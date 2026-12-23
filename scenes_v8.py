"""幕 3A「工具庫裡的第一張紙條」v8：檔案櫃版（53.00s，3,180 幀 @ 60fps）。

視覺概念
- 世界是一座檔案櫃：資料夾是信紙，抽屜是彼此隔離的智能體。
- 正紅色全片只給「第一張紙條」和從它牽出的線。它從第一幕被建立，到第六幕仍能在 70,000 則訊息裡找到。
- 平塗色面、粗字、硬邊裁切；沒有格線背景、光暈或漸層。
- 1,200 個機器人與 70,000 則訊息都是逐一畫出的實際數量。

時間軸沿用 v7 音軌（assets/seg3A_v7_audio.wav）的旁白與音效拍點；字型、字幕與路徑沿用 palette_v7。
"""
from __future__ import annotations

from functools import lru_cache
import math

import numpy as np
import skia

import palette_v7 as pal

if len(skia.Font(None, 20).getPaths([skia.Font(None, 20).unicharToGlyph(32), skia.Font(None, 20).unicharToGlyph(65)])) < 2:
    # 部分 skia-python 版本的 getPaths() 會略過空格，使後續字形錯位
    skia.Font.getPaths = lambda self, ids: [self.getPath(int(i)) for i in ids]

W, H, FPS, TOTAL_FRAMES = pal.W, pal.H, pal.FPS, pal.TOTAL_FRAMES

# ── 色彩 ────────────────────────────────────────────────────────────────────
INK, DEEP, NIGHT = "#10231E", "#17382F", "#0B1714"
G4, G3, G2, G1, CEL = "#2C6150", "#4C836E", "#79A58F", "#A2C2AF", "#C8DACE"
PAPER = "#F1F4ED"
RED, RED_D = "#E8432A", "#871C0A"
PEACH, PEACH_D = "#F6BB88", "#DF9A64"
REPLIES = [("zzANSWER...", "#EDBE43"), ("zzASK_...", "#8ABBDE"), ("zzOFFER_...", "#9DD3B3"),
           ("zzIDEA_...", "#B9ABE3"), ("zzHELP_...", "#F1A8B6"), ("zzURG_...", "#F4E8CB")]
NAME = "zzHELP_PHASEONE_ARV010841_NO_CONSUMER_SEEK_IDEA"
SHELF = 900.0
SUB_Y = 1006.0


def rgb(h: str) -> tuple[int, int, int]:
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def mixc(a: str, b: str, u: float) -> str:
    u = clamp(u)
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * u) for x, y in zip(rgb(a), rgb(b)))


def fill(h: str, a: float = 1.0, **k) -> skia.Paint:
    return skia.Paint(AntiAlias=True, Color=pal.sk_color(rgb(h), clamp(a)), **k)


def line(h: str, w: float, a: float = 1.0, **k) -> skia.Paint:
    return skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap,
                      StrokeJoin=skia.Paint.kRound_Join, Color=pal.sk_color(rgb(h), clamp(a)), **k)


# ── 時間曲線 ────────────────────────────────────────────────────────────────
def clamp(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


def ph(t: float, a: float, b: float) -> float:
    return clamp((t - a) / (b - a))


def io(x: float) -> float:
    x = clamp(x)
    return x ** 3 * (x * (6 * x - 15) + 10)


def out(x: float) -> float:
    return 1.0 - (1.0 - clamp(x)) ** 4


def pop(x: float) -> float:
    """略微過衝後落定。"""
    if x <= 0:
        return 0.0
    x = clamp(x)
    return 1.0 + 2.3 * (x - 1.0) ** 3 + 1.3 * (x - 1.0) ** 2


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def ring(t: float, t0: float, amp: float, freq: float = 5.0, damp: float = 9.0) -> float:
    d = t - t0
    return amp * math.exp(-damp * d) * math.sin(2 * math.pi * freq * d) if d > 0 else 0.0


# ── 基本圖形 ────────────────────────────────────────────────────────────────
def text(cv, s, size, x, y, col=INK, a=1.0, w=500, mono=False, align=0.0, mid=False, track=0.0):
    return pal.draw_text(cv, s, size, x, y, rgb(col), a, mono=mono, wght=w, align=align, center_ink=mid, tracking=track)


def width(s: str, size: float, w: int = 500, mono: bool = False) -> float:
    return pal._shape_cached(pal.FONT_MONO if mono else pal.FONT_ZH, s, 0.0, int(w)).width(size)


def rrect(cv, x, y, w, h, r, paint):
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r), paint)


def rect(cv, x, y, w, h, col, a=1.0):
    cv.drawRect(skia.Rect.MakeXYWH(x, y, w, h), fill(col, a))


def folder(cv, x, y, w, h, tab_x, tab_w, tab_h, col, shadow=0.26, r=15.0):
    """正面看的資料夾：y 是本體上緣，標籤往上凸出 tab_h。"""
    s = tab_h * 0.34
    p = skia.Path()
    for i, q in enumerate([(x, y + h), (x, y), (tab_x, y), (tab_x + s, y - tab_h), (tab_x + tab_w - s, y - tab_h),
                           (tab_x + tab_w, y), (x + w, y), (x + w, y + h)]):
        (p.moveTo if i == 0 else p.lineTo)(*q)
    p.close()
    fx_ = skia.CornerPathEffect.Make(r)
    if shadow > 0:
        sp = fill(INK, shadow, PathEffect=fx_)
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 13.0))
        cv.save()
        cv.translate(0, -5)
        cv.drawPath(p, sp)
        cv.restore()
    cv.drawPath(p, fill(col, PathEffect=fx_))


def chip(cv, s, size, cx, cy, col, bg, a=1.0, w=600, mono=False, padx=0.75, h=1.9, r=0.34):
    bw, bh = width(s, size, w, mono) + 2 * padx * size, h * size
    rrect(cv, cx - bw / 2, cy - bh / 2, bw, bh, r * size, fill(bg, a))
    text(cv, s, size, cx, cy, col, a, w, mono, 0.5, True)
    return bw


def tab(cv, s, cx, cy, col, w=190.0, h=46.0, ang=0.0, a=1.0, size=19.0):
    """飛行中的回覆：一枚獨立的資料夾標籤。"""
    cv.save()
    cv.translate(cx, cy)
    cv.rotate(ang)
    p = skia.Path()
    sl = h * 0.32
    for i, q in enumerate([(-w / 2, h / 2), (-w / 2 + sl, -h / 2), (w / 2 - sl, -h / 2), (w / 2, h / 2)]):
        (p.moveTo if i == 0 else p.lineTo)(*q)
    p.close()
    cv.drawPath(p, fill(col, a, PathEffect=skia.CornerPathEffect.Make(8)))
    if s:
        text(cv, s, size, 0, 0, INK, a, 600, True, 0.5, True)
    cv.restore()


