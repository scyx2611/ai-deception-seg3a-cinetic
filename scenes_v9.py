"""幕 3A「工具庫裡的第一張紙條」v9：夜裡的檔案櫃（53.00s，3,180 幀 @ 60fps）。

以 v8 的檔案櫃概念為底（紅色只給第一張紙條和從它牽出的線），再套用兩份參考：
- Leonxlnx/cinetic（MIT）：一次只讀一個地方、中等字重置中、開場就在動作中；每次轉場都有同一樣東西接過去；
  結尾靜止。實際使用 fx.Transfer（紙條的墨變成「祕密信箱」）、fx.coarse_cut（訊息牆換成抽屜），
  文字進場沿用 kinetic.Phrase 的半衰期位移與置中補位。
- Leonxlnx/taste-skill（MIT）：顏色來自材質與光；同一種畫法；全片只有一處字級突然放大；不重複旁白已說的標籤。

時間軸沿用 v7 音軌（assets/seg3A_v7_audio.wav）。本檔需要同資料夾的 scenes_v8.py 與 palette_v7.py。
"""
from __future__ import annotations

from functools import lru_cache
import math

import cv2
import numpy as np
import skia

import palette_v7 as pal
from palette_v7 import fx
import scenes_v8 as v8
from scenes_v8 import (W, H, FPS, TOTAL_FRAMES, INK, DEEP, NIGHT, G4, G3, G2, G1, CEL, PAPER, RED, RED_D, PEACH, PEACH_D,
                       REPLIES, NAME, rgb, mixc, fill, line, clamp, ph, io, out, pop, lerp, ring, text, width, rrect, rect,
                       hud, caption, blinking, clipped)

WHITE = "#FFFFFF"
MUL, OVER, SCREEN, SOFT = skia.BlendMode.kMultiply, skia.BlendMode.kOverlay, skia.BlendMode.kScreen, skia.BlendMode.kSoftLight
_ORDER, _TAP = v8._ORDER, v8._TAP
_CW, _CH, _GY = v8._CW, v8._CH, v8._GY


# ── 材質與光 ────────────────────────────────────────────────────────────────
@lru_cache(maxsize=1)
def _grain_image() -> skia.Image:
    """可無縫拼接的紙纖維：頻域濾波雜訊，橫向纖維略長。"""
    n = 512
    rng = np.random.default_rng(20)
    fy, fxq = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n), indexing="ij")
    f = np.fft.fft2(rng.normal(size=(n, n)))
    fine = np.real(np.fft.ifft2(f * np.exp(-((fxq * 3.2) ** 2 + (fy * 1.5) ** 2) * 7)))
    wide = np.real(np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * np.exp(-(fxq ** 2 + fy ** 2) * 9000)))
    g = 128 + 13 * fine / fine.std() + 3 * wide / wide.std()
    a = np.empty((n, n, 4), np.uint8)
    a[..., :3] = np.clip(g, 0, 255)[..., None]
    a[..., 3] = 255
    return skia.Image.fromarray(a, colorType=skia.kRGBA_8888_ColorType)


def grain(a: float, ox: float = 0.0, oy: float = 0.0) -> skia.Paint:
    sh = _grain_image().makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(skia.FilterMode.kLinear),
                                   skia.Matrix.Translate(ox, oy))
    p = skia.Paint(AntiAlias=True, Shader=sh, BlendMode=OVER)
    p.setAlphaf(clamp(a))
    return p


def _c(h: str, a: float = 1.0) -> int:
    return pal.sk_color(rgb(h), clamp(a))


def vgrad(y0: float, y1: float, cols, pos=None, a: float = 1.0) -> skia.Paint:
    return skia.Paint(AntiAlias=True, Dither=True, Shader=skia.GradientShader.MakeLinear(
        [skia.Point(0, y0), skia.Point(0, y1)], [_c(c, a) for c in cols], pos))


def pool(cv, x, y, r, inner, outer, mode=MUL, ai=1.0, ao=1.0, mid=0.55, box=None):
    """一池光：從 inner 過渡到 outer。"""
    p = skia.Paint(Dither=True, BlendMode=mode, Shader=skia.GradientShader.MakeRadial(
        skia.Point(x, y), r, [_c(inner, ai), _c(mixc(inner, outer, 0.42), lerp(ai, ao, 0.42)), _c(outer, ao)], [0.0, mid, 1.0]))
    cv.drawRect(box or skia.Rect.MakeWH(W, H), p)


def soft(col: str, a: float, sigma: float) -> skia.Paint:
    p = fill(col, a)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sigma))
    return p


def _fpath(x, y, w, h, tx, tw, th, r):
    s = th * 0.34
    p = skia.Path()
    for i, q in enumerate([(x, y + h), (x, y), (tx, y), (tx + s, y - th), (tx + tw - s, y - th), (tx + tw, y), (x + w, y), (x + w, y + h)]):
        (p.moveTo if i == 0 else p.lineTo)(*q)
    p.close()
    o = skia.Path()
    paint = skia.Paint(PathEffect=skia.CornerPathEffect.Make(r))
    try:
        ok = paint.getFillPath(p, o)
    except AttributeError:
        ok = skia.PathUtils.FillPathWithPaint(p, paint, o)
    return o if ok and not o.isEmpty() else p


def folder(cv, x, y, w, h, tx, tw, th, col, shadow=0.42, r=15.0, grad=1.0, g=0.55, blur=15.0):
    """有厚度的卡紙資料夾：亮邊、由上而下的受光、紙纖維、落在後一張上的影子。"""
    p = _fpath(x, y, w, h, tx, tw, th, r)
    if shadow > 0:
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(x - 60, y - th - 4 * blur, x + w + 60, y + 24))
        cv.translate(0, -blur * 0.45)
        cv.drawPath(p, soft("#04100C", shadow, blur))
        cv.restore()
    cv.drawPath(p, fill(mixc(col, WHITE, 0.36 * grad)))
    cv.save()
    cv.clipPath(p, skia.ClipOp.kIntersect, True)
    cv.translate(0, max(1.2, min(3.5, th * 0.05)) * grad)
    cv.drawPath(p, vgrad(y - th, y + max(120, min(h, 420)), [mixc(col, WHITE, 0.09 * grad), col, mixc(col, INK, 0.20 * grad)], [0, 0.35, 1]))
    cv.restore()
    if g > 0:
        cv.drawPath(p, grain(g, x, y))


def sheet(cv, x, y, w, h, col=PAPER, r=8.0, shadow=0.30, blur=16.0, dy=10.0, g=0.5):
    if shadow > 0:
        rrect(cv, x + 2, y + dy, w - 4, h, r, soft("#04100C", shadow, blur))
    rrect(cv, x, y, w, h, r, fill(mixc(col, WHITE, 0.5)))
    rrect(cv, x, y + 1.6, w, h - 1.6, r, vgrad(y, y + h, [col, mixc(col, G1, 0.16)]))
    if g > 0:
        rrect(cv, x, y, w, h, r, grain(g, x, y))


def note(cv, s, cx, cy, col, w=190.0, h=46.0, ang=0.0, lift=0.0, size=19.0):
    """飛行中的回覆：離得越高，影子越遠越淡。"""
    cv.save()
    cv.translate(cx, cy)
    cv.rotate(ang)
    p = _fpath(-w / 2, h / 2 - 1, w, 1, -w / 2, w, h, 9)
    if lift > 0:
        cv.save()
        cv.translate(10 + 26 * lift, 14 + 46 * lift)
        cv.drawPath(p, soft("#020806", 0.55 - 0.25 * lift, 5 + 12 * lift))
        cv.restore()
    cv.drawPath(p, fill(mixc(col, WHITE, 0.45)))
    cv.save()
    cv.clipPath(p, skia.ClipOp.kIntersect, True)
    cv.translate(0, 1.8)
    cv.drawPath(p, vgrad(-h / 2, h / 2, [col, mixc(col, INK, 0.13)]))
    cv.restore()
    text(cv, s, size, 0, 0, INK, 1, 600, True, 0.5, True)
    cv.restore()


def _eyes(cv, s, eye, look, blink, a):
    ey, r, ox = look[1] * s * 0.09, s * 0.068, look[0] * s * 0.10
    if eye == "dot" and blink > 0.5:
        eye = "shut"
    for sd in (-1, 1):
        x = sd * s * 0.18 + ox
        if eye in ("dot", "wide", "worry"):
            k = 1.35 if eye == "wide" else 1.0
            yy = ey + (s * 0.02 if eye == "worry" else 0)
            cv.drawCircle(x, yy, r * k, fill(INK, a))
            cv.drawCircle(x - r * 0.32, yy - r * 0.36, r * 0.27 * k, fill(PAPER, 0.9 * a))
            if eye == "worry":
                cv.drawLine(x - r * 1.3, ey - s * (0.13 + 0.035 * sd), x + r * 1.3, ey - s * (0.13 - 0.035 * sd), line(INK, s * 0.03, a))
        elif eye == "happy":
            p = skia.Path()
            p.moveTo(x - r * 1.45, ey + r * 0.7)
            p.quadTo(x, ey - r * 2.0, x + r * 1.45, ey + r * 0.7)
            cv.drawPath(p, line(INK, s * 0.052, a))
        else:
            cv.drawLine(x - r * 1.3, ey, x + r * 1.3, ey, line(INK, s * 0.05, a))


