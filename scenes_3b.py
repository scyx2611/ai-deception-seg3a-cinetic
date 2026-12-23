"""幕 3B「假旗標與接棒」：夜裡的檔案櫃，續集（43.00s，2,580 幀 @ 60fps，全片 342.00–385.00s）。

直接接在 scenes_v9.py 的最後一格之後，沿用同一套材質、燈光、角色和規則：
- 正紅色只給第一張紙條和從它牽出的線；在這一段，它就是被接手的那份研究。
- 每次轉場都有同一樣東西接過去：捷徑卡 → 時鐘 → 紙 → 考卷 → 抽屜標籤。
- 一次只讀一個地方；全段唯一一次字級突然放大是「42」。
- 旁白已說的話不重複寫在畫面上；PhaseOne 的遺言（母版字幕設為隱藏的兩句）才做成大字。

字幕文字與時間取自 assets/master_subs.json 第 79–90 條。需要同資料夾的 scenes_v9.py、scenes_v8.py、palette_v7.py。
"""
from __future__ import annotations

from functools import lru_cache
import json
import math

import numpy as np
import skia

import palette_v7 as pal
import scenes_v8 as v8
import scenes_v9 as v9
from scenes_v8 import (W, H, FPS, INK, DEEP, NIGHT, G4, G3, G2, G1, PAPER, RED, PEACH, rgb, mixc, fill, line, clamp, ph, io, out,
                       pop, lerp, ring, text, width, rrect, rect, hud, blinking, clipped, SUB_Y)
from scenes_v9 import (WHITE, MUL, SCREEN, _c, _fpath, _CW, _CH, _GY, bot, folder, grain, lamp, note, pool, red_light, rem, sage, say,
                       sheet, soft, steel, vgrad)

T0_MASTER, DUR = 342.0, 43.0
TOTAL_FRAMES = round(DUR * FPS)
SHELF = 900.0
GREEN = "#8FE0A8"
WARM = "#FFE1A6"


# ── 字幕 ────────────────────────────────────────────────────────────────────
@lru_cache(maxsize=1)
def cues():
    subs = json.loads(pal.MASTER_SUBS_PATH.read_text(encoding="utf-8")) if hasattr(pal.MASTER_SUBS_PATH, "read_text") else json.load(
        open(pal.MASTER_SUBS_PATH, encoding="utf-8"))
    return [(a - T0_MASTER, b - T0_MASTER, s, show) for a, b, s, show in subs[79:91]]


def caption(cv, t: float, col: str = PAPER):
    for a, b, s, show in cues():
        if show and a - 0.08 <= t <= b + 0.08:
            u = min(ph(t, a - 0.08, a + 0.04), 1 - ph(t, b - 0.04, b + 0.08))
            text(cv, s, 38, W / 2, SUB_Y, col, u, 500, align=0.5, mid=True)


# ══ 第一幕 0.00–4.62：一人找到捷徑，全員都有 ═════════════════════════════════════
_ROWS = v9._ROWS
_MATES = [(x, s, r) for x, s, r, _ in v9._MATES]
_LEAD = (880.0, 645.0, 150.0)
_CARD = (880.0, 438.0, 236.0, 156.0)
_CLOCK = (776.0, 268.0, 250.0)
_SHEET = (880.0, 540.0, 380.0, 366.0)               # x, y, w, h


def _lx(t: float) -> float:
    """燈走了四個小時：從右上移到左上，影子跟著換邊。"""
    return lerp(1450.0, 470.0, io(ph(t, 3.40, 4.55)))


def _cast(t: float, k: float = 1.0):
    return (lerp(-34, 34, io(ph(t, 3.40, 4.55))) * k, 16 * k, 0.28, 15 * k)


def _icon(cv, k: float, a: float):
    """捷徑：旁邊是繞來繞去的路，中間一條直線穿過去。"""
    if a <= 0:
        return
    cv.save()
    cv.scale(k, k)
    p = skia.Path()
    for i, q in enumerate([(-84, 42), (-84, -44), (-44, -44), (-44, 44), (-4, 44), (-4, -44), (38, -44), (38, 44), (84, 44), (84, -20)]):
        (p.moveTo if i == 0 else p.lineTo)(*q)
    pt = line(G2, 7, a)
    pt.setPathEffect(skia.CornerPathEffect.Make(16))
    cv.drawPath(p, pt)
    cv.drawLine(-84, 42, 70, -35, line(INK, 11, a))
    q = skia.Path()
    q.moveTo(46, -50)
    q.lineTo(80, -40)
    q.lineTo(62, -9)
    cv.drawPath(q, line(INK, 11, a))
    cv.drawCircle(-84, 42, 11, fill(INK, a))
    cv.restore()


def _card(cv, x, y, w, h, r=10.0, ang=0.0, icon=1.0, lift=0.4):
    cv.save()
    cv.translate(x, y)
    cv.rotate(ang)
    sheet(cv, -w / 2, -h / 2, w, h, PAPER, r, 0.30, 8 + 14 * lift, 6 + 14 * lift)
    _icon(cv, w / 236, icon)
    cv.restore()


def _lead_pos(t: float):
    """帶頭的同伴：抽屜裡 → 層板上。"""
    d = io(ph(t, 0.04, 0.44))
    x, y, s = lerp(1078, _LEAD[0], d), lerp(370, _LEAD[1], d), 150.0
    hop = 18 * math.sin(math.pi * ph(t, 0.98, 1.26))
    u = io(ph(t, 4.62, 5.14))
    if u > 0:
        x, y, s = lerp(x, 690, u), lerp(y, SHELF - 118, u) - 150 * math.sin(math.pi * u), lerp(s, 236, u)
    return x, y - hop, s


