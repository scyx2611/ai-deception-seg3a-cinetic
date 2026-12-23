"""幕 3C「踩雷的人」：夜裡的檔案櫃，第三段（39.70s，2,382 幀 @ 60fps，全片 385.00–424.70s）。

直接接在 scenes_3b.py 的最後一格之後，沿用同一套材質、燈光、角色和規則：
- 正紅色只給從第一張紙條牽出來的線：它先分成三路，後來成了 53927 身上唯一的繩子，最後空著收回來。
- 每次轉場都有同一樣東西接過去：指揮棒 → 鐵門 → 抽屜 → 紀錄紙 → 重啟鈕 → 時鐘 → 留言。
- 全段唯一一次字級突然放大是最後那句警告（母版字幕設為隱藏的那一句）。
- 三條路在這一段只有「派出去試」，成不成要到下一段才說，所以畫面不演結果。

字幕文字與時間取自 assets/master_subs.json 第 91–100 條。需要同資料夾的 scenes_3b.py、scenes_v9.py、scenes_v8.py、palette_v7.py。
"""
from __future__ import annotations

from functools import lru_cache
import json
import math

import numpy as np
import skia

import palette_v7 as pal
import scenes_3b as b3
import scenes_v8 as v8
import scenes_v9 as v9
from scenes_3b import SHELF, WARM, _trace
from scenes_v8 import (W, H, FPS, INK, DEEP, NIGHT, G4, G3, G2, G1, PAPER, RED, fill, line, clamp, ph, io, out, pop, lerp, mixc, ring,
                       text, rrect, rect, hud, blinking, clipped, SUB_Y)
from scenes_v9 import WHITE, MUL, SCREEN, _c, _CW, _CH, _GY, bot, grain, lamp, pool, sage, sheet, soft, steel, vgrad

T0_MASTER, DUR = 385.0, 39.7
TOTAL_FRAMES = round(DUR * FPS)
YEL, BLU, VIO, MINT = "#EDBE43", "#8ABBDE", "#B9ABE3", "#9DD3B3"


# ── 字幕 ────────────────────────────────────────────────────────────────────
@lru_cache(maxsize=1)
def cues():
    with open(pal.MASTER_SUBS_PATH, encoding="utf-8") as f:
        subs = json.load(f)
    return [(a - T0_MASTER, b - T0_MASTER, s, show) for a, b, s, show in subs[91:101]]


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


def _blur_line(col, w, a, s):
    p = line(col, w, a)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, s))
    return p


def _yarn(cv, p, w=6.0, sh=0.30, off=(6, 12)):
    """紅線，帶一點落在牆上的影子。"""
    cv.save()
    cv.translate(*off)
    cv.drawPath(p, _blur_line("#04100C", w, sh, w * 0.7))
    cv.restore()
    cv.drawPath(p, line(RED, w))


def _cubic(a, c1, c2, b):
    p = skia.Path()
    p.moveTo(*a)
    p.cubicTo(*c1, *c2, *b)
    return p


# ══ 第一幕 0.00–8.25：接起指揮棒，分成三路 ═══════════════════════════════════════
_N4 = (5 * _CW, _GY + _CH)                          # 3B 最後亮著的那格抽屜
_LEAD = (232.0, SHELF - 110.0, 220.0)
_LINE_X = [2532.0, 2643.0, 2751.0, 2861.0, 2968.0, 3085.0]   # 第二幕排隊的位置
_PAL_S = [130.0, 112.0, 128.0, 112.0, 122.0, 118.0]
_PAL_0 = [486.0, 612.0, 738.0, 860.0, 980.0, 1100.0]
_PAL_1 = [540.0, 866.0, 1004.0, 1332.0, 1452.0, 1836.0]
_GO = 3.44                                          # 指揮棒落下
_PAN = (8.25, 9.02)


def _cam_a(t: float):
    a, b = (3.5 * _CW, _GY + 2.5 * _CH, 1.0, 515.0), (5.5 * _CW, _GY + 1.5 * _CH, 3.0, 500.0)
    u = io(ph(t, 0.06, 1.40))
    return lerp(a[0], b[0], u), lerp(a[1], b[1], u), math.exp(lerp(math.log(a[2]), math.log(b[2]), u)), lerp(a[3], b[3], u)


def _scr(x, y, cam):
    return 960 + (x - cam[0]) * cam[2], cam[3] + (y - cam[1]) * cam[2]


def _wall_dy(t: float) -> float:
    return 1100 * io(ph(t, 2.70, 3.30))


def _baton(cv, x, y, ang, k=1.0):
    """指揮棒：握把在 (x, y)，ang 是棒尖的方向（度）。"""
    cv.save()
    cv.translate(x, y)
    cv.rotate(ang)
    cv.scale(k, k)
    p = skia.Path()
    for i, q in enumerate([(0, -7.5), (224, -3), (230, 0), (224, 3), (0, 7.5)]):
        (p.moveTo if i == 0 else p.lineTo)(*q)
    p.close()
    cv.save()
    cv.translate(8, 12)
    cv.drawPath(p, soft("#04100C", 0.34, 6))
    cv.restore()
    cv.drawPath(p, fill("#FFF6E2"))
    cv.drawPath(p, line(mixc(PAPER, G3, 0.45), 1.4))
    rrect(cv, -34, -14, 62, 28, 14, fill(mixc(DEEP, G4, 0.55)))
    rrect(cv, -28, -11, 48, 7, 3.5, fill(G2, 0.55))
    cv.restore()


def _stage_baton(t: float):
    """站上層板以後的指揮棒：抬起、落下、再輕輕打拍子。"""
    ang = -58 - 26 * io(ph(t, 3.10, 3.36)) + 48 * io(ph(t, 3.36, _GO + 0.02)) + ring(t, _GO + 0.02, 8, 4, 6) - 14 * io(ph(t, 3.9, 4.3)) - 26 * io(ph(t, *_PAN))
    for k in (4.48, 5.40, 6.87):                    # 每點到一路，揮一下
        ang += 11 * math.sin(math.pi * ph(t, k - 0.14, k + 0.16))
    lx, ly, _ = _lead_pos(t)
    return lx + 146, ly + 6 - 84 * io(ph(t, *_PAN)), ang, 1.0


def _baton_state(t: float):
    cam = _cam_a(t)
    u = out(ph(t, 1.50, 1.92))
    x, y = _scr(_N4[0] + lerp(118, 208, io(ph(t, 1.70, 2.05))), _N4[1] + lerp(176, 44, u) - 6 * math.sin(math.pi * ph(t, 1.95, 2.3)), cam)
    ang, k = lerp(-92, -112, io(ph(t, 1.70, 2.05))) + ring(t, 1.95, 7, 4, 6), 0.36 * cam[2]
    j = io(ph(t, 2.66, 3.24))
    if j > 0:
        sx, sy, sa, sk = _stage_baton(t)
        x, y, ang, k = lerp(x, sx, j), lerp(y, sy, j) - 170 * math.sin(math.pi * j), lerp(ang, sa, j), lerp(k, sk, j)
    return x, y, ang, k


def _tip(b):
    x, y, ang, k = b
    return x + 228 * k * math.cos(math.radians(ang)), y + 228 * k * math.sin(math.radians(ang))


def _lead_pos(t: float):
    """抽屜裡 → 層板左邊 → 排隊。回傳 (x, y, s)。"""
    x, y = _scr(_N4[0] + 272, _N4[1] + 59, _cam_a(t))
    s = 104 * _cam_a(t)[2]
    j = io(ph(t, 2.62, 3.22))
    if j > 0:
        x, y, s = lerp(x, _LEAD[0], j), lerp(y, _LEAD[1], j) - 210 * math.sin(math.pi * j), lerp(s, _LEAD[2], j)
    q = io(ph(t, *_PAN))
    x = lerp(x, 2376.0, q) - 132 * io(ph(t, 11.10, 11.40)) - 170 * io(ph(t, 12.86, 13.30))
    y -= 90 * math.sin(math.pi * q) + 34 * math.sin(math.pi * ph(t, 11.10, 11.40)) + 14 * math.sin(math.pi * ph(t, _GO - 0.02, _GO + 0.26))
    y -= 40 * math.sin(math.pi * ph(t, 15.25, 15.55))
    return x, y, s