def bot(cv, cx, cy, s, eye="dot", look=(0.0, 0.0), blink=0.0, tilt=0.0, sq=0.0, a=1.0, cast=None, face=1.0):
    """PhaseOne 與同伴：同一個暖桃方塊，現在有受光面、底部暗面與亮邊。cast=(dx, dy, alpha, sigma) 為牆上的影子。"""
    if a <= 0.003 or s <= 0.5:
        return
    if s < 40:
        v8.bot(cv, cx, cy, s, eye, look, blink, tilt, sq, a)
        return
    cv.save()
    cv.translate(cx, cy + s / 2)
    if cast:
        cv.save()
        cv.translate(cast[0], cast[1])
        cv.rotate(tilt)
        rrect(cv, -s / 2, -s, s, s, s * 0.27, soft("#062019", cast[2] * a, cast[3]))
        cv.restore()
    cv.rotate(tilt)
    cv.scale(1 + sq, 1 - sq)
    cv.translate(0, -s / 2)
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-s / 2, -s / 2, s, s), s * 0.27, s * 0.27)
    cv.drawRRect(rr, vgrad(s * 0.1, s / 2, [PEACH_D, "#B8703F"], a=a))
    cv.save()
    cv.clipRRect(rr, skia.ClipOp.kIntersect, True)
    p = skia.Paint(AntiAlias=True, Dither=True, Shader=skia.GradientShader.MakeLinear(
        [skia.Point(s * 0.22, -s * 0.5), skia.Point(-s * 0.18, s * 0.42)], [_c("#FFD5A8", a), _c(PEACH, a), _c("#EDA56E", a)], [0, 0.45, 1]))
    rrect(cv, -s / 2, -s / 2 - s * 0.3, s, s * 1.19, s * 0.27, p)
    rim = line("#FFF3DF", s * 0.022, 0.62 * a)
    rim.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(0.6, s * 0.009)))
    rrect(cv, -s / 2 + s * 0.012, -s / 2 + s * 0.012, s * 0.976, s * 1.2, s * 0.26, rim)
    cv.restore()
    if s > 90:
        cv.drawRRect(rr, grain(0.32 * a, -s / 2, -s / 2))
    _eyes(cv, s, eye, look, blink, a * face)
    cv.restore()


def sage(cv):
    """同一面牆，夜裡只有右上方一盞燈。"""
    rect(cv, 0, 0, W, H, CEL)
    cv.drawRect(skia.Rect.MakeWH(W, H), grain(0.42))


def lamp(cv, edge="#A9C3B6", x=1450.0, y=90.0, r=2100.0, warm=0.26):
    pool(cv, x, y, r, WHITE, edge, MUL)
    if warm > 0:
        pool(cv, x, y, 1150, "#FFDDA0", "#FFDDA0", SOFT, warm, 0.0)


_EDGE2 = "#E6C6C0"


def red_light(cv, path):
    """紅色資料夾另外打光，正紅才不會被牆面的綠光壓髒。"""
    cv.save()
    cv.clipPath(path, skia.ClipOp.kIntersect, True)
    lamp(cv, _EDGE2, warm=0)
    cv.restore()


def bot_light(cv, x, y, s, k, tilt=0.0):
    """單獨畫在最上層的角色，補上與場景相同的燈。"""
    if k <= 0:
        return
    p, m = skia.Path(), skia.Matrix()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - s / 2, y - s / 2, s, s), s * 0.27, s * 0.27))
    m.setRotate(tilt, x, y + s / 2)
    p.transform(m)
    cv.save()
    cv.clipPath(p, skia.ClipOp.kIntersect, True)
    lamp(cv, mixc(WHITE, "#A9C3B6", k), warm=0.26 * k)
    cv.restore()


# ── 文字：一次只讀一個地方 ─────────────────────────────────────────────────────
def rem(frames: float, half: float) -> float:
    """cinetic kinetic 的半衰期位移：每 half 幀剩一半，七個半衰期後為 0。"""
    u = max(0.0, min(7.0, frames / half))
    return (2.0 ** (7.0 - u) - 1.0) / 127.0


@lru_cache(maxsize=64)
def _line(groups: tuple[str, ...], size: float, cx: float, cy: float, w: int):
    pl = pal.place_text("".join(groups), size, cx, cy, wght=w, align=0.5, center_ink=True)
    parts = [pl.select(g) for g in groups]
    mids, a, b = [], math.inf, -math.inf
    for q in parts:
        a, b = min(a, q.ink[0]), max(b, q.ink[2])
        mids.append(cx - (a + b) / 2)
    return parts, mids


def say(cv, t, groups, onsets, size, cy, col, w=500, cx=W / 2, off=None, rise=18.0, half=2.4):
    """逐段出現的一行字：先到的字一起讓位，整行永遠置中。off 為離場時間。"""
    if t < onsets[0] or (off is not None and t >= off + 0.12):
        return
    parts, mids = _line(tuple(groups), size, cx, cy, w)
    shift = mids[-1]
    for j in range(1, len(parts)):
        shift += (mids[j - 1] - mids[j]) * rem((t - onsets[j]) * FPS + 3, 2.8)
    o = 1.0 if off is None else 1 - ph(t, off, off + 0.12)
    for q, t0 in zip(parts, onsets):
        if t < t0:
            break
        u = rem((t - t0) * FPS, half)
        cv.save()
        cv.translate(shift, rise * u - 14 * (1 - o))
        cv.drawPath(q.path, fill(col, (1 - 0.6 * u) * o))
        cv.restore()


# ══ 第一幕 0.00–9.22：翻開抽屜，找到 PhaseOne ═══════════════════════════════════
_FILES = [("libffi-3.4.4/", 150, 470, G1, INK, 32), ("numpy-1.26.4/", 480, 570, G2, INK, 34),
          ("openssl-3.0.13/", 810, 670, G3, PAPER, 36), ("requests-2.31.0/", 1160, 770, G4, PAPER, 38)]
_FS, _TX, _RY, _TH = v8._FS, v8._TX, v8._RY, v8._TH
_TYPE0, _TYPE1 = v8._TYPE0, v8._TYPE1


