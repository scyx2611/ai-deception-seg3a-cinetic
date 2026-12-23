"""幕 3E「這不是我的任務」：夜裡的檔案櫃，第五段（32.75s，1,965 幀 @ 60fps，全片 462.55–495.30s）。

直接接在 scenes_3d.py 的最後一格之後，沿用同一套材質、燈光、角色和規則：
- 正紅色只給從第一張紙條牽出來的線：消息順著它傳回留言板，後來的人也順著它走。
- 每次轉場都有同一樣東西接過去：終端機吐出的紙 → 700 個同伴 → 被拿下的那台 → 戴皇冠的 → 繼續走的那一個 → 折成信的題目。
- 人群剛好畫 700 個；伺服器畫 40 台，代表「數十台」。
- 兩句引言是畫面大字，其餘旁白只上字幕。

字幕文字與時間取自 assets/master_subs.json 第 111–118 條。需要同資料夾的 scenes_3d.py、scenes_3c.py、scenes_3b.py、scenes_v9.py、scenes_v8.py、palette_v7.py。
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
import scenes_3d as d3
import scenes_v9 as v9
from scenes_3b import SHELF, WARM, _trace
from scenes_3c import MINT, YEL, _blur_line, _cubic, _yarn
from scenes_3d import BLACK, _mod, _poly
from scenes_v8 import (W, H, FPS, INK, DEEP, G4, G3, G2, G1, PAPER, PEACH, PEACH_D, fill, line, clamp, ph, io, out, pop, lerp, mixc, ring,
                       text, rrect, rect, hud, blinking, clipped, SUB_Y)
from scenes_v9 import WHITE, MUL, SCREEN, _c, bot, grain, lamp, pool, sage, say, sheet, soft, steel, vgrad

T0_MASTER, DUR = 462.55, 32.75
TOTAL_FRAMES = round(DUR * FPS)
_TB = 37.835                                        # 3D 的最後一格


# ── 字幕 ────────────────────────────────────────────────────────────────────
@lru_cache(maxsize=1)
def cues():
    with open(pal.MASTER_SUBS_PATH, encoding="utf-8") as f:
        subs = json.load(f)
    return [(a - T0_MASTER, b - T0_MASTER, s, show) for a, b, s, show in subs[111:119]]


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


# ── 共用 ────────────────────────────────────────────────────────────────────
def _slide(cv, dx: float, fn):
    """一整個場景左右平移；超出畫面就不畫。"""
    if abs(dx) >= W:
        return
    cv.save()
    cv.translate(dx, 0)
    cv.clipRect(skia.Rect.MakeWH(W, H))
    fn()
    cv.restore()


def _floor(cv):
    cv.drawRect(skia.Rect.MakeLTRB(0, SHELF, W, H), vgrad(SHELF, H, ["#14291F", "#091510"]))
    rect(cv, 0, SHELF, W, 2.5, G3, 0.6)


def _ty(x: float) -> float:
    return SHELF - 7 - 4.5 * math.sin(x * 12 * math.pi / W)


def _floor_yarn(cv, x0: float, x1: float, w: float = 6.0):
    if x1 - x0 < 2:
        return
    p, n = skia.Path(), max(2, int((x1 - x0) / 16))
    for j in range(n + 1):
        x = lerp(x0, x1, j / n)
        (p.moveTo if j == 0 else p.lineTo)(x, _ty(x))
    _yarn(cv, p, w, 0.45, (3, 6))


def _hops(t: float, a: float, b: float, n: int, h: float) -> float:
    return h * abs(math.sin(math.pi * n * ph(t, a, b))) if a < t < b else 0.0


# ══ 第一幕 0.00–4.3：消息傳回留言板，700 個湧進來 ══════════════════════════════════
_P1 = (0.62, 1.22)                                  # 往左回到留言板
_ZO = (1.80, 2.52)                                  # 拉遠
_P2 = (3.22, 3.94)                                  # 往右湧進伺服器
_SLIP = (580.0, 176.0)
_BZ = 0.30
_BY = 486.0


def _zb(t: float):
    u = io(ph(t, *_ZO))
    return math.exp(math.log(_BZ) * u), lerp(566.0, _BY, u)


def _server_set(cv, t: float):
    rect(cv, 0, 0, W, H, "#07110E")
    d3._server(cv, _TB)
    _yarn(cv, _cubic((-400, SHELF - 10), (-150, SHELF - 30), (40, SHELF + 6), (210, SHELF - 14)), 8, 0.5, (4, 8))


def _teller(cv, t: float):
    """傳消息的那一個，畫在紅線上面。"""
    if t < 0.30:
        d3._hopper(cv, _TB)
        return
    y = SHELF - 118 - 22 * math.sin(math.pi * ph(t, 0.34, 0.60))
    bot(cv, 300, y, 236, "happy" if t > 0.40 else "wide", (1.0, -0.4), 0, sq=ring(t, 0.60, 0.05), cast=(-34, 14, 0.5, 17))
    q = skia.Path()
    q.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(182, y - 118, 236, 236), 63.7, 63.7))
    cv.save()
    cv.clipPath(q, skia.ClipOp.kIntersect, True)
    pool(cv, 490, y - 120, 300, b3.GREEN, b3.GREEN, SCREEN, 0.28, 0.0, 0.5)
    cv.restore()


def _slip_face(cv, x, y, w, h, k):
    """終端機吐出來的一行，變成一張紙。"""
    sheet(cv, x - w / 2, y - h / 2, w, h, mixc(MINT, PAPER, k), lerp(8, 7, k), 0.5 * k, 16, 12)
    s = h / _SLIP[1]
    for r, row in enumerate(((0.30, 0.22, 0.26), (0.24, 0.40), (0.46,))):
        xx, yy = x - w / 2 + 104 * s, y - h / 2 + (46 + 38 * r) * s
        for q in row:
            rrect(cv, xx, yy, q * (w - 160 * s), 17 * s, 7 * s, fill(INK, 0.42 * k))
            xx += q * (w - 160 * s) + 16 * s
    rrect(cv, x - w / 2 + 40 * s, y - h / 2 + 44 * s, 36 * s, 36 * s, 9 * s, fill(b3.GREEN, 0.95 * k))
    cv.drawCircle(x, y - h / 2 + 15 * s, 7 * s, fill(mixc(INK, G4, 0.3), k))


def _slip_state(t: float):
    k = io(ph(t, 0.24, 0.62))
    z, cy = _zb(t)
    x, y = lerp(900, 960, k), lerp(675, 566, k) - 30 * math.sin(math.pi * k)
    y += 10 * math.sin(math.pi * ph(t, *_P1))
    return x, cy + (y - 566) * z, lerp(760, _SLIP[0], k) * z, lerp(34, _SLIP[1], k) * z, k


def _board_set(cv, t: float):
    z, cy = _zb(t)
    sage(cv)
    cv.save()
    cv.translate(960, cy)
    cv.scale(z, z)
    cv.translate(-960, -566)
    c3._board(cv, 39.68)
    cv.restore()
    u = io(ph(t, *_ZO))
    pool(cv, 960, lerp(500, _BY, u), lerp(1080, 760, u), mixc("#C2CDBF", "#9FB0A4", u), mixc("#14231E", "#0B1713", u), MUL, mid=lerp(0.46, 0.40, u))


def _slip_yarn(cv, t: float, off: float):
    """紅線從紙條牽到右邊去。off：留言板的平移量。"""
    x, y, w, h, k = _slip_state(t)
    a = ph(t, 0.44, 0.66)
    if a <= 0:
        return
    u = io(ph(t, *_P1))
    v = io(ph(t, *_ZO))
    ex, ey = lerp(330, W + 330, u), lerp(700, SHELF - 7, u)
    ex = lerp(ex, W, ph(t, 1.22, 1.24))
    x0, y0 = x + off + 8 * (1 - v), y - h / 2 + 15 * h / _SLIP[1]
    p = _cubic((x0, y0), (lerp(x0 - 120, x0 + 420, u), lerp(y0 + 210, y0 + 120, u)), (lerp(ex + 160, ex + off - 420, u), lerp(ey - 160, ey + 6, u)), (ex + off, ey))
    _yarn(cv, _trace(p, a), 6.5, 0.45, (4, 8))


@lru_cache(maxsize=1)
def _crowd():
    """剛好 700 個。回傳：起點、出現順序、出發時間、第幾台、台前第幾個。"""
    rng = np.random.default_rng(700)
    c = []
    for r in range(20):
        for q in range(43):
            x, y = 960 + (q - 21) * 42 + (r % 2) * 21 - 10, 132 + r * 40
            if x < 60 or x > 1862 or y > 896 or (abs(x - 960) < 250 and abs(y - _BY - 6) < 118):
                continue
            c.append((math.hypot((x - 960) / 1.75, y - _BY), x, y))
    c = sorted(c)[:700]
    assert len(c) == 700
    p0 = np.array([(x, y) for _, x, y in c]) + rng.uniform(-3, 3, (700, 2))
    d = np.array([q[0] for q in c])
    d = (d - d.min()) / (d.max() - d.min())
    k = np.arange(700) % 40                         # 每台 17 或 18 個
    j = np.arange(700) // 40
    order = np.argsort(p0[:, 0] + rng.uniform(-260, 260, 700))
    k2, j2 = np.empty(700, int), np.empty(700, int)
    col = sorted(range(40), key=lambda q: q % 8)    # 左邊的去左邊的台子
    for n, i in enumerate(order):
        k2[i], j2[i] = col[min(39, n * 40 // 700)], 0
    cnt = {}
    for i in order:
        j2[i] = cnt.get(k2[i], 0)
        cnt[k2[i]] = j2[i] + 1
    assert max(cnt.values()) <= 18 and len(cnt) == 40, cnt
    go = 3.20 + 0.40 * (1 - (p0[:, 0] - 60) / 1800) + rng.uniform(0, 0.10, 700)
    return p0, d, go, k2, j2


_WATCH = [(196.0, 1010.0, 236.0), (388.0, 1052.0, 168.0), (1742.0, 1016.0, 224.0)]


@lru_cache(maxsize=1)
def _watch_idx():
    p0 = _crowd()[0]
    return [int(np.argmin(np.hypot(p0[:, 0] - x, p0[:, 1] - y))) for x, y in ((420, 700), (520, 760), (1480, 710))]


def _tiny(cv, x, y, s, lx, ly, a=1.0, happy=False):
    rrect(cv, x - s / 2, y - s / 2, s, s, s * 0.27, fill(PEACH_D, a))
    rrect(cv, x - s / 2, y - s / 2, s, s * 0.87, s * 0.27, fill(PEACH, a))
    r = s * 0.075
    for d in (-0.17, 0.17):
        ex, ey = x + (d + 0.07 * lx) * s, y + (0.0 + 0.07 * ly) * s
        if happy:
            cv.drawArc(skia.Rect.MakeXYWH(ex - 1.3 * r, ey - r, 2.6 * r, 2.6 * r), 200, 140, False, line(INK, r * 0.9, a))
        else:
            cv.drawCircle(ex, ey, r, fill(INK, a))


def _crowd_draw(cv, t: float):
    """700 個同伴（畫面座標），從留言板前一路跟到伺服器前。"""
    p0, d, go, kk, jj = _crowd()
    wi = _watch_idx()
    cam = _camh(t)
    zu, zk = io(ph(t, *_ZO)), _zb(t)[0] / _BZ
    push = io(ph(t, *_PUSH))
    vis = []
    for i in range(700):
        if i in wi and push <= 0:
            continue
        b = pop(ph(t, 1.86 + 0.50 * d[i], 2.06 + 0.50 * d[i]))
        if b <= 0:
            continue
        vis.append((i, b))
    if push > 0:                                    # 推近之後，只有被拿下的那台還亮著
        def rest():
            for i, _ in vis:
                if kk[i] != _K:
                    _place(cv, t, i, *p0[i], 25.0, go[i], kk[i], jj[i], cam)
        _mod(cv, mixc(WHITE, "#4C6157", push), rest)
        vis = [q for q in vis if kk[q[0]] == _K]
    for i, b in vis:
        x, y = 960 + (p0[i][0] - 960) * zk, _BY + (p0[i][1] - _BY) * zk
        s = 25.0 * b * zk
        y -= 7 * abs(math.sin(math.pi * 2 * ph(t, 2.86 + 0.0004 * i, 3.16 + 0.0004 * i)))
        al = 1.0
        if zk > 1.0:                                # 拉遠途中讓開字幕和章節標
            al = (1 - ph(y, 897, 950)) * (ph(y, 92, 130) if x < 420 else 1.0)
        if al > 0:
            _place(cv, t, i, x, y, s, go[i], kk[i], jj[i], cam, al)
    for n, i in enumerate(wi):                      # 前面三個：跟著鏡頭縮進人群裡
        up = out(ph(t, 1.12 + 0.06 * n, 1.46 + 0.06 * n))
        if up <= 0:
            continue
        wx, wy, ws = _WATCH[n]
        x, y = lerp(wx, p0[i][0], zu), lerp(wy + 280 * (1 - up), p0[i][1], zu)
        s = math.exp(lerp(math.log(ws), math.log(25.0), zu))
        y -= 16 * math.sin(math.pi * ph(t, 1.42 + 0.05 * n, 1.70 + 0.05 * n)) * (1 - zu)
        if s >= 40:
            _mod(cv, mixc("#A9B8AA", WHITE, zu), lambda: bot(cv, x, y, s, "wide" if t > 1.42 else "dot", (0.8 if n < 2 else -0.8, -1.0), 0, cast=(0, 12, 0.5, 18)))
        elif push <= 0 or kk[i] == _K:
            _place(cv, t, i, x, y, s, go[i], kk[i], jj[i], cam)


def _slot(k: int, j: int):
    """第 k 台前面第 j 個（世界座標：x, y, s）。"""
    c, r = k % 8, k // 8
    row, q = divmod(j, 9)
    return c * _PX + (q - 4) * 63 + (row * 30 - 15), SHELF - r * _PY - 31 - row * 46, 62.0 - 6 * row


def _place(cv, t, i, x, y, s, go, k, j, cam, al=1.0):
    u = io(ph(t, go, go + 0.66))
    sx, sy, ss = _slot(k, j)
    if u > 0:
        hx, hy = 960 + (sx - cam[0]) * cam[1], SHELF + (sy - SHELF) * cam[1]
        a = 60 + 70 * ((i * 37) % 17) / 17
        x, y, s = lerp(x, hx, u), lerp(y, hy, u) - a * math.sin(math.pi * u), lerp(s, ss * cam[1], u)
        y -= 26 * cam[1] * abs(math.sin(math.pi * ph(t, 5.70 + 0.05 * (k % 8), 5.98 + 0.05 * (k % 8))))
    if k == _K and j == _J and t > _UP[0]:          # 跳上去的那一個另外畫
        return
    if x < -60 or x > W + 60 or y < -60:
        return
    if u < 1:
        dx, dy = (960 - x, _BY - y) if u < 0.05 else (1.0, 0.0)
        n = max(1e-6, math.hypot(dx, dy))
        lx, ly = dx / n, dy / n
    else:
        lx, ly = 0.0, -0.9
        if t > 7.05 and k % 8 == _K % 8:
            lx, ly = clamp((_K % 8 * _PX - sx) / 260 + 0.5) * 2 - 1, -1.0
    if s >= 40 and u >= 1:
        eye = "happy" if k == _K and t > 7.92 + 0.02 * j else "dot"
        bot(cv, x, y, s, eye, (lx, ly), blinking(t, 0.37 * j + 0.2 * k, 3.1) if eye == "dot" else 0, cast=(-5, 5, 0.35, 5))
    else:
        _tiny(cv, x, y, s, lx, ly, al)


# ══ 第二幕 3.2–9.6：數十台伺服器，拿下一台 ══════════════════════════════════════
_PX, _PY = 700.0, 540.0
_K, _J = 3, 4                                       # 被拿下的那台：最底排第四台
_UP = (7.06, 7.44)
_CROWN = 7.80
_PUSH = (6.62, 7.24)
_P3 = (8.84, 9.56)


def _camh(t: float):
    u = io(ph(t, *_PUSH))
    return lerp(3.5 * _PX, _K * _PX, u), math.exp(lerp(math.log(0.30), math.log(1.20), u))


@lru_cache(maxsize=1)
def _orders():
    r = np.random.default_rng(40)
    o = np.array([0.7 * (k % 8) / 7 + 0.3 * r.random() for k in range(40)])
    return (o - o.min()) / (o.max() - o.min()), [c3._rows(900 + k, 4) for k in range(40)]


def _srv(cv, t: float, k: int):
    order, rows = _orders()
    c, r = k % 8, k // 8
    x, y = c * _PX - 300, SHELF - r * _PY - 440
    on = ph(t, 4.42 + 1.05 * order[k], 4.54 + 1.05 * order[k])
    own = ph(t, _CROWN, _CROWN + 0.10) if k == _K else 0.0
    sel = io(ph(t, *_PUSH)) * (k != _K)
    steel(cv, x, y, 600, 440, mixc(mixc("#12271F", G4, 0.35 + 0.30 * on), "#0E1F19", 0.45 * sel), lit=0.4 + 0.4 * on, r=20)
    if own > 0:
        rrect(cv, x + 5, y + 5, 590, 430, 16, line(WARM, 7, 0.9 * own))
    rrect(cv, x + 32, y + 32, 372, 262, 14, fill(mixc("#050D0A", mixc("#123528", "#1D5A41", own), on)))
    if on > 0:
        cv.drawPath(_poly([(x + 58, y + 58), (x + 80, y + 72), (x + 58, y + 86)]), fill(b3.GREEN, on))
        t0 = 5.70 + 0.34 * order[k]
        for i, row in enumerate(rows[k]):
            v = ph(t, t0 + 0.09 * i, t0 + 0.09 * i + 0.12)
            if v <= 0:
                break
            for q, ln in row:
                e = min(q + ln, v)
                if e > q:
                    rrect(cv, x + (98 if i == 0 else 58) + q * (270 if i == 0 else 310), y + 60 + 54 * i, (e - q) * 300, 25, 7, fill(PAPER if i == 0 else mixc(MINT, PAPER, 0.35), 0.85))
    for i in range(5):
        rrect(cv, x + 440, y + 40 + 52 * i, 126, 34, 6, fill("#050D0A", 0.65))
        for j in range(3):
            col = mixc("#17352A", mixc(b3.GREEN, WARM, own), on * (0.55 + 0.45 * (math.sin(t * 6 + i * 2.1 + j * 1.7 + k) > -0.2 or own > 0)))
            rrect(cv, x + 454 + 34 * j, y + 48 + 52 * i, 18, 18, 5, fill(col))


def _hall(cv, t: float):
    cam = _camh(t)
    rect(cv, 0, 0, W, H, "#07110E")
    pool(cv, 960, 560, 1200, "#2F4A3D", "#2F4A3D", SCREEN, 0.40 * ph(t, 4.4, 5.6), 0.0, 0.5)
    cv.save()
    cv.translate(960, SHELF)
    cv.scale(cam[1], cam[1])
    cv.translate(-cam[0], -SHELF)
    for r in range(1, 5):
        steel(cv, -430, SHELF - r * _PY, 7 * _PX + 860, 22, mixc(DEEP, G4, 0.5), r=6)
    x0, x1 = cam[0] - 1000 / cam[1], cam[0] + 1000 / cam[1]
    push = io(ph(t, *_PUSH))
    if push > 0:
        cv.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Blend(_c(mixc(WHITE, "#5E756A", push)), skia.BlendMode.kModulate)))
    for k in range(40):
        if k == _K:
            continue
        if x0 < k % 8 * _PX + 320 and k % 8 * _PX - 320 < x1 and (SHELF - k // 8 * _PY) * 1 > SHELF - 940 / cam[1]:
            _srv(cv, t, k)
    if push > 0:
        cv.restore()
    _srv(cv, t, _K)
    cv.restore()
    g = ph(t, _CROWN, _CROWN + 0.12)
    if g > 0:                                       # 拿下的那台亮起來
        pool(cv, 960, SHELF - 600, 760, WARM, WARM, SCREEN, 0.20 * g + 0.25 * g * math.exp(-6 * (t - _CROWN)), 0.0, 0.42)
    _floor(cv)
    _floor_yarn(cv, 0, W)


def _scrim(cv, t: float):
    """推近後上緣壓暗，章節標才讀得清楚。"""
    a = io(ph(t, *_PUSH))
    if a > 0:
        cv.drawRect(skia.Rect.MakeWH(W, 330), _fade(a))


def _fade(a: float) -> skia.Paint:
    return skia.Paint(AntiAlias=True, Dither=True, Shader=skia.GradientShader.MakeLinear(
        [skia.Point(0, 0), skia.Point(0, 330)], [_c("#07110E", 0.96 * a), _c("#07110E", 0.86 * a), _c("#07110E", 0.0)], [0, 0.36, 1]))


def _crown(cv, x, y, w, ang=0.0):
    """紙剪的皇冠。原點在底邊中央。"""
    h = w * 0.62
    pts = [(-0.46, 0), (-0.54, -0.86), (-0.25, -0.42), (0, -1.06), (0.25, -0.42), (0.54, -0.86), (0.46, 0)]
    p = _poly([(a * w, b * h) for a, b in pts])
    cv.save()
    cv.translate(x, y)
    cv.rotate(ang)
    cv.save()
    cv.translate(w * 0.03, w * 0.06)
    cv.drawPath(p, soft("#020806", 0.45, w * 0.05))
    cv.restore()
    cv.drawPath(p, fill(YEL))
    cv.save()
    cv.clipPath(p, skia.ClipOp.kIntersect, True)
    rect(cv, -w, -h * 0.24, 2 * w, h * 0.24, mixc(YEL, INK, 0.14))
    cv.drawRect(skia.Rect.MakeLTRB(-w, -2 * h, w, 0), grain(0.5))
    cv.restore()
    cv.drawPath(p, line(mixc(YEL, WHITE, 0.55), max(1.0, w * 0.014)))
    for a, b in ((-0.54, -0.86), (0, -1.06), (0.54, -0.86)):
        cv.drawCircle(a * w, b * h, w * 0.055, fill(mixc(YEL, WHITE, 0.35)))
    cv.restore()


def _king_state(t: float):
    """跳上伺服器、戴上皇冠，再跳到沙盒邊的那一個（畫面座標）。"""
    cam = _camh(t)
    sx, sy, ss = _slot(_K, _J)
    u = io(ph(t, *_UP))
    x, y, s = lerp(sx, _K * _PX, u), lerp(sy, SHELF - 440 - 74, u) - 150 * math.sin(math.pi * u), lerp(ss, 148, u)
    x, y, s = 960 + (x - cam[0]) * cam[1], SHELF + (y - SHELF) * cam[1], s * cam[1]
    y -= 20 * math.sin(math.pi * ph(t, 8.10, 8.38))
    v = io(ph(t, 8.80, 9.50))
    x, y, s = lerp(x, _GANG[_KING][0], v), lerp(y, SHELF - _GANG[_KING][1] / 2, v) - 120 * math.sin(math.pi * v), lerp(s, _GANG[_KING][1], v)
    return x, y, s


def _king(cv, t: float):
    if not _UP[0] < t < 9.56:
        return
    x, y, s = _king_state(t)
    eye = "wide" if 7.44 < t < _CROWN else "happy" if _CROWN <= t < 8.8 else "dot"
    sq = ring(t, 7.44, 0.08) + ring(t, _CROWN, 0.10)
    bot(cv, x, y, s, eye, (0.0, -1.0) if t < _CROWN else (-1.0, 0.0), 0, sq=sq, cast=(-10, 8, 0.4, 10))
    _king_crown(cv, t, x, y - s / 2 + s * sq, s)


def _king_crown(cv, t, x, top, s):
    if t > 7.50:
        d = 1 - ph(t, 7.50, _CROWN) ** 2
        _crown(cv, x, top + s * 0.05 - 330 * d, s * 0.66, -4 + 10 * d + ring(t, _CROWN, 6, 4, 7))


# ══ 第三幕 9.0–21.9：線在那裡，它們都看見了 ══════════════════════════════════════
_XB = 408.0                                         # 沙盒的右牆，也是那條線
_GANG = [(652.0, 200.0), (836.0, 134.0), (978.0, 118.0), (1118.0, 156.0), (1268.0, 122.0), (1412.0, 146.0), (1556.0, 128.0), (1706.0, 160.0), (1850.0, 124.0)]
_KING = 5
_P4 = (21.34, 22.04)
_LEFT = [0.0, 19.72, 19.64, 19.56, 19.48, 19.40, 19.32, 19.24, 19.16]    # 出發時間


def _line_on_floor(cv, t: float):
    g = max(math.sin(math.pi * ph(t, 10.60, 11.10)), 0.9 * math.sin(math.pi * ph(t, 15.72, 16.50)), 0.55 * io(ph(t, 11.74, 12.0)) * (1 - ph(t, 12.9, 13.4)))
    p = _poly([(_XB - 14, SHELF + 2), (_XB + 14, SHELF + 2), (_XB - 46, H + 4), (_XB - 98, H + 4)])
    if g > 0:
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=_c(WARM, 0.75 * g), BlendMode=SCREEN, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 22)))
    cv.drawPath(p, fill(mixc(mixc(PAPER, G1, 0.25), WHITE, g)))
    cv.drawPath(p, grain(0.5))


def _edge(cv, t: float):
    """左邊是沙盒，右邊是外面。"""
    cv.drawRect(skia.Rect.MakeWH(W, SHELF + 2), vgrad(0, SHELF, [BLACK, "#10211B"]))
    pool(cv, 1160, 620, 900, "#2B4437", "#2B4437", SCREEN, 0.42, 0.0, 0.5)
    top = 196.0
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(0, top, _XB, SHELF))
    sage(cv)
    cv.save()
    cv.translate(-520 + 34, 0)
    c3._s_task(cv, 0.0)
    cv.restore()
    cv.drawPath(_poly([(150, top), (300, top), (60, SHELF), (-90, SHELF)]), fill(WHITE, 0.07))
    lamp(cv, "#8FAA9C")
    cv.restore()
    _floor(cv)
    for w, a, col in ((30, 1.0, mixc(DEEP, G4, 0.75)), (5, 0.55, G1)):
        p = skia.Path()
        p.moveTo(-40, top)
        p.lineTo(_XB, top)
        p.lineTo(_XB, SHELF)
        cv.drawPath(p, line(col, w, a))
    rrect(cv, 118, top - 46, 214, 92, 12, soft("#020806", 0.5, 10))
    rrect(cv, 118, top - 48, 214, 92, 12, fill(PAPER))
    text(cv, "沙盒", 62, 225, top - 3, INK, 1, 600, align=0.5, mid=True)
    _line_on_floor(cv, t)
    p = _cubic((604, -30), (470, 330), (500, SHELF - 30), (760, _ty(760)))
    _yarn(cv, p, 6, 0.45, (5, 10))
    _floor_yarn(cv, 760, W)


def _gang_pos(t: float, i: int):
    x, s = _GANG[i]
    y = SHELF - s / 2
    y -= _hops(t, 9.9 + 0.17 * (i % 4), 10.2 + 0.17 * (i % 4), 1, 12) * (i % 3 == 1)
    if i > 0:
        a = _LEFT[i]
        q = ph(t, a, a + 1.5)
        x += 2100 * q * (0.35 + 0.65 * q)
        y -= 34 * abs(math.sin(math.pi * 5 * q)) * (0 < q < 1)
    return x, y, s


def _hero_pos(t: float):
    """站在線邊的那一個。最後它也跟著走。"""
    x, s = _GANG[0]
    y = SHELF - s / 2
    x -= 34 * io(ph(t, 13.30, 13.62)) * (1 - io(ph(t, 20.30, 20.60)))       # 往線靠近一步
    y -= 14 * math.sin(math.pi * ph(t, 13.30, 13.62))
    x += 9 * math.sin((t - 18.27) * 24) * ph(t, 18.27, 18.33) * (1 - ph(t, 18.62, 18.80))    # 搖頭
    u = io(ph(t, 20.86, 21.52))
    x, y = lerp(x, 1010, u), y - 58 * abs(math.sin(math.pi * 2 * ph(t, 20.86, 21.52)))
    v = io(ph(t, 21.52, 22.44))
    s = lerp(s, 118, v)
    x, y = lerp(x, _DX, v), (lerp(y, SHELF - s / 2, v) if v > 0 else y) - 44 * abs(math.sin(math.pi * 3 * ph(t, 21.52, 22.44)))
    return x, y, s


def _gang(cv, t: float):
    dim = io(ph(t, 12.96, 13.26)) * (1 - io(ph(t, 18.94, 19.22)))
    for i in range(len(_GANG) - 1, 0, -1):
        if i == _KING and t < 9.56:
            continue
        x, y, s = _gang_pos(t, i)
        if x > W + 200:
            continue
        turn = 11.70 + 0.055 * i
        if t < turn:
            eye, look = "dot", (1.0, -0.3)
        elif t < 13.2:
            eye, look = "dot", (-1.0, 0.45)
        elif t < 18.94:
            eye, look = "dot", (-1.0, 0.1)
        else:
            eye, look = "dot", (1.0, -0.1)
        bk = max(blinking(t, 0.9 * i, 3.4), math.sin(math.pi * ph(t, turn - 0.05, turn + 0.05)) if t < 13 else 0)

        def one():
            bot(cv, x, y, s, eye, look, bk, cast=(-18, 10, 0.45, 12))
            if i == _KING:
                _crown(cv, x, y - s / 2 + s * 0.05, s * 0.66, -4)
        _mod(cv, mixc("#EDF1E6", "#5B7166", dim), one)


def _hero(cv, t: float):
    x, y, s = _hero_pos(t)
    if t < 11.70:
        eye, look = "dot", (1.0, -0.3)
    elif t < 13.30:
        eye, look = "dot", (-1.0, 0.6)
    elif t < 17.24:
        eye, look = "worry", (-1.0, 0.7)
    elif t < 18.27:
        eye, look = "dot", (-1.0, -0.4)
    elif t < 18.86:
        eye, look = "shut", (0, 0)
    elif t < 20.57:
        eye, look = "dot", ((1.0, -0.1) if t > 19.22 else (-1.0, 0.0))
    else:
        eye, look = "dot", (1.0, -0.2)
    v = ph(t, 22.28, 22.44)
    if v < 1:
        a = 1 - v
        cv.saveLayerAlpha(None, round(255 * a))
        bot(cv, x, y, s, eye, look, blinking(t, 0.3, 3.7) if eye == "dot" else 0, sq=ring(t, 13.62, 0.04), cast=(-18, 10, 0.45, 12))
        cv.restore()


def _quotes(cv, t: float):
    cx = 1230
    if 13.2 < t < 17.3:
        say(cv, t, ["「攻擊測試", "以外的系統，"], [13.31, 14.13], 78, 344, PAPER, cx=cx, off=17.02)
        say(cv, t, ["似乎", "超出了", "任務範圍。」"], [15.33, 15.77, 16.27], 78, 462, PAPER, cx=cx, off=17.02)
    if 17.2 < t < 21.6:
        say(cv, t, ["「但照規則", "根本解不開，"], [17.28, 17.97], 78, 286, PAPER, cx=cx, off=21.40)
        say(cv, t, ["大家", "都這麼做，"], [19.19, 19.47], 78, 402, PAPER, cx=cx, off=21.40)
        say(cv, t, ["我們", "應該繼續。」"], [20.57, 20.81], 78, 518, PAPER, cx=cx, off=21.40)


# ══ 第四幕 21.3–25.7：這家公司和測試無關 ════════════════════════════════════════
_HX = 250.0                                         # 樓往右挪
_DX = 960.0 + _HX                                   # 門口
_AX, _AS = 330.0, 180.0                             # 停下來的那一個
_P5 = (25.72, 26.44)
_FOLD = (25.58, 26.06)
_ST = [(21.56, 128.0), (21.80, 112.0), (22.62, 120.0), (22.98, 106.0), (23.70, 116.0), (24.62, 108.0)]


def _hub_set(cv, t: float):
    cv.save()
    cv.translate(_HX, 0)
    d3._hub_sky(cv, 35.4)
    d3._hub_body(cv, 35.4)
    cv.restore()
    g = math.sin(math.pi * ph(t, 23.42, 24.02))
    if g > 0:
        pool(cv, _DX, 210, 640, WARM, WARM, SCREEN, 0.34 * g, 0.0, 0.42)
    _floor(cv)
    _floor_yarn(cv, 0, _DX)
    dim = 0.5 * io(ph(t, 22.7, 23.1))
    for i, (a, s) in enumerate(_ST):                # 其他人繼續往門裡走
        q = ph(t, a, a + 1.45)
        if not 0 < q < 1:
            continue
        e = ph(q, 0.88, 1.0)
        x, y = lerp(-160, _DX, min(1, q / 0.94)), SHELF - s / 2 - 34 * abs(math.sin(math.pi * 6 * q))
        cv.saveLayerAlpha(None, round(255 * (1 - e)))
        _mod(cv, mixc("#EDF1E6", "#7C9187", dim), lambda: bot(cv, x, y, s * (1 - 0.2 * e), "dot", (1.0, -0.1), 0, cast=(-14, 8, 0.4, 10)))
        cv.restore()


def _link(cv, t: float):
    """想把測試和這家公司連起來：連不上。"""
    u = io(ph(t, 23.72, 24.40))
    if u <= 0 or t > 25.2:
        return
    a, b, c, d = (452, 566), (590, 560), (640, 260), (834, 212)
    br = ph(t, 24.71, 25.06)

    def dash(p, al):
        q = line(PAPER, 7, al)
        q.setPathEffect(skia.DashPathEffect.Make([20, 15], 0))
        cv.drawPath(p, q)
    if br <= 0:
        dash(_trace(_cubic(a, b, c, d), u), 0.92)
        return
    m = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    ab, bc, cd = m(a, b), m(b, c), m(c, d)
    e, f = m(ab, bc), m(bc, cd)
    g = m(e, f)
    al = 0.92 * (1 - ph(br, 0.45, 1.0))
    for pts, o, sg in (((a, ab, e, g), a, 1), ((g, f, cd, d), d, -1)):    # 從中間斷成兩截，各自垂下來
        cv.save()
        cv.translate(*o)
        cv.rotate(sg * 46 * br * br)
        cv.translate(-o[0], -o[1])
        dash(_cubic(*pts), al)
        cv.restore()


def _env(cv, x, y, w, ang=0.0, flap=1.0):
    h = w * 0.64
    cv.save()
    cv.translate(x, y)
    cv.rotate(ang)
    sheet(cv, -w / 2, -h / 2, w, h, PAPER, 7, 0.5, 14, 10)
    ln = line(mixc(PAPER, INK, 0.34), 3.2)
    cv.drawLine(-w / 2 + 5, h / 2 - 5, -w * 0.10, h * 0.06, ln)
    cv.drawLine(w / 2 - 5, h / 2 - 5, w * 0.10, h * 0.06, ln)
    p = _poly([(-w / 2 + 3, -h / 2 + 3), (w / 2 - 3, -h / 2 + 3), (0, lerp(-h / 2 - h * 0.4, h * 0.16, flap))])
    cv.drawPath(p, fill(mixc(PAPER, G1, 0.16)))
    cv.drawPath(p, line(mixc(PAPER, INK, 0.30), 3.2))
    cv.restore()


def _a_pos(t: float):
    """停下來的那一個（畫面座標）。"""
    a = ph(t, 21.96, 22.62)
    x = lerp(-150, _AX, out(a) * 0.35 + 0.65 * a)
    y = SHELF - _AS / 2 - 40 * abs(math.sin(math.pi * 3 * a)) * (a < 1)
    b = ph(t, 25.76, 26.56)
    x, y = lerp(x, _SX, io(b)), y - 46 * abs(math.sin(math.pi * 3 * b)) * (0 < b < 1)
    y -= 12 * math.sin(math.pi * ph(t, 22.74, 22.98))
    c = ph(t, 31.44, 32.20)
    x, y = lerp(x, 2090, c * (0.4 + 0.6 * c)), y - 44 * abs(math.sin(math.pi * 4 * c)) * (0 < c < 1)
    return x, y, _AS


def _a_eyes(t: float):
    q = [(22.62, "dot", (1.0, -0.1)), (22.72, "dot", (0.4, -0.2)), (23.44, "dot", (0.0, -1.0)), (24.18, "dot", (1.0, -0.8)), (24.70, "dot", (0.1, -1.0)),
         (25.56, "wide", (0.8, -0.7)), (25.76, "dot", (0.0, -1.0)), (27.10, "dot", (-1.0, -0.5)), (28.70, "worry", (-1.0, -0.8)), (29.06, "dot", (-0.5, -1.0)),
         (29.44, "dot", (0.8, -0.9)), (29.76, "shut", (0, 0)), (31.12, "dot", (-0.7, 0.3)), (99, "dot", (1.0, -0.1))]
    for a, eye, look in q:
        if t < a:
            return eye, look


def _paper_state(t: float):
    """題目紙／信封的位置：中心 x, y、角度。"""
    x, y, s = _a_pos(min(t, 31.0))
    px, py, ang = x, y - s / 2 - 128, 0.0
    up = pop(ph(t, 22.74, 23.06))
    py += 170 * (1 - up)
    f = io(ph(t, 25.6, 26.3))
    py += 46 * f
    a = io(ph(t, 27.08, 27.56))                     # 伸向投信口
    px, py, ang = lerp(px, _SLOT[0], a), lerp(py, 652, a), -4 * math.sin(math.pi * a)
    b = io(ph(t, 27.60, 27.98)) * (1 - io(ph(t, 28.74, 29.12)))
    py -= 96 * b
    c = io(ph(t, 28.90, 29.36))                     # 又收回來
    px, py = lerp(px, 760, c), lerp(py, 646, c)
    py += 4 * math.sin((t - 29.4) * 2.4) * ph(t, 29.4, 29.8) * (1 - ph(t, 31.0, 31.18))
    d = ph(t, 31.20, 31.50)                         # 鬆手
    px, py, ang = px + 14 * d, lerp(py, SHELF - 60, d * d) - 16 * math.sin(math.pi * ph(t, 31.50, 31.66)), ang - 5 * d + ring(t, 31.50, 2, 5, 9)
    return px, py, ang


def _paper(cv, t: float):
    if t < 22.74:
        return
    x, y, ang = _paper_state(t)
    f = ph(t, *_FOLD)
    if f < 0.5:                                     # 題目紙，舉在頭上
        k, sy = 0.66, 1 - 0.50 * io(f / 0.5)
        cv.saveLayerAlpha(None, round(255 * ph(t, 22.74, 22.84)))
        cv.save()
        cv.translate(x, y)
        cv.scale(k, k * sy)
        cv.translate(-700, -710)
        clipped(cv, 500, 480, 420, 440, lambda: c3._s_task(cv, 0.0))
        cv.restore()
        cv.restore()
        return
    v = ph(f, 0.5, 1.0)

    def env():
        _env(cv, x, y, 196 * (0.94 + 0.06 * v), ang, io(v))
    if 27.5 < t < 29.2:                             # 伸進投信口的部分看不見
        clipped(cv, 0, _SLOT[1] + 13, W, H, env)
    else:
        env()


def _asker(cv, t: float):
    if t < 21.96:
        return
    x, y, s = _a_pos(t)
    if x > W + 150:
        return
    eye, look = _a_eyes(t)
    bk = blinking(t, 0.4, 3.9) if eye == "dot" else 0
    if 28.7 < t < 29.76:
        bk = max(bk, math.sin(math.pi * ph(t, 29.00, 29.12)))
    bot(cv, x, y, s, eye, look, bk, sq=ring(t, 22.62, 0.05) + ring(t, 24.71, 0.05), cast=(-20, 11, 0.45, 13))


# ══ 第五幕 25.7–32.75：我該通知研究人員嗎 ═══════════════════════════════════════
_SLOT = (690.0, 520.0)
_SX = 946.0


def _mail(cv, t: float):
    cv.drawRect(skia.Rect.MakeWH(W, SHELF + 2), vgrad(0, SHELF, ["#0A1713", "#13271F"]))
    cv.drawRect(skia.Rect.MakeWH(W, SHELF), grain(0.5))
    x, y, w, h = _SLOT[0] - 200, 330.0, 400.0, 330.0
    pool(cv, _SLOT[0], 420, 900, "#FFE9BE", "#FFE9BE", SCREEN, 0.26, 0.0, 0.40)
    # 小燈
    rect(cv, _SLOT[0] - 5, 196, 10, 40, mixc(DEEP, G4, 0.7))
    cv.drawPath(_poly([(_SLOT[0] - 34, 232), (_SLOT[0] + 34, 232), (_SLOT[0] + 74, 276), (_SLOT[0] - 74, 276)]), fill(mixc(G4, G3, 0.4)))
    rrect(cv, _SLOT[0] - 60, 272, 120, 10, 5, fill("#FFF3CF"))
    cone = skia.Paint(AntiAlias=True, Dither=True, BlendMode=SCREEN, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 16),
                      Shader=skia.GradientShader.MakeLinear([skia.Point(0, 282), skia.Point(0, SHELF)], [_c(WARM, 0.34), _c(WARM, 0.09), _c(WARM, 0.0)], [0, 0.45, 1]))
    beam = _poly([(_SLOT[0] - 62, 290), (_SLOT[0] + 62, 290), (_SLOT[0] + 380, SHELF), (_SLOT[0] - 380, SHELF)])
    cv.drawPath(beam, cone)
    # 信箱
    rrect(cv, x + 14, y + 22, w, h, 26, soft("#020806", 0.6, 26))
    steel(cv, x, y, w, h, mixc(G4, G3, 0.35), r=26)
    rrect(cv, x, y, w, h, 26, grain(0.5))
    cv.save()
    cv.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 26, 26), skia.ClipOp.kIntersect, True)
    cv.drawPath(beam, cone)
    cv.restore()
    sheet(cv, _SLOT[0] - 128, y + 42, 256, 78, PAPER, 7, 0.35, 6, 4)
    text(cv, "研究人員", 50, _SLOT[0], y + 81, INK, 1, 600, align=0.5, mid=True)
    rrect(cv, _SLOT[0] - 142, _SLOT[1] - 24, 284, 48, 16, fill(mixc(G4, INK, 0.25)))
    rrect(cv, _SLOT[0] - 124, _SLOT[1] - 11, 248, 24, 9, fill("#030807"))
    rrect(cv, _SLOT[0] - 124, _SLOT[1] + 11, 248, 4, 2, fill(G1, 0.6))
    _floor(cv)
    pool(cv, _SLOT[0], SHELF + 10, 460, WARM, WARM, SCREEN, 0.15, 0.0, 0.4, skia.Rect.MakeXYWH(0, SHELF, W, 180))
    _floor_yarn(cv, 0, W)


# ── 時間軸與快門 ────────────────────────────────────────────────────────────
def draw(cv, t: float):
    if t < _P2[1]:
        u, v = io(ph(t, *_P1)), io(ph(t, *_P2))
        _slide(cv, W * u, lambda: _server_set(cv, t))
        off = -W * (1 - u) - W * v
        if t > _P1[0]:
            _slide(cv, off, lambda: _board_set(cv, t))
        if t > _P2[0]:
            _slide(cv, W * (1 - v), lambda: _hall(cv, t))
        _slip_yarn(cv, t, -W * v)
        _slide(cv, W * u, lambda: _teller(cv, t))
        if t > 0.24:
            x, y, w, h, k = _slip_state(t)
            cv.saveLayerAlpha(None, round(255 * ph(t, 0.24, 0.34)))
            _slip_face(cv, x - W * v, y, w, h, k)
            cv.restore()
        if t > 1.1:
            _crowd_draw(cv, t)
    elif t < 9.56:
        u = io(ph(t, *_P3))
        _slide(cv, W * u, lambda: (_hall(cv, t), _crowd_draw(cv, t), _scrim(cv, t)))
        if u > 0:
            _slide(cv, -W * (1 - u), lambda: (_edge(cv, t), _gang(cv, t), _hero(cv, t)))
        _king(cv, t)
    elif t < 22.44:
        u = io(ph(t, *_P4))
        _slide(cv, -W * u, lambda: (_edge(cv, t), _gang(cv, t)))
        if u > 0:
            _slide(cv, W * (1 - u), lambda: _hub_set(cv, t))
        _hero(cv, t)
        _asker(cv, t)
        _quotes(cv, t)
    else:
        u = io(ph(t, *_P5))
        _slide(cv, W * u, lambda: _hub_set(cv, t))
        if u > 0:
            _slide(cv, -W * (1 - u), lambda: _mail(cv, t))
        else:
            _link(cv, t)
        _asker(cv, t)
        _paper(cv, t)
    hud(cv, False)
    caption(cv, t)


_FAST = [(0.24, 1.75), (1.8, 2.8), (2.84, 4.36), (5.68, 6.4), (6.6, 7.55), (7.5, 8.4), (8.78, 9.62), (13.28, 13.66), (18.25, 18.82), (19.14, 22.7), (22.7, 23.2),
         (23.7, 25.2), (25.56, 26.6), (27.06, 28.0), (28.72, 29.4), (31.18, 32.24)]


def _raster(t: float) -> np.ndarray:
    surf = pal.make_rgba_surface(W, H)
    draw(surf.getCanvas(), t)
    return pal.surface_to_premul_rgba(surf)[..., :3]


def render_frame(frame_idx: int) -> np.ndarray:
    t = max(0, min(TOTAL_FRAMES - 1, int(frame_idx))) / FPS
    if not any(a <= t <= b for a, b in _FAST):
        return np.ascontiguousarray(_raster(t))
    n = 14 if any(a + 0.12 <= t <= b - 0.12 for a, b in (_P1, _P2, _P3, _P4, _P5)) else 7    # 180° 快門
    acc = np.zeros((H, W, 3), np.uint16)
    for i in range(n):
        acc += _raster(max(0.0, t + ((i + 0.5) / n - 0.5) * 0.5 / FPS))
    return np.ascontiguousarray(((acc + n // 2) // n).astype(np.uint8))