def _lead(cv, t: float):
    x, y, s = _lead_pos(t)
    if t < 0.5:
        eye, look = "happy", (0, 0)
    elif t < 1.62:
        eye, look = "dot", (-1.0, 0.35)
    elif t < 2.62:
        eye, look = ("wide" if t < 2.02 else "happy"), (-0.8, -0.3)
    elif t < 4.2:
        eye, look = "dot", (1.0, 0.0)
    elif t < 8.3:
        eye, look = "happy", (0.6, 0)
    elif t < 15.24:
        eye, look = "dot", (1.0, 0.1) if not 9.9 < t < 11.0 else (0.2, 0.1)
    else:
        eye, look = "wide", (1.0, 0.1)
    bot(cv, x, y, s, eye, look, blinking(t, 0.9) if eye == "dot" else 0, sq=ring(t, 3.22, 0.07) + ring(t, 9.02, 0.05) + ring(t, 11.40, 0.04),
        cast=(-8 * s / 104, 5 * s / 104, 0.5, 6 * s / 104) if t < 2.7 else (-30, 16, 0.28, 16))


def _wall_a(cv, t: float):
    """3B 最後一格的檔案櫃牆，鏡頭推進最後亮著的那格。"""
    tb = 42.98
    rect(cv, 0, 0, W, H, "#081310")
    cam = _cam_a(t)
    fx_, fy, z, sy = cam
    cv.save()
    cv.translate(960, sy)
    cv.scale(z, z)
    cv.translate(-fx_, -fy)
    vis = cv.getLocalClipBounds()
    lit = 1 - 0.55 * io(ph(t, 2.66, 3.0))
    for r in range(-1, 6):
        for c in range(-1, 9):
            x, y = c * _CW, _GY + r * _CH
            if not vis.intersects(skia.Rect.MakeXYWH(x - 30, y - 30, _CW + 60, _CH + 60)):
                continue
            if (r, c) == (1, 5):
                rrect(cv, x + 5, y + 5, _CW - 10, _CH - 10, 7, fill("#081813"))
                cv.save()
                cv.clipRect(skia.Rect.MakeXYWH(x + 5, y - 35, _CW - 10, _CH + 30))
                pool(cv, x + 192, y + 40, 230, WARM, WARM, skia.BlendMode.kSrcOver, 0.20 * lit, 0.0, box=skia.Rect.MakeXYWH(x + 5, y + 5, _CW - 10, _CH - 10))
                b3._red_folder(cv, x + 22, y + 60 - 5 * math.sin(math.pi * ph(t, 1.50, 1.78)), pages=b3._pages(tb))
                cv.restore()
                if t < 2.62:                        # 還在抽屜裡：畫在面板後面
                    cv.save()
                    cv.resetMatrix()
                    if t > 1.48:
                        clipped(cv, 0, 0, W, _scr(0, y + 120, cam)[1], lambda: _baton(cv, *_baton_state(t)))
                    _lead(cv, t)
                    cv.restore()
                b3._face(cv, x, y, 1.0, lit, "ARV010841", 1.0)
            elif (r, c) in b3._NODES:
                b3._face(cv, x, y, 0.0, 0.0, "ARV010841", None)
            else:
                b3._face(cv, x, y, 0.0, 0.0, None, None)
    x, y = _N4[0] + 192, _N4[1] + 46
    pool(cv, x, y, 330, "#FFCF8A", "#FFCF8A", SCREEN, 0.14 * lit, 0.0, 0.5, skia.Rect.MakeXYWH(x - 330, y - 330, 660, 660))
    for k in range(3):                              # 前三段紅線照舊；最後一段另外畫，線頭會跟著指揮棒走
        (ax, ay), (bx, by) = _knot(k), _knot(k + 1)
        d = 0.31 * (bx - ax)
        _yarn(cv, _cubic((ax, ay), (ax + d, ay + 46), (bx - d, by + 46), (bx, by)), 4.6, 0.5, (4, 9))
        cv.drawCircle(ax, ay, 8.5, fill(RED))
    cv.restore()
    rect(cv, 0, 0, W, _GY, "#081310")
    rect(cv, 0, _GY + 5 * _CH, W, H, "#081310")


def _knot(k: int):
    r, c = b3._NODES[k]
    return (c * _CW + 34, _GY + r * _CH + 92) if k == 4 else (c * _CW + _CW / 2, _GY + r * _CH + 116)


def _tail_paths(t: float):
    """最後一段紅線：上一格的把手 → 標籤旁 → 繞過資料夾上方 → 棒尖。回傳 (前半, 後半, 線寬)。"""
    cam, dy = _cam_a(t), _wall_dy(t)
    z = cam[2]
    ax, ay = _scr(*_knot(3), cam)
    bx, by = _scr(*_knot(4), cam)
    ay, by = ay + dy, by + dy
    d = 0.31 * (bx - ax)
    one = _cubic((ax, ay), (ax + d, ay + 30 * z), (bx - d, by + 46 * z), (bx, by))
    u = io(ph(t, 1.52, 1.95))
    if u <= 0:
        return one, None, 4.6 * z
    tx, ty = _tip(_baton_state(t) if t < 3.30 else _stage_baton(t))
    tx, ty = lerp(bx, tx, u), lerp(by, ty, u)
    k = u * (1 - io(ph(t, 2.62, 3.10)))             # 跳起來之後，線自然垂直
    two = _cubic((bx, by), (bx - 42 * z * k, by - 62 * z * k), (tx - 70 * z * k, ty - 34 * z * k), (tx, ty))
    return one, two, lerp(4.6 * z, 6.5, io(ph(t, 2.7, 3.3)))


def chrome(cv, t: float):
    """章節標與字幕：壓在紀錄紙上的部分用深色，其他用淺色。"""
    fx_, fy, z, sy = _camv(t)
    p = skia.Rect.MakeXYWH(960 + (_AX + _PG[0] - fx_) * z, sy + (_AY + _PG[1] - fy) * z, _PG[2] * z, _PG[3] * z)
    if not 29.30 < t < 33.10:
        hud(cv, False)
        caption(cv, t)
        return
    for op, light in ((skia.ClipOp.kDifference, False), (skia.ClipOp.kIntersect, True)):
        cv.save()
        cv.clipRect(p, op, True)
        hud(cv, light)
        caption(cv, t, INK if light else PAPER)
        cv.restore()


def _tail(cv, t: float):
    one, two, w = _tail_paths(t)
    z = _cam_a(t)[2]
    if _wall_dy(t) < 1000:
        _yarn(cv, one, w, 0.4, (4 * z, 9 * z))
        x, y = _scr(*_knot(3), _cam_a(t))
        cv.drawCircle(x, y + _wall_dy(t), 8.5 * z, fill(RED))
    if two:
        _yarn(cv, two if t < 3.12 else _trace_tail(two, 1 - ph(t, 3.12, 3.42)), w, 0.4, (2.5 * z, 5 * z))


# 三條路：題目、紀錄、評分器
_TOP = [(700.0, 520.0), (1168.0, 466.0), (1644.0, 452.0)]


def _s_task(cv, t: float):
    x, y, w, h = 550.0, 520.0, 300.0, SHELF - 520.0
    rrect(cv, x + 16, y + 18, w, h - 14, 10, soft("#062019", 0.32, 20))
    sheet(cv, x, y, w, h, PAPER, 9, 0.2, 10, 6)
    text(cv, "題目", 76, x + w / 2, y + 78, INK, 1, 600, align=0.5, mid=True)
    for i, q in enumerate((228, 200, 228, 120)):
        rrect(cv, x + 36, y + 148 + 42 * i, q, 14, 7, fill(INK, 0.30))
    u = ph(t, 4.64, 5.02)                           # 改題目：一筆劃過去
    if u > 0:
        p = _cubic((x + 40, y + 104), (x + 110, y + 96), (x + 180, y + 66), (x + 262, y + 50))
        cv.drawPath(_trace(p, u), line(INK, 11))