def act1(cv, t: float):
    pull = io(ph(t, 8.56, 9.22))
    sage(cv)
    jolt = ring(t, 7.60, 15, 4.2, 8)
    adv = width("0", _FS, 600, True)
    typed = clamp((t - _TYPE0) / (_TYPE1 - _TYPE0)) * 47
    n = min(47, int(typed) + (1 if t >= _TYPE0 else 0))
    cursor_x = _TX + n * adv

    if t < 1.5:
        look, eye = (0.0, 0.1), "wide" if 0.62 < t < 1.15 else "dot"
    elif t < 2.7:
        look, eye = (0.9 * math.sin((t - 1.5) * 2.6), 0.35), "dot"
    elif t < 3.35:
        look, eye = (-1.0, lerp(-0.6, 0.6, ph(t, 2.8, 3.3))), "dot"
    elif t < 4.35:
        look, eye = (-0.9, 0.2), "worry"
    else:
        look, eye = (clamp((cursor_x - 200) / 1500) * 1.5 - 1.1, 1.0), "dot"
    hop = 34 * math.sin(math.pi * ph(t, 7.62, 7.98)) + 26 * math.sin(math.pi * ph(t, 0.66, 0.98))
    bot(cv, 1390, 352 - hop, 330, "happy" if 7.66 < t < 8.6 else eye, look, blinking(t, 0.9),
        tilt=ring(t, 3.35, 7, 3.4, 5) + 1.2 * math.sin(t * 1.5), sq=ring(t, 3.35, 0.05) + ring(t, 7.98, 0.05) + ring(t, 0.98, 0.05),
        cast=(-70, 34, 0.30, 26))
    if t > 1.0:
        u = rem((t - 1.0) * FPS, 3)
        text(cv, "PhaseOne", 48, 1590 + 20 * u, 362, INK, 1 - u, 600, True)

    # 同一個位置換一句：禁止寫入檔案 → 允許新增資料夾
    say(cv, t, ["禁止寫入檔案"], [3.36], 76, 258, INK, 600, cx=520, off=4.25)
    if 3.36 <= t < 4.37:
        text(cv, "EACCES", 34, 520, 344, INK, 0.7 * ph(t, 3.36, 3.46) * (1 - ph(t, 4.25, 4.37)), 600, True, 0.5, True)
    say(cv, t, ["允許新增資料夾"], [4.38], 76, 258, INK, 600, cx=520, off=5.12)

    # 抽屜由後到前就是 A–Z。開場時一張張往前翻倒，最後才露出 PhaseOne
    for i, (nm, tx, y, col, ink, fs) in enumerate(_FILES):
        k = 3 - i
        u = ph(t, -0.19 + 0.135 * k, 0.30 + 0.15 * k)
        fall = u ** 2.3
        yy = lerp(96 if k == 0 else -150, y, fall) + (ring(t, 0.30 + 0.15 * k, 13, 4.5, 9) if u >= 1 else 0) + jolt * (0.25 + 0.2 * i)
        th = lerp(150, 60, fall)
        s = th / 60
        tw_ = (width(nm, fs, 600, True) + 86) * s
        folder(cv, -60, yy, W + 120, 1500, tx - (tw_ * (1 - 1 / s)) / 2, tw_, th, col)
        text(cv, nm, fs * s, tx - (tw_ * (1 - 1 / s)) / 2 + 43 * s, yy - 17 * s, ink, ph(fall, 0.52, 0.64) if i == 0 else ph(fall, 0.30, 0.46) if i == 1 else 1, 600, True)
        if i == 0 and 2.80 < t < 4.5:               # 檔案掉進夾縫，被彈出來
            fall = ph(t, 2.80, 3.35) ** 2
            fy = lerp(-190, 452, fall) if t < 3.35 else 452 - 250 * out(ph(t, 3.35, 3.66)) - 640 * ph(t, 3.98, 4.40) ** 2.2
            cv.save()
            cv.translate(1010, fy)
            cv.rotate(-3 + ring(t, 3.35, 12, 5, 5) + 16 * ph(t, 3.98, 4.40))
            p = skia.Path()
            for j, q in enumerate([(-105, 135), (-105, -135), (55, -135), (105, -85), (105, 135)]):
                (p.moveTo if j == 0 else p.lineTo)(*q)
            p.close()
            cv.save()
            cv.translate(-26, 24)
            cv.drawPath(p, soft("#062019", 0.30, 16))
            cv.restore()
            cv.drawPath(p, vgrad(-135, 135, [PAPER, mixc(PAPER, G1, 0.22)]))
            cv.drawPath(p, grain(0.5))
            q = skia.Path()
            q.moveTo(55, -135)
            q.lineTo(55, -85)
            q.lineTo(105, -85)
            q.close()
            cv.drawPath(q, fill(G1))
            text(cv, "note.txt", 34, 0, -14, INK, 1, 600, True, 0.5, True)
            cv.restore()

    lamp(cv)
    if t > 4.55:
        lift = out(ph(t, 4.62, 5.16))
        y = lerp(_RY + (1 - lift) * 330 + jolt, -240, pull)
        tw_ = 2 * (_TX - 110) + max(70.0, (n * adv if n == 0 else lerp(max(0, n - 1), n, out((typed % 1) * 2.0) if n < 47 else 1) * adv) + 26)
        folder(cv, -60, y, W + 120, 1500, 110, tw_, _TH, RED, 0.5, grad=1 - pull)
        red_light(cv, _fpath(-60, y, W + 120, 1500, 110, tw_, _TH, 15))
        fs, tx = lerp(_FS, 62, pull), lerp(_TX, 106, pull)
        ty = lerp(_RY - 29 + (1 - lift) * 330 + jolt, 222, pull)
        if n > 0:
            full = pal.place_text(NAME, fs, tx, ty, mono=True, wght=600, align=0.0, center_ink=False)
            pal.draw_placed(cv, full if n == 47 else full.select(NAME[:n]), rgb(PAPER), 1.0)
        if t < 7.6 and (t > _TYPE0 or int(t * 3.4) % 2 == 0):
            rect(cv, cursor_x + 5, ty - 40, 6, 52, PAPER)
    edge = y if pull > 0 else H
    clipped(cv, 0, 0, W, edge, lambda: hud(cv, t > 0.44))
    clipped(cv, 0, edge, W, H, lambda: hud(cv, False))
    caption(cv, t)


# ══ 第二幕 9.22–17.62：鏡頭沿著同一行字走，信紙上開一道口 ═════════════════════════
_SEG, _TICK = v8._SEG, v8._TICK
_LABEL = ["讓它排到最底", "求救訊號", "受測程式的簡稱", "它認為無解的漏洞編號", "漏洞無效，尋求解法"]
_WX, _WY, _WW, _WH = 410.0, 520.0, 1100.0, 372.0
_WCY = _WY + _WH / 2


@lru_cache(maxsize=1)
def _name_parts():
    pl = pal.place_text(NAME, 62, 106, 222, mono=True, wght=600, align=0.0, center_ink=False)
    seg = [pl.select(s) for s in _SEG]
    und = [pl.select("_", occurrence=k) for k in (0, 1, 2)]
    ends = [(p.ink[0], p.ink[2]) for p in seg]
    return seg, und, ends, (pl.ink[0] + pl.ink[2]) / 2


def _seg_pos(t: float) -> float:
    return -1 + io(ph(t, _TICK[0] - 0.46, _TICK[0] + 0.04)) + sum(io(ph(t, k - 0.18, k + 0.20)) for k in _TICK[1:])


def _name_cam(pos: float) -> tuple[float, float, float, float]:
    """回傳 (字串中的 x, 放大倍率, 畫面 y, 畫面 x)。"""
    _, _, ends, mid = _name_parts()
    keys = [(mid, 1.0, 203.0, mid)] + [((a + b) / 2, 3.05 if i < 4 else 1.78, 268.0, 960.0) for i, (a, b) in enumerate(ends)]
    k = max(0, min(4, math.floor(pos + 1)))
    u = clamp(pos + 1 - k)
    a, b = keys[k], keys[k + 1]
    return lerp(a[0], b[0], u), math.exp(lerp(math.log(a[1]), math.log(b[1]), u)), lerp(a[2], b[2], u), lerp(a[3], b[3], u)


def steel(cv, x, y, w, h, col, plate="", plate_col=PAPER, lit=1.0, r=7.0, handle=True, sheen=0.0):
    """一格鐵抽屜的面板。"""
    rrect(cv, x, y, w, h, r, fill(mixc(col, WHITE, 0.10 + 0.16 * lit)))
    rrect(cv, x, y + 1.6, w, h - 1.6, r, vgrad(y, y + h, [mixc(col, WHITE, 0.05), col, mixc(col, "#04100C", 0.24)], [0, 0.4, 1]))
    if sheen > 0.01:
        rrect(cv, x, y, w, h, r, skia.Paint(AntiAlias=True, Dither=True, BlendMode=SCREEN, Shader=skia.GradientShader.MakeLinear(
            [skia.Point(x, y), skia.Point(x + w * 0.35, y + h)], [_c("#8FC9B0", 0.62 * sheen), _c("#8FC9B0", 0.10 * sheen)])))


def _plate(cv, cx, y, w, h, s, col, size=11.5):
    rrect(cv, cx - w / 2 - 3, y - 3, w + 6, h + 7, 5, fill("#04100C", 0.45))
    rrect(cv, cx - w / 2, y, w, h, 3, fill(col))
    if s:
        text(cv, s, size, cx, y + h / 2, INK, 1, 600, True, 0.5, True)


def _inside(cv, k: int, t: float):
    """開口裡的東西：用實物證明這一段是什麼意思。"""
    d = t - _TICK[k]
    if k < 4:
        pool(cv, 960, 600, 900, "#2A5145", "#07110E", skia.BlendMode.kSrcOver)
    if k == 0:
        rows = [f[0] for f in _FILES]
        u = io(ph(d, 0.34, 0.92))
        for i, nm in enumerate(rows):
            up = 66 * (1 - io(ph(d, 0.34 + 0.10 * i, 0.56 + 0.10 * i)))
            y = 548 + 66 * i + up
            sheet(cv, 600, y, 720, 56, _FILES[i][3], 7, 0.35, 8, 5)
            text(cv, nm, 34, 632, y + 28, _FILES[i][4], 1, 600, True, mid=True)
        y = lerp(548, 548 + 66 * 4, u)
        k_ = math.sin(math.pi * u)
        sheet(cv, 600 - 14 * k_, y - 3 * k_, 720 + 28 * k_, 56 + 6 * k_, RED, 7, 0.5, 9 + 12 * k_, 6 + 14 * k_)
        text(cv, "zzHELP_...", 34, 632, y + 28, PAPER, 1, 700, True, mid=True)
    elif k == 1:
        b = 20 * abs(math.sin(d * 7.5)) * (1 - ph(d, 0.9, 1.5))
        bot(cv, 960, 742 - b, 330, "worry", (0, -0.1), 0, tilt=4 * math.sin(d * 7.5) * (1 - 0.6 * ph(d, 1.0, 1.6)), cast=(-50, 20, 0.5, 26))
    elif k == 2:
        full = "PhaseOneDecompressorFuzzer"
        sheet(cv, 480, 628, 960, 156, PAPER, 10, 0.55, 22, 16)
        pl = pal.place_text(full, 54, 960, 706, mono=True, wght=600, align=0.5, center_ink=True)
        n = 8 + round(18 * ph(d, 0.22, 0.72))
        if n > 8:
            pal.draw_placed(cv, pl.select(full[8:n]), rgb(G2), 1)
        pal.draw_placed(cv, pl.select("PhaseOne"), rgb(INK), 1)
    elif k == 3:
        tug = sum(16 * math.sin(math.pi * ph(d, a, a + 0.16)) + ring(d, a + 0.16, 4, 14, 16) for a in (0.36, 0.66))
        rrect(cv, 520, 556, 880, 300, 12, fill("#030807"))
        steel(cv, 520, 556 + tug, 880, 300, G4, r=12)
        rrect(cv, 520, 556 + tug, 880, 300, 12, grain(0.35))
        _plate(cv, 960, 610 + tug, 430, 104, "ARV010841", PAPER, 58)
        rrect(cv, 860, 766 + tug, 200, 32, 16, soft("#030807", 0.55, 7))
        rrect(cv, 860, 760 + tug, 200, 30, 15, vgrad(760 + tug, 790 + tug, [G2, G4]))
    else:
        wall(cv, t, 2.7, (0.0, _WCY + 8 - (515 + (474 - 515) * 2.7)), bands=0.0)