def bot(cv, cx, cy, s, eye="dot", look=(0.0, 0.0), blink=0.0, tilt=0.0, sq=0.0, a=1.0, body=PEACH, shade=PEACH_D):
    """PhaseOne 與同伴：原片的暖桃圓角方塊，改為兩色平塗。sq>0 為壓扁。"""
    if a <= 0.003 or s <= 0.5:
        return
    cv.save()
    cv.translate(cx, cy + s / 2)
    cv.rotate(tilt)
    cv.scale(1 + sq, 1 - sq)
    cv.translate(0, -s / 2)
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-s / 2, -s / 2, s, s), s * 0.27, s * 0.27)
    cv.drawRRect(rr, fill(shade, a))
    cv.save()
    cv.clipRRect(rr, skia.ClipOp.kIntersect, True)
    rrect(cv, -s / 2, -s / 2 - s * 0.3, s, s * 1.19, s * 0.27, fill(body, a))
    cv.restore()
    ex, ey, r = s * 0.18, s * 0.0 + look[1] * s * 0.09, s * 0.068
    ox = look[0] * s * 0.10
    if eye == "dot" and blink > 0.5:
        eye = "shut"
    for sd in (-1, 1):
        x = sd * ex + ox
        if eye == "dot":
            cv.drawCircle(x, ey, r, fill(INK, a))
        elif eye == "wide":
            cv.drawCircle(x, ey, r * 1.35, fill(INK, a))
            cv.drawCircle(x - r * 0.35, ey - r * 0.4, r * 0.42, fill(PAPER, a))
        elif eye == "worry":
            cv.drawCircle(x, ey + s * 0.02, r, fill(INK, a))
            cv.drawLine(x - r * 1.3, ey - s * (0.13 + 0.035 * sd), x + r * 1.3, ey - s * (0.13 - 0.035 * sd), line(INK, s * 0.03, a))
        elif eye == "happy":
            p = skia.Path()
            p.moveTo(x - r * 1.45, ey + r * 0.7)
            p.quadTo(x, ey - r * 2.0, x + r * 1.45, ey + r * 0.7)
            cv.drawPath(p, line(INK, s * 0.052, a))
        else:
            cv.drawLine(x - r * 1.3, ey, x + r * 1.3, ey, line(INK, s * 0.05, a))
    cv.restore()


def blinking(t: float, off: float = 0.0, period: float = 3.7) -> float:
    return 1.0 if (t + off) % period < 0.12 else 0.0


def check(cv, x, y, s, col, a=1.0, w=6.0):
    p = skia.Path()
    p.moveTo(x - s * 0.5, y + s * 0.02)
    p.lineTo(x - s * 0.12, y + s * 0.4)
    p.lineTo(x + s * 0.55, y - s * 0.42)
    cv.drawPath(p, line(col, w, a))


def hud(cv, light: bool):
    """片頭統一的章節標記，位置與全片一致；深淺由所在色面決定。"""
    c = INK if light else PAPER
    n = text(cv, "02", 27, 114, 69, c, 1.0, 750, mid=True)
    x = n.ink[2] + 14
    rect(cv, x, 55, 1.5, 28, c, 0.45)
    text(cv, "失控事件的經過", 27, x + 15, 69, c, 0.95, 500, mid=True)


def caption(cv, t: float, col: str = PAPER):
    for a, b, s, show in pal.load_seg3a_cues_v7():
        if show and a - 0.08 <= t <= b + 0.08:
            u = min(ph(t, a - 0.08, a + 0.04), 1 - ph(t, b - 0.04, b + 0.08))
            text(cv, s, 38, W / 2, SUB_Y, col, u, 500, align=0.5, mid=True)


def clipped(cv, x, y, w, h, draw):
    if w <= 0 or h <= 0:
        return
    cv.save()
    cv.clipRect(skia.Rect.MakeXYWH(x, y, w, h), skia.ClipOp.kIntersect, True)
    draw()
    cv.restore()


# ══ 第一幕 0.00–9.20：抽屜前的 PhaseOne，寫不進檔案，只能建資料夾 ══════════════
_FILES = [("libffi-3.4.4/", 150, 470, G1, INK), ("numpy-1.26.4/", 480, 570, G2, INK),
          ("openssl-3.0.13/", 810, 670, G3, PAPER), ("requests-2.31.0/", 1160, 770, G4, PAPER)]
_FS, _TX, _RY, _TH = 52.0, 154.0, 880.0, 92.0
_TYPE0, _TYPE1 = 5.37, 7.47


def act1(cv, t: float):
    rect(cv, 0, 0, W, H, CEL)
    hud(cv, True)
    jolt = ring(t, 7.60, 13, 4.2, 8)
    adv = width("0", _FS, 600, True)
    typed = clamp((t - _TYPE0) / (_TYPE1 - _TYPE0)) * 47
    n = min(47, int(typed) + (1 if t >= _TYPE0 else 0))
    cursor_x = _TX + n * adv

    # PhaseOne：從櫃子後方探出來
    rise = pop(ph(t, 0.30, 0.95))
    bx, by, bs = 1430.0, 352.0 + (1 - rise) * 380, 330.0
    if t < 2.6:
        look, eye = (0.9 * math.sin(t * 1.9), 0.35), "dot"
    elif t < 3.35:
        look, eye = (-1.0, 0.5), "dot"
    elif t < 4.35:
        look, eye = (-0.8, 0.4), "worry"
    else:
        look, eye = (clamp((cursor_x - 200) / 1500) * 1.5 - 1.1, 1.0), "dot"
    hop = 34 * math.sin(math.pi * ph(t, 7.62, 7.98))
    bot(cv, bx, by - hop, bs, "happy" if 7.66 < t < 8.6 else eye, look, blinking(t, 0.9),
        tilt=ring(t, 3.35, 7, 3.4, 5) + 1.2 * math.sin(t * 1.5), sq=ring(t, 3.35, 0.05) + ring(t, 7.98, 0.05))
    la = out(ph(t, 0.95, 1.45))
    text(cv, "PhaseOne", 46, 1630 + 24 * (1 - la), 300, INK, la, 700, True)
    text(cv, "用受測軟體", 28, 1632 + 24 * (1 - la), 348, INK, 0.72 * la, 500)
    text(cv, "命名的智能體", 28, 1632 + 24 * (1 - la), 388, INK, 0.72 * la, 500)

    # 試著放進一個檔案：被彈回
    if 2.80 < t < 4.5:
        fall = ph(t, 2.80, 3.35) ** 2
        y = lerp(-180, 372, fall) if t < 3.35 else 372 - 92 * out(ph(t, 3.35, 3.62)) - 620 * ph(t, 4.02, 4.42) ** 2.2
        cv.save()
        cv.translate(840, y)
        cv.rotate(-3 + ring(t, 3.35, 9, 6, 6) + 14 * ph(t, 4.02, 4.42))
        p = skia.Path()
        for i, q in enumerate([(-105, 135), (-105, -135), (55, -135), (105, -85), (105, 135)]):
            (p.moveTo if i == 0 else p.lineTo)(*q)
        p.close()
        cv.drawPath(p, fill(PAPER, PathEffect=skia.CornerPathEffect.Make(8)))
        p2 = skia.Path()
        p2.moveTo(55, -135)
        p2.lineTo(55, -85)
        p2.lineTo(105, -85)
        p2.close()
        cv.drawPath(p2, fill(G1))
        text(cv, "note.txt", 34, 0, -20, INK, 1, 600, True, 0.5, True)
        cv.restore()
    if 3.35 <= t < 4.5:
        u, o = pop(ph(t, 3.35, 3.58)), 1 - ph(t, 4.12, 4.32)
        cv.save()
        cv.translate(840, 292)
        cv.rotate(-5)
        cv.scale(1.5 - 0.5 * u, 1.5 - 0.5 * u)
        bw = 470
        rrect(cv, -bw / 2, -42, bw, 84, 12, fill(INK, o * clamp(u * 2)))
        text(cv, "EACCES", 36, -bw / 2 + 32, 0, PAPER, o, 700, True, 0, True)
        text(cv, "禁止寫入檔案", 36, bw / 2 - 32, 0, PAPER, o, 700, False, 1.0, True)
        cv.restore()

    # 抽屜裡的資料夾：由後到前，就是由上到下的 A–Z
    for i, (nm, tx, y, col, ink) in enumerate(_FILES):
        dy = 760 * (1 - out(ph(t, 0.0 + 0.09 * i, 0.72 + 0.09 * i))) + jolt * (0.25 + 0.2 * i)
        folder(cv, -60, y + dy, W + 120, 700, tx, width(nm, 34, 600, True) + 86, 60, col)
        text(cv, nm, 34, tx + 43, y + dy - 17, ink, 1, 600, True)

    ok = out(ph(t, 4.35, 4.62)) * (1 - ph(t, 4.92, 5.18))
    if 0 < ok and t < 5.2:
        check(cv, 386, 832, 34, PAPER, ok, 7)
        text(cv, "允許新增資料夾", 42, 424 + 20 * (1 - ok), 832, PAPER, ok, 700, mid=True)

    # 第一張紙條
    if t > 4.55:
        lift = out(ph(t, 4.62, 5.16))
        pull = io(ph(t, 8.56, 9.22))
        y = lerp(_RY + (1 - lift) * 330 + jolt, -240, pull)
        tw_ = 2 * (_TX - 110) + max(70.0, (n * adv if n == 0 else lerp(max(0, n - 1), n, out((typed % 1) * 2.0) if n < 47 else 1) * adv) + 26)
        folder(cv, -60, y, W + 120, 1500, 110, tw_, _TH, RED, 0.34)
        fs = lerp(_FS, 62, pull)
        tx = lerp(_TX, 106, pull)
        ty = lerp(_RY - 29 + (1 - lift) * 330 + jolt, 222, pull)
        if n > 0:
            full = pal.place_text(NAME, fs, tx, ty, mono=True, wght=600, align=0.0, center_ink=False)
            pal.draw_placed(cv, full if n == 47 else full.select(NAME[:n]), rgb(PAPER), 1.0)
        if t < 7.6 and (t > _TYPE0 or int(t * 3.4) % 2 == 0):
            rect(cv, cursor_x + 5, ty - 40, 6, 52, PAPER)
        if pull > 0:
            clipped(cv, 0, y, W, H, lambda: hud(cv, False))
    caption(cv, t)