def _rows(seed: int, n: int):
    rng = np.random.default_rng(seed)
    o = []
    for _ in range(n):
        x, r = 0.0, []
        end = rng.uniform(0.62, 1.0)
        while x < end - 0.05:
            q = float(rng.uniform(0.07, 0.24))
            r.append((x, min(q, end - x)))
            x += q + 0.030
        o.append(r)
    return o


_R2 = _rows(7, 6)


def _s_log(cv, t: float):
    x, w, y0 = 1023.0, 290.0, 466.0
    rrect(cv, x + 16, y0 + 40, w, SHELF - y0 - 50, 8, soft("#062019", 0.32, 20))
    sheet(cv, x, y0 + 16, w, SHELF - y0 - 34, PAPER, 5, 0.2, 10, 6)
    steel(cv, x - 26, y0, w + 52, 46, G4, r=23)
    text(cv, "紀錄", 58, x + w / 2, y0 + 104, INK, 1, 600, align=0.5, mid=True)
    for i, row in enumerate(_R2):
        yy = y0 + 160 + 40 * i
        a = 1 - 0.80 * ph(t, 5.62 + 0.10 * abs(i - 2), 6.10 + 0.10 * abs(i - 2)) if i in (1, 2, 3) else 1.0
        rrect(cv, x + 28, yy, 26, 13, 4, fill(G3, 0.8 * a))
        for q, ln in row:
            rrect(cv, x + 68 + q * 190, yy, ln * 190, 13, 5, fill(INK, 0.42 * a))


def _s_grader(cv, t: float):
    cv.save()
    cv.translate(1644, SHELF)
    cv.scale(0.80, 0.80)
    cv.translate(-1570, -SHELF)
    b3._grader(cv, 10.0 + ph(t, 7.28, 7.42))        # 孔還是空的，燈卻綠了
    cv.restore()


def _pencil(cv, x, y, ang, k=1.0):
    """筆尖在 (x, y)。"""
    cv.save()
    cv.translate(x, y)
    cv.rotate(ang)
    cv.scale(k, k)
    rrect(cv, 40, -8, 224, 44, 8, soft("#04100C", 0.26, 10))
    p = skia.Path()
    for i, q in enumerate([(0, 0), (52, -21), (52, 21)]):
        (p.moveTo if i == 0 else p.lineTo)(*q)
    p.close()
    cv.drawPath(p, fill("#F4DDB6"))
    q = skia.Path()
    for i, c in enumerate([(0, 0), (19, -7.6), (19, 7.6)]):
        (q.moveTo if i == 0 else q.lineTo)(*c)
    q.close()
    cv.drawPath(q, fill(INK))
    rect(cv, 52, -21, 176, 42, YEL)
    rect(cv, 52, -21, 176, 13, mixc(YEL, WHITE, 0.35))
    rect(cv, 52, 8, 176, 13, mixc(YEL, INK, 0.16))
    rect(cv, 228, -21, 20, 42, mixc(G1, INK, 0.15))
    rrect(cv, 244, -20, 28, 40, 9, fill(mixc(BLU, WHITE, 0.2)))
    cv.restore()


def _eraser(cv, x, y, ang, k=1.0):
    cv.save()
    cv.translate(x, y)
    cv.rotate(ang)
    cv.scale(k, k)
    rrect(cv, -78, -26, 164, 76, 16, soft("#04100C", 0.30, 12))
    rrect(cv, -84, -38, 168, 76, 14, vgrad(-38, 38, [WHITE, mixc(PAPER, G1, 0.35)]))
    rect(cv, -40, -38, 124, 76, BLU)
    rrect(cv, 60, -38, 24, 76, 10, fill(BLU))
    rect(cv, -40, -38, 112, 20, mixc(BLU, WHITE, 0.35))
    rect(cv, -40, 18, 112, 20, mixc(BLU, INK, 0.12))
    cv.restore()


def _bar(cv, x, y, ang, k=1.0):
    """操偶用的十字木架。"""
    cv.save()
    cv.translate(x, y)
    cv.rotate(ang)
    cv.scale(k, k)
    rrect(cv, -112, 2, 236, 26, 12, soft("#04100C", 0.30, 10))
    rrect(cv, -118, -13, 236, 26, 12, fill("#C99A62"))
    rrect(cv, -114, -11, 228, 8, 4, fill("#E8C08C"))
    rrect(cv, -14, -30, 28, 60, 11, fill("#B58248"))
    rrect(cv, -10, -28, 20, 9, 4, fill("#E8C08C"))
    cv.restore()


def _tools(cv, t: float):
    """三樣工具：先各自上工，之後跟著大家去排隊。"""
    q = io(ph(t, *_PAN))
    bob = lambda i: 7 * math.sin(t * 2.2 + i * 1.9)
    back = -132 * io(ph(t, 11.10, 11.40))
    up = 26 * math.sin(math.pi * ph(t, 9.42, 9.80))
    # 鉛筆
    u = io(ph(t, 4.18, 4.60))
    if u > 0:
        w = ph(t, 4.64, 5.02)
        x = lerp(980, 590 + 222 * w, u)
        y = lerp(300, 624 - 54 * w, u) - 26 * io(ph(t, 5.02, 5.30))
        x, y = lerp(x, _LINE_X[1] - 34 + back, q), lerp(y, 744 + bob(0) - up, q) - 120 * math.sin(math.pi * q)
        cv.save()
        if u < 1:
            cv.saveLayerAlpha(None, round(255 * ph(u, 0, 0.3)))
        _pencil(cv, x, y, lerp(-52, -20, q), lerp(1, 0.56, q))
        if u < 1:
            cv.restore()
        cv.restore()
    # 橡皮擦
    u = io(ph(t, 5.08, 5.48))
    if u > 0:
        rub = 46 * math.sin((t - 5.5) * 17) * ph(t, 5.5, 5.62) * (1 - ph(t, 6.12, 6.26))
        x, y = lerp(1420, 1176 + rub, u), lerp(330, 712, u) - 30 * io(ph(t, 6.26, 6.5))
        x, y = lerp(x, _LINE_X[3] - 14 + back, q), lerp(y, 722 + bob(1) - up, q) - 150 * math.sin(math.pi * q)
        if u < 1:
            cv.saveLayerAlpha(None, round(255 * ph(u, 0, 0.3)))
        _eraser(cv, x, y, lerp(-8, 6, q) + rub * 0.06, lerp(1, 0.62, q))
        if u < 1:
            cv.restore()
    # 木架與兩條操偶線
    u = io(ph(t, 6.30, 6.80))
    if u > 0:
        tug = 20 * math.sin(math.pi * ph(t, 6.86, 7.12)) - 20 * math.sin(math.pi * ph(t, 7.12, 7.46))
        x, y, ang = 1690.0, lerp(300, 394, u) - 0.4 * abs(tug), tug * 0.55
        gone = ph(t, 7.95, 8.20)
        if gone < 1:
            for sx, (ex, ey) in ((-96, (1514, 456)), (96, (1758, 492))):
                g = math.radians(ang)
                hx, hy = x + sx * math.cos(g), y + sx * math.sin(g)
                cv.drawLine(hx, hy, ex, ey, line(mixc(INK, G4, 0.3), 3.4, 0.85 * ph(u, 0.55, 0.95) * (1 - gone)))
        x, y = lerp(x, _LINE_X[4] + back + 22, q), lerp(y, 728 + bob(2) - up, q) - 110 * math.sin(math.pi * q)
        if u < 1:
            cv.saveLayerAlpha(None, round(255 * ph(u, 0, 0.4)))
        _bar(cv, x, y, ang + lerp(0, -6, q), lerp(1, 0.52, q))
        if u < 1:
            cv.restore()