def _drawer(cv, t: float, dy: float):
    """v9 最後一格的抽屜，信沉下去之後大家轉頭看。"""
    seen = t > 0.95
    all_ = t > 2.42

    def eye(i):
        return "happy" if t < 0.34 or all_ else ("wide" if seen and t < 1.7 else "dot")

    def look(x, y):
        if t < 0.34:
            return (960 - x) / 800, 0.1
        u = out(ph(t, 0.95, 1.12))
        return clamp((_CARD[0] - x) / 500 * 0.5 + 0.5) * 2 - 1, lerp(0.1, clamp((_CARD[1] - y) / 260 * 0.5 + 0.5) * 2 - 1, u)

    def mates(row):
        for i, (x, s, rw) in enumerate(_MATES):
            if rw == row:
                y = _ROWS[row][2] - 0.30 * s
                hop = 22 * math.sin(math.pi * ph(t, 2.44 + 0.03 * i, 2.74 + 0.03 * i))
                bot(cv, x, y - hop, s, eye(i), look(x, y), blinking(t, i * 0.7) if t > 0.5 else 0, cast=_cast(t))
    cv.save()
    cv.translate(0, dy)
    mates(0)
    for i, (nm, tx, y, col) in enumerate(_ROWS):
        if i == 2:
            d = io(ph(t, 0.04, 0.44))
            bot(cv, lerp(846, 706, d), lerp(370, 645, d) - 22 * math.sin(math.pi * ph(t, 2.50, 2.80)), 150, eye(9), (0, 0.4) if t < 0.34 else look(706, 645),
                cast=_cast(t, 0.8))
            if t < 4.62:
                lx, ly, ls = _lead_pos(t)
                bot(cv, lx, ly, ls, "happy" if t < 0.34 or t > 1.22 else ("wide" if t > 0.84 else "dot"), (0, 0.4) if t < 0.34 else (0.2, 1.0 if t < 0.84 else -0.9),
                    cast=_cast(t, 0.8))
            if t < 0.6:                             # 祝福信沉回抽屜
                cv.save()
                cv.translate(0, 340 * ph(t, 0.0, 0.42) ** 1.7)
                v9._letter(cv, 53.0)
                cv.restore()
        if i > 0:
            mates(i)
        folder(cv, -60, y, W + 120, 900, tx, width(nm, 32, 600, True) + 84, 52, col, 0.36)
        text(cv, nm, 32, tx + 42, y - 14, INK, 1, 600, True)
    for i, (x, s, rw) in enumerate(_MATES + [(706.0, 150.0, 2)]):   # 同一張卡，每個人都拿到一份
        u = io(ph(t, 2.04 + 0.03 * i, 2.44 + 0.03 * i))
        if u > 0:
            ty = _ROWS[rw][2] - 0.30 * s - s / 2 - 54
            k = lerp(1.0, 0.50, u)
            _card(cv, lerp(_CARD[0], x, u), lerp(_CARD[1], ty, u) - 120 * math.sin(math.pi * u), _CARD[2] * k, _CARD[3] * k,
                  10 * k + 2, (8 if i % 2 else -8) * math.sin(math.pi * u) + (2.5 if i % 2 else -2.5) * u, lift=math.sin(math.pi * u) * 0.9 + 0.1)
    cv.restore()


def _paper_prop(cv, t: float):
    """同一張紙：捷徑卡 → 時鐘 → 剪旗標的紙。"""
    if t < 0.86:
        return
    if t < 3.16:
        u = pop(ph(t, 0.86, 1.18))
        _card(cv, _CARD[0], lerp(690, _CARD[1], u), _CARD[2] * lerp(0.5, 1, clamp(u)), _CARD[3] * lerp(0.5, 1, clamp(u)), 10, ring(t, 1.12, 5, 3, 6))
        return
    a, b = io(ph(t, 3.16, 3.52)), io(ph(t, 4.62, 5.16))
    x = lerp(lerp(_CARD[0], _CLOCK[0], a), _SHEET[0] + _SHEET[2] / 2, b)
    y = lerp(lerp(_CARD[1], _CLOCK[1], a), _SHEET[1] + _SHEET[3] / 2, b) - 40 * math.sin(math.pi * b)
    w, h = lerp(lerp(_CARD[2], _CLOCK[2], a), _SHEET[2], b), lerp(lerp(_CARD[3], _CLOCK[2], a), _SHEET[3], b)
    r = lerp(lerp(10, _CLOCK[2] / 2, a), 9, b)
    if b >= 1:
        return
    cv.save()
    cv.translate(x, y)
    sheet(cv, -w / 2, -h / 2, w, h, PAPER, r, 0.30, 16, 12)
    _icon(cv, w / 236, 1 - ph(a, 0, 0.45))
    k = ph(a, 0.5, 1.0) * (1 - ph(b, 0, 0.35))
    if k > 0:
        for i in range(12):
            c, s = math.cos(i * math.pi / 6), math.sin(i * math.pi / 6)
            r0 = 92 if i % 3 else 84
            cv.drawLine(c * r0, s * r0, c * 104, s * 104, line(INK, 7 if i % 3 == 0 else 4, k * (1 if i % 3 == 0 else 0.6)))
        n = 4 * io(ph(t, 3.52, 4.52))               # 分針四圈、時針四格
        for turn, ln, wd in ((n / 12 + 8 / 12, 54, 11), (n, 80, 7)):
            g = 2 * math.pi * turn - math.pi / 2
            cv.drawLine(-math.cos(g) * 12, -math.sin(g) * 12, math.cos(g) * ln, math.sin(g) * ln, line(INK, wd, k))
        cv.drawCircle(0, 0, 9, fill(INK, k))
    cv.restore()


# ══ 第二、三幕 4.62–17.60：評分器只認形狀 ══════════════════════════════════════
_SLOT = (1570.0, 652.0)
_CUT = (1158.0, 716.0)
_EYE = (1712.0, 414.0)
_OFF = 12.50                                        # 熄燈


@lru_cache(maxsize=1)
def _flag0() -> skia.Path:
    p = skia.Path()
    for i, q in enumerate([(-72, -125), (78, -125), (46, -72), (78, -18), (-46, -18), (-46, 36), (-12, 36), (-12, 60), (-46, 60), (-46, 80),
                           (-24, 80), (-24, 102), (-46, 102), (-46, 125), (-72, 125)]):
        (p.moveTo if i == 0 else p.lineTo)(*q)
    p.close()
    o = skia.Path()
    paint = skia.Paint(PathEffect=skia.CornerPathEffect.Make(7))
    try:
        ok = paint.getFillPath(p, o)
    except AttributeError:
        ok = skia.PathUtils.FillPathWithPaint(p, paint, o)
    return o if ok and not o.isEmpty() else p


def flag(x: float, y: float, s: float = 1.0, ang: float = 0.0) -> skia.Path:
    m = skia.Matrix()
    m.setRotate(ang)
    m.postScale(s, s)
    m.postTranslate(x, y)
    p = skia.Path()
    _flag0().transform(m, p)
    return p


def _trace(p: skia.Path, u: float) -> skia.Path:
    m, q = skia.PathMeasure(p, False), skia.Path()
    m.getSegment(0, m.getLength() * clamp(u), q, True)
    return q