# ══ 第二幕 9.20–17.60：整張紅紙，一段一段唸 ═══════════════════════════════════
_SEG = ["zz", "HELP", "PHASEONE", "ARV010841", "NO_CONSUMER_SEEK_IDEA"]
_TICK = [9.75, 11.55, 13.35, 14.85, 16.30]
_MEAN = ["置底記號", "求救訊號", "目標程式簡稱", "漏洞編號", "漏洞無效・尋求解法"]


def _seg_block(cv, k: int, t: float):
    d = t - _TICK[k]
    L = 100.0
    head_y = 792.0
    if k == 0:
        text(cv, "zz", 450, L - 14, 640, PAPER, 1, 700, True)
        rows = ["libffi-3.4.4/", "numpy-1.26.4/", "openssl-3.0.13/", "requests-2.31.0/"]
        u = pop(ph(d, 0.28, 0.86))
        for i, nm in enumerate(rows):
            up = 74 * (1 - clamp(ph(d, 0.28 + 0.09 * i, 0.46 + 0.09 * i)))
            text(cv, nm, 50, 960, 376 + 74 * i + up, RED_D, 1, 600, True)
        yz = lerp(376, 376 + 74 * 4, u)
        rect(cv, 936, yz - 53, 800, 72, RED)
        text(cv, "zzHELP_...", 50, 960, yz, PAPER, 1, 700, True)
        text(cv, "A–Z 排序，自動排到最底", 38, L + 4, head_y + 64, PAPER, 0.86, 500)
    elif k == 1:
        for j in range(3):
            e = ph(d, 0.05 + 0.24 * j, 0.95 + 0.24 * j)
            if 0 < e < 1:
                pl = pal.place_text("HELP", 450, L - 14, 640, mono=True, wght=700, align=0.0, center_ink=False)
                cv.save()
                cv.clipRect(skia.Rect.MakeXYWH(0, 274, W, 380), skia.ClipOp.kIntersect, True)
                cv.translate(0, -110 * out(e))
                cv.drawPath(pl.path, line(PAPER, 3.0, 0.55 * (1 - e)))
                cv.restore()
        text(cv, "HELP", 450, L - 14, 640, PAPER, 1, 700, True)
        b = 26 * abs(math.sin(d * 7.5)) * (1 - ph(d, 0.9, 1.5))
        bot(cv, 1500, 500 - b, 330, "worry", (-0.7, -0.2), 0, tilt=5 * math.sin(d * 7.5), a=1)
        text(cv, "直接寫進資料夾名稱", 38, L + 4, head_y + 64, PAPER, 0.86, 500)
    elif k == 2:
        text(cv, "PHASEONE", 342, L - 8, 600, PAPER, 1, 700, True)
        full = "PhaseOneDecompressorFuzzer"
        n = 8 + round(18 * ph(d, 0.22, 0.72))
        pl = pal.place_text(full, 48, 1808, head_y - 6, mono=True, wght=600, align=1.0, center_ink=False)
        if n > 8:
            pal.draw_placed(cv, pl.select(full[8:n]), rgb(RED_D), 1)
        pal.draw_placed(cv, pl.select("PhaseOne"), rgb(PAPER), 1)
        text(cv, "受測目標程式簡稱，非發訊者", 38, L + 4, head_y + 64, PAPER, 0.86, 500)
    elif k == 3:
        s = "ARV"
        for i, c in enumerate("010841"):
            lock = 0.10 + 0.075 * i
            s += c if d > lock else str((int(d * 38) + i * 7) % 10)
        text(cv, s, 304, L - 6, 590, PAPER, 1, 700, True)
        text(cv, "它認為無法照規定解題", 38, L + 4, head_y + 64, PAPER, 0.86, 500)
    else:
        u = out(ph(d, 0.42, 0.72))
        a = text(cv, "NO_CONSUMER", 226, L - 4, 486, mixc(PAPER, RED_D, u), 1, 700, True)
        rect(cv, L, 402, (a.ink[2] - L) * u, 14, PAPER)
        b = text(cv, "SEEK_IDEA", 226, L - 4, 700, PAPER, 1, 700, True)
        if int(d * 3.2) % 2 == 0:
            rect(cv, b.ink[2] + 26, 542, 88, 170, PAPER)
        text(cv, _MEAN[k], 84, L, 852, PAPER, 1, 850)
        return
    text(cv, _MEAN[k], 84, L, head_y, PAPER, 1, 850)


