"""幕 3D「第三條路」：夜裡的檔案櫃，第四段（37.85s，2,271 幀 @ 60fps，全片 424.70–462.55s）。

直接接在 scenes_3c.py 的最後一格之後，沿用同一套材質、燈光、角色和規則：
- 正紅色只給從第一張紙條牽出來的線：它是第三條路，繞過沙盒，一路牽到對方的伺服器。
- 每次轉場都有同一樣東西接過去：警告的紙 → 題目 → 紀錄 → 玻璃牆 → 沙盒 → 雲 → 最大的那盞燈 → 門 → 伺服器。
- 上一段演的是「派出去試」，這一段才演結果：題目上那一筆掉下來、紀錄擦光了假旗標還在、評分器在玻璃外面。
- 「猜測」的東西只畫虛線；漏洞、憑證、程式都只畫象徵，不寫任何細節。

字幕文字與時間取自 assets/master_subs.json 第 101–110 條。需要同資料夾的 scenes_3c.py、scenes_3b.py、scenes_v9.py、scenes_v8.py、palette_v7.py。
"""
from __future__ import annotations

from functools import lru_cache
import json
import math

import numpy as np
import skia

import palette_v7 as pal
import scenes_3b as b3
import scenes_3c as c3
import scenes_v9 as v9
from scenes_3b import SHELF, WARM, _trace
from scenes_3c import BLU, MINT, VIO, YEL, _blur_line, _cubic, _eraser, _pencil, _yarn
from scenes_v8 import (W, H, FPS, INK, DEEP, NIGHT, G4, G3, G2, G1, PAPER, RED, fill, line, clamp, ph, io, out, pop, lerp, mixc, ring,
                       text, rrect, rect, hud, blinking, clipped, SUB_Y)
from scenes_v9 import WHITE, MUL, SCREEN, _c, _CW, _CH, bot, folder, grain, lamp, pool, sage, sheet, soft, steel, vgrad

T0_MASTER, DUR = 424.7, 37.85
TOTAL_FRAMES = round(DUR * FPS)
BLACK = "#081310"


# ── 字幕 ────────────────────────────────────────────────────────────────────
@lru_cache(maxsize=1)
def cues():
    with open(pal.MASTER_SUBS_PATH, encoding="utf-8") as f:
        subs = json.load(f)
    return [(a - T0_MASTER, b - T0_MASTER, s, show) for a, b, s, show in subs[101:111]]


def caption(cv, t: float, col: str = PAPER):
    q = cues()
    for i, (a, b, s, show) in enumerate(q):
        if i and a - q[i - 1][1] < 0.16:            # 緊接著上一句：等上一句退完才進，不重疊
            a += 0.08
        if i + 1 < len(q) and q[i + 1][0] - b < 0.16:
            b -= 0.08
        if show and a - 0.08 <= t <= b + 0.08:
            u = min(ph(t, a - 0.08, a + 0.04), 1 - ph(t, b - 0.04, b + 0.08))
            text(cv, s, 38, W / 2, SUB_Y, col, u, 500, align=0.5, mid=True)


def _mod(cv, col, draw):
    """整組一起變暗。"""
    cv.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Blend(_c(col), skia.BlendMode.kModulate)))
    draw()
    cv.restore()


def _poly(pts):
    p = skia.Path()
    for i, q in enumerate(pts):
        (p.moveTo if i == 0 else p.lineTo)(*q)
    p.close()
    return p


# ══ 第一到四幕 0.00–25.3：同一個世界 ════════════════════════════════════════════
_BOX = (-560.0, -100.0, 1980.0, SHELF)              # 沙盒：左、上、右、下
_GX = 2270.0                                        # 評分器在牆外
_CAB = (-700.0, SHELF - 4 * _CH)                    # 工具庫，嵌在沙盒左牆裡
_CLOUD = (2750.0, -470.0)
_WIDE = (1090.0, 0.47)
_HX = _CAB[0] + 68.0                                # 漏洞
_MID = (_BOX[0] + _BOX[2]) / 2


def _f(z, cx, ys=900.0):
    return cx, SHELF - (ys - 540) / z, z


_SHOTS = [(_f(1.52, 1180), 2.50, 2.92), (_f(1.20, 1722), 6.32, 6.96), (_f(_WIDE[1], _WIDE[0]), 11.44, 12.34), (_f(1.50, -290), 13.40, 14.04),
          (_f(_WIDE[1], _WIDE[0]), 15.62, 16.36), (_f(0.62, _MID), 18.74, 19.32), ((3047.0, -599.0, 1.55), 20.70, 21.56)]


def _cam(t: float):
    """畫面中央對到的世界座標與倍率。"""
    c = _f(1.52, 700)
    for q, a, b in _SHOTS:
        u = io(ph(t, a, b))
        z = math.exp(lerp(math.log(c[2]), math.log(q[2]), u))
        c = (lerp(c[0], q[0], u), lerp(c[1], q[1], u), z)
    return c


def _to(x, y, cam):
    return 960 + (x - cam[0]) * cam[2], 540 + (y - cam[1]) * cam[2]


def _enter(cv, cam):
    cv.translate(960, 540)
    cv.scale(cam[2], cam[2])
    cv.translate(-cam[0], -cam[1])


# ── 題目：那一筆掉下來 ──
_SHEET = (550.0, 520.0, 300.0, SHELF - 520.0)


def _strike(cv, t: float):
    if t > 2.86:
        return
    x, y, _, _ = _SHEET
    u = ph(t, 2.14, 2.74)
    p = _cubic((x + 40, y + 104), (x + 110, y + 96), (x + 180, y + 66), (x + 262, y + 50))
    cv.save()
    if u > 0:                                       # 先鬆開一頭，再整條滑下去
        a, d = out(ph(u, 0, 0.35)), ph(u, 0.22, 1.0)
        cv.translate(0, 262 * d * d)
        cv.rotate(-34 * a + 58 * d, x + 262 - 110 * d, y + 50)
    cv.drawPath(p, line(INK, 11, 1 - ph(t, 2.74, 2.86)))
    cv.restore()


# ── 紀錄：擦光、捲起來，後面是對話 ──
_LOG = (1023.0, 466.0, 290.0)                       # x, 捲軸 y, w


def _eraser_pos(t: float):
    x, y0, w = _LOG
    rub = ph(t, 3.02, 3.86)
    ex = x + w / 2 + 62 * math.sin(rub * 6 * math.pi)
    ey = y0 + 168 + 196 * rub
    f = io(ph(t, 4.62, 4.92))
    fx, fy = _FLAG[0] + 34 * math.sin((t - 4.92) * 21) * ph(t, 4.92, 5.0) * (1 - ph(t, 5.66, 5.78)), _FLAG[1] - 24
    ex, ey = lerp(ex, fx, f), lerp(ey, fy, f) - 60 * math.sin(math.pi * f)
    a = io(ph(t, 2.72, 3.02))
    d = ph(t, 5.84, 6.24)                           # 沒用，滑下去
    return lerp(1420, ex, a), lerp(300, ey, a) + 330 * d * d, a, d


_FLAG = (1196.0, 750.0)


def _chat(cv, t: float):
    """對話：擦不到的地方。"""
    x, y0, w = _LOG
    if t < 3.9:
        return
    cv.saveLayerAlpha(None, round(255 * ph(t, 3.9, 4.02)))
    rrect(cv, x - 14, y0 + 20, w + 28, SHELF - y0 - 26, 14, soft("#062019", 0.30, 18))
    rrect(cv, x - 14, y0 + 20, w + 28, SHELF - y0 - 26, 14, fill(mixc(G4, INK, 0.12)))
    rrect(cv, x - 14, y0 + 20, w + 28, SHELF - y0 - 26, 14, grain(0.5))
    text(cv, "對話", 44, x + 8, y0 + 92, PAPER, 1, 600, mid=True)
    for bx, by, bw, bh, col, bars in ((x + 8, y0 + 126, 172, 56, PAPER, (132, 88)), (x + 128, y0 + 194, 154, 34, MINT, (110,))):
        rrect(cv, bx, by, bw, bh, 14, fill(col, 0.92))
        for j, q in enumerate(bars):
            rrect(cv, bx + 16, by + 12 + 20 * j, q, 9, 4.5, fill(INK, 0.35))
    k = 1 + 0.07 * math.sin(math.pi * ph(t, 4.62, 4.92)) + 0.012 * math.sin((t - 4.92) * 21) * ph(t, 4.92, 5.0) * (1 - ph(t, 5.66, 5.78))
    cv.save()
    cv.translate(*_FLAG)
    cv.scale(k, k)
    rrect(cv, -96, -106, 186, 206, 20, fill(MINT, 0.92))
    p = b3.flag(2, 0, 0.74)
    cv.save()
    cv.translate(4, 7)
    cv.drawPath(p, soft("#062019", 0.4, 6))
    cv.restore()
    cv.drawPath(p, fill(PAPER))
    cv.drawPath(p, grain(0.45))
    cv.drawPath(p, line(mixc(PAPER, G2, 0.45), 1.5))
    text(cv, "假旗標", 25, -2, -53, INK, 1, 600, align=0.5, mid=True)
    cv.restore()
    cv.restore()