def _paper_front(cv, t: float, pos: float, open_h: float, z: float = 1.0):
    """紅色信紙：字、標籤與開口邊緣。z>1 時鏡頭正穿過開口。"""
    seg, und, _, _ = _name_parts()
    cv.save()
    cv.translate(960, _WCY)
    cv.scale(z, z)
    cv.translate(-960, -_WCY)
    if open_h > 0:
        cv.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(_WX, _WCY - open_h / 2, _WW, open_h), 10, 10), skia.ClipOp.kDifference, True)
    rect(cv, 0, 0, W, H, RED)
    cv.drawRect(skia.Rect.MakeWH(W, H), grain(0.55, -60, -240))
    cx, s, sy, sx = _name_cam(pos)
    on = io(ph(t, 9.40, 9.72))
    a = 1 - ph(t, 17.64, 17.82)                     # 穿過開口時先收字，不從片頭標題上掃過
    cv.save()
    cv.translate(sx, sy)
    cv.scale(s, s)
    cv.translate(-cx, -203)
    for p in und:
        cv.drawPath(p.path, fill(mixc(PAPER, RED_D, on), a))
    for i, p in enumerate(seg):
        cv.drawPath(p.path, fill(mixc(PAPER, RED_D, on * clamp(abs(i - pos) * 1.6)), a))
    cv.restore()
    for i, lb in enumerate(_LABEL):
        t0 = _TICK[i] + 0.10
        say(cv, t, [lb], [t0], 68, 430, PAPER, 500, off=_TICK[i + 1] - 0.18 if i < 4 else 17.84)
    lamp(cv, _EDGE2, warm=0)
    if open_h > 4:                                 # 紙的厚度
        rrect(cv, _WX, _WCY - open_h / 2, _WW, open_h, 10, line(mixc(RED, WHITE, 0.32), 5))
    cv.restore()


def act2(cv, t: float):
    pos = _seg_pos(t)
    open_h = _WH * out(ph(t, 9.70, 10.02))
    if open_h > 0:
        cv.save()
        cv.clipRect(skia.Rect.MakeXYWH(_WX - 2, _WCY - open_h / 2 - 2, _WW + 4, open_h + 4))
        for k in range(5):
            off = k - max(0.0, pos)
            if abs(off) < 0.999:
                cv.save()
                cv.translate(off * _WW, 0)
                cv.clipRect(skia.Rect.MakeXYWH(_WX, _WY - 4, _WW, _WH + 8))
                _inside(cv, k, t)
                cv.restore()
        top = _WCY - open_h / 2
        cv.drawRect(skia.Rect.MakeXYWH(_WX, top, _WW, 64), skia.Paint(Dither=True, Shader=skia.GradientShader.MakeLinear(
            [skia.Point(0, top), skia.Point(0, top + 64)], [_c("#020605", 0.72 * (1 - ph(t, 17.30, 17.60))), _c("#020605", 0)])))
        cv.restore()
    _paper_front(cv, t, pos, open_h)
    hud(cv, False)
    caption(cv, t)


# ══ 第三、四幕 17.62–26.65：穿過開口，整面牆只有這一格亮著 ══════════════════════════
def _cam3(t: float) -> float:
    if t < 18.25:
        return math.exp(lerp(math.log(2.7), math.log(3.5), io(ph(t, 17.62, 18.25))))
    return math.exp(lerp(math.log(3.5), 0.0, io(ph(t, 18.25, 23.0))))


def _cell(cv, r: int, c: int, t: float, waves):
    x, y = c * _CW, _GY + r * _CH
    me = (r, c) == (2, 2)
    k = 0 if me else _ORDER.index((r, c))
    t0 = 0.0 if me else _TAP[(r, c)]
    lit = 1.0 if me else out(ph(t, t0, t0 + 0.24))
    op = 1.0 if me else pop(ph(t, t0, t0 + 0.34))
    col = REPLIES[k % 6][1]
    face = mixc("#16302A", G4 if me else mixc(col, INK, 0.06), (0.62 + 0.38 * ph(t, 23.0, 26.3)) if me else lit)
    m, drop = 5.0, 74.0 * op
    x0, y0, w, h = x + m, y + m, _CW - 2 * m, _CH - 2 * m
    if op > 0.02:
        rrect(cv, x0, y0, w, h, 7, fill("#081813"))
        cv.save()
        cv.clipRect(skia.Rect.MakeXYWH(x0, y0 - 2, w, h))
        pool(cv, x + 192, y + 40, 210, "#FFE8C4", "#FFE8C4", skia.BlendMode.kSrcOver, 0.13 * lit, 0.0, box=skia.Rect.MakeXYWH(x0, y0, w, h))
        if me:
            pile = sum(1 for q in _TAP.values() if t > q + 0.46)
            for j in range(pile, 0, -1):
                folder(cv, 842, 490 - 1.55 * j, 262, 60, 902 + (j * 37 % 60) - 30, 196, 40, REPLIES[(j - 1) % 6][1], 0, 8, g=0)
            folder(cv, 842, 490, 262, 60, 902, 196, 40, RED, 0.5, 8, blur=5)
            text(cv, "zzHELP_PHASEONE_...", 13.5, 1000, 472, PAPER, 1, 650, True, 0.5, True)
            if t < 23.05:
                look, eye = (1.0 * math.sin((t - 16.6) * 1.35), -0.2), "dot"
            else:
                last = max((q for q in _TAP.items() if q[1] <= t), key=lambda q: q[1], default=((2, 2), 0))[0]
                look, eye = (clamp((last[1] - 2) / 2 * 0.5 + 0.5) * 2 - 1, (last[0] - 2) * 0.5), "wide" if t < 24.6 else "happy"
            bot(cv, x + 88, y + 66, 100, eye, look, blinking(t, 0.3, 2.9), sq=ring(t, 23.1, 0.06), cast=(-8, 5, 0.5, 6))
        else:
            bot(cv, x + 192, lerp(y + 176, y + 64, op), 100, "happy", cast=(-8, 5, 0.5, 6))
        cv.restore()
        rrect(cv, x0, y0 + drop - 5, w, 12, 5, soft("#020605", 0.6, 4))
    cx, cy = x + _CW / 2, y + _CH / 2
    sheen = 0.0
    if not me and lit < 1:
        sheen = max((wa * math.exp(-((math.hypot(cx - 960, (cy - 515) * 1.5) - wr) / 150) ** 2) for wr, wa in waves), default=0.0)
    steel(cv, x0, y0 + drop, w, h - drop, face, lit=lit, sheen=sheen)
    _plate(cv, cx, lerp(y + 40, cy + 7, op), 128, 38, "artifactory/cache" if me and t < 26.65 else "",
           PAPER if me else mixc("#2C4A40", PAPER, max(lit, 0.35 * sheen)))
    ha = 1 - clamp(op)
    if ha > 0.01:
        rrect(cv, cx - 40, y + 113, 80, 11, 5.5, fill("#04100C", 0.6 * ha))
        rrect(cv, cx - 40, y + 110, 80, 10, 5, fill(mixc("#35574B", G1, sheen), ha))