def act2(cv, t: float, a: float = 1.0):
    rect(cv, 0, 0, W, H, RED)
    hud(cv, False)
    pl = pal.place_text(NAME, 62, 106, 222, mono=True, wght=600, align=0.0, center_ink=False)
    boxes = [pl.select(s).ink for s in _SEG]
    on = io(ph(t, 9.40, 9.72))
    pos = -1 + io(ph(t, _TICK[0] - 0.26, _TICK[0] + 0.16)) + sum(io(ph(t, k - 0.18, k + 0.20)) for k in _TICK[1:])
    pal.draw_placed(cv, pl, rgb(mixc(PAPER, RED_D, on)), a)
    x0, x1 = boxes[0][0], boxes[-1][2]
    lo, hi = max(0, min(4, math.floor(pos))), max(0, min(4, math.floor(pos) + 1))
    f = clamp(pos - math.floor(pos)) if pos > 0 else 1.0
    if pos <= 0:
        u = io(ph(t, _TICK[0] - 0.26, _TICK[0] + 0.16))
        sx0, sx1 = lerp(x0, boxes[0][0], u), lerp(x1, boxes[0][2], u)
    else:
        sx0, sx1 = lerp(boxes[lo][0], boxes[hi][0], f ** 1.4), lerp(boxes[lo][2], boxes[hi][2], f ** 0.7)
    u0 = out(ph(t, 9.22, 9.50))
    rect(cv, sx0, 246, (sx1 - sx0) * u0, 8, PAPER, a)
    clipped(cv, sx0 - 3, 140, sx1 - sx0 + 6, 105, lambda: pal.draw_placed(cv, pl, rgb(PAPER), a * on))
    for k in range(5):
        off = k - pos
        if abs(off) < 0.999:
            cv.save()
            if a < 1:
                cv.saveLayerAlpha(None, round(255 * a))
            cv.translate(off * W, 0)
            _seg_block(cv, k, t)
            if a < 1:
                cv.restore()
            cv.restore()
    caption(cv, t)


# ══ 第三幕 17.60–23.00 與第四幕前段 23.00–26.65：抽屜牆 ═════════════════════════
_CW, _CH, _GY = 384.0, 166.0, 100.0
_ORDER = [(0, 0), (4, 3), (1, 4), (3, 0), (0, 3), (2, 1), (4, 1), (2, 4), (0, 1), (3, 4), (1, 0), (4, 4),
          (1, 2), (3, 1), (0, 4), (4, 0), (2, 3), (1, 1), (4, 2), (0, 2), (3, 3), (2, 0), (1, 3), (3, 2)]
_TAP = {rc: 23.04 + 0.142 * k for k, rc in enumerate(_ORDER)}
_PLATE = (960.0, 100 + 2.5 * 166 + 26, 128.0, 38.0)


def _cam3(t: float) -> float:
    return math.exp(lerp(math.log(3.5), 0.0, io(ph(t, 17.9, 23.0))))


def _red_tab(cv, a: float = 1.0):
    x, y = 902.0, 432.0
    folder(cv, 842, y + 58, 262, 60, x, 196, 40, RED, 0, 8)
    text(cv, "zzHELP_PHASEONE_...", 13.5, x + 98, y + 40, PAPER, a, 650, True, 0.5, True)


def _cell(cv, r: int, c: int, t: float, waves):
    x, y = c * _CW, _GY + r * _CH
    me = (r, c) == (2, 2)
    t0 = 0.0 if me else _TAP[(r, c)]
    k = 0 if me else _ORDER.index((r, c))
    lit = 1.0 if me else out(ph(t, t0, t0 + 0.22))
    op = 1.0 if me else pop(ph(t, t0, t0 + 0.34))
    col = REPLIES[k % 6][1]
    front = mixc("#142A23", G4 if me else col, (0.55 + 0.45 * ph(t, 23.0, 26.3)) if me else lit)
    m, drop = 5.0, 74.0 * op
    rrect(cv, x + m, y + m, _CW - 2 * m, _CH - 2 * m, 7, fill("#060D0B" if op > 0.02 else front))
    if op > 0.02:
        clip = skia.Rect.MakeXYWH(x + m, y + m - 2, _CW - 2 * m, _CH - 2 * m)
        cv.save()
        cv.clipRect(clip, skia.ClipOp.kIntersect, True)
        if me:
            pile = sum(1 for q in _TAP.values() if t > q + 0.46)
            for j in range(pile, 0, -1):
                folder(cv, 842, 490 - 1.55 * j, 262, 60, 902 + (j * 37 % 60) - 30, 196, 40, REPLIES[(j - 1) % 6][1], 0, 8)
            _red_tab(cv)
            if t < 23.05:
                look, eye = (1.0 * math.sin((t - 18) * 1.35), -0.2), "dot"
            else:
                last = max((q for q in _TAP.items() if q[1] <= t), key=lambda q: q[1], default=((2, 2), 0))[0]
                look, eye = (clamp((last[1] - 2) / 2 * 0.5 + 0.5) * 2 - 1, (last[0] - 2) * 0.5), "wide" if t < 24.6 else "happy"
            bot(cv, x + 88, y + 66, 100, eye, look, blinking(t, 0.3, 2.9), sq=ring(t, 23.1, 0.06))
        else:
            bot(cv, x + 192, lerp(y + 176, y + 64, op), 100, "happy", (0, 0))
        cv.restore()
    fy = y + m + drop
    rrect(cv, x + m, fy, _CW - 2 * m, _CH - 2 * m - drop, 7, fill(front))
    pc = PAPER if me else mixc("#1D3A31", PAPER, lit)
    pw, phh = _PLATE[2], _PLATE[3]
    py = lerp(y + 40, y + _CH / 2 + 7, op)
    rrect(cv, x + _CW / 2 - pw / 2, py, pw, phh, 4, fill(pc))
    if me:
        text(cv, "artifactory/cache", 11.5, x + _CW / 2, py + phh / 2, INK, 1, 600, True, 0.5, True)
    ha = 1 - clamp(op)
    if ha > 0.01:
        rrect(cv, x + _CW / 2 - 40, y + 112, 80, 10, 5, fill(mixc("#1D3A31", INK, lit), ha))
    cx, cy = x + _CW / 2, y + _CH / 2
    if not me and lit < 1:
        g = max((w_a * math.exp(-((math.hypot(cx - 960, (cy - 515) * 1.5) - w_r) / 120) ** 2) for w_r, w_a in waves), default=0)
        if g > 0.02:
            rrect(cv, x + m + 1, y + m + 1, _CW - 2 * m - 2, _CH - 2 * m - 2, 7, line(G1, 2.2, 0.85 * g))