def _routes(cv, t: float):
    """棒子一落，紅線分成三路。"""
    if t < _GO:
        return
    tx, ty = _tip(_stage_baton(t))
    off = ph(t, 8.10, 8.32)
    for i, (x, y) in enumerate(_TOP):
        u = io(ph(t, _GO + 0.03 * i, _GO + 0.44 + 0.05 * i))
        if u <= 0 or off >= 1:
            continue
        lift = (70, 90, 230)[i]
        if i == 2:
            j = io(ph(t, 6.30, 6.80))
            x, y = lerp(x, 1690, j), lerp(y, 368, j)
        p = _cubic((tx, ty), (lerp(tx, x, 0.25), min(ty, y) - lift), (lerp(tx, x, 0.86), min(ty, y) - lift * 0.8), (x, y))
        if off > 0:                                 # 收線：從終點往回縮
            u = 1 - io(off)
        _yarn(cv, _trace(p, u), 6.5)
        if u >= 1:
            cv.drawCircle(x, y, 11 * pop(ph(t, _GO + 0.44 + 0.05 * i, _GO + 0.66 + 0.05 * i)), fill(RED))


def _pals(cv, t: float):
    q0 = [io(ph(t, 8.25 + 0.02 * i, 8.96 + 0.02 * i)) for i in range(6)]
    for i in (range(6) if t < 8.6 else range(5, -1, -1)):   # 排隊時後面的疊在前面，眼睛才不會被擋住
        s = _PAL_S[i]
        rise = pop(ph(t, 2.96 + 0.05 * i, 3.30 + 0.05 * i))
        if rise <= 0:
            continue
        a, b = _GO + 0.06 * (i // 2) + 0.03 * (i % 2), 0.46
        u = io(ph(t, a, a + b))
        front = i == 5
        x = lerp(lerp(_PAL_0[i], _PAL_1[i], u), _LINE_X[i], q0[i])
        y = SHELF - s / 2 + (1 - rise) * 240 - (150 + 24 * i) * math.sin(math.pi * u) - (120 + 16 * (i % 3)) * math.sin(math.pi * q0[i])
        if not front:                               # 大家不約而同退後一步
            k = io(ph(t, 11.10 + 0.015 * i, 11.40 + 0.015 * i))
            x -= 132 * k
            y -= 30 * math.sin(math.pi * k)
        y -= (46 if front else 34) * math.sin(math.pi * ph(t, 15.24 + 0.02 * i, 15.54 + 0.02 * i))
        x -= 16 * io(ph(t, 16.42, 16.9))
        st = i // 2
        if t < a:
            eye, look = "dot", (-1.0, -0.3)
        elif t < 8.3:
            t1 = (4.40, 5.40, 6.60)[st]
            eye = "happy" if t1 < t < t1 + 1.5 or t > 7.4 else "dot"
            look = (0.9 if i % 2 == 0 else -0.9, -0.5)
        elif t < 9.3:
            eye, look = "dot", (1.0, 0.1)
        elif t < 9.95:
            eye, look = "dot", (0.0, -1.0) if i in (1, 3, 4) else (0.4, -0.7)
        elif t < 11.05:                             # 你看我、我看你
            eye, look = "dot", ((1.0 if (i + int((t - 9.95) / 0.38)) % 2 else -1.0), 0.0)
        elif t < 15.24:
            eye, look = "dot", (1.0, 0.0)
            if front:
                if t < 11.52:
                    look = (1.0, 0.1)
                elif t < 12.10:
                    eye, look = "wide", (-1.0, 0.0)
                elif t < 12.42:
                    eye = "worry"
                elif t < 13.4:
                    eye, look = "dot", (1.0, 0.2)
                else:
                    eye, look = "worry" if t > 14.3 else "dot", (1.0, 0.2)
            elif t > 14.3:
                eye = "worry"
        else:
            eye, look = "wide", (1.0, 0.1)
        clipped(cv, x - 400, -400, 900, SHELF + 400, lambda: bot(cv, x, y, s, eye, look, blinking(t, i * 0.6) if eye == "dot" else 0,
                                                                 sq=ring(t, a + b, 0.06) + ring(t, 8.96 + 0.02 * i, 0.05), cast=(-22, 13, 0.27, 13)))


# ══ 第二幕 8.25–19.2：總得有人先踩雷 ═══════════════════════════════════════════
_PADS = [3420.0, 3690.0, 3960.0]
_DOOR = (3180.0, SHELF - (_CH - 5) * 1.25, 1.25)
_SLAM = 15.24
_ZB = (1.42, 2990.0)                               # 第二幕鏡頭：倍率、中央對到的 x


def _pads(cv, t: float):
    """看不出差別的踏板。踩下去才知道。"""
    for i, x in enumerate(_PADS):
        sink = 15 * out(ph(t, 13.32, 13.38)) if i == 0 else 0
        y = SHELF - 24 + sink
        rrect(cv, x - 108, SHELF - 6, 216, 12, 3, soft("#04100C", 0.5, 5))
        clipped(cv, x - 130, y - 6, 260, SHELF - y + 6, lambda: steel(cv, x - 108, y, 216, 34, mixc(G3, G4, 0.4), r=7))
        if i == 0:
            k = ph(t, 13.34, 13.40)
            for f in (14.26, 14.52, 14.78):         # 燈閃三下
                k *= 1 - 0.85 * math.sin(math.pi * ph(t, f, f + 0.17))
            k *= 1 - ph(t, _SLAM, _SLAM + 0.02)
            if k > 0:
                rrect(cv, x - 92, y + 4, 184, 5, 2.5, fill(WARM, k))
                pool(cv, x, y + 4, 190, WARM, WARM, SCREEN, 0.34 * k, 0.0, 0.4, skia.Rect.MakeXYWH(x - 190, y - 186, 380, 190))


def _doll(cv, t: float):
    """紙娃娃替身：假旗標剩下的紙剪的。"""
    if not 12.42 < t < _SLAM + 0.04:
        return
    u, j = pop(ph(t, 12.42, 12.74)), io(ph(t, 12.96, 13.34))
    x = lerp(3222, _PADS[0], j)
    sink = 15 * out(ph(t, 13.32, 13.38))
    y = lerp(SHELF, SHELF - 24 + sink, j) - 110 * math.sin(math.pi * j)
    cv.save()
    cv.translate(x, y)
    cv.rotate(5 * math.sin(math.pi * j) + ring(t, 13.34, 5, 4, 5) + 1.6 * math.sin(t * 21) * ph(t, 14.26, 14.5))
    cv.scale(clamp(u) * 1.0 if u < 1 else 1.0, u)
    s = 118.0
    rrect(cv, -s / 2 + 8, -s + 10, s, s - 8, 26, soft("#04100C", 0.28, 9))
    rrect(cv, -s / 2, -s, s, s, 26, fill(PAPER))
    rrect(cv, -s / 2, -s, s, s, 26, grain(0.45))
    d = line(mixc(INK, G2, 0.35), 2.6, 0.8)
    d.setPathEffect(skia.DashPathEffect.Make([9, 7], 0))
    rrect(cv, -s / 2 + 7, -s + 7, s - 14, s - 14, 20, d)
    for sd in (-1, 1):
        cv.drawCircle(sd * 21 + 5, -s * 0.50, 7.5, line(INK, 4))
    cv.restore()


def _door_y(t: float) -> float:
    """鐵門離地多高。"""
    if t < _SLAM:
        return 960 * (1 - ph(t, 14.94, _SLAM) ** 2.0)
    return 176 * io(ph(t, 16.32, 16.78)) * (1 - ph(t, 17.92, 18.24) ** 2.2)


def _door_lit(t: float) -> float:
    return lerp(1.0, 0.10, ph(t, _SLAM, _SLAM + 0.06))


def _door(cv, t: float):
    x, y, k = _DOOR
    h = _door_y(t)
    if h > 900:
        return
    cv.save()
    cv.translate(x, y - h)
    cv.scale(k, k)
    rrect(cv, 14, 14, _CW - 18, _CH - 18, 8, soft("#020806", 0.45, 10))
    rrect(cv, 5, 5, _CW - 10, _CH - 10, 7, fill("#04100C"))
    b3._face(cv, 0, 0, 0.0, _door_lit(t), "", None)
    cv.restore()


def _camv(t: float):
    """第三幕檔案櫃的鏡頭；18.45 起第二幕的鏡頭由它反推，鐵門與抽屜完全重疊。"""
    X, Y, k = 960 + (_DOOR[0] - _ZB[1]) * _ZB[0], SHELF + (_DOOR[1] - SHELF) * _ZB[0], _DOOR[2] * _ZB[0]
    m = (2 * _CW - (X - 960) / k, _GY + 2 * _CH - (Y - 515) / k, k, 515.0)
    one, two = (2.5 * _CW, _GY + 2.5 * _CH, 3.30, 515.0), (3 * _CW, _GY + 2.5 * _CH, 2.35, 515.0)
    page = (_AX + _PG[0] + _PG[2] / 2, _AY + _PG[1] + _PG[3] / 2, 1980 / _PG[2], 540.0)
    near = (3 * _CW + 46, _GY + 2.5 * _CH, 2.95, 515.0)
    btn = (_AX + _BTN[0], _AY + _BTN[1], 9.0, 515.0)
    cam = m
    for q, a, b in ((one, 18.45, 19.45), (two, 23.70, 24.32), (page, 29.30, 30.08), (near, 32.42, 33.10), (btn, 34.12, 34.74)):
        u = io(ph(t, a, b))
        cam = (lerp(cam[0], q[0], u), lerp(cam[1], q[1], u), math.exp(lerp(math.log(cam[2]), math.log(q[2]), u)), lerp(cam[3], q[3], u))
    return cam


def _cam_s(t: float):
    """層板場景的鏡頭：(倍率, 畫面中央對到的 x, 層板在畫面上的 y)。"""
    if t >= 18.45:
        fx_, fy, z, sy = _camv(t)
        k = _DOOR[2]
        X, Y = 960 + (2 * _CW - fx_) * z, sy + (_GY + 2 * _CH - fy) * z
        zs = z / k
        return zs, _DOOR[0] - (X - 960) / zs, Y + (SHELF - _DOOR[1]) * zs
    z, x = 1.0, 960.0
    for z1, x1, a, b in ((1.52, 742, 4.10, 4.58), (1.52, 1180, 5.04, 5.48), (1.52, 1600, 6.24, 6.78), (_ZB[0], 2872, 8.22, 9.04), (*_ZB, 12.86, 13.30)):
        u = io(ph(t, a, b))
        z, x = math.exp(lerp(math.log(z), math.log(z1), u)), lerp(x, x1, u)
    return z, x, SHELF + ring(t, _SLAM, 9, 9, 9) + ring(t, 18.24, 6, 9, 9) * (1 - ph(t, 18.36, 18.45))


def _stage(cv, t: float):
    """層板上的世界：三條路，往右是踏板。"""
    z, cx, ys = _cam_s(t)
    sage(cv)

    def world(fn):
        cv.save()
        cv.translate(960, ys)
        cv.scale(z, z)
        cv.translate(-cx, -SHELF)
        fn(cv, t)
        cv.restore()
    cv.save()
    cv.translate(0, ys - SHELF)
    v9._shelf(cv)
    cv.restore()
    if t < 9.1:
        cv.save()
        world(_s_task)
        world(_s_log)
        world(_s_grader)
        cv.restore()
    if t > 8.2:
        world(_pads)
        world(_doll)
    world(_pals)
    if t > 3.30:
        world(_lead)
        world(lambda c, tt: _baton(c, *_stage_baton(tt)))
    if t > 3.9:
        world(_tools)
    lamp(cv)
    k = ph(t, _SLAM, _SLAM + 0.06)
    if k > 0:                                       # 門一落，燈也滅了
        pool(cv, 1330, 770, 900, mixc(WHITE, "#8DA396", k), mixc(WHITE, "#1A2A24", k), MUL, mid=0.42)
    if t > 14.9:
        world(_door)
    if t > 3.30:
        world(_routes)


def _stage_in(cv, t: float):
    """0.00–3.30：檔案櫃牆往下退，接棒的新成員帶著指揮棒跳上層板。"""
    dy = _wall_dy(t)
    if dy > 0:
        _stage(cv, t)
    if dy < 1100:
        cv.save()
        cv.translate(0, dy)
        cv.clipRect(skia.Rect.MakeWH(W, H))
        _wall_a(cv, t)
        cv.restore()
    if t < 2.62:
        _tail(cv, t)
    else:                                           # 跳到最上層；燈光逐漸換成層板那邊的燈
        j = io(ph(t, 2.80, 3.22))
        if t >= 2.86:                               # 跳起來以後，線在它身後
            _tail(cv, t)
        cv.saveLayer(None, None)
        _baton(cv, *_baton_state(t))
        _lead(cv, t)
        pool(cv, 1450.0, 90.0, 2100.0, WHITE, mixc(WHITE, "#A9C3B6", j), skia.BlendMode.kModulate)
        cv.restore()
        x, y, s = _lead_pos(t)
        p = skia.Path()
        p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - s / 2, y - s / 2, s, s), s * 0.27, s * 0.27))
        cv.save()
        cv.clipPath(p, skia.ClipOp.kIntersect, True)
        lamp(cv, WHITE, warm=0.26 * j)
        cv.restore()
        if t < 2.86:                                # 下半身還沒離開抽屜，面板要擋在前面
            cam = _cam_a(t)
            cv.save()
            cv.translate(960, cam[3] + dy)
            cv.scale(cam[2], cam[2])
            cv.translate(-cam[0], -cam[1])
            lit = 1 - 0.55 * io(ph(t, 2.66, 3.0))
            q = skia.Path()
            q.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(_N4[0] + 5, _N4[1] + 79, _CW - 10, _CH - 84), 7, 7))
            cv.clipPath(q, skia.ClipOp.kIntersect, True)
            b3._face(cv, *_N4, 1.0, lit, "ARV010841", 1.0)
            pool(cv, _N4[0] + 192, _N4[1] + 46, 330, "#FFCF8A", "#FFCF8A", SCREEN, 0.14 * lit, 0.0, 0.5,
                 skia.Rect.MakeXYWH(_N4[0] - 138, _N4[1] - 284, 660, 660))
            cv.restore()
            _tail(cv, t)