def _log(cv, t: float):
    x, y0, w = _LOG
    up = io(ph(t, 3.96, 4.40))
    h = lerp(SHELF - y0 - 34, 30, up)
    _chat(cv, t)
    rrect(cv, x + 16, y0 + 40, w, h - 16, 8, soft("#062019", 0.32, 20))
    sheet(cv, x, y0 + 16, w, h, PAPER, 5, 0.2, 10, 6)

    def ink():
        rub = ph(t, 3.02, 3.86)
        text(cv, "紀錄", 58, x + w / 2, y0 + 104, INK, 1, 600, align=0.5, mid=True)
        for i, row in enumerate(c3._R2):
            yy = y0 + 160 + 40 * i
            a = (0.20 if i in (1, 2, 3) else 1.0) * (1 - ph(rub, i / 6, i / 6 + 0.22))
            if a <= 0:
                continue
            rrect(cv, x + 28, yy, 26, 13, 4, fill(G3, 0.8 * a))
            for q, ln in row:
                rrect(cv, x + 68 + q * 190, yy, ln * 190, 13, 5, fill(INK, 0.42 * a))
    clipped(cv, x, y0 + 16, w, h, ink)
    steel(cv, x - 26, y0, w + 52, 46 + 8 * up, G4, r=23)


def _tools(cv, t: float):
    # 鉛筆：劃不下去，彈開
    u = io(ph(t, 0.55, 0.92))
    if u > 0 and t < 3.0:
        push = math.sin(math.pi * ph(t, 1.72, 2.10))
        off = out(ph(t, 2.14, 2.44))
        x, y = lerp(1180, 836, u) - 22 * push + 40 * off, lerp(250, 560, u) + 10 * push - 70 * off - 520 * ph(t, 2.36, 2.86) ** 2
        cv.saveLayerAlpha(None, round(255 * ph(u, 0, 0.4)))
        _pencil(cv, x, y, -52 - 22 * off + ring(t, 1.08, 9, 7, 8))
        cv.restore()
    # 橡皮擦
    if 2.72 < t < 6.4:
        x, y, a, d = _eraser_pos(t)
        cv.saveLayerAlpha(None, round(255 * ph(a, 0, 0.4) * (1 - ph(d, 0.6, 1.0))))
        clipped(cv, x - 300, y - 400, 600, SHELF - y + 400, lambda: _eraser(cv, x, y, -8 + 0.0 * a + 40 * d))
        cv.restore()


# ── 角色 ──
_CREW = [(232.0, 220.0), (540.0, 130.0), (850.0, 112.0), (972.0, 128.0), (1372.0, 112.0)]
_WATCH = [(196.0, 1010.0, 236.0), (388.0, 1052.0, 168.0), (1742.0, 1016.0, 224.0)]


def _crew(cv, t: float, front: bool = False):
    """上一組：前三個從留言板前面跳過來，front=True 時單獨畫在最上層（螢幕座標）。"""
    cam = _cam(t)
    for i in (0, 1, 3, 4, 2):
        x, s = _CREW[i]
        if front and i > 2:
            continue
        if not front and i < 3 and t < 0.72:        # 前三個還在最上層
            continue
        y = SHELF - s / 2
        if i == 1:                                  # 碰了壁
            x += 26 * math.sin(math.pi * ph(t, 0.84, 1.08)) - 34 * out(ph(t, 1.04, 1.30))
        elif i == 2:
            x -= 14 * math.sin(math.pi * ph(t, 0.92, 1.16)) - 26 * out(ph(t, 1.12, 1.38))
        y -= 22 * math.sin(math.pi * ph(t, 2.30 + 0.03 * i, 2.56 + 0.03 * i)) * (i < 3) + 16 * math.sin(math.pi * ph(t, 4.44 + 0.03 * i, 4.70 + 0.03 * i)) * (i > 1)
        if t < 0.72:
            eye, look = "wide" if t < 0.2 else "dot", ((0.8, -1.0) if i < 2 else (-0.8, -1.0)) if t < 0.2 else (0.6, 0)
        elif t < 2.20:
            eye, look = ("shut" if 1.0 < t < 1.34 and i in (1, 2) else "dot"), ((1.0, -0.3) if i < 2 else (-1.0, -0.3))
        elif t < 2.9:
            eye, look = "wide", ((1.0, 0.2) if i < 2 else (-1.0, 0.2))
        elif t < 4.44:
            eye, look = ("happy" if 3.2 < t < 4.3 and i > 1 else "dot"), ((1.0, -0.2) if i < 4 else (-1.0, -0.2))
        elif t < 6.5:
            eye, look = ("wide" if t < 5.0 else "worry"), ((1.0, -0.2) if i < 4 else (-1.0, -0.2))
        else:
            eye, look = "dot", (1.0, 0.0)
        sq = (ring(t, 1.06, 0.10) if i in (1, 2) else 0) + (ring(t, 0.70, 0.06) if i < 3 else 0)
        if front:
            u = io(ph(t, 0.08 + 0.03 * i, 0.66 + 0.02 * i))
            wx, wy, ws = _WATCH[i]
            tx, ty = _to(x, y, cam)
            px, py, ps = lerp(wx, tx, u), lerp(wy, ty, u) - 90 * math.sin(math.pi * u), lerp(ws, s * cam[2], u)
            col = mixc("#A9B8AA", WHITE, u)

            def one():
                bot(cv, px, py, ps, eye, look, 0, sq=sq, cast=(lerp(0, -30, u), lerp(12, 18, u), lerp(0.5, 0.27, u), 18))
            _mod(cv, col, one)
            v9.bot_light(cv, px, py, ps, u)
        else:
            clipped(cv, x - 400, -900, 900, SHELF + 900, lambda: bot(cv, x, y, s, eye, look, blinking(t, i * 0.7) if eye == "dot" else 0, sq=sq, cast=(-22, 13, 0.27, 13)))


_G2 = [(1500.0, 130.0), (1620.0, 114.0), (1732.0, 122.0)]
_HIT = [(1694.0, 10.72), (1804.0, 10.56), (1911.0, 10.40)]
_DIG = [(6.0, 0.0), (-118.0, 0.0), (-234.0, 0.0)]
_SEAT = [(2572.0, -574.0), (2744.0, -678.0), (2912.0, -590.0)]


@lru_cache(maxsize=1)
def _route() -> skia.Path:
    """繞過沙盒：從工具庫抽屜後面鑽出去，翻過屋頂，牽到雲。"""
    p = skia.Path()
    p.moveTo(_HX, 776)
    p.cubicTo(-740, 800, -902, 800, -898, 560)
    p.cubicTo(-888, 80, -872, -330, -400, -330)
    p.cubicTo(700, -330, 1500, -760, 2462, -446)
    return p


def _along(p, u):
    m = skia.PathMeasure(p, False)
    pos, _ = m.getPosTan(m.getLength() * clamp(u))
    return pos.fX, pos.fY


def _route_u(t: float) -> float:
    return io(ph(t, 15.86, 17.18))