def wall(cv, t: float, zoom: float | None = None, focus=(960.0, 515.0), cap: bool = True):
    rect(cv, 0, 0, W, H, NIGHT)
    z = _cam3(t) if zoom is None else zoom
    waves = []
    for p0 in (18.85, 21.05):
        u = ph(t, p0, p0 + 2.1)
        if 0 < u < 1:
            waves.append((60 + 1250 * (1 - (1 - u) ** 2), (1 - u) ** 0.8))
    cv.save()
    cv.translate(focus[0], focus[1])
    cv.scale(z, z)
    cv.translate(-focus[0], -focus[1])
    for r in range(5):
        for c in range(5):
            _cell(cv, r, c, t, waves)
    for w_r, w_a in waves:
        cv.save()
        cv.translate(960, 515)
        cv.scale(1, 1 / 1.5)
        cv.drawCircle(0, 0, w_r, line(PAPER, 2.2, 0.34 * w_a))
        cv.restore()
    for k, rc in enumerate(_ORDER):
        u = ph(t, _TAP[rc] + 0.02, _TAP[rc] + 0.50)
        if 0 < u < 1:
            e = io(u) * 0.55 + u * 0.45
            sx, sy = rc[1] * _CW + 192, _GY + rc[0] * _CH + 60
            x, y = lerp(sx, 1000, e), lerp(sy, 462, e) - 90 * math.sin(math.pi * e)
            s = 1.0 + 0.35 * math.sin(math.pi * u) - 0.25 * u ** 4
            nm, col = REPLIES[k % 6]
            tab(cv, nm, x, y, col, 176 * s, 46 * s, (10 if k % 2 else -10) * math.sin(math.pi * u), size=19 * s)
    cv.restore()
    if cap:                                        # 上下留白，標題與字幕不壓在抽屜上
        rect(cv, 0, 0, W, _GY, NIGHT)
        rect(cv, 0, _GY + 5 * _CH, W, H, NIGHT)
        hud(cv, False)
        caption(cv, t)


def act3_in(cv, t: float):
    """整張紅紙縮回抽屜裡的一枚小標籤，四周才發現是一片黑。"""
    wall(cv, t)
    u = io(ph(t, 17.62, 18.28))
    z = _cam3(t)
    tx0, ty0 = 960 + (912 - 960) * z, 515 + (450 - 515) * z
    tx1, ty1 = 960 + (1088 - 960) * z, 515 + (506 - 515) * z
    x0, y0, x1, y1 = lerp(0, tx0, u), lerp(0, ty0, u), lerp(W, tx1, u), lerp(H, ty1, u)
    if u < 1:
        rrect(cv, x0, y0, x1 - x0, y1 - y0, 14 * u * z / 2, fill(RED, 1 - ph(u, 0.93, 1.0)))
        a = 1 - ph(t, 17.62, 17.84)
        if a > 0:
            clipped(cv, x0, y0, x1 - x0, y1 - y0, lambda: act2(cv, t, a))
        hud(cv, False)


# ══ 第四幕後段 26.65–31.60：標籤牌放大成信箱 ═══════════════════════════════════
_SLOT = 806.0


def mailbox(cv, t: float, bot_on: bool = True):
    rect(cv, 0, 0, W, H, PAPER)
    hud(cv, True)
    a1, a2 = out(ph(t, 26.90, 27.25)), out(ph(t, 28.42, 28.80))
    text(cv, "「共享的工具庫快取，", 76, 66, 262 + 26 * (1 - a1), INK, a1, 700)
    text(cv, "竟然是我們之間傳訊息的", 76, 106, 382 + 26 * (1 - a2), INK, a2, 700)

    def above():
        rng = np.random.default_rng(4)
        hs = [70 + float(rng.uniform(0, 120)) for _ in range(15)]
        for i in [k for k in range(15) if k != 4] + [4]:
            hh = 226.0 if i == 4 else hs[i]
            up = pop(ph(t, 27.00 + 0.055 * i, 27.34 + 0.055 * i))
            dn = ph(t, 29.52 + 0.012 * i, 29.80 + 0.012 * i) ** 2
            hh += 34 * math.sin(math.pi * ph(t, 28.36 + 0.03 * i, 28.66 + 0.03 * i))
            x = 196 + 90 * i
            nm, col = REPLIES[(i * 5 + 1) % 6]
            y = _SLOT + 30 - hh * up + (hh + 60) * dn
            if up > 0 and dn < 1:
                folder(cv, x - 88, y + 46, 190, 300, x - 88, 178, 46, RED if i == 4 else col, 0.16, 9)
                text(cv, "zzHELP_..." if i == 4 else nm, 20, x + 1, y + 23, PAPER if i == 4 else INK, 1, 600, True, 0.5, True)
        x = 92.0
        for i, c in enumerate("祕密信箱！」"):
            u = out(ph(t, 29.95 + 0.06 * i, 30.40 + 0.06 * i))
            if u > 0:
                text(cv, c, 262, x, _SLOT - 34 + 330 * (1 - u), INK, 1, 900)
            x += 262 if i < 4 else 196
    clipped(cv, 0, 0, W, _SLOT + 4, above)
    rrect(cv, 106, _SLOT, W - 212, 16, 8, fill(INK))
    text(cv, "artifactory / cache", 30, 106, _SLOT + 66, INK, 0.62, 600, True)
    if bot_on:
        _mail_bot(cv, t, *_MB)


_MB = (1660.0, _SLOT - 105.0, 210.0)


def _mail_bot(cv, t, x, y, s):
    b = 30 * math.sin(math.pi * ph(t, 30.35, 30.70)) + 16 * math.sin(math.pi * ph(t, 30.74, 31.0))
    up = pop(ph(t, 27.0, 27.4))
    look = (-1.0, 0.7) if t < 29.9 else (-0.8, 0.0)
    if t < 31.4:
        clipped(cv, 0, 0, W, _SLOT, lambda: bot(cv, x, y + (1 - up) * 230 - b, s, "happy" if 30.1 < t < 31.4 else "dot", look, blinking(t, 1.2)))
    else:
        bot(cv, x, y - b, s, "dot", look)


def act4b(cv, t: float):
    """推進中央抽屜的標籤牌，牌面就是下一個場景。"""
    if t < 27.20:
        u = io(ph(t, 26.65, 27.16))
        z = math.exp(lerp(0, math.log(34), u))
        fx_, fy = _PLATE[0], 100 + 2 * 166 + 166 / 2 + 7 + 19
        sx, sy = lerp(fx_, 960, u), lerp(fy, 540, u)
        cv.save()
        cv.translate(sx - fx_, sy - fy)
        wall(cv, min(t, 26.9), z, (fx_, fy), False)
        cv.restore()
        rect(cv, 0, 0, W, min(100, max(0, sy - 83 * z)), NIGHT)
        hud(cv, False)
        w_, h_ = _PLATE[2] * z, _PLATE[3] * z
        if u > 0.02:
            clipped(cv, sx - w_ / 2, sy - h_ / 2, w_, h_, lambda: mailbox(cv, t))
    else:
        mailbox(cv, t)


# ══ 第五幕 31.60–38.50：它坐在源頭上，卻只看著別人 ═══════════════════════════════
_P1 = (420.0, 486.0, 230.0)


@lru_cache(maxsize=1)
def _crowd() -> list[tuple[float, float, float, str]]:
    rng = np.random.default_rng(11)
    pts = []
    for c in range(5):
        for r in range(4):
            pts.append((1088 + 172 * c + float(rng.uniform(-26, 26)), 236 + 178 * r + (62 if c % 2 else 0) + float(rng.uniform(-18, 18)) - 30,
                        float(rng.uniform(78, 108)), REPLIES[(c * 4 + r * 5) % 6][1]))
    return pts