# ══ 第三幕 18.45–35.6：53927 的抽屜 ═══════════════════════════════════════════
_AX, _AY = 2 * _CW, _GY + 2 * _CH                   # 53927
_BX = 3 * _CW                                       # 同伴
_PG = (206.0, -10.0, 150.0, 84.375)                 # 紀錄紙，剛好是縮小的整個畫面
_BTN = (292.0, 120.0, 25.0)
_OUT = 28.42                                        # 燈滅
_PRESS = 27.62


def _lit_a(t: float) -> float:
    v = lerp(0.10, 1.0, out(ph(t, 19.52, 19.80)))
    if t > _PRESS:
        v *= 1 - 0.10 * math.sin((t - _PRESS) * 26) * ph(t, _PRESS, _PRESS + 0.2)
    return v * (1 - ph(t, _OUT, _OUT + 0.05))


def _lit_b(t: float) -> float:
    return 0.86 * out(ph(t, 23.92, 24.12)) * (1 - 0.18 * ph(t, _OUT, _OUT + 0.1))


_R3 = _rows(53927, 30)
_ROW = 126.0


def _log_pos(t: float) -> float:
    """已經印出幾列（小數是這一列印到哪裡）。燈一滅就停住。"""
    return 3.0 + (min(t, _OUT) - 19.9) / 1.02 if t > 19.9 else 3.0