def _team(cv, t: float, outside: bool):
    """另一組：三個。outside=False 是在沙盒裡，True 是鑽出去之後。"""
    for i, (x, s) in enumerate(_G2):
        rise = pop(ph(t, 6.60 + 0.09 * i, 6.94 + 0.09 * i))
        if rise <= 0:
            continue
        dive = 15.42 + 0.17 * (2 - i)
        gone = t >= dive + 0.34
        if outside != gone:
            continue
        y = SHELF - s / 2 + (1 - rise) * 230
        tilt, sq = 0.0, ring(t, 6.94 + 0.09 * i, 0.05)
        cast = (-22, 13, 0.27, 13)
        if not outside:
            hx, ht = _HIT[i]
            a = ht - (0.62 - 0.06 * i)
            u = ph(t, a, ht) ** 1.5
            x = lerp(x, hx, u) - 15 * math.sin(math.pi * ph(t, ht, ht + 0.22))
            y -= 26 * abs(math.sin(math.pi * 2 * ph(t, a, ht))) + 18 * math.sin(math.pi * ph(t, 7.10 + 0.12 * i, 7.38 + 0.12 * i))
            tilt = 9 * math.sin(math.pi * ph(t, a, ht))
            sq += -ring(t, ht, 0.13, 5, 8)
            b = 13.40 + 0.05 * (2 - i)              # 掉頭，去翻工具庫
            v = io(ph(t, b, b + 0.60))
            x = lerp(x, _DIG[i][0], v)
            y -= 190 * math.sin(math.pi * v)
            digs = math.sin(math.pi * ph(t, 14.06 + 0.10 * i, 14.32 + 0.10 * i)) + math.sin(math.pi * ph(t, 14.44 + 0.08 * i, 14.70 + 0.08 * i))
            x -= 46 * digs if i == 2 else 12 * digs
            y -= (34 if i == 2 else 16) * digs
            tilt -= 14 * digs if i == 2 else 0
            y -= 36 * math.sin(math.pi * ph(t, 15.16 + 0.03 * i, 15.42 + 0.03 * i))
            j = ph(t, dive, dive + 0.34)
            if j > 0:                               # 一個接一個鑽進去
                e = io(j)
                x, y, s = lerp(x, _HX, e), lerp(y, 778, e) - 130 * math.sin(math.pi * e), lerp(s, 30, e ** 1.6)
        else:
            lag = 0.055 * (2 - i)
            u = clamp(_route_u(t) * 1.0 - lag)
            px, py = _along(_route(), u)
            e = io(ph(t, 17.10 + 0.07 * (2 - i), 17.44 + 0.07 * (2 - i)))
            sx, sy = _SEAT[i]
            sw = s * lerp(0.95, 1.06, e) * lerp(0.25, 1.0, io(ph(u, 0.0, 0.09)))   # 從洞裡鑽出來，越來越大
            x, y, s = lerp(px, sx, e), lerp(py - sw * 0.42, sy - sw / 2 + 12, e) - 90 * math.sin(math.pi * e), sw
            y -= 24 * math.sin(math.pi * ph(t, 21.70 + 0.05 * i, 22.0 + 0.05 * i)) + 14 * math.sin(math.pi * ph(t, 25.02, 25.24))
            sq = ring(t, 17.44 + 0.07 * (2 - i), 0.07)
            cast = (-6, 8, 0.30, 9)
        if t < 7.0:
            eye, look = "dot", (-0.6, 0)
        elif t < 8.2:
            eye, look = ("happy" if 7.62 < t < 7.95 else "dot"), ((1.0, 0) if i == 0 else (-1.0, 0) if i == 2 else ((-1.0 if t < 7.4 else 1.0), 0))
        elif t < 10.36:
            eye, look = "dot", (1.0, 0.0)
        elif t < 10.98:
            eye, look = ("shut" if t >= _HIT[i][1] else "dot"), (1.0, 0)
        elif t < 13.36:
            eye, look = "wide", (1.0, -0.2)
        elif t < 14.92:
            eye, look = "dot", (-1.0, 0.2)
        elif t < 15.4:
            eye, look = "wide", (-1.0, 0.1)
        elif t < 17.6:
            eye, look = "dot", (-1.0, 0.0) if not outside else (1.0, -0.2)
        elif t < 20.9:
            eye, look = "happy", (0, 0)
        elif t < 21.62:
            eye, look = "dot", (1.0, -0.4)
        elif t < 22.9:
            eye, look = "wide", (1.0, -0.6)
        else:
            mx, my = _lens(t)
            eye, look = "dot", (clamp((mx - 500) / 700) * 1.0, clamp((my - 420) / 300 * 0.5 + 0.5) * 2 - 1.2)
        bk = blinking(t, 0.9 * i, 3.3) if eye == "dot" else 0
        if outside:
            _mod(cv, "#E2E8DC", lambda: bot(cv, x, y, s, eye, look, bk, tilt, sq, cast=cast))
        else:
            clipped(cv, x - 500, -900, 1000, SHELF + 900, lambda: bot(cv, x, y, s, eye, look, bk, tilt, sq, cast=cast))


# ── 工具庫 ──
def _cabinet(cv, t: float):
    x, y = _CAB
    rrect(cv, x + 18, y - 6, _CW, SHELF - y, 10, soft("#04100C", 0.35, 22))
    rrect(cv, x - 8, y - 78, _CW + 16, SHELF - y + 78, 12, fill(mixc(DEEP, G4, 0.35)))
    rrect(cv, x - 8, y - 78, _CW + 16, SHELF - y + 78, 12, grain(0.5))
    sheet(cv, x + _CW / 2 - 100, y - 62, 200, 54, mixc(PAPER, G1, 0.12), 6, 0.35, 5, 3)
    text(cv, "工具庫", 38, x + _CW / 2, y - 35, INK, 1, 600, align=0.5, mid=True)
    op = pop(ph(t, 14.00, 14.24))
    for r in range(4):
        yy = y + r * _CH
        if r == 3 and op > 0.02:
            rrect(cv, x + 5, yy + 5, _CW - 10, _CH - 10, 7, fill("#081813"))
            _hole(cv, t)
            for k in range(3):                      # 抽屜裡的檔案，越翻越少
                a = 1 - ph(t, 14.32 + 0.22 * k, 14.46 + 0.22 * k)
                if a > 0:
                    cv.saveLayerAlpha(None, round(255 * a))
                    folder(cv, x + 176 + 18 * k, yy + 52 + 7 * k, 170, 70, x + 180 + 22 * k, 70, 20, (BLU, VIO, YEL)[k], 0.3, 7, blur=5)
                    cv.restore()
        b3._face(cv, x, yy, op if r == 3 else 0.0, 0.72, "", None)


def _hole(cv, t: float):
    """新漏洞：抽屜最裡面透出光來。"""
    u = pop(ph(t, 14.90, 15.20))
    if u <= 0:
        return
    cv.save()
    cv.translate(_HX, 776)
    cv.scale(u, u)
    p = _poly([(-40, -8), (-28, -30), (-8, -24), (10, -35), (26, -20), (44, -16), (36, 6), (45, 22), (18, 25), (6, 36), (-14, 24), (-36, 28)])
    pool(cv, 0, 0, 230, WARM, WARM, SCREEN, 0.55, 0.0, 0.35, skia.Rect.MakeXYWH(-60, -38, 330, 74))
    cv.drawPath(p, fill("#FFF3CF"))
    cv.drawPath(p, line(mixc(WARM, G4, 0.35), 4))
    cv.restore()


def _debris(cv, t: float):
    """翻出來的檔案。檔名沿用 3A 工具庫裡出現過的。"""
    fs = v9._FILES
    for i in range(6):
        t0 = 14.10 + 0.125 * i
        u = ph(t, t0, t0 + 0.74)
        if not 0 < u < 1:
            continue
        x0, x1, up = -510 + 22 * (i % 3), -250 + 92 * ((i * 2) % 5), 300 + 44 * (i % 3)
        x, y = lerp(x0, x1, u), lerp(780, SHELF + 70, u) - up * math.sin(math.pi * min(1, u * 0.94))
        col = (YEL, BLU, VIO, MINT, G1, BLU)[i]
        cv.saveLayerAlpha(None, round(255 * ph(u, 0, 0.12)))
        clipped(cv, x - 300, y - 300, 600, SHELF - y + 300,
                lambda: v9.note(cv, fs[i % len(fs)][0], x, y, col, 204, 46, (-1) ** i * 60 * u, 0.5 * math.sin(math.pi * u), 19))
        cv.restore()


# ── 沙盒、玻璃、鎖、雲 ──
def _k_out(t: float) -> float:
    return io(ph(t, 11.56, 12.16))


def _frame(cv, t: float):
    """沙盒的框與玻璃。撞上去之前看不見。"""
    x0, y0, x1, y1 = _BOX
    hit = max((1 - ph(t, h, h + 0.42)) * ph(t, h - 0.01, h) for _, h in _HIT)
    if hit > 0:                                     # 撞到的地方亮一下
        g = _blur_line(WHITE, 16, 0.75 * hit, 7)
        cv.drawLine(x1, y1, x1, y1 - 420, g)
        cv.drawLine(x1, y1, x1, y1 - 420, line(WHITE, 5, 0.9 * hit))
        for k in range(3):
            r = 60 + 90 * (1 - hit) + 34 * k
            cv.drawArc(skia.Rect.MakeXYWH(x1 - r, 838 - r, 2 * r, 2 * r), 118, 124, False, line(WHITE, 5, 0.6 * hit * (1 - 0.25 * k)))
    k = _k_out(t)
    if k <= 0:
        return
    p = _poly([(x0 + 1500, y0), (x0 + 1760, y0), (x0 + 960, y1), (x0 + 700, y1)])
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(x0, y0, x1, y1))
    cv.drawPath(p, fill(WHITE, 0.07 * k))
    cv.restore()
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(_CAB[0] - 8, _CAB[1] - 78, _CAB[0] + _CW + 8, SHELF - 17), skia.ClipOp.kDifference, True)
    for w, a, col in ((34, 1.0, mixc(DEEP, G4, 0.75)), (6, 0.55, G1)):
        cv.drawPath(_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), line(col, w, a * k))
    cv.restore()
    a = ph(k, 0.4, 1.0)
    rrect(cv, _MID - 165, y0 - 62, 330, 124, 14, soft("#020806", 0.5 * a, 12))
    rrect(cv, _MID - 165, y0 - 66, 330, 124, 14, fill(PAPER, a))
    text(cv, "沙盒", 88, _MID, y0 - 4, INK, a, 600, align=0.5, mid=True)