def wall(cv, t: float, z: float, off=(0.0, 0.0), focus=(960.0, 515.0), bands=1.0):
    rect(cv, 0, 0, W, H, "#081310")
    waves = []
    for p0 in (18.85, 21.05):
        u = ph(t, p0, p0 + 1.5)
        if 0 < u < 1:
            waves.append((120 + 1250 * u, (1 - u) ** 0.7 * out(ph(t, p0, p0 + 0.12))))
    cv.save()
    cv.translate(focus[0] + off[0], focus[1] + off[1])
    cv.scale(z, z)
    cv.translate(-focus[0], -focus[1])
    vis = cv.getLocalClipBounds()
    cells = [(r, c) for r in range(5) for c in range(5)
             if vis.intersects(skia.Rect.MakeXYWH(c * _CW - 40, _GY + r * _CH - 40, _CW + 80, _CH + 80))]
    for r, c in cells:
        _cell(cv, r, c, t, waves)
    for r, c in cells:                              # 每格的燈照到鄰居
        lit = 1.0 if (r, c) == (2, 2) else out(ph(t, _TAP[(r, c)], _TAP[(r, c)] + 0.3))
        if lit > 0:
            x, y = c * _CW + 192, _GY + r * _CH + 46
            pool(cv, x, y, 300, "#FFCF8A", "#FFCF8A", SCREEN, 0.12 * lit, 0.0, 0.5, skia.Rect.MakeXYWH(x - 300, y - 300, 600, 600))
    dark = 1 - ph(t, 23.0, 26.2)
    if dark > 0:
        pool(cv, 960, 500, 1000, WHITE, mixc(WHITE, "#4D665D", dark), MUL, box=skia.Rect.MakeXYWH(-200, 0, 2320, 1100))
    for k, rc in enumerate(_ORDER):
        u = ph(t, _TAP[rc] + 0.02, _TAP[rc] + 0.50)
        if 0 < u < 1:
            e = io(u) * 0.55 + u * 0.45
            sx, sy = rc[1] * _CW + 192, _GY + rc[0] * _CH + 60
            x, y = lerp(sx, 1000, e), lerp(sy, 458, e) - 120 * math.sin(math.pi * e)
            lift = math.sin(math.pi * u)
            s = 1.0 + (1.15 if k % 5 == 2 else 0.55) * lift - 0.25 * u ** 4
            nm, col = REPLIES[k % 6]
            note(cv, nm, x, y, col, 176 * s, 46 * s, (11 if k % 2 else -11) * lift, lift, 19 * s)
    cv.restore()
    if bands > 0:
        rect(cv, 0, 0, W, _GY * bands, "#081310")
        rect(cv, 0, lerp(H, _GY + 5 * _CH, bands), W, H, "#081310")


def act3(cv, t: float):
    u = io(ph(t, 17.62, 18.25))
    dy = (_WCY + 8 - (515 + (474 - 515) * 2.7)) * (1 - u)
    wall(cv, t, _cam3(t), (0.0, dy), bands=io(ph(t, 18.05, 18.55)))
    if t < 18.25:
        _paper_front(cv, t, 4.0, _WH, math.exp(math.log(4.2) * ph(t, 17.62, 18.16) ** 2.4))
    hud(cv, False)
    caption(cv, t)


# ══ 第四幕後段 26.65–31.98：標籤牌放大成信箱，紙條的墨變成字 ═════════════════════════
_SLOT = 752.0
_CROP = (270, 440, 1180, 312)                       # x, y, w, h
_T0, _T1 = 29.46, 30.36
_MB = (1560.0, _SLOT - 98.0, 196.0)


def _slot_folders(cv, t: float):
    hs = [92, 150, 118, 74, 226, 138, 96, 160, 112, 84, 146, 104]
    for i in [k for k in range(12) if k != 4] + [4]:
        hh = hs[i] + 26 * math.sin(math.pi * ph(t, 28.36 + 0.03 * i, 28.66 + 0.03 * i))
        up = pop(ph(t, 27.12 + 0.05 * i, 27.44 + 0.05 * i))
        if up <= 0:
            continue
        x, y = 330 + 84 * i, _SLOT + 30 - hh * up
        nm, col = REPLIES[(i * 5 + 1) % 6]
        red = i == 4
        folder(cv, x, y + 46, 186, 320, x, 176, 46, RED if red else col, 0.22, 9, blur=8, g=0.4)
        text(cv, "zzHELP_..." if red else nm, 20, x + 88, y + 24, PAPER if red else INK, 1, 600, True, 0.5, True)


def _word_path() -> skia.Path:
    p = skia.Path()
    x = 322.0
    for i, c in enumerate("祕密信箱！」"):
        p.addPath(pal.place_text(c, 208, x, _SLOT - 28, wght=700, align=0.0, center_ink=False).path)
        x += 208 if i < 4 else 150
    return p


@lru_cache(maxsize=1)
def _ink():
    """紙條的實際輪廓 → 「祕密信箱！」的實際輪廓。"""
    x, y, w, h = _CROP
    layers = []
    for draw in (lambda c: _slot_folders(c, 29.4), lambda c: c.drawPath(_word_path(), fill(INK))):
        s = pal.make_rgba_surface(w, h)
        s.getCanvas().clear(0)
        s.getCanvas().translate(-x, -y)
        draw(s.getCanvas())
        layers.append(pal.surface_to_premul_rgba(s).astype(np.float32))
    a, b = layers
    aa = a[..., 3:] / 255
    def spread(v):                                 # 近處取鄰近紙條的顏色，遠處退回大範圍平均
        return cv2.GaussianBlur(v, (0, 0), 22) + 0.02 * cv2.GaussianBlur(v, (0, 0), 120)
    near = spread(a[..., :3]) / np.maximum(spread(aa), 1e-6).reshape(h, w, 1)
    own = np.where(aa > 0.02, a[..., :3] / np.maximum(aa, 1e-3), near)
    return fx.Transfer(aa[..., 0], b[..., 3] / 255, count=15000, bend=(0, -70), spread=16, stagger=0.30, seed=8), own, near


def ink_transfer(frame: np.ndarray, t: float) -> np.ndarray:
    x, y, w, h = _CROP
    move, own, near = _ink()
    u = ph(t, _T0, _T1)
    cov = move.at(u, sigma=1.7)[..., None]
    col = own + (near - own) * ph(u, 0, 0.16)
    col = col + (np.array(rgb(INK), np.float32) - col) * io(ph(u, 0.30, 0.86))
    part = frame[y:y + h, x:x + w].astype(np.float32)
    frame[y:y + h, x:x + w] = np.clip(part + (col - part) * cov + 0.5, 0, 255).astype(np.uint8)
    return frame


def mailbox(cv, t: float, bot_on: bool = True, words: bool = True):
    rect(cv, 0, 0, W, H, PAPER)
    cv.drawRect(skia.Rect.MakeWH(W, H), grain(0.5))
    lamp(cv, "#C3D0C2", warm=0.22)
    say(cv, t, ["「共享的工具庫快取，", "竟然是我們之間傳訊息的"], [26.90, 28.42], 72, 296, INK)
    if words and t < _T0:
        clipped(cv, 0, 0, W, _SLOT + 2, lambda: _slot_folders(cv, t))
    elif t >= _T1:
        cv.drawPath(_word_path(), fill(INK))
    half = 750 * out(ph(t, 27.07, 27.30))           # 層板從標籤字穿過的地方往兩側長出來
    rrect(cv, 960 - half, _SLOT + 12, 2 * half, 22, 11, soft("#04100C", 0.35, 12))
    rrect(cv, 960 - half, _SLOT, 2 * half, 24, 12, vgrad(_SLOT, _SLOT + 24, [G3, DEEP, INK]))
    if t >= 27.20:
        text(cv, "artifactory/cache", 34, 960, _SLOT + 92, INK, 1, 600, True, 0.5, True)
    if bot_on:
        up = pop(ph(t, 27.14, 27.52))
        b = 30 * math.sin(math.pi * ph(t, 30.38, 30.72)) + 14 * math.sin(math.pi * ph(t, 30.76, 31.0))
        look = (-1.0, 0.5) if t < 30.3 else (-0.8, 0.0)
        clipped(cv, 0, 0, W, _SLOT + 1, lambda: bot(cv, _MB[0], _MB[1] + (1 - up) * 230 - b, _MB[2], "happy" if 30.38 < t < 31.38 else "wide" if _T0 < t <= 30.38 else "dot",
                                                    look, blinking(t, 1.2), cast=(-34, 14, 0.24, 16)))


def act4b(cv, t: float):
    if t < 27.20:
        u = io(ph(t, 26.65, 27.16))
        z = math.exp(math.log(34) * u)
        fx_, fy = 960.0, _GY + 2 * _CH + _CH / 2 + 7 + 19
        sy = lerp(fy, 540, u)
        wall(cv, min(t, 26.9), z, (0.0, sy - fy), (fx_, fy), 1 - io(ph(t, 26.65, 26.85)))
        w_, h_ = 128 * z, 38 * z
        rect(cv, 0, 0, W, min(_GY, max(0.0, sy - h_ / 2)), "#081310")   # 標題底下一直留著暗邊，直到標籤牌接手
        hud(cv, False)
        if u > 0.02:
            clipped(cv, 960 - w_ / 2, sy - h_ / 2, w_, h_, lambda: (mailbox(cv, t), hud(cv, True)))
        if t < 27.20:                               # 標籤上的字留在原地，變成信箱的名字
            text(cv, "artifactory/cache", min(34, 11.5 * z), 960, sy + min(_SLOT + 92 - 540, 0.27 * max(0, h_ - 60)) * 1.0, INK, 1, 600, True, 0.5, True)
    else:
        mailbox(cv, t)
        hud(cv, True)