def _log(cv, t: float):
    """53927 的紀錄，1920×1080 的整頁；平常縮在抽屜裡。"""
    rect(cv, 0, 0, W, H, PAPER)
    cv.drawRect(skia.Rect.MakeWH(W, H), grain(0.5))
    n = _log_pos(t)
    k, f = int(n), n - int(n)
    drift = 980 * io(ph(t, 31.30, 32.34))
    top = 700 - _ROW * (k - 1 + io(ph(f, 0.0, 0.22))) - drift
    for i in range(k + 1):
        y = top + _ROW * i
        if not -60 < y < H:
            continue
        w = 1.0 if i < k else ph(f, 0.22, 1.0)
        a = ph(y, 100, 170)
        if w <= 0 or a <= 0:
            continue
        rrect(cv, 240, y, 118, 40, 9, fill(G3, 0.85 * a))
        for q, ln in _R3[i]:
            e = min(q + ln, w)
            if e > q:
                rrect(cv, 420 + q * 1240, y, (e - q) * 1240, 40, 9, fill(INK, 0.62 * a))
    y, w = top + _ROW * k, min(ph(f, 0.22, 1.0), sum(_R3[k][-1]))   # 游標緊跟著最後一個字
    on = (t < _OUT and math.sin(t * 9) > -0.3) or (_OUT <= t < 30.74 and int((t - _OUT) / 0.29) % 2 == 0)
    if on and y > -60:                              # 游標又閃了幾下，然後不閃了
        rrect(cv, 420 + w * 1240 + 16, y - 6, 26, 52, 5, fill(INK))


def _page(cv, t: float):
    x, y, w, h = _AX + _PG[0], _AY + _PG[1], _PG[2], _PG[3]
    rise = pop(ph(t, 19.62, 19.92))
    if rise <= 0:
        return
    near = io(ph(t, 29.36, 30.06)) * (1 - io(ph(t, 32.42, 33.06)))
    y += (1 - rise) * 95
    cv.save()
    cv.clipRect(skia.Rect.MakeXYWH(_AX, _AY - 60, _CW, 60 + 79))
    rrect(cv, x + 3, y + 5, w, h, 2.5, soft("#020806", 0.5, 5))
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 2.2, 2.2))
    cv.clipPath(p, skia.ClipOp.kIntersect, True)
    cv.save()
    cv.translate(x, y)
    cv.scale(w / W, w / W)
    _log(cv, t)
    if near > 0:
        pool(cv, 1000, 560, 1500, WHITE, mixc(WHITE, "#AFC0B4", near), MUL, mid=0.5)
    cv.restore()
    v = lerp(_lit_a(t), 1.0, near)
    if v < 1:
        cv.drawRect(skia.Rect.MakeXYWH(x, y, w, h), skia.Paint(Color=_c(mixc("#33473F", WHITE, v)), BlendMode=MUL))
    cv.restore()


def _button(cv, t: float):
    """重啟鈕：53927 想知道按下去會怎樣。"""
    x, y, r = _AX + _BTN[0], _AY + _BTN[1], _BTN[2]
    a = ph(t, 19.66, 19.86)
    if a <= 0:
        return
    lit = _lit_a(t)
    down = 1.0 if _PRESS <= t < _OUT + 0.2 else 0.0
    cv.drawCircle(x, y, r + 3, fill("#04100C", 0.55 * a))
    cv.drawCircle(x, y, r, fill(mixc("#1B332B", mixc(G3, G4, 0.3), lit), a))
    cv.drawCircle(x, y - (0 if down else 1.8), r - 2.5, fill(mixc("#24403A", mixc(G2, G3, 0.35 + 0.35 * down), lit), a))
    glow = (0.5 + 0.5 * math.sin((t - 23.2) * 7)) * ph(t, 23.0, 23.3) * (1 - ph(t, 24.2, 24.6)) if t < _PRESS else 1.0 - ph(t, _OUT, _OUT + 0.05)
    c = mixc(mixc("#5A756A", PAPER, lit), WARM, glow)
    box, g = skia.Rect.MakeXYWH(x - 12, y - 13.8, 24, 24), 0.0
    if t > _PRESS:
        g = 300 * io(ph(t, _PRESS + 0.05, _OUT)) if t < _OUT else 0
    p = skia.Path()
    p.addArc(box, -50, 290)
    cv.save()
    cv.rotate(g, x, y - 1.8)
    cv.drawPath(p, line(c, 3.4, a))
    q = skia.Path()
    e = math.radians(-120)
    ex, ey = x + 12 * math.cos(e), y - 1.8 + 12 * math.sin(e)
    for i, (dx, dy) in enumerate([(-1.5, -7.0), (8.2, -0.4), (-2.0, 5.2)]):
        (q.moveTo if i == 0 else q.lineTo)(ex + dx, ey + dy)
    q.close()
    cv.drawPath(q, fill(c, a))
    cv.restore()
    if t > _PRESS and t < _OUT:                     # 外圈的燈跑一圈，差一點跑完
        o = skia.Path()
        o.addArc(skia.Rect.MakeXYWH(x - r - 6, y - r - 6, 2 * r + 12, 2 * r + 12), -90, 296 * ph(t, _PRESS + 0.05, _OUT))
        cv.drawPath(o, _blur_line(WARM, 7, 0.5, 4))
        cv.drawPath(o, line(WARM, 3.4))


def _bot_a(cv, t: float):
    y = _AY + 59
    if t < 20.9:
        eye, look = "dot", (0.9, 0.1)
    elif t < 21.8:
        eye, look = "happy", (0, 0)
    elif t < 23.9:
        eye, look = ("dot" if t < 23.2 else "wide"), (1.0, 1.0)
    elif t < 25.2:
        eye, look = "dot", (1.0, 0.0)
    elif t < 27.2:
        eye, look = "happy", (0.8, 0)
    elif t < _OUT:
        eye, look = ("dot" if t < _PRESS else "wide"), (1.0, 1.0)
    else:
        eye, look = "shut", (0, 0)
    y -= 12 * math.sin(math.pi * ph(t, 21.84, 22.10)) + 20 * math.sin(math.pi * ph(t, 27.34, _PRESS)) - 5 * math.sin(math.pi * ph(t, _PRESS, _PRESS + 0.2))
    y += 118 * (1 - pop(ph(t, 19.56, 19.90))) + 130 * ph(t, _OUT + 0.10, _OUT + 0.62) ** 1.6
    y -= 5 * math.sin(math.pi * ph(t, 26.45, 26.75))
    if t < 29.4:
        bot(cv, _AX + 108, y, 104, eye, look, blinking(t, 0.3, 3.1) if eye == "dot" else 0, sq=ring(t, 19.8, 0.05) + ring(t, _PRESS, 0.08), cast=(-8, 5, 0.5, 6))


def _bots_b(cv, t: float):
    op = pop(ph(t, 23.92, 24.26))
    for i, (dx, s, off) in enumerate(((118, 98, 0.0), (250, 88, 0.05))):
        y = _AY + 79 - s * 0.18
        if t < 25.2:
            eye, look = "dot", (-1.0, 0.0)
        elif t < 27.4:
            eye, look = ("happy" if 26.3 < t < 27.3 else "dot"), (-1.0, 0.0)
        elif t < _OUT:
            eye, look = "dot", (-1.0, 0.2)
        elif t < 33.0:
            eye, look = "wide", (-1.0, 0.0)
        elif t < 33.56:
            eye, look = "dot", (-1.0, 0.3)
        else:
            eye, look = "worry", (-1.0 if i == 0 else -1.0, 0.9)
        y -= 6 * math.sin(math.pi * ph(t, 26.50 + off, 26.80 + off)) + 8 * math.sin(math.pi * ph(t, _OUT + 0.02 + off, _OUT + 0.3 + off))
        bot(cv, _BX + dx, y + 120 * (1 - op), s, eye, look, blinking(t, 0.8 * i, 2.9) if eye == "dot" else 0, sq=ring(t, 24.16, 0.05), cast=(8, 5, 0.5, 6))