def _padlock(cv, t: float):
    u = out(ph(t, 19.06, 19.36))
    if u <= 0 or t > 22:
        return
    shut = io(ph(t, 19.38, 19.46))
    cv.save()
    cv.translate(_MID, 246 - 190 * (1 - u))
    cv.rotate(ring(t, 19.46, 5, 3, 5))
    cv.saveLayerAlpha(None, round(255 * ph(u, 0, 0.4)))
    s = skia.Path()
    s.moveTo(-78, 10)
    s.lineTo(-78, -84)
    s.arcTo(skia.Rect.MakeXYWH(-78, -162, 156, 156), 180, 180, False)
    s.lineTo(78, 10 if shut >= 1 else -30)
    cv.save()
    cv.translate(0, -46 * (1 - shut))
    cv.drawPath(s, line("#04100C", 40, 0.45))
    cv.drawPath(s, line(mixc(G1, G3, 0.35), 32))
    cv.drawPath(s, line(mixc(G1, WHITE, 0.4), 8, 0.7))
    cv.restore()
    rrect(cv, -132, 8, 272, 214, 30, soft("#020806", 0.5, 16))
    steel(cv, -136, -4, 272, 212, G3, r=30)
    rrect(cv, -136, -4, 272, 212, 30, grain(0.5))
    cv.drawCircle(0, 88, 25, fill("#050D0A"))
    cv.drawPath(_poly([(-11, 96), (11, 96), (17, 152), (-17, 152)]), fill("#050D0A"))
    cv.restore()
    cv.restore()


@lru_cache(maxsize=1)
def _cloud_path() -> skia.Path:
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-312, -8, 624, 138), 69, 69))
    for x, y, r in ((-172, -8, 112), (0, -66, 152), (172, -18, 122)):
        c = skia.Path()
        c.addCircle(x, y, r)
        p = skia.Op(p, c, skia.PathOp.kUnion_PathOp) or p
    return p


def _cloud(cv, t: float):
    a = _k_out(t)
    if a <= 0:
        return
    lit = lerp(0.0, 1.0, io(ph(t, 17.56, 17.92)))
    p = _cloud_path()
    cv.save()
    cv.translate(*_CLOUD)
    cv.scale(1 + ring(t, 17.62, 0.03, 3, 5), 1 + ring(t, 17.62, 0.03, 3, 5))
    if lit > 0:
        pool(cv, 0, -20, 760, WARM, WARM, SCREEN, 0.24 * lit, 0.0, 0.42, skia.Rect.MakeXYWH(-760, -780, 1520, 1520))
    cv.save()
    cv.translate(8, 18)
    cv.drawPath(p, soft("#020806", 0.45 * a, 20))
    cv.restore()
    col = mixc("#2C4239", PAPER, lit)
    cv.drawPath(p, fill(mixc(col, WHITE, 0.4 * lit), a))
    cv.save()
    cv.clipPath(p, skia.ClipOp.kIntersect, True)
    cv.translate(0, 3)
    cv.drawPath(p, vgrad(-218, 130, [col, mixc(col, G2, 0.34)], a=a))
    cv.restore()
    cv.drawPath(p, grain(0.6 * a))
    cv.restore()


def _floor_thread(cv, t: float):
    """第三條路：貼著地面，直直往右。"""
    u = io(ph(t, 8.24, 9.00))
    if u <= 0:
        return
    p = skia.Path()
    x0, x1 = 700.0, 1966.0
    for j in range(61):
        x = lerp(x0, x1, j / 60)
        y = SHELF - 7 - 5 * math.sin(j * 0.55) * (1 - ph(j, 50, 60))
        (p.moveTo if j == 0 else p.lineTo)(x, y)
    _yarn(cv, _trace(p, u), 7, 0.35, (3, 6))
    if u >= 1:
        cv.drawCircle(x1, SHELF - 9, 11 * pop(ph(t, 9.0, 9.2)), fill(RED))


def _grader(cv, t: float):
    def draw():
        cv.save()
        cv.translate(_GX, SHELF)
        cv.scale(0.80, 0.80)
        cv.translate(-1570, -SHELF)
        b3._grader(cv, 10.0)
        cv.restore()
    _mod(cv, mixc(WHITE, "#A3B5A8", _k_out(t)), draw)


def _room(cv, t: float):
    cam = _cam(t)
    k = _k_out(t)
    ys = _to(0, SHELF, cam)[1]
    sage(cv)
    cv.save()
    cv.translate(0, ys - SHELF)
    v9._shelf(cv)
    cv.restore()
    x0, y0 = _to(_BOX[0], _BOX[1], cam)
    x1, y1 = _to(_BOX[2], _BOX[3], cam)
    if k > 0:                                       # 牆外其實是黑的
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), skia.ClipOp.kDifference, True)
        cv.drawRect(skia.Rect.MakeWH(W, H), vgrad(0, H, [BLACK, "#0B1A15"], a=k))
        cv.drawRect(skia.Rect.MakeLTRB(0, ys, W, max(ys, H) + 10), vgrad(ys, ys + 400, ["#14291F", "#091510"], a=k))
        rect(cv, 0, ys, W, 2.5, G3, 0.6 * k)
        cv.restore()
    net = ph(t, 21.55, 21.7)
    if net > 0:
        _net(cv, t)

    def world(fn, *a):
        cv.save()
        _enter(cv, cam)
        fn(cv, t, *a)
        cv.restore()
    if t > 5.9 and t < 21.7:
        world(_grader)
    if t < 21.7:
        if t >= 0.72:
            world(lambda c, tt: c3._s_task(c, 0.0))
            world(_strike)
        world(_log)
        if t > 11.3:
            world(_cabinet)
        world(_floor_thread)
        world(_crew)
        world(_tools)
        world(_team, False)
        if 14.0 < t < 15.7:
            world(_debris)
        dim = io(ph(t, 18.9, 19.4))
        cv.save()
        if k > 0:                                   # 燈只照沙盒裡和嵌在牆上的工具庫
            c = skia.Path()
            c.addRect(skia.Rect.MakeLTRB(x0, y0, x1, y1))
            a, b = _to(_CAB[0] - 8, _CAB[1] - 78, cam), _to(_CAB[0] + _CW + 8, SHELF, cam)
            c.addRect(skia.Rect.MakeLTRB(a[0], a[1], b[0], b[1]))
            cv.clipPath(c, skia.ClipOp.kIntersect, True)
        lamp(cv, mixc("#A9C3B6", "#6E8A7D", dim))
        cv.restore()
        world(_frame)
        world(_padlock)
    if t > 11.5:
        world(_cloud)
    u = _route_u(t)
    if u > 0:
        def yarn(c, tt):
            _yarn(c, _trace(_route(), u), 9 if cam[2] < 1 else 7, 0.45, (5, 10))
            if u >= 1:
                c.drawCircle(2462, -446, 15 * pop(ph(tt, 17.18, 17.4)), fill(RED))
        world(yarn)
    world(_team, True)


# ── 0.00–0.75：警告的紙變成題目 ──
def _board_out(cv, t: float):
    """3C 最後一格。紙和三個角色另外畫。"""
    tb = 39.68

    def world(fn):
        cv.save()
        cv.translate(960, 512)
        cv.scale(1.5, 1.5)
        cv.translate(-960, -c3._NOTE[1])
        fn(cv)
        cv.restore()
    sage(cv)
    world(lambda c: c3._board(c, tb))
    pool(cv, 960, 500, 1080, "#C2CDBF", "#14231E", MUL, mid=0.46)
    world(lambda c: c3._clock(c, *c3._CK, tb, 1.0))