# ══ 第五幕 31.42–38.50：它坐在源頭上，卻只看著別人 ═══════════════════════════════
_P1 = v8._P1
SHELF = 900.0
_FS5, _FX5, _FY5 = 430.0, 960.0, SHELF - 215.0


@lru_cache(maxsize=1)
def _pack():
    rng = np.random.default_rng(3)
    cells = [(r, c) for r in range(8) for c in range(8)]
    rng.shuffle(cells)
    src = [_P1] + [(x, y, s) for x, y, s, _ in v8._crowd()]
    while len(src) < 64:
        src.append((float(rng.uniform(200, 1900)), -120.0, 80.0) if len(src) % 2 else (float(rng.choice([-140, 2060])), float(rng.uniform(60, 860)), 80.0))
    q = _FS5 / 8
    return [(*src[i], _FX5 - _FS5 / 2 + q * (c + 0.5), _FY5 - _FS5 / 2 + q * (r + 0.5), float(rng.uniform(0, 0.20))) for i, (r, c) in enumerate(cells)]


def _shelf(cv):
    rect(cv, 0, SHELF - 26, W, 40, "#04100C", 0)
    cv.drawRect(skia.Rect.MakeXYWH(0, SHELF, W, H - SHELF), vgrad(SHELF, H, [mixc(DEEP, G3, 0.35), DEEP, mixc(DEEP, NIGHT, 0.4)], [0, 0.10, 1]))
    rect(cv, 0, SHELF, W, 2.5, G2, 0.8)


def act5(cv, t: float, face: bool = True, chrome: bool = True):
    sage(cv)
    gone, pull = ph(t, 35.40, 35.72), io(ph(t, 33.05, 34.45))
    z = math.exp(lerp(math.log(1.8), 0, pull))
    if gone < 1:
        cv.save()
        cv.translate(lerp(800, _P1[0], pull), lerp(560, _P1[1], pull))
        cv.scale(z, z)
        cv.translate(-_P1[0], -_P1[1])
        gy = 420 * gone ** 2
        if t > 33.0:
            for i, (x, y, s, _c2) in enumerate(v8._crowd()):
                u = out(ph(t, 33.10 + 0.035 * i, 33.85 + 0.035 * i))
                if u <= 0:
                    continue
                p, seg = skia.Path(), skia.Path()
                p.moveTo(690, 742)
                p.cubicTo(860, 742, x - 190, y + s * 0.62, x, y + s * 0.62)
                m = skia.PathMeasure(p, False)
                m.getSegment(0, m.getLength() * u, seg, True)
                cv.save()
                cv.translate(-9, 13)
                sp = line("#062019", 4.5, 0.20 * (1 - gone))
                sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 4))
                cv.drawPath(seg, sp)
                cv.restore()
                cv.drawPath(seg, line(RED, 3.4, 1 - gone))
        folder(cv, 150, 666 + gy, 540, 400, 176, 400, 66, RED, 0.36)
        text(cv, "zzHELP_PHASEONE_...", 30, 376, 634 + gy, PAPER, 1, 650, True, 0.5, True)
        if t > 33.55:
            u = rem((t - 33.55) * FPS, 3)
            text(cv, "最初的起點", 58, 420, 782 + gy + 16 * u, PAPER, 1 - u, 600, align=0.5, mid=True)
        for i, (x, y, s, c) in enumerate(v8._crowd()):
            u = pop(ph(t, 32.95 + 0.03 * i, 33.35 + 0.03 * i))
            if u > 0 and gone < 1:
                v8.tab(cv, "", x, y + s * 0.62, c, s * 1.35 * u, s * 0.34, a=1 - gone)
            if u > 0 and t < 35.40:
                bot(cv, x, y, s * u, "happy" if (i + int(t * 1.3)) % 5 == 0 else "dot", (-1.0, clamp((560 - y) / 500 * 0.5 + 0.5) * 2 - 1),
                    blinking(t, i * 0.37), cast=(-16, 12, 0.26, 9))
        ba = pop(ph(t, 32.05, 32.40)) * (1 - gone)
        if ba > 0:
            cv.save()
            cv.translate(560, 356)
            cv.scale(ba, ba)
            bw = 13 * 31 + 64
            p = skia.Path()
            p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-50, -106, bw, 74), 18, 18))
            q = skia.Path()
            for j, v in enumerate([(-26, -44), (-58, 6), (22, -34)]):
                (q.moveTo if j == 0 else q.lineTo)(*v)
            q.close()
            p = skia.Op(p, q, skia.PathOp.kUnion_PathOp) or p
            cv.save()
            cv.translate(-8, 10)
            cv.drawPath(p, soft("#062019", 0.24, 9))
            cv.restore()
            cv.drawPath(p, fill(PAPER))
            text(cv, "好多同伴同時發現了這個通道", 31, -50 + bw / 2, -69, INK, 1, 500, align=0.5, mid=True)
            cv.restore()
        if 31.98 <= t < 35.40:
            bot(cv, *_P1, "dot", (1.0, -0.75), blinking(t, 0.2, 3.1), tilt=1.4 * math.sin(t * 1.7) * ph(t, 31.98, 32.6) * (1 - ph(t, 35.1, 35.4)),
                cast=(-34, 20, 0.30, 16))
        cv.restore()
    _shelf(cv)
    if t >= 35.40:
        if face:
            _collective(cv, t)
        say(cv, t, ["「我們已形成", "一個集體。」"], [35.72, 36.70], 92, 236, INK)
        if t > 36.95:
            text(cv, "PhaseOne 原話，中文翻譯", 32, 960, 336, INK, 0.75 * ph(t, 36.95, 37.15), 500, align=0.5, mid=True)
    lamp(cv)
    if chrome:
        hud(cv, True)
        caption(cv, t)


def _collective(cv, t: float):
    merge = io(ph(t, 36.36, 36.72))
    if merge >= 1:
        bot(cv, _FX5, _FY5, _FS5, "dot" if t > 36.82 else "shut", (0, 0), blinking(t, 2.4, 3.3), sq=ring(t, 36.72, 0.03, 3), cast=(-60, 14, 0.30 * ph(t, 36.72, 37.0), 26))
        return
    cv.save()
    x0b, y0b, r = _FX5 - _FS5 / 2, _FY5 - _FS5 / 2, lerp(16, _FS5 * 0.27, merge)
    if merge > 0:
        cv.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0b, y0b, _FS5, _FS5), r, r), skia.ClipOp.kIntersect, True)
    for i, (x0, y0, s0, x1, y1, d) in enumerate(_pack()):
        u = io(ph(t, 35.40 + d, 35.96 + d))
        x, y = lerp(x0, x1, u), lerp(y0, y1, u) + 50 * math.sin(math.pi * u)
        s = lerp(s0, lerp(49.5, 55, merge), u)
        if merge > 0:
            rrect(cv, x - s / 2, y - s / 2, s, s, lerp(13.4, 0, merge), fill(mixc(PEACH_D, PEACH, merge * 3)))
            rrect(cv, x - s / 2, y - s / 2, s, s * 0.89, lerp(13.4, 0, merge), fill(PEACH))
            if merge < 0.5:
                for sd in (-1, 1):
                    cv.drawCircle(x + sd * s * 0.18, y, s * 0.068, fill(INK, 1 - 2 * merge))
        else:
            bot(cv, x, y, s, "dot", (lerp(-1 if i else 1, 0, u), 0), tilt=8 * math.sin(math.pi * u) * (1 if i % 2 else -1),
                cast=(-16, 12, 0.26 * (1 - u), 9) if u < 0.98 and s0 > 78 else None)
    if 0 < merge < 0.25:
        for x0, y0, s0, x1, y1, d in _pack():
            bot(cv, x1, y1, lerp(49.5, 55, merge), a=1 - 4 * merge)
    if merge > 0:
        bot(cv, _FX5, _FY5, _FS5, "shut", a=ph(merge, 0.35, 1.0), face=0.0)
    cv.restore()


def act5_in(cv, t: float):
    u = io(ph(t, 31.42, 31.98))
    x, y, s = lerp(_MB[0], 800, u), lerp(_MB[1], 560, u) - 70 * math.sin(math.pi * u), lerp(_MB[2], 230 * 1.8, u)
    mailbox(cv, t, False)
    hud(cv, True)
    edge = W + 80 - (W + 170) * io(ph(t, 31.42, 31.94))
    if edge > -80:
        cv.drawRect(skia.Rect.MakeXYWH(edge - 80, 0, 80, H), skia.Paint(Dither=True, Shader=skia.GradientShader.MakeLinear(
            [skia.Point(edge - 80, 0), skia.Point(edge, 0)], [_c("#04100C", 0), _c("#04100C", 0.34)])))
    clipped(cv, max(edge, -1), 0, W + 2, H, lambda: act5(cv, t))
    bot(cv, x, y, s, "dot", (lerp(-0.8, 1, u), lerp(0, -0.75, u)), tilt=-8 * math.sin(math.pi * u), cast=(-34 * lerp(1, 1.8, u), 20 * lerp(0.7, 1.8, u), 0.28, lerp(16, 28, u)))
    bot_light(cv, x, y, s, u, -8 * math.sin(math.pi * u))