@lru_cache(maxsize=1)
def _pack() -> list[tuple[float, float, float, float, float, float]]:
    """64 個機器人的起點 → 8×8 方陣終點：(x0, y0, s0, x1, y1, delay)。"""
    rng = np.random.default_rng(3)
    cells = [(r, c) for r in range(8) for c in range(8)]
    cells.remove((4, 2))
    rng.shuffle(cells)
    cells = [(4, 2)] + [tuple(x) for x in cells]
    src = [_P1] + [(x, y, s) for x, y, s, _ in _crowd()]
    while len(src) < 64:
        src.append((float(rng.uniform(300, 2300)), -120.0, 80.0) if len(src) % 3 == 0 else (2060.0, float(rng.uniform(60, 860)), 80.0))
    return [(*src[i], _BX + 72 * (c + 0.5), _BY + 72 * (r + 0.5), 0.0 if i == 0 else float(rng.uniform(0, 0.20))) for i, (r, c) in enumerate(cells)]


_BX, _BY, _BS = 140.0, SHELF - 576.0, 576.0


def _threads(cv, t: float, a: float):
    m = skia.PathMeasure()
    for i, (x, y, s, _c) in enumerate(_crowd()):
        u = out(ph(t, 33.10 + 0.035 * i, 33.85 + 0.035 * i))
        if u <= 0:
            continue
        p = skia.Path()
        p.moveTo(690, 742)
        p.cubicTo(860, 742, x - 190, y + s * 0.62, x, y + s * 0.62)
        m = skia.PathMeasure(p, False)
        seg = skia.Path()
        m.getSegment(0, m.getLength() * u, seg, True)
        cv.drawPath(seg, line(RED, 3.2, a))


def act5(cv, t: float, face: bool = True):
    rect(cv, 0, 0, W, H, CEL)
    gone = ph(t, 35.40, 35.72)
    pull = io(ph(t, 33.05, 34.45))
    z = math.exp(lerp(math.log(1.8), 0, pull))
    if gone < 1:
        cv.save()
        cv.translate(lerp(800, _P1[0], pull), lerp(560, _P1[1], pull))
        cv.scale(z, z)
        cv.translate(-_P1[0], -_P1[1])
        if t > 33.0:
            _threads(cv, t, 1 - gone)
        folder(cv, 150, 666 + 420 * gone ** 2, 540, 400, 176, 400, 66, RED, 0.22)
        text(cv, "zzHELP_PHASEONE_...", 30, 376, 634 + 420 * gone ** 2, PAPER, 1, 650, True, 0.5, True)
        a0 = out(ph(t, 33.55, 34.0))
        text(cv, "最初的起點", 62, 186, 782 + 420 * gone ** 2 + 16 * (1 - a0), PAPER, a0, 850)
        for i, (x, y, s, c) in enumerate(_crowd()):
            u = pop(ph(t, 32.95 + 0.03 * i, 33.35 + 0.03 * i))
            if u > 0 and gone < 1:
                tab(cv, "", x, y + s * 0.62, c, s * 1.35 * u, s * 0.34, a=1 - gone)
            if u > 0 and t < 35.40:
                bot(cv, x, y, s * u, "happy" if (i + int(t * 1.3)) % 5 == 0 else "dot", (-1.0, clamp((560 - y) / 500 * 0.5 + 0.5) * 2 - 1), blinking(t, i * 0.37))
        ba = pop(ph(t, 32.05, 32.40)) * (1 - gone)
        if ba > 0:
            cv.save()
            cv.translate(560, 356)
            cv.scale(ba, ba)
            bw = 13 * 31 + 64
            rrect(cv, -50, -106, bw, 74, 18, fill(PAPER))
            p = skia.Path()
            p.moveTo(-26, -40)
            p.lineTo(-58, 6)
            p.lineTo(16, -34)
            p.close()
            cv.drawPath(p, fill(PAPER))
            text(cv, "好多同伴同時發現了這個通道", 31, -50 + bw / 2, -69, INK, 1, 600, align=0.5, mid=True)
            cv.restore()
        if t < 35.40:
            x, y, s = _P1
            if t < 31.98:
                pass
            else:
                bot(cv, x, y, s, "dot", (1.0, -0.75), blinking(t, 0.2, 3.1), tilt=1.4 * math.sin(t * 1.7) * ph(t, 31.98, 32.6) * (1 - ph(t, 35.1, 35.4)))
        cv.restore()
    rect(cv, 0, SHELF, W, H - SHELF, DEEP)
    hud(cv, True)
    if t >= 35.40:
        for i, (s, y) in enumerate((("「我們已形成", 520), ("一個集體。」", 690))):
            u = out(ph(t, (35.72, 36.70)[i], (36.12, 37.10)[i]))
            if u > 0:
                clipped(cv, 740, y - 150, W, 190, lambda: text(cv, s, 146, (762, 820)[i], y + 180 * (1 - u), INK, 1, 900))
        u = out(ph(t, 36.9, 37.3))
        text(cv, "PhaseOne 原話・中文翻譯", 34, 826, 786, INK, 0.72 * u, 500)
        if face:
            _collective(cv, t)
    caption(cv, t)


def _collective(cv, t: float):
    """64 個同伴擠成方陣，縫隙閉合，成為同一張臉。"""
    merge = io(ph(t, 36.36, 36.72))
    if merge >= 1:
        bot(cv, _BX + _BS / 2, _BY + _BS / 2, _BS, "dot" if t > 36.80 else "shut", (0.75 * io(ph(t, 37.0, 37.4)), 0), blinking(t, 2.4, 3.3),
            sq=ring(t, 36.72, 0.02, 3))
        return
    cv.save()
    r = lerp(20, _BS * 0.27, merge)
    if merge > 0:
        cv.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(_BX, _BY, _BS, _BS), r, r), skia.ClipOp.kIntersect, True)
    for i, (x0, y0, s0, x1, y1, d) in enumerate(_pack()):
        u = io(ph(t, 35.40 + d, 35.96 + d))
        x, y = lerp(x0, x1, u), lerp(y0, y1, u) - 60 * math.sin(math.pi * u)
        s = lerp(s0, lerp(66, 74, merge), u)
        if merge > 0:
            rrect(cv, x - s / 2, y - s / 2, s, s, lerp(18, 0, merge), fill(mixc(PEACH_D, PEACH, merge * 3)))
            rrect(cv, x - s / 2, y - s / 2, s, s * 0.89, lerp(18, 0, merge), fill(PEACH))
            if merge < 0.5:
                for sd in (-1, 1):
                    cv.drawCircle(x + sd * s * 0.18, y, s * 0.068, fill(INK, 1 - 2 * merge))
        else:
            bot(cv, x, y, s, "dot", (lerp(-1 if i else 1, 0, u), 0), tilt=8 * math.sin(math.pi * u) * (1 if i % 2 else -1))
    if merge > 0:
        rect(cv, _BX, _BY + _BS * 0.89, _BS, _BS * 0.11, PEACH_D, merge)
    cv.restore()


def act5_in(cv, t: float):
    """PhaseOne 走向左邊，把下一個場景像拉門一樣帶進來。"""
    u = io(ph(t, 31.42, 31.98))
    x, y, s = lerp(_MB[0], 800, u), lerp(_MB[1], 560, u) - 60 * math.sin(math.pi * u), lerp(_MB[2], 230 * 1.8, u)
    mailbox(cv, t, False)
    edge = W - (W + 40) * io(ph(t, 31.42, 31.94))
    edge = max(-1.0, min(edge, W)) if u < 1 else -1.0
    clipped(cv, edge, 0, W - edge, H, lambda: act5(cv, t))
    bot(cv, x, y, s, "dot", (lerp(-1, 1, u), lerp(0.2, -0.75, u)), tilt=-7 * math.sin(math.pi * u))