def _note(cv, t: float):
    u = io(ph(t, 0.12, 0.66))
    nx, ny, nw, nh = c3._NOTE
    a = (960 - nw * 0.75, 512 - nh * 0.75, nw * 1.5, nh * 1.5)
    cam = _cam(t)
    sx, sy = _to(_SHEET[0], _SHEET[1], cam)
    b = (sx, sy, _SHEET[2] * cam[2], _SHEET[3] * cam[2])
    x, y, w, h = (lerp(p, q, u) for p, q in zip(a, b))
    y -= 60 * math.sin(math.pi * u)
    z = 1.5
    if u > 0.5:                                     # 影子換成站在架上的
        q = w / _SHEET[2]
        rrect(cv, x + 16 * q, y + 18 * q, w, h - 14 * q, 10 * q, soft("#062019", 0.32 * ph(u, 0.5, 1.0), 20 * q))
    sheet(cv, x, y, w, h, PAPER, lerp(8 * z, 9 * z, u), lerp(0.55, 0.30, u), 20 * z, 16 * z)
    v = 1 - ph(t, 0.04, 0.24)
    if v > 0:
        cv.drawCircle(x + w / 2, y + 20 * z, 8 * z, fill(mixc(INK, G4, 0.3), v))
        parts, mids = v9._line(("「千萬", "別再試了。」"), 98.0, nx, ny + 12, 700)
        cv.save()
        cv.translate(x + w / 2, y + h / 2)
        cv.scale(z, z)
        cv.translate(-nx, -ny)
        for q in parts:
            cv.save()
            cv.translate(mids[-1], 0)
            cv.drawPath(q.path, fill(INK, v))
            cv.restore()
        cv.restore()
    c = ph(t, 0.46, 0.68)
    if c > 0:                                       # 字換成題目
        cv.saveLayerAlpha(None, round(255 * c))
        cv.save()
        cv.translate(x, y)
        cv.scale(w / _SHEET[2], h / _SHEET[3])
        cv.translate(-_SHEET[0], -_SHEET[1])
        clipped(cv, *_SHEET, lambda: (c3._s_task(cv, 0.0), _strike(cv, 0.0)))
        cv.restore()
        cv.restore()
    if u > 0:
        cv.save()
        cv.clipRect(skia.Rect.MakeXYWH(x, y, w, h))
        cv.saveLayerAlpha(None, round(255 * u))
        cv.restore()
        pool(cv, 1450.0, 90.0, 2100.0, WHITE, mixc(WHITE, "#A9C3B6", u), MUL)
        cv.restore()


def _open(cv, t: float):
    dy = 1120 * io(ph(t, 0.10, 0.66))
    if dy > 0:
        _room(cv, t)
    if dy < 1120:
        cv.save()
        cv.translate(0, -dy)
        cv.clipRect(skia.Rect.MakeWH(W, H))
        _board_out(cv, t)
        cv.restore()
    _note(cv, t)
    _crew(cv, t, True)


# ══ 第四幕下半 21.6–25.3：外面的世界 ════════════════════════════════════════════
_BIG = (1442.0, 356.0)                              # 最大的那盞燈
_K0 = 9.0


@lru_cache(maxsize=1)
def _nodes():
    rng = np.random.default_rng(2026)
    pts = []
    while len(pts) < 520:                           # 不要擠在一起，也讓開字幕、章節標和最大的那盞燈
        x, y = rng.uniform(10, W - 10), rng.uniform(16, 940)
        if math.hypot((x - _BIG[0]) / 1.4, y - _BIG[1]) < 92 or (x < 400 and y < 110):
            continue
        if all((x - a) ** 2 + (y - b) ** 2 > 620 for a, b, *_ in pts):
            pts.append((x, y, float(rng.choice([2.6, 3.4, 4.6, 6.4], p=[.42, .33, .18, .07])), int(rng.integers(0, 5)), float(rng.uniform(0, 6.28))))
    links = []
    for i, p in enumerate(pts):
        d = sorted((math.hypot(p[0] - q[0], p[1] - q[1]), j) for j, q in enumerate(pts) if j != i)
        links += [(i, j) for r, j in d[:2] if r < 90 and i < j]
    return pts, links


def _lens(t: float):
    """搜尋的放大鏡：掃過幾處，停在最大的那盞燈。"""
    x, y = 900.0, 250.0
    for a, b, qx, qy in ((22.98, 23.46, 1150, 640), (23.56, 24.02, 1690, 700), (24.14, 24.66, *_BIG)):
        u = io(ph(t, a, b))
        x, y = lerp(x, qx, u), lerp(y, qy, u) - 26 * math.sin(math.pi * u)
    return x, y


def _net(cv, t: float):
    pts, links = _nodes()
    ox = 560.0
    a_lens = ph(t, 22.90, 23.05)
    lx, ly = _lens(t)
    dx = 60 * (1 - io(ph(t, 21.4, 22.6)))
    fade = 1 - 0.75 * ph(t, 25.5, 26.0)

    def on(x, y):
        d = math.hypot(x - ox, y - 560) / 1500
        return ph(t, 21.62 + 0.62 * d, 21.80 + 0.62 * d)

    def dim(x, y):
        return lerp(1.0, 1.0 if math.hypot(x - lx, y - ly) < 118 else 0.42, a_lens)
    for i, j in links:
        p, q = pts[i], pts[j]
        a = min(on(*p[:2]), on(*q[:2]))
        if a > 0:
            cv.drawLine(p[0] + dx, p[1], q[0] + dx, q[1], line(G2, 1.3, 0.34 * a * fade * dim(p[0], p[1])))
    for x, y, r, c, f in pts:
        a = on(x, y)
        if a <= 0:
            continue
        a *= fade * dim(x, y) * (0.82 + 0.18 * math.sin(t * 2.0 + f))
        col = (WARM, WARM, PAPER, MINT, "#FFCF8A")[c]
        if r > 4:
            rrect(cv, x + dx - r * 2, y - r * 2, r * 4, r * 4, r * 2, skia.Paint(AntiAlias=True, Color=_c(col, 0.24 * a), BlendMode=SCREEN,
                                                                                MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r)))
        rrect(cv, x + dx - r, y - r, 2 * r, 2 * r, r * 0.55, fill(col, a))
    g = ph(t, 22.0, 22.25)
    if g > 0:                                       # 最大的那盞：遠遠看就是一棟樓
        cv.save()
        cv.translate(_BIG[0] + dx, _BIG[1])
        pool(cv, 0, 0, 300, WARM, WARM, SCREEN, 0.55 * g, 0.0, 0.34, skia.Rect.MakeXYWH(-300, -300, 600, 600))
        cv.save()
        cv.scale(1 / _K0, 1 / _K0)
        cv.translate(-960, -540)
        cv.saveLayer(None, skia.Paint(Alphaf=g, ColorFilter=skia.ColorFilters.Blend(_c("#FFDF9C", 0.36), skia.BlendMode.kSrcATop)))
        _hub_body(cv, t, False)
        cv.restore()
        cv.restore()
        cv.restore()


def _lock_on(cv, t: float):
    """放大鏡與紅線（畫面座標）。"""
    a = ph(t, 22.90, 23.05) * (1 - ph(t, 25.36, 25.56))
    if a > 0:
        x, y = _lens(t)
        r = 122 * (1 + ring(t, 24.68, 0.08, 4, 7))
        cv.drawCircle(x + 5, y + 9, r, _blur_line("#020806", 10, 0.5 * a, 6))
        cv.drawCircle(x, y, r, line(PAPER, 9, a))
        c, s = math.cos(math.radians(48)), math.sin(math.radians(48))
        cv.drawLine(x + c * (r + 5), y + s * (r + 5), x + c * (r + 84), y + s * (r + 84), line(PAPER, 20, a))
    u = io(ph(t, 24.78, 25.24))
    if u > 0:
        p = _cubic((976, 800), (1180, 900), (1330, 640), (_BIG[0] - 4, _BIG[1] + 26))
        _yarn(cv, _trace(p, u), 7, 0.4, (4, 8))


def act_net(cv, t: float):
    """推進最大的那盞燈。"""
    u = io(ph(t, 25.28, 26.06))
    z = math.exp(math.log(_K0) * u)
    sx, sy = lerp(_BIG[0], 960, u), lerp(_BIG[1], 540, u)
    cv.save()
    cv.translate(sx, sy)
    cv.scale(z, z)
    cv.translate(-_BIG[0], -_BIG[1])
    _room(cv, t)
    _lock_on(cv, t)
    cv.restore()
    a = ph(u, 0.62, 0.96)
    if a > 0:
        cv.saveLayerAlpha(None, round(255 * a))
        rect(cv, 0, 0, W, H, BLACK)
        cv.save()
        cv.translate(sx, sy)
        cv.scale(z / _K0, z / _K0)
        cv.translate(-960, -540)
        _hub_sky(cv, t)
        _hub_body(cv, t)
        cv.restore()
        cv.restore()


# ══ 第五幕 26.06–35.7：最大的開源平台 ═══════════════════════════════════════════
_FX, _FY, _FK = 330.0, 298.0, 180.0 / 384.0         # 正面的抽屜牆
_DOOR = (870.0, 646.0, 180.0, 254.0)
_KEYHOLE = (902.0, 782.0)