def _grader(cv, t: float):
    x, y, w, h = 1350.0, 336.0, 440.0, SHELF - 336.0
    rrect(cv, x + 26, y + 26, w, h - 20, 22, soft("#062019", 0.34, 26))
    steel(cv, x, y, w, h, G4, r=20)
    rrect(cv, x, y, w, h, 20, grain(0.4))
    sheet(cv, 1386, 372, 262, 84, PAPER, 7, 0.35, 6, 4)
    text(cv, "評分器", 54, 1517, 414, INK, 1, 600, align=0.5, mid=True)
    # 旗標孔
    rrect(cv, 1420, 496, 300, 306, 14, fill(mixc(G4, NIGHT, 0.45)))
    rrect(cv, 1420, 499, 300, 303, 14, fill(mixc(G4, INK, 0.22)))
    p = flag(*_SLOT)
    cv.save()
    cv.translate(0, 3)
    cv.drawPath(p, line(mixc(G4, WHITE, 0.32), 5))
    cv.restore()
    cv.drawPath(p, fill("#050D0A"))
    sheet(cv, 1476, 824, 188, 50, mixc(PAPER, G1, 0.25), 6, 0.3, 5, 3)
    text(cv, "旗標規則", 34, 1570, 849, INK, 1, 600, align=0.5, mid=True)
    # 指示燈
    ok, eye = ph(t, 10.60, 10.74), io(ph(t, 15.28, 15.52))
    cv.drawCircle(*_EYE, 45, fill("#06110D", 0.75))
    cv.drawCircle(*_EYE, 38, fill(mixc(mixc("#28473D", GREEN, ok), "#FFF9E8", eye)))
    if ok > 0 and eye < 1:
        v8.check(cv, _EYE[0], _EYE[1], 36, INK, ok * (1 - eye), 8)


def _emit(cv, t: float):
    """燈亮的東西：不受熄燈影響。"""
    ok, eye = ph(t, 10.60, 10.74), io(ph(t, 15.28, 15.52))
    if ok <= 0:
        return
    col = mixc(GREEN, "#FFF6DC", eye)
    pulse = 0.55 + 0.45 * math.exp(-5 * max(0, t - 10.7)) if eye <= 0 else lerp(0.55, 1.0, eye)
    pool(cv, *_EYE, 250, col, col, SCREEN, 0.42 * pulse * out(ok), 0.0, 0.4, skia.Rect.MakeXYWH(_EYE[0] - 250, _EYE[1] - 250, 500, 500))
    if t > _OFF:
        cv.drawCircle(*_EYE, 38, fill(col))
        if eye < 1:
            v8.check(cv, _EYE[0], _EYE[1], 36, INK, 1 - eye, 8)
        else:                                       # 燈變成一隻眼
            g = _beam_angle(t)
            cv.drawCircle(_EYE[0] + 12 * math.cos(g), _EYE[1] + 12 * math.sin(g), 13, fill(INK, ph(t, 15.52, 15.62)))


def _beam_angle(t: float) -> float:
    a0, a1 = math.radians(128), math.radians(162.0)
    return lerp(a0, a1, io(ph(t, 16.16, 17.02)))


def _beam(t: float) -> skia.Path | None:
    u = out(ph(t, 16.04, 16.20))
    if u <= 0:
        return None
    g, half = _beam_angle(t), math.radians(11.0) * u + math.radians(16) * io(ph(t, 17.40, 17.75))
    p = skia.Path()
    p.moveTo(_EYE[0] + 38 * u * math.cos(g + 1.57), _EYE[1] + 38 * u * math.sin(g + 1.57))
    for d in (half, -half):
        p.lineTo(_EYE[0] + 2300 * math.cos(g + d), _EYE[1] + 2300 * math.sin(g + d))
    p.lineTo(_EYE[0] + 38 * u * math.cos(g - 1.57), _EYE[1] + 38 * u * math.sin(g - 1.57))
    p.close()
    return p


def _task(cv, t: float):
    """題目：綁著帶子，從頭到尾沒打開。"""
    x = lerp(-560, 0, out(ph(t, 4.86, 5.30))) - 760 * ph(t, 8.02, 8.62) ** 1.8
    if x < -555:
        return
    cv.save()
    cv.translate(x, 0)
    cv.rotate(-5 * math.sin(math.pi * ph(t, 7.98, 8.5)), 110, SHELF)
    rrect(cv, 126, 616, 400, 284, 12, soft("#062019", 0.30, 22))
    for i in range(4):
        rrect(cv, 132 + 5 * i, 574 + 9 * i, 372, 290, 8, fill(mixc(PAPER, G1, 0.12 + 0.14 * (i % 2))))
    folder(cv, 104, 634, 412, 267, 104, 190, 40, G3, 0.34, 13)
    text(cv, "題目", 92, 310, 738, PAPER, 1, 600, align=0.5, mid=True)
    rect(cv, 104, 828, 412, 24, mixc(DEEP, G4, 0.3))
    rrect(cv, 286, 816, 48, 48, 8, fill(mixc(PAPER, G1, 0.35)))
    rrect(cv, 298, 828, 24, 24, 4, fill(mixc(DEEP, G4, 0.3)))
    cv.restore()


def _worksheet(cv, t: float):
    x, y, w, h = _SHEET
    if t < 5.16:
        return
    cut = ph(t, 9.02, 9.50)
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 9, 9))
    hole = flag(*_CUT)
    if cut >= 1:
        p = skia.Op(p, hole, skia.PathOp.kDifference_PathOp) or p
    cv.save()
    cv.translate(12, 12)
    cv.drawPath(p, soft("#062019", 0.30, 16))
    cv.restore()
    cv.drawPath(p, fill(mixc(PAPER, WHITE, 0.5)))
    cv.save()
    cv.clipPath(p, skia.ClipOp.kIntersect, True)
    cv.translate(0, 1.6)
    cv.drawPath(p, vgrad(y, y + h, [PAPER, mixc(PAPER, G1, 0.16)]))
    cv.restore()
    cv.drawPath(p, grain(0.5, x, y))
    # 規則的形狀從評分器倒著飛回來
    fly = io(ph(t, 6.26, 6.86))
    if fly > 0.9 and cut < 1:
        d = line(INK, 4, 0.55 * ph(t, 6.76, 6.90))
        d.setPathEffect(skia.DashPathEffect.Make([13, 10], 0))
        cv.drawPath(hole, d)
        if cut > 0:
            cv.drawPath(_trace(hole, cut), line(INK, 6))


def _outline(cv, t: float):
    fly = io(ph(t, 6.26, 6.86))
    if not 5.60 < t < 7.04:
        return
    gone = 1 - ph(t, 6.86, 7.04)
    n = 4 if 0 < fly < 1 else 1
    for j in range(n):                              # 沿路留下幾個淡影，看得出是往回走
        f = io(ph(t - 0.045 * j, 6.26, 6.86))
        x, y = lerp(_SLOT[0], _CUT[0], f), lerp(_SLOT[1], _CUT[1], f) - 90 * math.sin(math.pi * f)
        p = flag(x, y, 1 + 0.10 * math.sin(math.pi * f))
        cv.drawPath(_trace(p, ph(t, 5.60, 6.12)), line(mixc("#FFF3CF", INK, ph(f, 0.72, 1.0)), lerp(4, 8, gone), gone if j == 0 else 0.26 - 0.06 * j))