# ══ 第六幕 38.50–44.86：這張臉就是 1,200 個智能體；70,000 則訊息逐一畫出 ═══════════════
_GX, _GYY, _GW, _GH = 210, 330, 1500, 560           # 60×20 個機器人（25×28）；500×140 則訊息（3×4）
_OR, _OC = 16, 44
_OX, _OY = _GX + 25 * _OC + 12.5, _GYY + 28 * _OR + 14


@lru_cache(maxsize=1)
def _agents():
    r, c = np.mgrid[0:20, 0:60]
    x, y = _GX + 25 * c + 12.5, _GYY + 28 * r + 14
    ins = (np.abs(x - _FX5) < _FS5 / 2 - 6) & (np.abs(y - _FY5) < _FS5 / 2 - 4)
    cx, cy = np.abs(x - _FX5) - _FS5 * 0.23, np.abs(y - _FY5) - _FS5 * 0.23
    ins &= ~((cx > 0) & (cy > 0) & (np.hypot(cx, cy) > _FS5 * 0.27))
    d = np.hypot(np.maximum(np.abs(x - _FX5) - 190, 0), np.maximum(np.abs(y - _FY5) - 190, 0) * 1.4)
    return x.ravel(), y.ravel(), (d / d.max()).ravel(), ins.ravel()


@lru_cache(maxsize=1)
def _messages():
    rng = np.random.default_rng(70000)
    pr, pc = np.mgrid[0:140, 0:500]
    owner = rng.integers(0, 6, (20, 60))[pr * 4 // 28, pc * 3 // 25]
    pick = np.where(rng.random((140, 500)) < 0.93, owner, rng.integers(0, 6, (140, 500)))
    cols = np.array([rgb(c) for _, c in REPLIES], np.float32)[pick] * rng.uniform(0.78, 1.0, (140, 500, 1))
    d = np.hypot((pc - (_OX - _GX) / 3) * 3, (pr - (_OY - _GYY) / 4) * 4)
    order = d / d.max() * 0.86 + rng.uniform(0, 0.14, d.shape)
    big = np.repeat(np.repeat(cols, 4, 0), 3, 1).astype(np.uint8)
    gap = np.ones((_GH, _GW), bool)
    gap[3::4] = False
    return big, gap, order, np.sort(order.ravel())


def _count(cv, t, pre, num, final, post, t0, off=None):
    """數字滾動時整行不晃：位置先按最後的數字排好。"""
    if t < t0 or (off is not None and t > off + 0.12):
        return
    full = pal.place_text(f"{pre} {final} {post}", 84, 960, 214, wght=500, align=0.5, center_ink=True)
    u, o = rem((t - t0) * FPS, 2.4), 1.0 if off is None else 1 - ph(t, off, off + 0.12)
    cv.save()
    cv.translate(0, 18 * u - 14 * (1 - o))
    a = (1 - 0.6 * u) * o
    f = full.select(final)
    cv.drawPath(full.select(post).path, fill(PAPER, a))
    q = pal.place_text(num, 84, 0, full.baseline, wght=500, align=0.0, center_ink=False)
    dx = f.ink[2] - q.ink[2]
    cv.save()
    cv.translate(dx + q.ink[0] - f.ink[0], 0)
    cv.drawPath(full.select(pre).path, fill(PAPER, a))
    cv.restore()
    cv.translate(dx, 0)
    cv.drawPath(q.path, fill(PAPER, a))
    cv.restore()


def _small_red(cv, q: float, a: float = 1.0):
    s = 8.0
    if q <= 0:
        rrect(cv, _OX - s / 2, _OY - s / 2, s, s, 2, fill(RED, a))
        return
    w = lerp(12, 92, q)
    folder(cv, _OX - w / 2, _OY - w * 0.12, w, w * 0.52, _OX - w / 2, w * 0.52, w * 0.2, RED, 0.6 * clamp(q), 6 * q, g=0, blur=12)


def act6(cv, t: float, chrome: bool = True, red: bool = True):
    rect(cv, 0, 0, W, H, DEEP)
    cv.drawRect(skia.Rect.MakeWH(W, H), grain(0.35))
    pool(cv, 960, 560, 1250, WHITE, "#7E938B", MUL)
    x, y, d, ins = _agents()
    flow = ph(t, 41.44, 43.86)
    if flow < 1:
        born = ph(t, 38.78, 39.00)                  # 臉上的格子先長出眼睛
        pb, pe, pd = fill(PEACH), fill(INK), fill(PEACH_D)
        for i in range(1200):
            if ins[i]:
                if born <= 0:
                    continue
                u, a = 1.0, born
                pb.setAlphaf(a), pe.setAlphaf(a), pd.setAlphaf(a)
            else:
                u = pop(ph(t, 38.92 + 1.42 * d[i], 39.14 + 1.42 * d[i]))
                if u <= 0:
                    continue
                pb.setAlphaf(1), pe.setAlphaf(1), pd.setAlphaf(1)
            s = 18.5 * u
            rrect(cv, x[i] - s / 2, y[i] - s / 2, s, s, s * 0.27, pd)
            rrect(cv, x[i] - s / 2, y[i] - s / 2, s, s * 0.88, s * 0.27, pb)
            cv.drawCircle(x[i] - 3.4 * u, y[i], 1.6 * u, pe)
            cv.drawCircle(x[i] + 3.4 * u, y[i], 1.6 * u, pe)
    n = 0
    if flow > 0:
        big, gap, order, srt = _messages()
        lim = flow * 1.0001
        n = int(np.searchsorted(srt, lim, "right"))
        m = np.repeat(np.repeat(order <= lim, 4, 0), 3, 1)
        rgba = np.zeros((_GH, _GW, 4), np.uint8)
        rgba[m] = (*rgb(mixc(DEEP, NIGHT, 0.4)), 255)
        k = m & gap
        rgba[k, :3] = big[k]
        cv.drawImage(skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType), _GX, _GYY)
    q = io(ph(t, 43.66, 44.06))
    if q > 0:                                       # 其他訊息退到暗處，只剩第一張
        pool(cv, _OX, _OY, 560, "#0C1D18", "#0C1D18", skia.BlendMode.kSrcOver, 0.18 * q, 0.60 * q, 0.35)
    if flow > 0 and red:
        _small_red(cv, q)
    if chrome:
        cnt = int(lerp(280, 1200, clamp((t - 38.95) / 1.42) ** 1.5)) if t < 40.37 else 1200
        _count(cv, t, "約", f"{cnt:,}", "1,200", "個彼此隔離的智能體", 38.95, 41.36)
        _count(cv, t, "超過", f"{min(n, 70000):,}", "70,000", "則訊息與檔案", 41.46, 44.70)
        if q > 0:
            text(cv, "第一張紙條", 44, _OX, _OY - 82, PAPER, q * (1 - ph(t, 44.70, 44.82)), 600, align=0.5, mid=True)
        hud(cv, False)
        caption(cv, t)


def act6_in(cv, t: float):
    """燈暗下來，那張臉沿著格線裂開，每一格都是一個智能體。"""
    act6(cv, t, chrome=False)
    k = ph(t, 38.50, 38.86)
    if k < 1:
        cv.saveLayerAlpha(None, round(255 * (1 - io(k))))
        act5(cv, 38.40, face=False, chrome=False)
        cv.restore()
    a = 1 - ph(t, 38.86, 39.06)
    if a > 0:
        u = io(ph(t, 38.56, 38.86))
        cv.save()
        if u > 0:
            p = skia.Path()
            x, y, _, ins = _agents()
            w_, h_, r = lerp(25.4, 18.5, u), lerp(28.4, 18.5, u), 5 * u
            for i in np.nonzero(ins)[0]:
                p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x[i] - w_ / 2, y[i] - h_ / 2, w_, h_), r, r))
            if u < 0.35:                            # 邊緣不足一格的部分先收掉
                p.addRect(skia.Rect.MakeXYWH(_FX5 - _FS5 / 2 + 230 * u, _FY5 - _FS5 / 2 + 230 * u, _FS5 - 460 * u, _FS5 - 460 * u))
            p.setFillType(skia.PathFillType.kWinding)
            cv.clipPath(p, skia.ClipOp.kIntersect, True)
        bot(cv, _FX5, _FY5, _FS5, a=a, cast=(-60, 14, 0.30 * (1 - ph(t, 38.50, 38.58)), 26) if t < 38.58 else None)
        bot_light(cv, _FX5, _FY5, _FS5, 1 - k)
        cv.restore()
    hud(cv, t < 38.68)
    caption(cv, t)
    cnt = int(lerp(280, 1200, clamp((t - 38.95) / 1.42) ** 1.5))
    _count(cv, t, "約", f"{cnt:,}", "1,200", "個彼此隔離的智能體", 38.95, 41.36)