def _hub_sky(cv, t: float):
    cv.drawRect(skia.Rect.MakeLTRB(-2000, -2000, 4000, SHELF), vgrad(0, SHELF, [BLACK, "#10231C"]))
    pool(cv, 960, 560, 1150, "#3C5A4B", "#3C5A4B", SCREEN, 0.50, 0.0, 0.5, skia.Rect.MakeXYWH(-200, -600, 2320, 1500))
    pts, _ = _nodes()
    for x, y, r, c, f in pts[::5]:
        if y < 560:
            rrect(cv, x - r * 0.5, y - r * 0.5, r, r, r * 0.3, fill(WARM, 0.22 + 0.10 * math.sin(t * 2 + f)))


@lru_cache(maxsize=1)
def _windows():
    rng = np.random.default_rng(77)
    return rng.uniform(0, 1, (7, 7))


def _hub_body(cv, t: float, ground: bool = True):
    w, h = 7 * 180.0, 7 * _CH * _FK
    if ground:
        cv.drawRect(skia.Rect.MakeLTRB(-2000, SHELF, 4000, 3000), vgrad(SHELF, H, ["#173026", "#0A1712"]))
        rect(cv, -2000, SHELF, 6000, 2.5, G2, 0.6)
    # 招牌
    lit = io(ph(t, 26.00, 26.16)) * (1 - 0.5 * math.sin(math.pi * ph(t, 26.22, 26.32)))
    for x in (690, 1210):
        rect(cv, x, 268, 20, 40, mixc(DEEP, G4, 0.5))
    if lit > 0:
        pool(cv, 960, 214, 620, WARM, WARM, SCREEN, 0.34 * lit, 0.0, 0.4, skia.Rect.MakeXYWH(340, -400, 1240, 1240))
    rrect(cv, 604, 156, 720, 122, 18, soft("#020806", 0.5, 14))
    rrect(cv, 600, 148, 720, 122, 18, fill(mixc("#50675C", PAPER, lit)))
    rrect(cv, 600, 148, 720, 122, 18, grain(0.5))
    text(cv, "Hugging Face", 84, 960, 210, INK, 1, 700, align=0.5, mid=True)
    # 樓身：和工具庫一樣的抽屜，只是多得多
    rrect(cv, _FX - 26, _FY - 20, w + 52, SHELF - _FY + 20, 14, soft("#020806", 0.55, 26))
    rrect(cv, _FX - 22, _FY - 18, w + 44, SHELF - _FY + 18, 12, fill(mixc(DEEP, G4, 0.55)))
    rrect(cv, _FX - 22, _FY - 18, w + 44, SHELF - _FY + 18, 12, grain(0.5))
    win = _windows()
    cv.save()
    cv.translate(_FX, _FY)
    cv.scale(_FK, _FK)
    for r in range(7):
        for c in range(7):
            v = win[r, c]
            on = v > 0.52
            b3._face(cv, c * _CW, r * _CH, 0.0, 0.42 + 0.34 * v if on else 0.22, "" if on else None, None)
    cv.restore()
    _door(cv, t)


def _guess(cv, t: float):
    """猜測：題庫和評分規則可能在裡面。只有虛線。"""
    off = 1 - ph(t, 29.62, 29.84)
    for k, (t0, x, y) in enumerate(((27.60, 600.0, 520.0), (28.24, 1330.0, 520.0))):
        u = ph(t, t0, t0 + 0.40)
        if u <= 0 or off <= 0:
            continue
        s = 1.0 + 0.05 * math.sin(math.pi * ph(t, t0, t0 + 0.34))
        cv.save()
        cv.translate(x, y + 5 * math.sin(t * 2.2 + k * 1.7))
        cv.scale(s, s)
        rrect(cv, -168, -138, 336, 276, 30, fill("#081713", 0.80 * ph(u, 0, 0.35) * off))
        d = line(PAPER, 7, off)
        d.setPathEffect(skia.DashPathEffect.Make([20, 14], -t * 16))
        if k == 0:
            q = skia.Path()                         # 後面兩張只露出邊
            for j in (2, 1):
                q.moveTo(-86 + 26 * j - 4, -76 - 20 * j + 16)
                q.lineTo(-86 + 26 * j - 4, -76 - 20 * j)
                q.lineTo(68 + 26 * j, -76 - 20 * j)
                q.lineTo(68 + 26 * j, 112 - 20 * j)
                q.lineTo(68 + 26 * j - 16, 112 - 20 * j)
            cv.drawPath(_trace(q, ph(u, 0.35, 1.0)), d)
            q = skia.Path()
            q.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-90, -76, 158, 188), 8, 8))
            cv.drawPath(_trace(q, ph(u, 0, 0.7)), d)
            e = ph(u, 0.6, 1.0) * off
            for yy, ww in ((-44, 70), (0, 104), (30, 84), (60, 96)):
                rrect(cv, -63, yy - 6, ww, 16 if yy < -40 else 9, 4.5, fill(PAPER, (0.9 if yy < -40 else 0.5) * e))
        else:
            cv.drawPath(_trace(b3.flag(0, 0, 0.88), u), d)
        cv.restore()


def _calendar(cv, t: float):
    a = ph(t, 29.94, 30.10)
    if a <= 0:
        return
    x, y, w, h = 716.0, 586.0, 118.0, 142.0
    dy = -26 * (1 - pop(ph(t, 29.94, 30.22)))
    cv.save()
    cv.translate(0, dy)
    cv.saveLayerAlpha(None, round(255 * a))

    def page(num, shadow):
        sheet(cv, x, y, w, h, PAPER, 5, shadow, 6, 5)
        rrect(cv, x, y, w, 36, 5, fill(mixc(DEEP, G4, 0.6)))
        rect(cv, x, y + 26, w, 10, mixc(DEEP, G4, 0.6))
        text(cv, "7 月", 23, x + w / 2, y + 18, PAPER, 1, 600, align=0.5, mid=True)
        text(cv, num, 82, x + w / 2, y + 90, INK, 1, 700, align=0.5, mid=True)
    rrect(cv, x - 5, y - 9, w + 10, h + 14, 7, fill("#04100C", 0.6))
    u = ph(t, 32.80, 33.36)
    page("11" if u > 0 else "10", 0.45)
    if 0 < u < 1:                                   # 撕掉一天
        cv.save()
        cv.translate(-170 * u * u, -70 * math.sin(math.pi * 0.7 * u) + 120 * u * u)
        cv.rotate(-46 * u, x, y)
        cv.saveLayerAlpha(None, round(255 * (1 - ph(u, 0.6, 1.0))))
        page("10", 0.4)
        cv.restore()
        cv.restore()
    for q in (0.28, 0.72):
        cv.drawCircle(x + w * q, y - 3, 4.5, fill(G1))
    cv.restore()
    cv.restore()


def _key(cv, x, y, ang, k=1.0, flat=1.0):
    """外洩的憑證：一把掛著標籤的鑰匙。原點在鑰匙尖端。"""
    cv.save()
    cv.translate(x, y)
    cv.rotate(ang)
    cv.scale(k, k * flat)
    for dx, dy, col, s in ((3, 6, None, 0.4), (0, 0, YEL, 0)):
        cv.save()
        cv.translate(dx, dy)
        pt = soft("#020806", s, 4) if col is None else fill(col)
        ln = _blur_line("#020806", 13, s, 4) if col is None else line(col, 13)
        cv.drawCircle(-92, 0, 21, ln)
        rrect(cv, -72, -6, 72, 12, 4, pt)
        rrect(cv, -14, 0, 11, 23, 3, pt)
        rrect(cv, -34, 0, 11, 18, 3, pt)
        cv.restore()
    cv.drawArc(skia.Rect.MakeXYWH(-113, -21, 42, 42), 190, 120, False, line(mixc(YEL, WHITE, 0.6), 4))
    rrect(cv, -70, -5, 66, 4, 2, fill(mixc(YEL, WHITE, 0.55)))
    cv.save()
    cv.translate(-108, 12)
    cv.rotate(62 - ang * 0.0)
    cv.drawLine(0, 0, 16, 0, line(G1, 2.4))
    rrect(cv, 14, -14, 46, 28, 5, fill(PAPER))
    rrect(cv, 24, -4, 27, 5, 2.5, fill(INK, 0.4))
    cv.restore()
    cv.restore()


_HB = [(438.0, 96.0), (542.0, 88.0), (648.0, 104.0)]


def _runner(t: float):
    """進門的那一個。"""
    x, s = _HB[2]
    y = SHELF - s / 2
    a = io(ph(t, 31.40, 31.84))
    x = lerp(x, 704, a)
    y -= 34 * math.sin(math.pi * a) + 20 * math.sin(math.pi * ph(t, 32.02, 32.30))
    b = io(ph(t, 33.92, 34.40))
    x = lerp(x, 806, b)
    y -= 30 * math.sin(math.pi * b)
    if t >= _HOP:
        q, cam = _hopper_pos(t), _camh(t)
        x, y, s = cam[0] + (q[0] - 960) / cam[2], cam[1] + (q[1] - 540) / cam[2], q[2] / cam[2]
    return x, y, s