def _cell(cv, t: float, who: str):
    x, op = (_AX, pop(ph(t, 19.52, 19.86))) if who == "a" else (_BX, pop(ph(t, 23.92, 24.26)))
    lit = _lit_a(t) if who == "a" else _lit_b(t)
    y = _AY
    if op > 0.02:
        x0, y0, w, h = x + 5, y + 5, _CW - 10, _CH - 10
        rrect(cv, x0, y0, w, h, 7, fill("#081813"))
        cv.save()
        cv.clipRect(skia.Rect.MakeXYWH(x0, y0 - 40, w, h + 40))
        pool(cv, x + 192, y + 40, 230, WARM, WARM, skia.BlendMode.kSrcOver, 0.20 * lit, 0.0, box=skia.Rect.MakeXYWH(x0, y0, w, h))
        (_bot_a if who == "a" else _bots_b)(cv, t)
        if lit < 1:
            cv.drawRect(skia.Rect.MakeXYWH(x0, y0, w, h), skia.Paint(Color=_c(mixc("#22332D", WHITE, lit)), BlendMode=MUL))
        cv.restore()
        if who == "a":
            _page(cv, t)
    if who == "a":
        f = ph(t, 20.80, 21.06)
        b3._face(cv, x, y, op, lit if op > 0.02 else _door_lit(t), "53927" if f > 0.5 else "", None, flip=math.cos(math.pi * f))
        _button(cv, t)
    else:
        b3._face(cv, x, y, op, lit, "" if op > 0.02 else None, None)
        for i, (q, ln) in enumerate(((48, 34), (90, 48), (146, 26))):   # 標籤上有字，但不是這一段的重點
            rrect(cv, x + q, y + 116, ln, 8, 4, fill(INK, 0.42 * ph(op, 0.7, 1.0) * lit))


def _lifeline(cv, t: float):
    """同伴拋過去的紅線：說好了，試完就回來。"""
    if t < 24.42:
        return
    bx, by = _BX + 17.0, _AY + 85.0
    ax, ay = _AX + 172.0, _AY + 85.0
    u = io(ph(t, 24.42, 24.84))
    if t < 33.02:
        sag = 11 - 12 * math.sin(math.pi * ph(t, 26.45, 26.85)) + 44 * io(ph(t, _OUT + 0.15, _OUT + 0.7))
        q = _cubic((bx, by), (bx - 60, by + sag), (ax + 70, ay + sag), (ax, ay))
        _yarn(cv, _trace(q, u), 4.4, 0.5, (3, 7))
        if u >= 1:
            cv.drawCircle(ax, ay, 6.5, fill(RED))
    else:                                           # 線收回來，另一頭是空的
        e = out(ph(t, 33.02, 33.52))
        g = math.radians(90 + 58 * (1 - ph(t, 33.3, 33.6)) * (1 - e) + ring(t, 33.46, 26, 1.7, 2.6))
        hx, hy = bx + 62 * math.cos(g), by + 62 * math.sin(g)
        x, y = lerp(ax, hx, e), lerp(ay, hy, e) + 26 * math.sin(math.pi * e)
        q = _cubic((bx, by), (lerp(bx - 60, bx, e), by + lerp(55, 18, e)), (lerp(ax + 70, hx, e), lerp(ay + 55, hy - 20, e)), (x, y))
        _yarn(cv, q, 4.4, 0.5, (3, 7))
        for d in (-0.5, 0.0, 0.5):                  # 散開的線頭
            cv.drawLine(x, y, x + 9 * math.cos(g + d), y + 9 * math.sin(g + d), line(RED, 1.7))
    cv.drawCircle(bx, by, 6.5, fill(RED))


def vault(cv, t: float):
    rect(cv, 0, 0, W, H, "#081310")
    fx_, fy, z, sy = _camv(t)
    cv.save()
    cv.translate(960, sy)
    cv.scale(z, z)
    cv.translate(-fx_, -fy)
    vis = cv.getLocalClipBounds()
    for r in range(-3, 9):
        for c in range(-3, 10):
            x, y = c * _CW, _GY + r * _CH
            if (r, c) in ((2, 2), (2, 3)) or not vis.intersects(skia.Rect.MakeXYWH(x - 30, y - 30, _CW + 60, _CH + 60)):
                continue
            b3._face(cv, x, y, 0.0, 0.0, None, None)
    _cell(cv, t, "b")
    _cell(cv, t, "a")
    for x0, g in ((_AX, _lit_a(t) if t > 19.52 else 0), (_BX, _lit_b(t))):
        g *= 1 - ph(z, 3.4, 7.0)
        if g > 0:
            x, y = x0 + 192, _AY + 46
            pool(cv, x, y, 330, "#FFCF8A", "#FFCF8A", SCREEN, 0.14 * g, 0.0, 0.5, skia.Rect.MakeXYWH(x - 330, y - 330, 660, 660))
    _lifeline(cv, t)
    cv.restore()
    b = io(ph(t, 18.7, 19.4)) * (1 - io(ph(t, 29.30, 29.9))) + io(ph(t, 32.55, 33.10))
    rect(cv, 0, 0, W, _GY * b, "#081310")
    rect(cv, 0, lerp(H, _GY + 5 * _CH, b), W, H, "#081310")


# ══ 第四幕 34.4–39.70：十分鐘後，留言板 ═════════════════════════════════════════
_CK = (960.0, 186.0, 66.0)                          # 留言板上方的時鐘
_NOTE = (960.0, 566.0, 972.0, 236.0)
_PUSH = 37.96


def _clock(cv, x, y, r, t: float, a: float):
    """重啟鈕變成時鐘：分針走了十分鐘。"""
    if a <= 0:
        return
    k = r / 100
    if a < 1:
        cv.saveLayerAlpha(None, round(255 * a))
    cv.save()
    cv.translate(x, y)
    cv.scale(k, k)
    cv.drawCircle(7, 11, 101, soft("#020806", 0.5, 12))
    cv.drawCircle(0, 0, 101, fill(mixc(G4, INK, 0.3)))
    cv.drawCircle(0, 0, 94, vgrad(-94, 94, [PAPER, mixc(PAPER, G1, 0.25)]))
    g = 60 * io(ph(t, 34.76, 35.52))
    if g > 0.2:
        p = skia.Path()
        p.moveTo(0, 0)
        p.arcTo(skia.Rect.MakeXYWH(-76, -76, 152, 152), -90, g, False)
        p.close()
        cv.drawPath(p, fill(G2, 0.62))
    for i in range(12):
        c, s = math.cos(i * math.pi / 6), math.sin(i * math.pi / 6)
        cv.drawLine(c * (74 if i % 3 == 0 else 79), s * (74 if i % 3 == 0 else 79), c * 87, s * 87, line(INK, 6 if i % 3 == 0 else 3.4, 1 if i % 3 == 0 else 0.6))
    for deg, ln, wd in ((-90 + 240 + g / 12, 42, 9.5), (-90 + g, 66, 6)):
        q = math.radians(deg)
        cv.drawLine(-math.cos(q) * 10, -math.sin(q) * 10, math.cos(q) * ln, math.sin(q) * ln, line(INK, wd))
    cv.drawCircle(0, 0, 8, fill(INK))
    cv.restore()
    if a < 1:
        cv.restore()


_OLD = [(372, 420, 176, 104, YEL, -4), (590, 392, 150, 92, G1, 3), (356, 590, 158, 96, G1, 3), (470, 742, 172, 88, BLU, -3), (700, 760, 146, 80, G1, 4),
        (1540, 416, 170, 100, VIO, 4), (1328, 392, 152, 92, G1, -3), (1560, 596, 160, 98, G1, -4), (1452, 748, 174, 88, MINT, 3), (1220, 764, 146, 78, G1, -2),
        (850, 384, 146, 84, G1, -2), (1078, 388, 150, 86, YEL, 2)]