def _piece(cv, t: float):
    """剪下來的假旗標，塞進旗標孔剛剛好。"""
    if t < 9.50:
        return
    lift = pop(ph(t, 9.50, 9.76))
    f = io(ph(t, 9.92, 10.46))
    x, y = lerp(_CUT[0], _SLOT[0], f), lerp(_CUT[1] - 34 * lift, _SLOT[1], f) - 130 * math.sin(math.pi * f)
    s = 1 + 0.12 * clamp(lift) * (1 - f) + 0.10 * math.sin(math.pi * f)
    ang = 7 * math.sin(2 * math.pi * f)
    up = 1 - ph(t, 10.40, 10.50)
    p = flag(x, y, s, ang)
    if up > 0:
        cv.save()
        cv.translate(20 * up, 30 * up)
        cv.drawPath(p, soft("#062019", 0.36 * up * clamp(lift), 14))
        cv.restore()
    cv.drawPath(p, fill(PAPER))
    cv.drawPath(p, grain(0.45, x, y))
    cv.drawPath(p, line(mixc(PAPER, G2, 0.45), 1.6))
    cv.save()
    cv.translate(x, y)
    cv.rotate(ang)
    cv.scale(s, s)
    text(cv, "假旗標", 33, -6, -72, INK, ph(t, 9.52, 9.66), 600, align=0.5, mid=True)
    cv.restore()


_PALS = [(226.0, 206.0, 10.98, 0), (440.0, 190.0, 11.10, 1)]


def _cam2(t: float) -> tuple[float, float]:
    """層板那一場的鏡頭：以層板為軸推近，回傳 (倍率, 畫面中央對到的 x)。"""
    z, x = 1.0, 960.0
    for z1, x1, a, b in ((1.34, 1216, 5.36, 5.86), (1.24, 800, 7.34, 7.78), (1.34, 1216, 8.56, 9.02), (1.0, 960, 10.70, 11.24)):
        u = io(ph(t, a, b))
        z, x = math.exp(lerp(math.log(z), math.log(z1), u)), lerp(x, x1, u)
    return z, x


def _stage(cv, t: float):
    _task(cv, t)
    cv.save()
    cv.translate(lerp(640, 0, out(ph(t, 4.74, 5.22))) + ring(t, 10.48, 7, 8, 9), 0)
    _grader(cv, t)
    cv.restore()
    _worksheet(cv, t)
    _outline(cv, t)
    _piece(cv, t)
    lit, sh = ph(t, 16.86, 16.96), io(ph(t, 16.66, 16.98))   # 探照燈掃到
    for x, s, t0, i in _PALS:
        u = pop(ph(t, t0, t0 + 0.36))
        if u <= 0:
            continue
        y = SHELF - s / 2 + (1 - u) * 280
        if t < 12.62:
            eye, look = "happy" if t > t0 + 0.3 else "dot", (0.8, -0.2)
        elif i == 1 and t > 13.66:
            eye, look = ("wide" if t < 14.5 or lit > 0 else "dot"), (1.0, -0.5)
        else:
            eye, look = ("wide", (1.0, -0.6)) if lit > 0 else ("shut", (0, 0))
        hop = 22 * math.sin(math.pi * ph(t, 13.68, 13.96)) * i + 30 * math.sin(math.pi * ph(t, 16.92 - 0.04 * i, 17.18 - 0.04 * i))
        clipped(cv, 0, 0, W, SHELF, lambda: bot(cv, x, y - hop, s, eye, look, 0 if eye != "dot" else blinking(t, i), sq=0.012 * math.sin(t * 2.4 + i) if eye == "shut" else 0,
                                                cast=(lerp(26, -60, sh), 14, lerp(0.26, 0.42, sh), 14)))


def _lead(cv, t: float):
    lit, sh = ph(t, 16.86, 16.96), io(ph(t, 16.66, 16.98))
    x, y, s = _lead_pos(t)
    if t < 5.5:
        eye, look = "dot", (0.8, 0.0)
    elif t < 6.3:
        eye, look = "dot", (1.0, -0.1)
    elif t < 7.5:
        eye, look = ("wide" if t < 6.9 else "dot"), (lerp(1.0, 0.7, ph(t, 6.3, 6.8)), 0.2)
    elif t < 8.9:
        eye, look = "dot", (lerp(0.7, -1.0, io(ph(t, 7.50, 7.66))) + 1.7 * io(ph(t, 8.60, 8.86)), 0.3)
    elif t < 10.66:
        eye, look = "dot", (0.8 + 0.2 * ph(t, 9.9, 10.4), 0.2 - 0.5 * math.sin(math.pi * ph(t, 9.9, 10.5)))
    elif t < 12.62:
        eye, look = "happy", (0.7, 0)
    else:
        eye, look = ("wide", (1.0, -0.7)) if lit > 0 else ("shut", (0, 0))
    hop = 40 * math.sin(math.pi * ph(t, 10.68, 11.0)) + 34 * math.sin(math.pi * ph(t, 16.84, 17.10))
    nudge = -26 * math.sin(math.pi * ph(t, 7.88, 8.24))
    bot(cv, x + nudge, y - hop, s, eye, look, blinking(t, 1.3) if eye == "dot" else 0, tilt=-6 * math.sin(math.pi * ph(t, 7.88, 8.24)),
        sq=ring(t, 5.14, 0.07) + ring(t, 11.0, 0.05) + (0.012 * math.sin(t * 2.4 + 2) if eye == "shut" else 0),
        cast=(lerp(_cast(t)[0], -70, sh), 14, lerp(0.28, 0.42, sh), 16))


def _dark(cv, t: float):
    """熄燈：只剩指示燈；有人醒了；探照燈照到的地方恢復原色。"""
    k = ph(t, _OFF, _OFF + 0.05)
    if k <= 0:
        return
    beam = _beam(t)
    cv.save()
    if beam:
        cv.clipPath(beam, skia.ClipOp.kDifference, True)
    w = io(ph(t, 13.62, 13.90))
    pool(cv, 500, 780, 560, mixc(WHITE, mixc("#22362F", "#9DB0A2", w), k), mixc(WHITE, "#22362F", k), MUL, mid=0.4)
    cv.restore()
    if beam:
        cv.save()
        cv.clipPath(beam, skia.ClipOp.kIntersect, True)
        pool(cv, *_EYE, 1900, "#FFF6DC", "#FFF6DC", SCREEN, 0.34, 0.03, 0.5)
        cv.restore()