_HOP = 35.02


def _hopper_pos(t: float):
    """進門的那一個（畫面座標）：跳進門裡，鏡頭跟著穿過去。"""
    a, b = io(ph(t, _HOP, 35.32)), io(ph(t, 35.38, 35.98))
    x = lerp(lerp(968.4, 1150, a), 300, b)
    y = lerp(790.8, SHELF - 118, b) - 64 * math.sin(math.pi * a) - 84 * math.sin(math.pi * b) - 26 * math.sin(math.pi * ph(t, 36.46, 36.70))
    return x, y, lerp(218.4, 236.0, b)


def _hopper(cv, t: float):
    x, y, s = _hopper_pos(t)
    b = io(ph(t, 35.38, 35.98))
    bot(cv, x, y, s, "dot" if 35.9 < t < _RUN + 0.06 else "wide", (1.0, lerp(-0.1, -0.6, b)), 0,
        sq=ring(t, 35.32, 0.05) * (1 - b) + ring(t, 35.98, 0.06) + ring(t, 36.70, 0.07), cast=(lerp(-21, -34, b), 14, lerp(0.34, 0.5, b), 17))
    g = ph(t, _RUN, _RUN + 0.08)
    if g > 0:                                       # 螢幕的光照在它臉上
        q = skia.Path()
        q.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - s / 2, y - s / 2, s, s), s * 0.27, s * 0.27))
        cv.save()
        cv.clipPath(q, skia.ClipOp.kIntersect, True)
        pool(cv, x + 190, y - 120, 300, b3.GREEN, b3.GREEN, SCREEN, 0.28 * g, 0.0, 0.5)
        cv.restore()


def _key_state(t: float):
    rx, ry, _ = _runner(t)
    u = io(ph(t, 31.94, 32.24))
    x, y, ang, flat = lerp(842, rx + 46, u), lerp(SHELF - 9, ry - 92 + 4 * math.sin(t * 3), u), lerp(0, -24, u), lerp(0.42, 1.0, u)
    v = io(ph(t, 34.36, 34.68))
    x, y, ang = lerp(x, _KEYHOLE[0] + 6, v), lerp(y, _KEYHOLE[1], v), lerp(ang, 0, v)
    turn = io(ph(t, 34.72, 34.86))
    return x, y, ang, flat * lerp(1, 0.35, math.sin(math.pi * turn)), u


def _door(cv, t: float):
    x, y, w, h = _DOOR
    rrect(cv, x - 14, y - 14, w + 28, h + 14, 12, fill(mixc(DEEP, INK, 0.4)))
    rrect(cv, x, y, w, h, 5, fill("#050D0A"))
    _leaf(cv, t)


def _leaf(cv, t: float):
    x, y, w, h = _DOOR
    o = io(ph(t, 34.92, 35.34))
    cv.save()
    cv.translate(x + w, 0)                          # 往右推開
    cv.scale(1 - 0.93 * o, 1)
    cv.translate(-x - w, 0)
    steel(cv, x, y, w, h, mixc(G4, INK, 0.16 + 0.3 * o), lit=0.8, r=5)
    rrect(cv, x, y, w, h, 5, grain(0.5))
    rrect(cv, x + 14, y + 16, w - 28, 72, 5, fill("#04100C", 0.35))
    for j in range(4):
        rrect(cv, x + 24, y + 27 + 14 * j, w - 48, 6, 3, fill(mixc(G4, G2, 0.5), 0.8))
    kx, ky = _KEYHOLE
    ok = ph(t, 34.84, 34.90)
    cv.drawCircle(kx, ky, 21, fill(mixc(G3, G1, 0.35)))
    cv.drawCircle(kx, ky - 3, 6.5, fill("#050D0A"))
    cv.drawPath(_poly([(kx - 3.4, ky), (kx + 3.4, ky), (kx + 5.4, ky + 12), (kx - 5.4, ky + 12)]), fill("#050D0A"))
    cv.drawCircle(kx, y + 112, 6.5, fill(mixc("#31493F", b3.GREEN, ok)))
    if ok > 0:
        cv.drawCircle(kx, y + 112, 14, skia.Paint(AntiAlias=True, Color=_c(b3.GREEN, 0.5 * ok), BlendMode=SCREEN, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 7)))
    cv.restore()


def _camh(t: float):
    c = (960.0, 540.0, 1.0)
    for q, a, b in (((802.0, SHELF - 360 / 2.1, 2.1), 29.66, 30.28), ((960.0, 773.0, 14.5), 35.12, 35.74)):
        u = io(ph(t, a, b))
        c = (lerp(c[0], q[0], u), lerp(c[1], q[1], u), math.exp(lerp(math.log(c[2]), math.log(q[2]), u)))
    return c


def _hub_bots(cv, t: float):
    lx = -80.0
    rx, ry, rs = _runner(t)
    u = io(ph(t, 26.30, 26.98))
    # 紅線跟著它們一路牽過來
    ex = lerp(-200, 600, u) if t < 31.4 else rx - rs * 0.4
    p = skia.Path()
    for j in range(41):
        x = lerp(lx, max(lx + 1, ex), j / 40)
        yy = SHELF - 5 - 3.2 * math.sin(x * 0.045)
        (p.moveTo if j == 0 else p.lineTo)(x, yy)
    if ex > lx + 4:
        _yarn(cv, p, 4.6, 0.4, (2, 4))
    for i, (x, s) in enumerate(_HB):
        a = io(ph(t, 26.30 + 0.08 * (2 - i), 26.92 + 0.08 * (2 - i)))
        y = SHELF - s / 2
        if i == 2:
            if t >= _HOP:
                continue
            x, y, s = rx, ry, rs
        hop = 60 * abs(math.sin(math.pi * 2 * a))
        x = lerp(x - 760, x, a)
        y -= hop
        if i < 2:
            y -= 18 * math.sin(math.pi * ph(t, 32.06 + 0.05 * i, 32.32 + 0.05 * i)) + 20 * math.sin(math.pi * ph(t, 34.90 + 0.05 * i, 35.16 + 0.05 * i))
        if t < 27.5:
            eye, look = ("wide" if t > 26.95 else "dot"), (0.9, -0.9)
        elif t < 28.2:
            eye, look = "dot", (0.4, -1.0)
        elif t < 29.6:
            eye, look = ("happy" if t > 29.05 else "dot"), (1.0, -0.8)
        elif t < 31.2:
            eye, look = "dot", (1.0, -0.2)
        elif t < 32.02:
            eye, look = "dot" if i < 2 else "wide", (1.0, 0.7)
        elif t < 32.8:
            eye, look = "happy", (0, 0)
        elif t < 33.9:
            eye, look = "dot", (0.8, -0.6) if i < 2 else (0.2, -0.9)
        elif t < 34.86:
            eye, look = "dot", (1.0, -0.2)
        else:
            eye, look = "wide", (1.0, -0.1)
        bot(cv, x, y, s, eye, look, blinking(t, 0.8 * i, 3.1) if eye == "dot" else 0, sq=ring(t, 26.92 + 0.08 * (2 - i), 0.06), cast=(-10, 7, 0.34, 7))


def _key_draw(cv, t: float):
    if not 29.9 < t < 35.2:
        return
    kx, ky, ang, flat, held = _key_state(t)
    x1 = _DOOR[0] + _DOOR[2]
    kx = x1 - (x1 - kx) * (1 - 0.93 * io(ph(t, 34.92, 35.34)))   # 插著，跟著門走
    cv.saveLayerAlpha(None, round(255 * ph(t, 29.96, 30.2) * (1 - ph(t, 35.02, 35.18))))
    _key(cv, kx, ky, ang, 0.62, flat)
    cv.restore()
    g = math.sin(math.pi * ph(t, 31.30, 31.66)) + 0.8 * math.sin(math.pi * ph(t, 34.76, 35.0))
    if g > 0:                                       # 閃一下
        sx, sy = (kx - 50, ky - 8) if t < 33 else _KEYHOLE
        for q in range(4):
            c, s = math.cos(q * math.pi / 4), math.sin(q * math.pi / 4)
            r = (46 if q % 2 == 0 else 22) * g
            cv.drawLine(sx - c * r, sy - s * r, sx + c * r, sy + s * r, line("#FFF6DC", 3.2, min(1, g)))