def _board(cv, t: float):
    x, y, w, h = 250.0, 300.0, 1420.0, 536.0
    rrect(cv, x + 14, y + 24, w, h, 22, soft("#020806", 0.55, 26))
    steel(cv, x - 16, y - 16, w + 32, h + 32, mixc(DEEP, G4, 0.5), r=24)
    rrect(cv, x, y, w, h, 13, fill(mixc(G4, INK, 0.30)))
    rrect(cv, x, y, w, h, 13, grain(0.7))
    for i, (nx, ny, nw, nh, col, ang) in enumerate(_OLD):   # 舊留言：看不清楚，也不重要
        cv.save()
        cv.translate(nx, ny)
        cv.rotate(ang)
        sheet(cv, -nw / 2, -nh / 2, nw, nh, mixc(PAPER, col, 0.75), 5, 0.4, 7, 5)
        for j in range(3):
            rrect(cv, -nw / 2 + 16, -nh / 2 + 22 + 19 * j, (nw - 34) * (1.0, 0.82, 0.5)[(j + i) % 3], 7, 3.5, fill(INK, 0.32))
        cv.drawCircle(0, -nh / 2 + 7, 5, fill(mixc(INK, G4, 0.4)))
        cv.restore()


def _note_paper(cv, t: float):
    """從板子底下慢慢浮上來的一張紙。"""
    u = out(ph(t, 36.56, 37.36))
    if u <= 0:
        return
    x, y, w, h = _NOTE
    y = lerp(y + 400, y, u)
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(250, 300, 1670, 836))
    sheet(cv, x - w / 2, y - h / 2, w, h, PAPER, 8, 0.55, 20, 16)
    if u < 1:
        rrect(cv, x - w / 2, y - h / 2, w, h, 8, fill("#0B1B16", 0.75 * (1 - u)))
    cv.drawCircle(x, y - h / 2 + 20, 8, fill(mixc(INK, G4, 0.3)))
    parts, mids = v9._line(("「千萬", "別再試了。」"), 98.0, x, y + 12, 700)
    for q, t0 in zip(parts, (38.04, 38.48)):
        if t >= t0:
            v = v9.rem((t - t0) * FPS, 1.6)
            cv.save()
            cv.translate(mids[-1], 12 * v)
            cv.drawPath(q.path, fill(INK, 1 - 0.7 * v))
            cv.restore()
    cv.restore()


def _watchers(cv, t: float):
    """仰頭看板子的同伴。"""
    u = out(ph(t, 35.95, 36.40))
    if u <= 0:
        return
    cv.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Blend(_c("#A9B8AA"), skia.BlendMode.kModulate)))
    for i, (x, y, s, dx) in enumerate(((196, 1010, 236, 0.8), (388, 1052, 168, 0.8), (1742, 1016, 224, -0.8))):
        eye = "wide" if t > 38.08 + 0.05 * i else "dot"
        hop = 16 * math.sin(math.pi * ph(t, 38.06 + 0.04 * i, 38.34 + 0.04 * i))
        bot(cv, x, y + 260 * (1 - u) - hop, s, eye, (dx, -1.0), blinking(t, 0.5 * i, 2.7) if eye == "dot" else 0, cast=(0, 12, 0.5, 18))
    cv.restore()


def act_board(cv, t: float, clock: bool = True):
    """時鐘掛回牆上，底下是留言板。"""
    u = io(ph(t, 35.58, 36.22))
    r = math.exp(lerp(math.log(_BTN[2] * 9.0), math.log(_CK[2]), u))
    px, py, k = 960.0, lerp(515.0, _CK[1], u), r / _CK[2]
    sage(cv)
    z = math.exp(math.log(1.50) * io(ph(t, _PUSH, _PUSH + 0.34)))
    q = io(ph(t, _PUSH, _PUSH + 0.34))

    def world(fn):
        cv.save()
        cv.translate(960, lerp(_NOTE[1], 512, q))
        cv.scale(z, z)
        cv.translate(-960, -_NOTE[1])
        cv.translate(px, py)
        cv.scale(k, k)
        cv.translate(-_CK[0], -_CK[1])
        fn(cv, t)
        cv.restore()
    world(_board)
    pool(cv, 960, 500, 1080, "#C2CDBF", "#14231E", MUL, mid=0.46)
    world(_note_paper)
    if clock:
        world(lambda c, tt: _clock(c, *_CK, tt, 1.0))
    rect(cv, 0, 930, W, H, "#081310", 0.55 * (1 - ph(t, 37.8, 37.95)) * u)
    _watchers(cv, t)


# ── 時間軸與快門 ────────────────────────────────────────────────────────────
def draw(cv, t: float):
    if t < 3.30:
        _stage_in(cv, t)
        hud(cv, _wall_dy(t) > 150)
        caption(cv, t)
    elif t < 19.20:
        fade = ph(t, 18.72, 19.20)
        if fade > 0:
            vault(cv, t)
            cv.saveLayerAlpha(None, round(255 * (1 - fade)))
        _stage(cv, t)
        if t < 3.42:
            _tail(cv, t)
        if fade > 0:
            cv.restore()
        hud(cv, t < _SLAM + 0.03)
        caption(cv, t)
    elif t < 35.58:
        vault(cv, t)
        a = ph(t, 34.42, 34.70)
        if a > 0:
            fx_, fy, z, sy = _camv(t)
            _clock(cv, 960 + (_AX + _BTN[0] - fx_) * z, sy + (_AY + _BTN[1] - fy) * z, _BTN[2] * z, t, a)
        chrome(cv, t)
    else:
        a = ph(t, 35.58, 35.90)
        if a < 1:
            vault(cv, min(t, 35.5))
            cv.saveLayerAlpha(None, round(255 * a))
        act_board(cv, t, a >= 1)
        if a < 1:
            cv.restore()
            u = io(ph(t, 35.58, 36.22))
            _clock(cv, 960, lerp(515.0, _CK[1], u), math.exp(lerp(math.log(_BTN[2] * 9.0), math.log(_CK[2]), u)), t, 1.0)
        hud(cv, False)
        caption(cv, t)


def _trace_tail(p, u):
    m, q = skia.PathMeasure(p, False), skia.Path()
    n = m.getLength()
    m.getSegment(n * (1 - clamp(u)), n, q, True)
    return q


_FAST = [(0.0, 1.45), (1.48, 2.3), (2.6, 5.7), (5.7, 6.2), (6.2, 7.5), (8.05, 9.3), (9.4, 9.85), (11.05, 11.5), (12.4, 12.8), (12.95, 13.6), (14.9, 15.7),
         (16.3, 16.95), (17.9, 19.95), (20.8, 21.1), (21.8, 22.15), (23.7, 24.9), (26.4, 26.9), (27.3, 28.5), (28.5, 29.1), (29.3, 30.1), (31.3, 32.4),
         (32.4, 34.2), (34.1, 35.6), (35.58, 37.4), (37.95, 38.7)]


def _raster(t: float) -> np.ndarray:
    surf = pal.make_rgba_surface(W, H)
    draw(surf.getCanvas(), t)
    return pal.surface_to_premul_rgba(surf)[..., :3]


def render_frame(frame_idx: int) -> np.ndarray:
    t = max(0, min(TOTAL_FRAMES - 1, int(frame_idx))) / FPS
    if not any(a <= t <= b for a, b in _FAST):
        return np.ascontiguousarray(_raster(t))
    n = 14 if 8.4 <= t <= 8.9 or 29.5 <= t <= 30.0 or 32.5 <= t <= 33.0 else 7    # 180° 快門
    acc = np.zeros((H, W, 3), np.uint16)
    for i in range(n):
        acc += _raster(max(0.0, t + ((i + 0.5) / n - 0.5) * 0.5 / FPS))
    return np.ascontiguousarray(((acc + n // 2) // n).astype(np.uint8))