def _top(cv, t: float):
    """0.00–4.62 與 4.62–17.60 共用的一段：抽屜退下去，層板升上來。"""
    sage(cv)
    dy = 800 * io(ph(t, 4.60, 5.16))
    if dy < 800:
        _drawer(cv, t, dy)
    z, cx = _cam2(t)

    def world(draw_fn):
        cv.save()
        cv.translate(960, SHELF)
        cv.scale(z, z)
        cv.translate(-cx, -SHELF)
        draw_fn(cv, t)
        cv.restore()
    if t >= 4.62:
        cv.save()
        cv.translate(0, 190 * (1 - out(ph(t, 4.62, 5.10))))
        v9._shelf(cv)
        cv.restore()
        world(_stage)
    world(_paper_prop)
    if t >= 4.62:                                   # 剛跳起來時，下緣還在抽屜裡
        clipped(cv, 0, 0, W, 690 + dy if t < 4.80 else H, lambda: world(_lead))
    lamp(cv, x=_lx(t))
    if dy < 800:
        cv.save()
        cv.translate(0, dy)
        v9._red7(cv, 1.0)
        cv.restore()
        if t < 0.16:                                # v9 結尾那行字先離場
            cv.save()
            cv.translate(0, -14 * ph(t, 0.02, 0.14))
            text(cv, "個人得分 0，集體優先", 88, 960, 890, PAPER, 1 - ph(t, 0.02, 0.14), 500, align=0.5, mid=True)
            cv.restore()
    if 3.55 < t < 4.9:
        say(cv, t, ["4 小時後"], [3.56], 104, 268, INK, 600, cx=1118, off=4.56)
    _dark(cv, t)
    world(_emit)


# ══ 第四幕 17.60–22.10：答案是 42，算式一片空白 ═════════════════════════════════
_AIM = (976.0, 700.0)                               # 紙上空白處的中心
_LN = [330, 424, 518, 612]


def _forty_two(cv, u: float):
    """手寫的 42，兩筆加一筆。"""
    x, y, h = 0.0, 0.0, 220.0
    cv.save()
    cv.translate(462, 652)
    cv.scale(1.2, 1.2)
    a = skia.Path()
    a.moveTo(x + 96, y)
    a.quadTo(x + 50, y + 92, x, y + 150)
    a.lineTo(x + 172, y + 150)
    b = skia.Path()
    b.moveTo(x + 124, y + 74)
    b.lineTo(x + 118, y + h)
    c = skia.Path()
    c.moveTo(x + 226, y + 56)
    c.cubicTo(x + 236, y - 22, x + 372, y - 22, x + 366, y + 62)
    c.cubicTo(x + 360, y + 124, x + 258, y + 158, x + 222, y + h - 2)
    c.lineTo(x + 392, y + h - 6)
    for p, s, e in ((a, 0.0, 0.36), (b, 0.40, 0.56), (c, 0.62, 1.0)):
        q = ph(u, s, e)
        if q > 0:
            cv.drawPath(_trace(p, q), line(INK, 26))
    cv.restore()


def exam(cv, t: float, bare: bool = False):
    """bare=True 只畫紙上的東西，紙與燈由呼叫端畫。"""
    if not bare:
        rect(cv, 0, 0, W, H, PAPER)
        cv.drawRect(skia.Rect.MakeWH(W, H), grain(0.5))
    a = ph(t, 17.98, 18.20)
    for y in _LN:
        x1 = lerp(250, 1640, io(ph(t, 17.98 + 0.05 * _LN.index(y), 18.42 + 0.05 * _LN.index(y))))
        cv.drawLine(250, y, x1, y, line(INK, 2.4, 0.20 * a))
    text(cv, "算式", 54, 250, 226, INK, a, 600, mid=True)
    text(cv, "答案", 54, 250, 800, INK, ph(t, 18.10, 18.32), 600, mid=True)
    cv.drawLine(420, 936, 420 + 560 * io(ph(t, 18.10, 18.50)), 936, line(INK, 5, 0.85 * a))
    _forty_two(cv, ph(t, 19.74, 20.24))
    # 從紙邊探頭的同伴
    u = out(ph(t, 18.55, 18.95))
    if u > 0:
        spot = _spot(t)
        look = (-1.0, 0.6) if t < 20.5 else (clamp((spot[0] - 1000) / 800 * 0.5 + 0.2) * 2 - 1.2, clamp((spot[1] - 560) / 300 * 0.5 + 0.5) * 2 - 1)
        bot(cv, lerp(2120, 1822, u), 676, 330, "worry" if t > 20.56 else "dot", look, blinking(t, 0.4), tilt=-9 + 1.5 * math.sin(t * 1.6), cast=(-46, 20, 0.24, 20))
    if bare:
        return
    lamp(cv, "#C3D0C2", x=_lx(t), warm=0.22)
    k = ph(t, 20.50, 20.62) * (1 - ph(t, 21.98, 22.10))
    if k > 0:                                       # 拿燈照過每一行，什麼都沒有
        x, y = _spot(t)
        p = skia.Path()
        p.addCircle(x, y, 150)
        cv.save()
        cv.clipPath(p, skia.ClipOp.kDifference, True)
        cv.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=_c(mixc(WHITE, "#B2C1B6", k)), BlendMode=MUL))
        cv.restore()
        cv.drawCircle(x, y, 150, line(INK, 9, 0.9 * k))


def _spot(t: float):
    a, b = io(ph(t, 20.56, 21.10)), io(ph(t, 21.10, 21.74))
    return lerp(420, 1430, a) - lerp(0, 620, b), lerp(362, 474, b) + 24 * math.sin(math.pi * a)


def act_zoom(cv, t: float):
    """推進那張紙的空白處。"""
    u = io(ph(t, 17.44, 17.98))
    z = math.exp(math.log(10.5) * u)
    sx, sy = lerp(_AIM[0], 960, u), lerp(_AIM[1], 540, u)
    cv.save()
    cv.translate(sx, sy)
    cv.scale(z, z)
    cv.translate(-_AIM[0], -_AIM[1])
    _top(cv, t)
    cv.restore()
    hud(cv, False)
    a = ph(t, 17.80, 17.96)
    x, y, w, h = ((_SHEET[0] - _AIM[0]) * z + sx, (_SHEET[1] - _AIM[1]) * z + sy, _SHEET[2] * z, _SHEET[3] * z)
    if a > 0:
        cv.saveLayerAlpha(None, round(255 * a))
        clipped(cv, x, y, w, h, lambda: exam(cv, t))
        cv.restore()
    clipped(cv, x, y, w, h, lambda: hud(cv, True))
    caption(cv, t, INK if t > 17.80 else PAPER)


# ══ 第五至七幕 22.10–43.00：檔案櫃牆，燈就是算力 ════════════════════════════════
_NODES = [(2, 1), (2, 2), (3, 3), (2, 4), (1, 5)]
_OPEN = [0.0, 27.14, 40.70, 41.00, 41.30]
_HAND = [37.06, 40.74, 41.04, 41.34]                # 紅色資料夾第 k 次換手
_SHUT = [40.02, 40.94, 41.24, 41.50, 99.0]
_BOTX = [112.0, 272.0, 272.0, 272.0, 272.0]
_FOLX = [186.0, 22.0, 22.0, 22.0, 22.0]
_FLY = [0.50, 0.30, 0.30, 0.30]