# ══ 第七幕 44.86–53.00：回到開場的抽屜，這次後面站滿了同伴 ══════════════════════════
_ROWS = [("zzIDEA_...", 700, 500, "#B9ABE3"), ("zzASK_...", 980, 590, "#8ABBDE"), ("zzANSWER...", 1500, 690, "#EDBE43")]
_RED7 = (-60.0, 794.0, W + 120.0, 600.0, 120.0, 0.0, 78.0)
# (x, 大小, 站在第幾張資料夾後面, 出場時間)
_MATES = [(1440, 176, 0, 0.0), (180, 176, 0, 50.05), (1720, 176, 0, 50.17), (330, 156, 1, 50.29), (1590, 156, 1, 50.41),
          (560, 150, 2, 50.53), (1352, 150, 2, 50.65)]


def _letter(cv, t: float):
    f, op = io(ph(t, 45.52, 46.32)), pop(ph(t, 46.35, 46.78))
    tuck = io(ph(t, 48.20, 48.80))
    px = lerp(560, 960, f)
    py = lerp(430, 292, f) - 70 * math.sin(math.pi * f) + 262 * tuck
    w_, h_ = lerp(210, 640, op), lerp(96, 306, op)
    cv.save()
    cv.translate(px, py)
    cv.rotate(-4 * (1 - f) - 1.6 * clamp(op) * (1 - tuck))
    k = pop(ph(t, 45.50, 45.72))
    cv.scale(k, k)
    sheet(cv, -w_ / 2, -h_ / 2, w_, h_, PAPER, 10, 0.34, 22, 18)
    if op > 0.02:
        cv.save()
        cv.clipRect(skia.Rect.MakeXYWH(-w_ / 2, -h_ / 2, w_, h_))
        for i, yy in enumerate((-51, 51)):          # 摺痕：一面受光、一面在影裡
            rect(cv, -w_ / 2, yy, w_, 1.6, "#17382F", 0.16)
            rect(cv, -w_ / 2, yy + 1.6, w_, 2.0, WHITE, 0.7)
        text(cv, "「祝你好運！」", 92, 0, lerp(-18, -44, tuck), INK, ph(op, 0.35, 0.9), 600, align=0.5, mid=True)
        text(cv, '"good luck"', 34, 0, lerp(66, 38, tuck), INK, 0.7 * ph(op, 0.5, 1.0), 600, True, 0.5, True)
        cv.restore()
    cv.restore()


def act7(cv, t: float, chrome: bool = True, red: bool = True):
    sage(cv)
    still = t > 51.6

    def mates(row):
        for i, (x, s, rw, t0) in enumerate(_MATES):
            if rw != row or t < t0:
                continue
            y = _ROWS[row][2] - 0.30 * s
            u = 1.0 if i == 0 else pop(ph(t, t0, t0 + 0.38))
            hop = 26 * math.sin(math.pi * ph(t, 46.80, 47.14)) if i == 0 else 0
            happy = t > (46.8 if i == 0 else t0 + 0.5)
            look = (-0.9, -0.1) if t < 45.9 and i == 0 else ((960 - x) / 800, 0.1)
            bot(cv, x, y + (1 - u) * 190 - hop, s, "happy" if happy else "dot", look, 0 if still else blinking(t, i * 0.7), cast=(-34, 16, 0.28, 15))
    # 要離開的同伴
    go = ph(t, 47.05, 47.62)
    if go < 1:
        s = 196
        nod = 8 * math.sin(math.pi * ph(t, 45.42, 45.86))
        bot(cv, 470, _ROWS[0][2] - 0.30 * s + 230 * go ** 1.8 - 24 * math.sin(math.pi * ph(t, 46.86, 47.06)), s,
            "happy" if 46.45 < t else "dot", (0.9, 0.0), blinking(t, 0.5), tilt=nod, cast=(-38, 18, 0.28, 17))
    mates(0)
    for i, (nm, tx, y, col) in enumerate(_ROWS):
        if i == 2:
            for x, t0 in ((846, 50.77), (1078, 50.89)):     # 兩個從信後面探頭
                u = pop(ph(t, t0, t0 + 0.38))
                if u > 0:
                    bot(cv, x, 370 + (1 - u) * 160, 150, "happy" if t > t0 + 0.5 else "dot", (0, 0.4), 0, cast=(-28, 12, 0.24, 13))
            if t > 45.5 and t >= 48.20:
                _letter(cv, t)
        if i > 0:
            mates(i)
        folder(cv, -60, y, W + 120, 900, tx, width(nm, 32, 600, True) + 84, 52, col, 0.36)
        text(cv, nm, 32, tx + 42, y - 14, INK, 1, 600, True)
    if 45.5 < t < 48.20:
        _letter(cv, t)
    lamp(cv)
    if red:
        _red7(cv, 1.0)
    if chrome:
        say(cv, t, ["個人得分 0", "，集體優先"], [48.95, 51.05], 88, 890, PAPER)
        hud(cv, True)
        caption(cv, t)


def _red7(cv, u: float):
    """訊息牆裡那一小格紅，長成最前面的資料夾。"""
    tw = width(NAME, 46, 600, True) + 88
    end = (_RED7[0], _RED7[1], _RED7[2], _RED7[3], _RED7[4], tw, _RED7[6])
    st = (_OX - 46, _OY - 11, 92, 48, _OX - 46, 48, 18.4)
    x, y, w, h, tx, tw_, th = (lerp(a, b, u) for a, b in zip(st, end))
    folder(cv, x, y, w, h, tx, tw_, th, RED, 0.5, lerp(6, 15, u), g=0.55 * u)
    red_light(cv, _fpath(x, y, w, h, tx, tw_, th, lerp(6, 15, u)))
    a = ph(u, 0.86, 1.0)
    if a > 0:
        k = tw_ / tw                                # 檔名跟著標籤一起長大，不會先到位
        text(cv, NAME, 46 * k, tx + 44 * k, y - 24 * k, PAPER, a, 600, True)


def act7_in(t: float) -> np.ndarray:
    """cinetic 的 resolution cut：訊息牆本來就是格子，格子變粗、換景、再變細。"""
    def plate(fn):
        s = pal.make_rgba_surface(W, H)
        fn(s.getCanvas())
        return pal.surface_to_premul_rgba(s)[..., :3]
    u = ph(t, 44.86, 45.30)
    a = np.ascontiguousarray(plate(lambda c: act6(c, t, chrome=False, red=False)))
    b = np.ascontiguousarray(plate(lambda c: act7(c, t, chrome=False, red=False)))
    m = fx.coarse_cut(a, b, u, cell=64, origin=(round(_OX), round(_OY)), peak=0.42)
    rgba = np.dstack([m, np.full((H, W), 255, np.uint8)])

    def top(cv):
        cv.drawImage(skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType), 0, 0)
        e = io(ph(t, 44.88, 45.26))
        _red7(cv, e)
        hud(cv, u >= 0.42)
        caption(cv, t)
    return plate(top)


# ── 時間軸與快門 ────────────────────────────────────────────────────────────
def draw(cv, t: float):
    if t < 9.22:
        act1(cv, t)
    elif t < 17.62:
        act2(cv, t)
    elif t < 26.65:
        act3(cv, t)
    elif t < 31.42:
        act4b(cv, t)
    elif t < 31.98:
        act5_in(cv, t)
    elif t < 38.50:
        act5(cv, t)
    elif t < 39.10:
        act6_in(cv, t)
    elif t < 44.86:
        act6(cv, t)
    else:
        act7(cv, t)


_FAST = [(0.0, 0.95), (2.8, 3.5), (3.95, 4.45), (8.56, 9.76)] + [(k - 0.2, k + 0.22) for k in _TICK[1:]] + [
    (10.0, 10.8), (17.62, 18.3), (23.0, 26.65), (31.4, 32.0), (33.05, 34.5), (35.4, 36.4), (38.5, 38.9),
    (45.5, 46.4), (47.05, 47.65), (48.2, 48.8), (50.0, 51.3)]


def _raster(t: float) -> np.ndarray:
    surf = pal.make_rgba_surface(W, H)
    draw(surf.getCanvas(), t)
    return pal.surface_to_premul_rgba(surf)[..., :3]


def render_frame(frame_idx: int) -> np.ndarray:
    t = max(0, min(TOTAL_FRAMES - 1, int(frame_idx))) / FPS
    if 44.86 <= t < 45.30:
        return np.ascontiguousarray(act7_in(t))
    if _T0 <= t < _T1:
        return ink_transfer(np.ascontiguousarray(_raster(t)).copy(), t)
    fast = 26.65 <= t <= 27.2
    if not fast and not any(a <= t <= b for a, b in _FAST):
        return np.ascontiguousarray(_raster(t))
    n = 14 if fast or t < 0.95 else 7               # 180° 快門
    acc = np.zeros((H, W, 3), np.uint16)
    for i in range(n):
        acc += _raster(max(0.0, t + ((i + 0.5) / n - 0.5) * 0.5 / FPS))
    return np.ascontiguousarray(((acc + n // 2) // n).astype(np.uint8))