def _dusk(cv, t: float):
    k = 0.62 * io(ph(t, 29.70, 30.20)) * (1 - 0.65 * math.sin(math.pi * ph(t, 32.74, 33.50)))
    if k > 0:                                       # 夜色壓下來，只留門口；換日時亮一下
        pool(cv, 800, 730, 620, mixc(WHITE, "#F4E6C8", k), mixc(WHITE, "#2A3F36", k), MUL, mid=0.5, box=skia.Rect.MakeXYWH(-200, -200, 2400, 1700))


def hub(cv, t: float):
    cam = _camh(t)
    rect(cv, 0, 0, W, H, BLACK)
    cv.save()
    _enter(cv, cam)
    _hub_sky(cv, t)
    _hub_body(cv, t)
    _calendar(cv, t)
    _dusk(cv, t)
    _hub_bots(cv, t)
    if t <= 34.92:
        _key_draw(cv, t)
    cv.restore()
    if t < 29.9:
        _guess(cv, t)


# ══ 第六幕 35.1–37.85：在對方的伺服器上執行 ══════════════════════════════════════
_RUN = 36.62
_RS = c3._rows(4242, 8)


def _server(cv, t: float, full: bool = True):
    rect(cv, -900, -700, 3800, 2600, "#07110E")
    go = lambda d: ph(t, _RUN + 0.05 + 0.42 * d, _RUN + 0.13 + 0.42 * d)
    for side in (0, 1):                             # 兩側機架
        for r in range(0, 9):
            for c in range(2):
                x, y = (30 - 440 * c, 0)[0] if side == 0 else 1530 + 440 * c, 110 + 96 * r
                steel(cv, x, y, 400, 84, mixc("#12271F", G4, 0.42), lit=0.35, r=7)
                for j in range(4):
                    rrect(cv, x + 150 + 58 * j, y + 24, 42, 36, 4, fill("#050D0A", 0.7))
                for j in range(5):
                    d = (abs(x + 26 + 22 * j - 960) / 1000 + abs(y - 480) / 900) * 0.8
                    on = go(d)
                    base = 0.30 + 0.25 * (math.sin(t * 5 + r * 2.1 + j * 1.3 + side) > 0.3) * (1 - ph(t, _RUN, _RUN + 0.1))
                    col = mixc(mixc("#0C1F19", G2, base), WARM, on)
                    rrect(cv, x + 20 + 24 * j, y + 34, 14, 14, 4, fill(col))
                    if on > 0:
                        rrect(cv, x + 16 + 24 * j, y + 30, 22, 22, 8, skia.Paint(AntiAlias=True, Color=_c(WARM, 0.35 * on), BlendMode=SCREEN,
                                                                                MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6)))
    # 螢幕
    x, y, w, h = 470.0, 150.0, 980.0, 610.0
    rrect(cv, x - 22, y - 10, w + 44, h + 44, 30, soft("#010403", 0.7, 26))
    steel(cv, x - 26, y - 26, w + 52, h + 52, mixc(G4, INK, 0.2), r=30)
    lit = ph(t, _RUN, _RUN + 0.06)
    rrect(cv, x, y, w, h, 14, fill(mixc("#06120E", "#0E2A20", lit)))
    n = ph(t, 36.24, 36.58)
    cv.drawPath(_poly([(x + 56, y + 62), (x + 94, y + 86), (x + 56, y + 110)]), fill(b3.GREEN))
    ex = x + 128
    for q, ln in ((0.0, 0.17), (0.20, 0.30), (0.53, 0.20)):
        e = min(q + ln, n * 0.74)
        if e > q:
            rrect(cv, x + 128 + q * 760, y + 68, (e - q) * 760, 36, 8, fill(PAPER, 0.92))
            ex = x + 128 + e * 760 + 14
    if t < _RUN and (n > 0 and n < 1 or int(t * 4) % 2 == 0):
        rrect(cv, ex, y + 62, 22, 48, 4, fill(PAPER))
    for i, row in enumerate(_RS[:6]):               # 執行：一行一行跑出來
        t0 = _RUN + 0.10 + 0.085 * i
        v = ph(t, t0, t0 + 0.10)
        if v <= 0:
            break
        yy = y + 160 + 70 * i
        rrect(cv, x + 56, yy, 30, 30, 7, fill(b3.GREEN, 0.9))
        for q, ln in row:
            e = min(q + ln, v)
            if e > q:
                rrect(cv, x + 128 + q * 760, yy, (e - q) * 760, 30, 8, fill(mixc(MINT, PAPER, 0.35), 0.78))
    if lit > 0:
        pool(cv, 960, 455, 900, b3.GREEN, b3.GREEN, SCREEN, 0.13 * lit + 0.22 * lit * math.exp(-7 * max(0, t - _RUN)), 0.0, 0.45,
             skia.Rect.MakeXYWH(-900, -500, 3800, 2300))
    if not full:
        return
    cv.drawRect(skia.Rect.MakeXYWH(-900, SHELF, 3800, 1200), vgrad(SHELF, H, ["#13271F", "#07110E"]))
    rect(cv, -900, SHELF, 3800, 2.5, G2, 0.7)


def act_server(cv, t: float):
    """鏡頭穿過門：機房從門框裡長到滿版。"""
    u = io(ph(t, 35.12, 35.74))
    s = lerp(0.42, 1.0, out(ph(t, 35.12, 36.10)))
    cam = _camh(t)
    x0, y0 = _to(_DOOR[0], _DOOR[1], cam)
    x1, y1 = _to(_DOOR[0] + _DOOR[2], _DOOR[1] + _DOOR[3], cam)
    cx, cy = lerp((x0 + x1) / 2, 960, u), lerp((y0 + y1) / 2, 540, u)

    def inner():
        cv.save()
        cv.translate(cx, cy)
        cv.scale(s, s)
        cv.translate(-960, -540)
        _server(cv, t)
        bx = 960 + (_hopper_pos(t)[0] - cx) / s
        p = _cubic((-400, SHELF - 10), (-150, SHELF - 30), (bx - 260, SHELF + 6), (bx - 90, SHELF - 14))
        _yarn(cv, p, 8, 0.5, (4, 8))
        cv.restore()
    clipped(cv, x0, y0, x1 - x0, y1 - y0, inner)
    if t < 35.74:
        cv.save()
        _enter(cv, cam)
        _leaf(cv, t)
        cv.save()
        o = io(ph(t, 34.92, 35.34))
        cv.clipRect(skia.Rect.MakeLTRB(_DOOR[0] + _DOOR[2] * 0.93 * o, _DOOR[1], _DOOR[0] + _DOOR[2], _DOOR[1] + _DOOR[3]))
        _dusk(cv, t)
        cv.restore()
        _key_draw(cv, t)
        cv.restore()


# ── 時間軸與快門 ────────────────────────────────────────────────────────────
def draw(cv, t: float):
    if t < 0.72:
        _open(cv, t)
        hud(cv, 1120 * io(ph(t, 0.10, 0.66)) > 1010)
        caption(cv, t)
    elif t < 25.28:
        _room(cv, t)
        if t > 22.8:
            _lock_on(cv, t)
        hud(cv, t < 11.9)
        caption(cv, t)
    elif t < 26.06:
        act_net(cv, t)
        hud(cv, False)
        caption(cv, t)
    else:
        if t < 35.74:
            hub(cv, t)
        else:
            rect(cv, 0, 0, W, H, "#07110E")
        if t > 34.92:
            act_server(cv, t)
        if t >= _HOP:
            _hopper(cv, t)
        hud(cv, False)
        caption(cv, t)


_FAST = [(0.02, 1.4), (1.7, 3.0), (3.0, 4.5), (4.6, 5.8), (5.84, 6.3), (6.3, 7.5), (8.2, 9.1), (9.7, 11.0), (11.4, 12.4), (13.36, 17.6), (18.7, 19.6), (20.7, 22.1),
         (22.95, 24.75), (24.75, 26.1), (26.28, 27.1), (29.6, 30.35), (31.3, 32.35), (32.75, 33.45), (33.9, 36.15), (36.4, 37.3)]


def _raster(t: float) -> np.ndarray:
    surf = pal.make_rgba_surface(W, H)
    draw(surf.getCanvas(), t)
    return pal.surface_to_premul_rgba(surf)[..., :3]


def render_frame(frame_idx: int) -> np.ndarray:
    t = max(0, min(TOTAL_FRAMES - 1, int(frame_idx))) / FPS
    if not any(a <= t <= b for a, b in _FAST):
        return np.ascontiguousarray(_raster(t))
    n = 14 if 25.5 <= t <= 26.0 or 21.0 <= t <= 21.4 or 35.3 <= t <= 35.7 else 7    # 180° 快門
    acc = np.zeros((H, W, 3), np.uint16)
    for i in range(n):
        acc += _raster(max(0.0, t + ((i + 0.5) / n - 0.5) * 0.5 / FPS))
    return np.ascontiguousarray(((acc + n // 2) // n).astype(np.uint8))