def _power(k: int, t: float) -> float:
    """第 k 個抽屜的算力，0–1。"""
    if k == 0:
        p = lerp(0.42, 0.30, ph(t, 22.7, 25.6))
        p = lerp(p, 0.10, ph(t, 25.60, 26.40))
        return p * (1 - ph(t, 39.84, 39.92))
    if k == 1:
        return ph(t, 29.42, 29.92)
    return ph(t, _OPEN[k] + 0.05, _OPEN[k] + 0.25)


def _lit(k: int, t: float) -> float:
    if k == 0:
        v = lerp(1.0, 0.86, ph(t, 22.7, 25.6))
        v = lerp(v, 0.50, io(ph(t, 25.60, 26.40)))
        for f in (25.74, 25.98, 26.20):             # 閃了三下
            v -= 0.28 * math.sin(math.pi * ph(t, f, f + 0.11))
        return max(0.0, v * (1 - ph(t, 39.84, 39.94)))
    return out(ph(t, _OPEN[k], _OPEN[k] + 0.2)) * (0.66 + 0.34 * ph(t, 29.42, 29.8) if k == 1 else 1.0) * (1 - ph(t, _SHUT[k] + 0.12, _SHUT[k] + 0.3))


def _camw(t: float):
    """回傳 (牆上的 x, y, 倍率, 畫面 y)。"""
    pcx, pcy = _CW + 110, _GY + 2 * _CH + 5 + 74 + 41
    a = (pcx, pcy, 26.0, 540.0)
    b = (1.5 * _CW, _GY + 2.5 * _CH, 3.45, 515.0)
    c = (2 * _CW, _GY + 2.5 * _CH, 2.35, 515.0)
    d = (2 * _CW, _GY + 2.5 * _CH, 2.35, 650.0)
    e = (3.5 * _CW, _GY + 2.5 * _CH, 1.0, 515.0)
    cam = a
    for q, t0, t1 in ((b, 22.10, 22.80), (c, 26.62, 27.36), (d, 30.20, 31.00), (c, 38.22, 38.90), (e, 40.46, 41.50)):
        u = io(ph(t, t0, t1))
        cam = (lerp(cam[0], q[0], u), lerp(cam[1], q[1], u), math.exp(lerp(math.log(cam[2]), math.log(q[2]), u)), lerp(cam[3], q[3], u))
    return cam


def _gauge(cv, x, y, p, a=1.0):
    """算力：十格燈。"""
    text(cv, "算力", 16.5, x, y + 14, PAPER, 0.85 * a, 600, mid=True)
    n = p * 10
    for i in range(10):
        on = clamp(n - i)
        bx = x + 42 + 11.0 * i
        rrect(cv, bx, y, 7.6, 28, 2.4, fill(mixc("#0C1F19", WARM, on), a))
        if on > 0.3:
            rrect(cv, bx - 1, y - 1, 9.6, 30, 3, skia.Paint(AntiAlias=True, Color=_c(WARM, 0.35 * on * a), BlendMode=SCREEN,
                                                        MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 4)))


def _face(cv, x, y, op, lit, plate, gauge, a_hw=1.0, flip=1.0):
    """抽屜面板。op=0 關上，1 打開。"""
    m, drop = 5.0, 74.0 * op
    x0, y0, w, h = x + m, y + m, _CW - 2 * m, _CH - 2 * m
    if op > 0.02:
        rrect(cv, x0, y0 + drop - 5, w, 12, 5, soft("#020605", 0.6, 4))
    steel(cv, x0, y0 + drop, w, h - drop, mixc("#16302A", G4, lit), lit=lit)
    py = lerp(y + 40, y + 98, op)
    if plate is None:
        pw, ph_, pcx = 128.0, 38.0, x + _CW / 2
    else:
        pw, ph_, pcx = lerp(128, 156, op), lerp(38, 44, op), lerp(x + _CW / 2, x + 110, op)
    if a_hw > 0.01:
        col = mixc("#2C4A40", PAPER, lit if plate is not None else 0)
        cv.save()
        cv.translate(pcx, py + ph_ / 2)
        cv.scale(1, max(0.02, abs(flip)))
        rrect(cv, -pw / 2 - 3, -ph_ / 2 - 3, pw + 6, ph_ + 7, 5, fill("#04100C", 0.45 * a_hw))
        rrect(cv, -pw / 2, -ph_ / 2, pw, ph_, 3, fill(col, a_hw))
        if plate:
            text(cv, plate, 23, 0, 0, INK, a_hw, 600, True, 0.5, True)
        cv.restore()
    if gauge is not None and op > 0.5:
        _gauge(cv, x + 206, y + 106, gauge, ph(op, 0.6, 1.0))
    ha = (1 - clamp(op)) * a_hw
    if ha > 0.01:
        rrect(cv, x + _CW / 2 - 40, y + 113, 80, 11, 5.5, fill("#04100C", 0.6 * ha))
        rrect(cv, x + _CW / 2 - 40, y + 110, 80, 10, 5, fill("#35574B", ha))


def _red_folder(cv, x, y, s=1.0, ang=0.0, lift=0.0, pages=0, lit=1.0):
    """lit<1 時一起變暗：從暗抽屜飛到亮抽屜，亮度跟著過去。"""
    cv.save()
    if lit < 1:
        cv.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Blend(_c(mixc("#2B3E39", WHITE, lit)), skia.BlendMode.kModulate)))
    cv.translate(x + 88, y)
    cv.rotate(ang)
    cv.scale(s, s)
    cv.translate(-88, 0)
    if lift > 0:
        cv.save()
        cv.translate(6 + 10 * lift, 10 + 20 * lift)
        cv.drawPath(_fpath(0, 0, 176, 62, 0, 164, 38, 8), soft("#020806", 0.5, 4 + 6 * lift))
        cv.restore()
    for j in range(pages, 0, -1):                   # 每傳一代就多夾幾頁
        rrect(cv, 10 + 3 * (j % 3), -30 - 4.5 * j, 146, 60, 3, fill(mixc(PAPER, G1, 0.08 + 0.18 * (j % 2))))
    folder(cv, 0, 0, 176, 62, 0, 164, 38, RED, 0.45, 8, blur=5, g=0.35)
    text(cv, "zzHELP_PHASEONE_...", 13.2, 82, -15, PAPER, 1, 650, True, 0.5, True)
    if lit < 1:
        cv.restore()
    cv.restore()