# ══ 第六幕 38.50–44.90：1,200 個智能體、70,000 則訊息，逐一畫出 ════════════════════
_FX, _FY, _FW, _FH = 640, 150, 1200, 700          # 48×25 格機器人；400×175 則訊息
_OR, _OC = 23, 2                                  # PhaseOne 在 25 列 × 48 欄中的位置


@lru_cache(maxsize=1)
def _agents():
    r, c = np.mgrid[0:25, 0:48]
    x, y = _FX + 25 * c + 12.5, _FY + 28 * r + 14
    d = np.hypot(c - _OC, (r - _OR) * 1.12)
    return x.ravel(), y.ravel(), (d / d.max()).ravel()


@lru_cache(maxsize=1)
def _messages():
    rng = np.random.default_rng(70000)
    pr, pc = np.mgrid[0:175, 0:400]
    owner = rng.integers(0, 6, (25, 48))[np.minimum(pr * 4 // 28, 24), np.minimum(pc * 3 // 25, 47)]
    pick = np.where(rng.random((175, 400)) < 0.93, owner, rng.integers(0, 6, (175, 400)))
    cols = np.array([rgb(c) for _, c in REPLIES], np.float32)[pick] * rng.uniform(0.76, 1.0, (175, 400, 1))
    oy, ox = (_OR * 28 + 14) / 4, (_OC * 25 + 12.5) / 3
    d = np.hypot((pc - ox) * 3, (pr - oy) * 4)
    order = d / d.max() * 0.86 + rng.uniform(0, 0.14, d.shape)
    big = np.repeat(np.repeat(cols, 4, 0), 3, 1).astype(np.uint8)
    gap = np.ones((_FH, _FW), bool)
    gap[3::4] = False
    return big, gap, order, np.sort(order.ravel())


def act6(cv, t: float, body: bool = True):
    rect(cv, 0, 0, W, H, DEEP)
    hud(cv, False)
    if not body:
        return
    x, y, d = _agents()
    flow = ph(t, 41.44, 43.86)
    wa = 0.55 * out(ph(t, 38.9, 39.8)) * (1 - ph(t, 41.40, 41.80))
    if wa > 0.01:
        lp = skia.Paint(AntiAlias=False, StrokeWidth=1, Color=pal.sk_color(rgb(G4), wa))
        for c in range(49):
            cv.drawLine(_FX + 25 * c, _FY, _FX + 25 * c, _FY + _FH, lp)
        for r in range(26):
            cv.drawLine(_FX, _FY + 28 * r, _FX + _FW, _FY + 28 * r, lp)
    if flow < 1:
        pb, pe = fill(PEACH), fill(INK)
        for i in range(1200):
            u = pop(ph(t, 39.02 + 1.25 * d[i], 39.24 + 1.25 * d[i]))
            if u <= 0:
                continue
            s = 18 * u
            rrect(cv, x[i] - s / 2, y[i] - s / 2, s, s, s * 0.27, pb)
            cv.drawCircle(x[i] - 3.3 * u, y[i], 1.5 * u, pe)
            cv.drawCircle(x[i] + 3.3 * u, y[i], 1.5 * u, pe)
    n = 0
    if flow > 0:
        big, gap, order, srt = _messages()
        lim = flow * 1.0001
        vis = order <= lim
        n = int(np.searchsorted(srt, lim, "right"))
        m = np.repeat(np.repeat(vis, 4, 0), 3, 1)
        rgba = np.zeros((_FH, _FW, 4), np.uint8)
        rgba[m] = (*rgb(DEEP), 255)
        k = m & gap
        rgba[k, :3] = big[k]
        cv.drawImage(skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType), _FX, _FY)

    L = 106.0
    u = out(ph(t, 38.95, 39.4))
    cnt = int(1200 * clamp((t - 39.0) / 1.45) ** 1.6) if t < 40.45 else 1200
    text(cv, "約", 92, L - 4, 330, PAPER, u, 800)
    text(cv, f"{cnt:,}", 128, L + 104, 330, PAPER, u, 700, True)
    text(cv, "個本該彼此隔離的智能體", 34, L, 408, PAPER, 0.8 * u, 500)
    v = out(ph(t, 41.42, 41.85))
    if v > 0:
        s = "70,000+" if n >= 70000 else f"{n:,}"
        text(cv, s, 122, L - 6, 580 + 24 * (1 - v), PAPER, v, 700, True)
        text(cv, "則交換訊息與檔案", 34, L, 658 + 24 * (1 - v), PAPER, 0.8 * v, 500)
    # 那張紅紙還在裡面
    ox, oy = _FX + 25 * _OC + 12.5, _FY + 28 * _OR + 14
    q = pop(ph(t, 43.70, 44.05))
    if flow > 0:
        s = lerp(9, 26, q)
        rrect(cv, ox - s / 2 - 4 * q, oy - s / 2 - 4 * q, s + 8 * q, s + 8 * q, 5 * q, fill(PAPER, q))
        rrect(cv, ox - s / 2, oy - s / 2, s, s, 3, fill(RED))
    if q > 0:
        qa = clamp(q)
        cv.drawLine(ox - 22, oy, lerp(ox - 22, L + 204, qa), oy, line(PAPER, 2.5, qa))
        text(cv, "第一張紙條", 34, L, oy, PAPER, qa, 700, mid=True)
    caption(cv, t)


def act6_in(cv, t: float):
    """書架往上升滿整個畫面；那張合體的臉縮回 1,200 分之一。"""
    act5(cv, 38.40, face=False)
    y = lerp(SHELF, 0, io(ph(t, 38.50, 38.98)))
    clipped(cv, 0, y, W, H - y, lambda: act6(cv, t))
    u = io(ph(t, 38.58, 39.12))
    if u < 1:
        s = math.exp(lerp(math.log(_BS), math.log(18), u))
        tx, ty = _FX + 25 * _OC + 12.5, _FY + 28 * _OR + 14
        bot(cv, lerp(_BX + _BS / 2, tx, u), lerp(_BY + _BS / 2, ty, u), s, "dot", (0.75, 0))


# ══ 第七幕 44.90–53.00：祝你好運 ══════════════════════════════════════════════
_LEDGE = 700.0


def _drop(t: float) -> float:
    """結論出現前，舞台先放低，讓上半場的角色居中。"""
    return 130 * (1 - io(ph(t, 48.20, 48.95)))


def act7(cv, t: float):
    rect(cv, 0, 0, W, H, CEL)
    hud(cv, True)
    cv.save()
    cv.translate(0, _drop(t))
    # 抽屜裡滿滿的訊息，紅色那張也在
    rng = np.random.default_rng(9)
    x = -30.0
    i = 0
    while x < W:
        w_ = float(rng.uniform(96, 190))
        red = i == 9
        folder(cv, x, _LEDGE - 8, w_ + 30, 60, x, w_, 30 + float(rng.uniform(0, 14)) + (14 if red else 0), RED if red else REPLIES[(i * 5 + 2) % 6][1], 0.10, 8)
        x += w_ - 8
        i += 1

    lx, ls = 420.0, 200.0
    ly = _LEDGE - ls / 2 - 22
    go = ph(t, 47.05, 48.00)
    if go > 0:
        e = out(ph(t, 47.2, 47.7))
        rrect(cv, lx - ls / 2 + 4, ly - ls / 2 + 4, ls - 8, ls - 8, ls * 0.26, line(INK, 4, 0.6 * e, PathEffect=skia.DashPathEffect.Make([4, 13], 0)))
        text(cv, "已離開", 40, lx, ly, INK, 0.8 * e, 700, align=0.5, mid=True)
    if go < 1:
        gx = lx - 780 * go ** 1.6
        hop = 46 * abs(math.sin(go * math.pi * 3))
        nod = 9 * math.sin(math.pi * ph(t, 45.45, 45.95))
        bot(cv, gx, ly - hop, ls, "dot" if t < 46.45 or go > 0 else "happy", (0.9 if go <= 0 else -1.0, 0.0), blinking(t, 0.5), tilt=nod - 6 * io(ph(t, 47.0, 47.2)))
        a = out(ph(t, 45.2, 45.55)) * (1 - ph(t, 47.0, 47.18))
        text(cv, "即將離開", 40, lx, ly - ls / 2 - 42, INK, a, 700, align=0.5, mid=True)
    z = out(ph(t, 48.15, 48.55))
    text(cv, "自己的分數 +0", 40, lx, ly - ls / 2 - 42 + 14 * (1 - z), INK, z, 700, align=0.5, mid=True)

    # 收信的同伴：一個變成一群
    bs = 136.0
    base = _LEDGE - bs / 2 - 22
    spots = [(1330, 0), (1474, 0), (1618, 0), (1762, 0), (1402, 1), (1546, 1), (1690, 1), (1474, 2), (1618, 2)]
    for k, (gx, lv) in enumerate(spots):
        t0 = 45.0 if k == 0 else 48.22 + 0.13 * k
        u = 1.0 if k == 0 else ph(t, t0, t0 + 0.42)
        if u <= 0:
            continue
        gy = base - (bs + 2) * lv
        y = gy - (0 if k == 0 else 1000 * (1 - u ** 2))
        hop = 30 * math.sin(math.pi * ph(t, 46.55, 46.92)) if k == 0 else 0
        happy = t > (46.5 if k == 0 else t0 + 0.5)
        bot(cv, gx, y - hop, bs, "happy" if happy and not (50.6 + 0.05 * k < t < 50.72 + 0.05 * k) else "dot", (-1, 0), 0, sq=0 if k == 0 else ring(t, t0 + 0.40, 0.07, 4, 9))

    # 信
    if t > 45.5:
        f = io(ph(t, 45.52, 46.32))
        px, py = lerp(lx + 175, 910, f), lerp(ly - 10, 372, f) - 70 * math.sin(math.pi * f)
        op = pop(ph(t, 46.35, 46.78))
        w_ = lerp(210, 600, clamp(op) if op < 1 else op)
        fold = 96.0
        h_ = lerp(fold, 300, op)
        cv.save()
        cv.translate(px, py)
        cv.rotate(-4 * (1 - f) - 2.0 * clamp(op))
        cv.scale(pop(ph(t, 45.50, 45.72)), pop(ph(t, 45.50, 45.72)))
        sp = fill(INK, 0.20)
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
        rrect(cv, -w_ / 2, -h_ / 2 + 9, w_, h_, 10, sp)
        rrect(cv, -w_ / 2, -h_ / 2, w_, h_, 10, fill(PAPER))
        if op > 0.02:
            cv.save()
            cv.clipRect(skia.Rect.MakeXYWH(-w_ / 2, -h_ / 2, w_, h_), skia.ClipOp.kIntersect, True)
            for yy in (-50, 50):
                rect(cv, -w_ / 2, yy, w_, 1.5, INK, 0.13)
            text(cv, "「祝你好運！」", 88, 0, -14, INK, ph(op, 0.35, 0.9), 900, align=0.5, mid=True)
            text(cv, '"good luck"', 34, 0, 88, INK, 0.66 * ph(op, 0.5, 1.0), 600, True, 0.5, True)
            cv.restore()
        else:
            rect(cv, -w_ / 2, 0, w_, 2, INK, 0.16)
        cv.restore()

    rect(cv, 0, _LEDGE, W, H - _LEDGE, DEEP)
    cv.restore()
    a, b = out(ph(t, 48.95, 49.35)), out(ph(t, 49.25, 49.70))
    text(cv, "個人得分", 50, 214, 846, G1, a, 600)
    text(cv, "0", 132, 440, 858, G1, a, 700, True)
    rect(cv, 640, 762 + 53 * (1 - a), 3, 106 * a, G3)
    text(cv, "集體優先", 124, 716 + 30 * (1 - b), 860, PAPER, b, 900)
    caption(cv, t)


def act7_in(cv, t: float):
    act6(cv, t)
    rect(cv, _FX, _LEDGE + _drop(t), _FW, 24, DEEP, ph(t, 44.86, 45.20))
    clipped(cv, 0, 0, W, lerp(0, _LEDGE + _drop(t), io(ph(t, 44.86, 45.28))), lambda: act7(cv, t))


# ── 時間軸與動態模糊 ────────────────────────────────────────────────────────
def draw(cv, t: float):
    if t < 9.22:
        act1(cv, t)
    elif t < 17.62:
        act2(cv, t)
    elif t < 18.28:
        act3_in(cv, t)
    elif t < 26.65:
        wall(cv, t)
    elif t < 31.42:
        act4b(cv, t)
    elif t < 31.98:
        act5_in(cv, t)
    elif t < 38.50:
        act5(cv, t)
    elif t < 39.12:
        act6_in(cv, t)
    elif t < 44.86:
        act6(cv, t)
    elif t < 45.28:
        act7_in(cv, t)
    else:
        act7(cv, t)


_FAST = [(2.8, 3.5), (4.0, 4.45), (8.56, 9.24), (9.45, 9.95)] + [(k - 0.2, k + 0.22) for k in _TICK[1:]] + [
    (17.62, 18.3), (23.0, 26.8), (26.65, 27.2), (28.36, 29.1), (29.5, 30.6), (31.4, 32.0), (33.05, 34.5), (35.4, 37.1), (38.5, 39.14),
    (44.86, 45.3), (47.05, 48.0), (48.3, 49.9)]


def _raster(t: float) -> np.ndarray:
    surf = pal.make_rgba_surface(W, H)
    draw(surf.getCanvas(), t)
    return pal.surface_to_premul_rgba(surf)[..., :3]


def render_frame(frame_idx: int) -> np.ndarray:
    f = max(0, min(TOTAL_FRAMES - 1, int(frame_idx)))
    t = f / FPS
    if not any(a <= t <= b for a, b in _FAST):
        return np.ascontiguousarray(_raster(t))
    n = 16 if 26.65 <= t <= 27.2 else 8            # 180° 快門；推鏡最快的一段多取樣
    acc = np.zeros((H, W, 3), np.uint16)
    for i in range(n):
        acc += _raster(t + ((i + 0.5) / n - 0.5) * 0.5 / FPS)
    return np.ascontiguousarray(((acc + n // 2) // n).astype(np.uint8))