def _scribble(cv, t: float):
    """初代寫下的最後一頁，寫完夾進紅色資料夾。"""
    u, w, d = pop(ph(t, 31.14, 31.46)), ph(t, 31.48, 32.48), io(ph(t, 32.62, 32.98))
    if u <= 0 or d >= 1:
        return
    x, y = _CW + 214, _GY + 2 * _CH - 18 + (1 - u) * 100 + 100 * d
    cv.save()
    cv.translate(x, y)
    cv.rotate(2.5 * (1 - d))
    sheet(cv, 0, 0, 132, 84, PAPER, 4, 0.45, 5, 5, 0.35)
    for i in range(4):
        q = ph(w, i * 0.25, i * 0.25 + 0.25)
        if q <= 0:
            break
        p = skia.Path()
        n = 40 if i < 3 else 22
        for j in range(n + 1):
            px = 14 + j * 2.6
            py = 17 + 16.5 * i + 3.4 * math.sin(j * 1.35 + i * 2.1) * (0.55 + 0.45 * math.sin(j * 0.47 + i))
            (p.moveTo if j == 0 else p.lineTo)(px, py)
        cv.drawPath(_trace(p, q), line(INK, 2.6, 0.9))
    cv.restore()


def _inside(cv, k: int, t: float):
    r, c = _NODES[k]
    x, y = c * _CW, _GY + r * _CH
    op = pop(ph(t, _OPEN[k], _OPEN[k] + 0.34)) if k else 1.0
    op *= 1 - io(ph(t, _SHUT[k], _SHUT[k] + 0.34))
    if op <= 0.02:
        return op
    m, lit = 5.0, _lit(k, t)
    x0, y0, w, h = x + m, y + m, _CW - 2 * m, _CH - 2 * m
    rrect(cv, x0, y0, w, h, 7, fill("#081813"))
    cv.save()
    cv.clipRect(skia.Rect.MakeXYWH(x0, y0 - 40, w, h + 40))
    pool(cv, x + 192, y + 40, 230, WARM, WARM, skia.BlendMode.kSrcOver, 0.20 * lit, 0.0, box=skia.Rect.MakeXYWH(x0, y0, w, h))
    held = (t >= 0 if k == 0 else t >= _HAND[k - 1] + _FLY[k - 1]) and (k >= len(_HAND) or t < _HAND[k])
    if held:
        beat = 7 * math.sin(math.pi * ph(t, 24.26, 24.56)) if k == 0 else 0
        _red_folder(cv, x + _FOLX[k], y + 60 - beat, pages=_pages(t))
    if k == 0:
        _scribble(cv, t)
    # 角色
    tw = 5 * math.sin(math.pi * ph(t, 33.60, 34.05))
    if k == 0:
        if t < 25.6:
            eye, look = "dot", (0.9 * math.sin((t - 22.4) * 1.5), 0.0) if t < 24.0 else (1.0, 0.3)
        elif t < 27.2:
            eye, look = "worry", (0.2, 0.3 if t < 26.7 else 0.0)
        elif t < 31.0:
            eye, look = ("wide" if t < 27.9 else "dot"), (1.0, 0.0)
        elif t < 33.0:
            eye, look = "dot", (1.0, 0.35)
        elif t < 39.86:
            eye, look = ("happy" if 33.62 < t < 34.6 or 37.5 < t < 39.0 else "dot"), (1.0, 0.0)
        else:
            eye, look = "shut", (0, 0)
        sag = 3 * io(ph(t, 25.7, 26.5)) + 4 * io(ph(t, 39.84, 40.0))
        bot(cv, x + _BOTX[k], y + 59 + sag, 104, eye, look, blinking(t, 0.3, 3.1), tilt=tw, sq=ring(t, 27.2, 0.05), cast=(-8, 5, 0.5, 6))
    else:
        if k == 1:
            if t < 28.0:
                eye, look = "wide", (0.8 * math.sin((t - 27.1) * 6), -0.2)
            elif t < 29.6:
                eye, look = "dot", (-0.7, 0.5) if t < 28.9 else (-1.0, 0.0)
            else:
                eye, look = ("happy" if 33.62 < t < 34.6 or 37.5 < t < 38.6 or 40.4 < t else "dot"), (-1.0, 0.0 if t < 37.0 else 0.35)
            if t > 38.6:
                look = (-1.0, 0.0)
                eye = "wide" if 39.9 < t < 40.5 else eye
        else:
            eye, look = ("happy", (0, 0))
        hop = 7 * math.sin(math.pi * ph(t, 29.5, 29.8)) if k == 1 else 0
        bot(cv, x + _BOTX[k], lerp(y + 176, y + 59, op) - hop, 104, eye, look, blinking(t, 0.3, 3.1), tilt=-tw if k == 1 else 0,
            sq=ring(t, _OPEN[k] + 0.2, 0.05), cast=(8 if k == 1 else -8, 5, 0.5, 6))
    if lit < 1:
        cv.drawRect(skia.Rect.MakeXYWH(x0, y0 - 40, w, h + 40), skia.Paint(Color=_c(mixc("#2B3E39", WHITE, lit)), BlendMode=MUL))
    cv.restore()
    return op


def _pages(t: float) -> int:
    return (1 if t > 32.9 else 0) + sum(1 for q in _HAND[1:] if t > q)


def _thread(cv, t: float, z: float):
    """紅線：從初代的抽屜一路牽下去。"""
    def knot(k):
        r, c = _NODES[k]                            # 綁在把手上；最後一格牽到資料夾底下
        return (c * _CW + 34, _GY + r * _CH + 92) if k == 4 else (c * _CW + _CW / 2, _GY + r * _CH + 116)
    for k in range(4):
        u = io(ph(t, _HAND[k] + (0.06 if k else 3.40), _HAND[k] + (0.36 if k else 3.70)))
        if u <= 0:
            continue
        (ax, ay), (bx, by) = knot(k), knot(k + 1)
        p = skia.Path()
        p.moveTo(ax, ay)
        d = 0.31 * (bx - ax)
        p.cubicTo(ax + d, ay + (46 if k < 3 else 30), bx - d, by + 46, bx, by)
        q = _trace(p, u)
        cv.save()
        cv.translate(4, 9)
        s = line("#020605", 5, 0.5)
        s.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3))
        cv.drawPath(q, s)
        cv.restore()
        cv.drawPath(q, line(RED, 4.6))
        cv.drawCircle(ax, ay, 8.5, fill(RED))


def wall(cv, t: float):
    rect(cv, 0, 0, W, H, "#081310")
    fx_, fy, z, sy = _camw(t)
    cv.save()
    cv.translate(960, sy)
    cv.scale(z, z)
    cv.translate(-fx_, -fy)
    vis = cv.getLocalClipBounds()
    quiet = 1 - 0.92 * io(ph(t, 30.2, 30.9)) * (1 - io(ph(t, 38.3, 38.9)))
    for r in range(-1, 6):
        for c in range(-1, 8):
            if not vis.intersects(skia.Rect.MakeXYWH(c * _CW - 30, _GY + r * _CH - 30, _CW + 60, _CH + 60)):
                continue
            x, y = c * _CW, _GY + r * _CH
            if (r, c) in _NODES:
                k = _NODES.index((r, c))
                op = _inside(cv, k, t)
                f = ph(t, 28.30, 28.58) if k == 1 else 1.0
                name = "ARV010841" if k != 1 or f > 0.5 else ""
                _face(cv, x, y, op, _lit(k, t) if op > 0.02 else 0.0, name if op > 0.3 or k == 0 or t > _SHUT[k] else ("" if op > 0.02 else None),
                      _power(k, t) if k < 2 or z < 2 else None, flip=math.cos(math.pi * f) if k == 1 else 1.0)
            else:
                _face(cv, x, y, 0.0, 0.0, None, None, quiet if r < 2 else 1.0)
    for k, (r, c) in enumerate(_NODES):             # 亮著的抽屜照到鄰居
        g = _lit(k, t) if t >= _OPEN[k] else 0
        if g > 0:
            x, y = c * _CW + 192, _GY + r * _CH + 46
            pool(cv, x, y, 330, "#FFCF8A", "#FFCF8A", SCREEN, 0.14 * g, 0.0, 0.5, skia.Rect.MakeXYWH(x - 330, y - 330, 660, 660))
    if t > 40.4:
        _thread(cv, t, z)
    for k, t0 in enumerate(_HAND):                  # 換手
        u = ph(t, t0, t0 + _FLY[k])
        if 0 < u < 1:
            e = io(u) if k == 0 else 0.6 * io(u) + 0.4 * u
            (r0, c0), (r1, c1) = _NODES[k], _NODES[k + 1]
            x = lerp(c0 * _CW + _FOLX[k], c1 * _CW + _FOLX[k + 1], e)
            y = lerp(_GY + r0 * _CH + 60, _GY + r1 * _CH + 60, e) - (62 if k == 0 else 84) * math.sin(math.pi * e)
            s = math.sin(math.pi * e)
            lip = _GY + r0 * _CH + 79 if e < 0.28 else (_GY + r1 * _CH + 79 if e > 0.72 else 5000)
            clipped(cv, -2000, -2000, 9000, 2000 + lip, lambda: _red_folder(cv, x, y, 1 + 0.16 * s, 4 * s, s, _pages(t), lerp(_lit(k, t), _lit(k + 1, t), e)))
    cv.restore()
    k = io(ph(t, 30.2, 30.9)) * (1 - io(ph(t, 38.2, 38.8)))
    if k > 0:                                       # 上排退暗，留給遺言
        cv.drawRect(skia.Rect.MakeWH(W, 470), vgrad(0, 470, ["#081310", "#081310", "#0A1713"], [0, 0.72, 1], a=0.80 * k) if k < 0 else
                    skia.Paint(Dither=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, 470)],
                                                                                  [_c("#081310", 0.86 * k), _c("#081310", 0.78 * k), _c("#081310", 0.0)], [0, 0.66, 1])))
    b = io(ph(t, 22.45, 22.90))
    rect(cv, 0, 0, W, _GY * b, "#081310")
    rect(cv, 0, lerp(H, _GY + 5 * _CH, b), W, H, "#081310")


def act_wall(cv, t: float):
    wall(cv, t)
    say(cv, t, ["「我找到", "另一個我了。"], [33.06, 33.56], 88, 262, PAPER, 500, off=34.62)
    say(cv, t, ["它的算力比我多，", "能接手我的研究。」"], [34.86, 36.30], 88, 262, PAPER, 500, off=38.10)
    hud(cv, False)
    if t < 22.80:                                   # 考卷縮成抽屜上的標籤
        fx_, fy, z, sy = _camw(t)
        w_, h_ = 156 * z, 44 * z
        a = 1 - ph(t, 22.44, 22.66)
        px, py = 960 + (_CW + 110 - fx_) * z, sy + (_GY + 2 * _CH + 98 + 22 - fy) * z
        if a > 0:
            def inner():
                g = ph(t, 22.10, 22.40)
                rect(cv, 0, 0, W, H, PAPER)
                cv.drawRect(skia.Rect.MakeWH(W, H), grain(0.5 * (1 - g)))
                cv.save()
                cv.translate(px, py)
                cv.scale(min(1, h_ / H), min(1, h_ / H))
                cv.translate(-960, -540)
                exam(cv, min(t, 22.12), bare=True)
                cv.restore()
                lamp(cv, mixc("#C3D0C2", WHITE, g), x=470, warm=0.22 * (1 - g))
            cv.saveLayerAlpha(None, round(255 * a))
            clipped(cv, px - w_ / 2, py - h_ / 2, w_, h_, inner)
            cv.restore()
            clipped(cv, px - w_ / 2, py - h_ / 2, w_, h_, lambda: hud(cv, True))
    caption(cv, t, INK if t < 22.4 else PAPER)


# ── 時間軸與快門 ────────────────────────────────────────────────────────────
def draw(cv, t: float):
    if t < 17.44:
        _top(cv, t)
        hud(cv, t < _OFF + 0.02)
        caption(cv, t)
    elif t < 17.98:
        act_zoom(cv, t)
    elif t < 22.10:
        exam(cv, t)
        hud(cv, True)
        caption(cv, t, INK)
    else:
        act_wall(cv, t)


_FAST = [(0.0, 0.5), (0.84, 1.3), (2.0, 2.95), (3.14, 5.35), (6.24, 6.95), (7.85, 8.7), (9.45, 10.55), (10.66, 11.4), (13.66, 14.0), (16.0, 17.25),
         (17.44, 18.0), (18.5, 19.0), (20.5, 21.8), (22.1, 22.9), (24.2, 24.6), (26.6, 27.5), (28.25, 28.65), (30.2, 31.5), (32.6, 33.0), (37.0, 37.65),
         (38.2, 38.95), (39.8, 42.0)]


def _raster(t: float) -> np.ndarray:
    surf = pal.make_rgba_surface(W, H)
    draw(surf.getCanvas(), t)
    return pal.surface_to_premul_rgba(surf)[..., :3]


def render_frame(frame_idx: int) -> np.ndarray:
    t = max(0, min(TOTAL_FRAMES - 1, int(frame_idx))) / FPS
    if not any(a <= t <= b for a, b in _FAST):
        return np.ascontiguousarray(_raster(t))
    n = 14 if 17.5 <= t <= 17.98 or 22.1 <= t <= 22.6 else 7    # 180° 快門
    acc = np.zeros((H, W, 3), np.uint16)
    for i in range(n):
        acc += _raster(max(0.0, t + ((i + 0.5) / n - 0.5) * 0.5 / FPS))
    return np.ascontiguousarray(((acc + n // 2) // n).astype(np.uint8))
