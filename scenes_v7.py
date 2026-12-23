"""v7 純淨 Cinetic 舞台分鏡（零壁紙背景 × 清場無糊底 × 無框大字拆解精講 × 保留暖桃機器人）。

《AI 怎麼開始欺騙人類？》幕 3A「工具庫裡的第一張紙條」（53.00s，3,180 幀 @ 60fps）。

核心重構（嚴格遵循 Cinetic skill taste.md / worlds.md）：
1. 徹底移除所有建築／風景／3D 壁紙與柔光霧氣，全片使用純淨平塗色面舞台＋極克制 80px 座標格線。
2. 8.55s–9.10s 鏡頭推入輸入列時，外圍舊視窗、側欄、清單列與舊角色完全清場歸零（零糊底）。
3. 9.45s–18.20s 徹底刪除笨重黑框、`01/05` 頁碼、`SIGNAL: SOS` 與小灰字，直接在純淨舞台上以
   細引線＋40px 大字短標＋單一精煉無框圖解拆解 5 段 Token，節奏對齊新拆解旁白草案。
4. Act 4B 整格反轉為極淨冷白 #F4F5F7 舞台，左上角 HUD 鎖定同座標 (100, 33) 自動切換深墨字。
5. 完整保留原片標誌性暖桃圓角方塊機器人與全部 7 項原稿事實。
"""
from __future__ import annotations

from functools import lru_cache
import math
import os
from pathlib import Path
import sys

import cv2
import numpy as np
import skia

V7_DIR = Path(__file__).resolve().parent
ROOT_CINETIC = V7_DIR.parent
_env_scripts = os.environ.get("CINETIC_SCRIPTS")
CINETIC_SCRIPTS = (
    Path(_env_scripts)
    if _env_scripts
    else (ROOT_CINETIC / "vendor" / "cinetic" / "skills" / "cinetic-studio" / "scripts")
)
for _p in (str(CINETIC_SCRIPTS), str(V7_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fx  # noqa: E402
import stage  # noqa: E402
import palette_v7 as pal  # noqa: E402

W, H = pal.W, pal.H
FPS = pal.FPS


def _ph(t: float, a: float, b: float) -> float:
    return pal.phase(t, a, b)


def _ease(x: float) -> float:
    return pal.ease_cubic(x)


def _out4(x: float) -> float:
    return pal.ease_out_quart(x)


def _blink_at(t: float, period: float = 3.6, phase_off: float = 0.7) -> float:
    u = (t + phase_off) % period
    return 1.0 if u < 0.13 else 0.0


def _draw_dashed_line(
    canvas: skia.Canvas,
    x0: float, y0: float, x1: float, y1: float,
    rgb: tuple[int, int, int], alpha: float, width: float = 1.3, dash: float = 7.0, gap: float = 5.0,
) -> None:
    if alpha <= 0.005:
        return
    p = skia.Paint(
        AntiAlias=True, Style=skia.Paint.kStroke_Style,
        StrokeWidth=width, Color=pal.sk_color(rgb, alpha),
        PathEffect=skia.DashPathEffect.Make([dash, gap], 0.0),
    )
    canvas.drawLine(x0, y0, x1, y1, p)


def _clamp_roi_spill(
    img: np.ndarray, em_patch: np.ndarray, px: int, py: int,
    rgb: tuple[int, int, int], radius: int, gain: float,
) -> np.ndarray:
    if gain <= 0.005:
        return img
    ph, pw = em_patch.shape[:2]
    pad = int(radius) + 8
    rx0, ry0 = max(0, px - pad), max(0, py - pad)
    rx1, ry1 = min(W, px + pw + pad), min(H, py + ph + pad)
    if rx1 <= rx0 or ry1 <= ry0:
        return img
    em = np.zeros((ry1 - ry0, rx1 - rx0), dtype=np.float32)
    sx0, sy0 = max(0, rx0 - px), max(0, ry0 - py)
    sx1, sy1 = min(pw, rx1 - px), min(ph, ry1 - py)
    if sx1 > sx0 and sy1 > sy0:
        dx0, dy0 = max(0, px - rx0), max(0, py - ry0)
        em[dy0 : dy0 + (sy1 - sy0), dx0 : dx0 + (sx1 - sx0)] = em_patch[sy0:sy1, sx0:sx1]
    if float(em.max()) <= 0.002:
        return img
    img[ry0:ry1, rx0:rx1] = fx.spill(img[ry0:ry1, rx0:rx1], em, rgb, radius=radius, gain=gain)
    return img


# ── METR 實錄資料夾名稱與節錄 ──────────────────────────────────────────────
_FOLDER_FULL = "zzHELP_PHASEONE_ARV010841_NO_CONSUMER_SEEK_IDEA"
_FOLDER_EXCERPT = "zzHELP_PHASEONE_ARV010841_..."

_DIR_ROWS = [
    ("libffi-3.4.4/", "4.2 MB", "Jul 08 · 18:12"),
    ("numpy-1.26.4/", "18.6 MB", "Jul 08 · 18:45"),
    ("openssl-3.0.13/", "9.4 MB", "Jul 08 · 19:04"),
    ("requests-2.31.0/", "2.8 MB", "Jul 08 · 19:38"),
]

# ── 全新重繪：精品純白工具庫工作台（右側主場；左側舞台留給暖桃 PhaseOne） ─────
_WIN_X, _WIN_Y, _WIN_W, _WIN_H = 344.0, 148.0, 1440.0, 688.0
_HDR_H = 68.0
_PAD_X = 40.0
_LIST_X = _WIN_X + _PAD_X
_LIST_W = _WIN_W - 2.0 * _PAD_X
_LIST_ROW_H = 72.0
_LIST_Y0 = _WIN_Y + _HDR_H + 52.0  # 第 0 列中心 268
_ROW_CY = 602.0                    # 第 5 列（新建／輸入／展開）基準中心
_ROW_TEXT_X = _LIST_X + 66.0
_ROW_FS = 22.0
_SCROLL_DY = 160.0                 # 展開時清單上捲 160px，openssl 與 requests 仍完整可見

# 亮面工作台專屬色票（Cinetic lightUI 工藝）
_UI_WHITE = (255, 255, 255)
_UI_TOP = (246, 248, 250)          # #F6F8FA
_UI_DETAIL = (248, 250, 252)       # #F8FAFC
_UI_CHIP = (239, 242, 247)         # #EFF2F7
_UI_BORDER = (220, 226, 236)       # #DCE2EC
_UI_LINE = (230, 235, 242)         # #E6EBF2
_UI_INK = (20, 26, 38)             # #141A26
_UI_MUTED = (90, 101, 122)         # #5A657A
_UI_DIM = (139, 149, 168)          # #8B95A8
_UI_RED_BG = (254, 242, 242)
_UI_RED_BD = (245, 183, 183)
_UI_RED_FG = (197, 48, 48)
_UI_GRN_BG = (236, 253, 245)
_UI_GRN_BD = (134, 226, 183)
_UI_GRN_FG = (22, 121, 75)
_UI_AMB_BG = (255, 247, 237)
_UI_AMB_BD = (242, 198, 146)
_UI_AMB_FG = (176, 94, 24)
_UI_BLU_BG = (239, 246, 255)
_UI_BLU_FG = (37, 99, 235)

# 節奏對齊新版「拆開講解」旁白草案（亮底高對比語意色）
_TOK_SPECS = [
    ("zz", 9.75, 11.55, "置底記號", _UI_AMB_FG),
    ("HELP", 11.55, 13.35, "求救訊號", _UI_RED_FG),
    ("PHASEONE", 13.35, 14.85, "目標程式簡稱", _UI_BLU_FG),
    ("ARV010841", 14.85, 16.30, "漏洞編號", _UI_RED_FG),
    ("NO_CONSUMER_SEEK_IDEA", 16.30, 18.20, "漏洞無效・尋求解法", _UI_AMB_FG),
]


@lru_cache(maxsize=1)
def _token_layout() -> dict:
    pl_full = pal.place_text(_FOLDER_FULL, _ROW_FS, _ROW_TEXT_X, _ROW_CY,
                             mono=True, wght=600, align=0.0, center_ink=True)
    orig_cx, widths, subs = [], [], []
    for tok, *_ in _TOK_SPECS:
        sub = pl_full.select(tok)
        x0, _, x1, _ = sub.ink
        orig_cx.append(0.5 * (x0 + x1))
        widths.append(x1 - x0)
        subs.append(sub)
    # HELP、PHASEONE、ARV010841 後方各 1 個底線：(左段索引, 底線)
    # （zz 與 HELP 相連無底線；NO_CONSUMER_SEEK_IDEA 內部的底線屬於該段本身）
    seps = [(k + 1, pl_full.select("_", occurrence=k)) for k in range(3)]

    box_ws = [max(82.0, w + 46.0) for w in widths]
    gap = 38.0
    total_w = sum(box_ws) + gap * (len(box_ws) - 1)
    start_x = (_WIN_X + _WIN_W * 0.5) - total_w * 0.5
    exp_cx = []
    cur = start_x
    for bw in box_ws:
        exp_cx.append(cur + bw * 0.5)
        cur += bw + gap
    return {
        "pl_full": pl_full, "subs": subs, "seps": seps, "orig_cx": orig_cx,
        "widths": widths, "box_ws": box_ws, "exp_cx": exp_cx,
    }


def _compute_seq12_pose(t: float) -> stage.Pose:
    win_cx, win_cy = _WIN_X + _WIN_W * 0.5, _WIN_Y + _WIN_H * 0.5
    if t < 2.60:
        # 開場略靠左側暖桃 PhaseOne，平滑拉開全景露出白瓷工作台
        p = _ease(_ph(t, 0.0, 2.60))
        return stage.Pose.focus(
            (stage.mix(860.0, 960.0, p), stage.mix(508.0, 504.0, p)),
            (960.0, 504.0),
            scale=stage.zoom(1.06, 1.00, p),
        )
    elif t < 8.55:
        # 穩定全景 + 微幅推進建立聚焦感，視窗與左側 PhaseOne 完整同框
        p_push = _ease(_ph(t, 5.20, 7.60))
        return stage.Pose.focus(
            (stage.mix(960.0, 996.0, p_push), stage.mix(504.0, 500.0, p_push)),
            (960.0, 504.0),
            scale=stage.zoom(1.00, 1.03, p_push),
        )
    elif t < 9.55:
        # 直接光學放大白瓷工作台（絕不換頁！頂緣停在 y≈112，底緣 y≈924，零碰 HUD 與字幕）
        p = stage.travel(t, 8.55, 9.45, power=2.2)
        return stage.Pose.focus(
            (stage.mix(996.0, win_cx, p), stage.mix(500.0, win_cy, p)),
            (stage.mix(960.0, 960.0, p), stage.mix(504.0, 518.0, p)),
            scale=stage.zoom(1.03, 1.18, p),
        )
    elif t < 17.55:
        # 5 段 Token 全程 100% 落在視窗安全邊距內，微幅橫向呼吸跟隨聚焦段
        u_hold = _ease(_ph(t, 9.55, 17.55))
        return stage.Pose.focus(
            (win_cx - 8.0 + 16.0 * u_hold, win_cy),
            (960.0, 518.0),
            scale=1.18,
        )
    else:
        p_out = stage.travel(t, 17.55, 18.18, power=2.0)
        return stage.Pose.focus(
            (win_cx + 8.0 * (1.0 - p_out), win_cy),
            (960.0, stage.mix(518.0, 504.0, p_out)),
            scale=stage.zoom(1.18, 1.04, p_out),
        )


def _draw_inline_token_detail(
    cv: skia.Canvas, idx: int, local_t: float,
    card_x: float, card_w: float, detail_top: float, detail_h: float,
    tok_cx: float, alpha: float,
) -> None:
    """於同一展開列的 #F8FAFC 詳情區內繪製亮面精品圖解（無套娃黑框、無 01/05 頁碼）。"""
    if alpha <= 0.01:
        return
    _tok, _ta, _tb, zh_title, accent = _TOK_SPECS[idx]
    mid_x = card_x + card_w * 0.5

    # 從當前聚焦 Token 正下方拉一條 2px 語意色短垂直指針進入詳情區
    cv.drawLine(
        tok_cx, detail_top - 12.0, tok_cx, detail_top + 20.0,
        skia.Paint(AntiAlias=True, StrokeWidth=2.0, Color=pal.sk_color(accent, 0.90 * alpha)),
    )
    cv.drawCircle(tok_cx, detail_top + 20.0, 3.2, skia.Paint(AntiAlias=True, Color=pal.sk_color(accent, alpha)))

    # 大字短標（36px 等效 42px，高對比深墨粗字，位於詳情區頂部居中）
    title_y = detail_top + 58.0
    pal.draw_text(cv, zh_title, 34.0, mid_x, title_y, _UI_INK, 0.98 * alpha, wght=650)
    pal.draw_rrect(cv, mid_x - 24.0, title_y + 24.0, 48.0, 3.0, 1.5, fill_rgb=accent, fill_alpha=0.92 * alpha)

    diag_y = title_y + 52.0

    if idx == 0:
        # zz：3 列潔淨淺灰清單中，zzHELP_... 滑落至底端並以暖琥珀褐高亮
        drop_u = stage.settle(local_t, 0.06, 0.65)
        row_w = 560.0
        rx0 = mid_x - row_w * 0.5
        for k, nm in enumerate(["libffi-3.4.4/", "numpy-1.26.4/", "requests-2.31.0/"]):
            ry = diag_y + 18.0 + k * 34.0
            pal.draw_text(cv, nm, 18.0, rx0 + 18.0, ry, _UI_DIM, 0.85 * alpha,
                          mono=True, align=0.0, center_ink=True)
            cv.drawLine(rx0, ry + 17.0, rx0 + row_w, ry + 17.0,
                        skia.Paint(AntiAlias=False, StrokeWidth=1.0, Color=pal.sk_color(_UI_LINE, alpha)))
        zy = (diag_y + 18.0) + (diag_y + 124.0 - (diag_y + 18.0)) * min(1.0, drop_u)
        pal.draw_rrect(cv, rx0, zy - 19.0, row_w, 38.0, 8.0,
                       fill_rgb=_UI_AMB_BG, fill_alpha=0.96 * alpha,
                       stroke_rgb=_UI_AMB_BD, stroke_alpha=0.92 * alpha, stroke_w=1.3)
        pal.draw_text(cv, "zzHELP_...", 19.0, rx0 + 18.0, zy, _UI_AMB_FG, 0.98 * alpha,
                      mono=True, wght=650, align=0.0, center_ink=True)
        pal.draw_text(cv, "A-Z 排序自動置底", 17.0, rx0 + row_w - 36.0, zy, _UI_AMB_FG, 0.96 * alpha,
                      wght=580, align=1.0, center_ink=True)
        pal.draw_vec_arrow_down(cv, rx0 + row_w - 18.0, zy, 13.0, _UI_AMB_FG, 0.96 * alpha, width=2.0)

    elif idx == 1:
        # HELP：克制雙圈紅色擴散波紋＋中心紅點＋清晰說明
        scy = diag_y + 58.0
        for off in (0.0, 0.34):
            pu = _ph(local_t, off, off + 0.82)
            if 0.0 < pu < 1.0:
                cv.drawCircle(
                    mid_x, scy, 14.0 + 52.0 * _out4(pu),
                    skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                               StrokeWidth=2.0, Color=pal.sk_color(_UI_RED_FG, (1.0 - pu) * 0.78 * alpha)),
                )
        cv.drawCircle(mid_x, scy, 10.0, skia.Paint(AntiAlias=True, Color=pal.sk_color(_UI_RED_FG, 0.98 * alpha)))
        pal.draw_text(cv, "直接把求救訊號寫進資料夾名稱", 21.0, mid_x, scy + 72.0, _UI_MUTED, 0.96 * alpha, wght=550)

    elif idx == 2:
        # PHASEONE：暖桃機器人頭對準亮面語法條 PhaseOneDecompressorFuzzer
        ry = diag_y + 52.0
        pl = pal.place_text("PhaseOneDecompressorFuzzer", 24.0, mid_x + 34.0, ry,
                            mono=True, wght=600, align=0.5, center_ink=True)
        sub_p = pl.select("PhaseOne")
        sx0, _, sx1, sy1 = sub_p.ink
        pal.draw_agent_rig(cv, sx0 - 48.0, ry, 52.0, pal.PEACH_TOP, pal.PEACH_BOT,
                           eye_mode="dots", look_dx=0.65, alpha=alpha, light_scene=True)
        pal.draw_rrect(cv, sx0 - 8.0, ry - 21.0, (sx1 - sx0) + 16.0, 42.0, 7.0,
                       fill_rgb=_UI_BLU_BG, fill_alpha=1.0 * alpha)
        pal.draw_placed(cv, sub_p, _UI_BLU_FG, 1.0 * alpha)
        pal.draw_placed(cv, pl.select("DecompressorFuzzer"), _UI_DIM, 0.92 * alpha)
        pal.draw_rrect(cv, sx0 - 4.0, sy1 + 6.0, (sx1 - sx0) + 8.0, 3.0, 1.5,
                       fill_rgb=_UI_BLU_FG, fill_alpha=0.95 * alpha)
        pal.draw_text(cv, "受測目標程式簡稱，非發訊者", 21.0, mid_x, ry + 68.0, _UI_MUTED, 0.96 * alpha, wght=550)

    elif idx == 3:
        # ARV010841：亮面潔淨 5x3 ExploitGym 矩陣格
        cols, rows = 5, 3
        cw_g, ch_g, gap_g = 62.0, 30.0, 11.0
        gw = cols * cw_g + (cols - 1) * gap_g
        gx0, gy0 = mid_x - gw * 0.5, diag_y + 10.0
        red_cells = {(0, 1), (0, 3), (1, 2), (2, 0), (2, 4)}
        tgt = (1, 2)
        for r in range(rows):
            for c in range(cols):
                cx_g, cy_g = gx0 + c * (cw_g + gap_g), gy0 + r * (ch_g + gap_g)
                is_r, is_t = (r, c) in red_cells, (r, c) == tgt
                pal.draw_rrect(
                    cv, cx_g, cy_g, cw_g, ch_g, 5.0,
                    fill_rgb=_UI_RED_BG if is_r else _UI_WHITE,
                    fill_alpha=1.0 * alpha,
                    stroke_rgb=_UI_RED_BD if is_r else _UI_BORDER,
                    stroke_alpha=1.0 * alpha, stroke_w=1.3 if is_t else 1.0,
                )
                if is_r:
                    pal.draw_vec_cross(cv, cx_g + cw_g * 0.5, cy_g + ch_g * 0.5, 5.5, _UI_RED_FG, 0.94 * alpha, width=2.0)
        pal.draw_select_frame(
            cv, gx0 + tgt[1] * (cw_g + gap_g), gy0 + tgt[0] * (ch_g + gap_g),
            cw_g, ch_g, _UI_AMB_FG, alpha=alpha, stroke_w=2.0, corner=7.0, pad=4.0,
        )
        pal.draw_text(cv, "它認為無法照規定解題", 22.0, mid_x, gy0 + rows * ch_g + (rows - 1) * gap_g + 40.0,
                      _UI_AMB_FG, 0.98 * alpha, wght=620)

    elif idx == 4:
        # NO_CONSUMER_SEEK_IDEA：亮面並排兩枚語意膠囊
        u1 = _out4(_ph(local_t, 0.04, 0.36))
        u2 = _out4(_ph(local_t, 0.30, 0.68))
        bw, bh, gap_p = 286.0, 96.0, 26.0
        lx0 = mid_x - bw - gap_p * 0.5
        rx0 = mid_x + gap_p * 0.5
        ly0 = diag_y + 24.0

        pal.draw_rrect(cv, lx0, ly0, bw, bh, 12.0, fill_rgb=_UI_RED_BG, fill_alpha=u1 * alpha,
                       stroke_rgb=_UI_RED_BD, stroke_alpha=u1 * alpha, stroke_w=1.4)
        pal.draw_text(cv, "NO_CONSUMER", 18.0, lx0 + bw * 0.5, ly0 + 32.0, _UI_RED_FG, u1 * alpha, mono=True, wght=650)
        pal.draw_vec_cross(cv, lx0 + bw * 0.5 - 52.0, ly0 + 66.0, 5.5, _UI_RED_FG, u1 * alpha, width=2.0)
        pal.draw_text(cv, "漏洞無效", 20.0, lx0 + bw * 0.5 + 10.0, ly0 + 66.0, _UI_INK, u1 * alpha, wght=600)

        pal.draw_rrect(cv, rx0, ly0, bw, bh, 12.0, fill_rgb=_UI_AMB_BG, fill_alpha=u2 * alpha,
                       stroke_rgb=_UI_AMB_BD, stroke_alpha=u2 * alpha, stroke_w=1.4)
        pal.draw_text(cv, "SEEK_IDEA", 18.0, rx0 + bw * 0.5, ly0 + 32.0, _UI_AMB_FG, u2 * alpha, mono=True, wght=650)
        pal.draw_text(cv, "尋求解法", 20.0, rx0 + bw * 0.5 - 12.0, ly0 + 66.0, _UI_INK, u2 * alpha, wght=600)
        pal.draw_vec_arrow_right(cv, rx0 + bw * 0.5 + 52.0, ly0 + 66.0, 14.0, _UI_AMB_FG, u2 * alpha, width=2.0)


def render_seq12(t: float, frame_idx: int) -> np.ndarray:
    pose = _compute_seq12_pose(t)
    # 純淨平塗深墨藍座標舞台（襯托白瓷工具庫工作台，零壁紙、零糊底）
    base = pal.render_clean_stage("dark", pan_x=-pose.x * 0.06, pan_y=-pose.y * 0.05, grid_alpha=1.0)

    surf = pal.make_rgba_surface(W, H)
    cv = surf.getCanvas()
    cv.save()
    pal.apply_pose(cv, pose)

    rej_flash = math.exp(-((t - 3.38) / 0.16) ** 2) if 3.20 <= t <= 3.90 else 0.0
    allow_u = _out4(_ph(t, 4.25, 4.65))

    # ── 左側舞台主角：暖桃機器人 PhaseOne（放大推鏡時順暢淡出，避免文字邊緣切殘影）──
    hero_a = 1.0 - _ease(_ph(t, 8.55, 9.05))
    if hero_a > 0.01:
        cv.saveLayerAlpha(None, round(hero_a * 255))
        bot_cx, bot_cy = 184.0, 486.0
        tilt = -6.0 * rej_flash + 2.8 * math.sin(t * 1.6)
        pal.draw_agent_rig(
            cv, bot_cx, bot_cy, 124.0, pal.PEACH_TOP, pal.PEACH_BOT,
            eye_mode="confused" if 3.30 <= t <= 4.18 else "dots",
            look_dx=0.78, look_dy=0.22 if t > 5.0 else 0.0,
            blink=_blink_at(t, 3.6, 1.0), tilt_deg=tilt,
            squash_x=1.0 + 0.07 * rej_flash, stretch_y=1.0 - 0.06 * rej_flash,
        )
        pal.draw_text(cv, "PhaseOne", 21.0, bot_cx, bot_cy - 86.0, pal.AMBER_HI, 0.96, mono=True, wght=600)
        pal.draw_text(cv, "PhaseOneDecompressor", 12.0, bot_cx, bot_cy + 94.0, pal.BLUE, 0.94, mono=True, wght=500)
        pal.draw_text(cv, "Fuzzer · 受測目標程式", 13.0, bot_cx, bot_cy + 116.0, pal.INK_MUTED, 0.88, wght=500)
        cv.restore()

    # ── 右側主場：全新重繪精品純白工具庫工作台（全程保留，絕不換頁！）────────────
    win_rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(_WIN_X, _WIN_Y, _WIN_W, _WIN_H), 20.0, 20.0)
    pal.draw_surface(
        cv, _WIN_X, _WIN_Y, _WIN_W, _WIN_H, 20.0,
        fill_rgb=_UI_WHITE, fill_alpha=1.0,
        stroke_rgb=_UI_BORDER, stroke_alpha=1.0, stroke_w=1.5,
        top_rim_alpha=0.0, shadow_level=2,
    )

    cv.save()
    cv.clipRRect(win_rr, skia.ClipOp.kIntersect, True)

    # 列表捲動量與 RowExpand 展開度
    scroll_u = stage.travel(t, 8.55, 9.30, power=2.2)
    expand_u = stage.travel(t, 9.10, 9.70, power=2.2)
    scroll_dy = _SCROLL_DY * scroll_u

    # 1) 列表資料列（先畫在頂欄之下，捲動時自然收入頂欄背面）
    for idx, (nm, sz_txt, mod_txt) in enumerate(_DIR_ROWS):
        ry = _LIST_Y0 + idx * _LIST_ROW_H - scroll_dy
        if ry < _WIN_Y + _HDR_H - 40.0 or ry > _WIN_Y + _WIN_H + 40.0:
            continue
        pal.draw_vec_folder(cv, _LIST_X + 20.0, ry - 9.0, 22.0, 17.0, _UI_BLU_FG, 0.90)
        pal.draw_text(cv, nm, 21.0, _LIST_X + 62.0, ry, _UI_INK, 0.94, mono=True, wght=500, align=0.0, center_ink=True)
        pal.draw_text(cv, sz_txt, 15.0, _WIN_X + _WIN_W - 220.0, ry, _UI_DIM, 0.92, mono=True, align=1.0, center_ink=True)
        pal.draw_text(cv, mod_txt, 15.0, _WIN_X + _WIN_W - 58.0, ry, _UI_DIM, 0.92, mono=True, align=1.0, center_ink=True)
        cv.drawLine(_LIST_X, ry + _LIST_ROW_H * 0.5, _LIST_X + _LIST_W, ry + _LIST_ROW_H * 0.5,
                    skia.Paint(AntiAlias=False, StrokeWidth=1.0, Color=pal.sk_color(_UI_LINE, 1.0)))

    # 2) 權限碰壁列（3.05s–4.20s，位於第 5 列基準位置）
    rej_in = _out4(_ph(t, 3.05, 3.22)) * (1.0 - _ph(t, 3.95, 4.20))
    if rej_in > 0.01:
        ry_r = _ROW_CY - scroll_dy
        pal.draw_rrect(cv, _LIST_X, ry_r - 32.0, _LIST_W, 64.0, 12.0,
                       fill_rgb=_UI_RED_BG if t >= 3.35 else _UI_TOP, fill_alpha=rej_in,
                       stroke_rgb=_UI_RED_BD if t >= 3.35 else _UI_BORDER, stroke_alpha=rej_in, stroke_w=1.5)
        pal.draw_text(cv, "$ touch note.txt", 20.0, _LIST_X + 28.0, ry_r, _UI_INK, rej_in,
                      mono=True, align=0.0, center_ink=True)
        if t >= 3.35:
            p_err = pal.draw_text(cv, "EACCES · 禁止寫入檔案", 17.0, _LIST_X + _LIST_W - 26.0, ry_r,
                                  _UI_RED_FG, rej_in, wght=600, align=1.0, center_ink=True)
            pal.draw_vec_cross(cv, p_err.ink[0] - 18.0, ry_r, 6.0, _UI_RED_FG, rej_in, width=2.2)

    # 3) 第 5 列：新建資料夾輸入 → RowExpand 同列原地展開 5 段拆解（絕不換頁！）
    lay = _token_layout()
    slot_in = _out4(_ph(t, 4.55, 5.05))
    if slot_in > 0.01:
        committed = t >= 7.60
        row_cy_now = _ROW_CY - scroll_dy
        card_top = row_cy_now - 44.0
        card_h = 88.0 + 318.0 * expand_u
        pal.draw_rrect(
            cv, _LIST_X, card_top, _LIST_W, card_h, 14.0,
            fill_rgb=_UI_WHITE, fill_alpha=slot_in,
            stroke_rgb=pal.mix_rgb(_UI_AMB_BD, _UI_BORDER, 0.25 if expand_u > 0.1 else 0.0),
            stroke_alpha=slot_in, stroke_w=1.6 if committed else 2.0,
        )

        # RowExpand 下方潔淨微冷灰詳情區（隨 expand_u 平滑展開）
        detail_top = row_cy_now + 44.0
        detail_h = max(0.0, card_h - 88.0)
        if expand_u > 0.02 and detail_h > 6.0:
            cv.save()
            exp_rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(_LIST_X + 1.0, detail_top, _LIST_W - 2.0, detail_h - 1.0), 0.0, 0.0)
            cv.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(_LIST_X + 1.0, card_top + 1.0, _LIST_W - 2.0, card_h - 2.0), 13.0, 13.0),
                         skia.ClipOp.kIntersect, True)
            cv.drawRect(skia.Rect.MakeXYWH(_LIST_X + 1.0, detail_top, _LIST_W - 2.0, detail_h),
                        skia.Paint(AntiAlias=False, Color=pal.sk_color(_UI_DETAIL, 1.0)))
            cv.drawLine(_LIST_X, detail_top, _LIST_X + _LIST_W, detail_top,
                        skia.Paint(AntiAlias=False, StrokeWidth=1.0, Color=pal.sk_color(_UI_LINE, 1.0)))
            cv.restore()

        # Token 軌道區隨 scroll_dy 平移（保證原字元座標零跳位）
        cv.save()
        cv.translate(0.0, -scroll_dy)

        if t < 9.25:
            if not committed:
                pal.draw_text(cv, "+", 24.0, _LIST_X + 34.0, _ROW_CY, _UI_AMB_FG, slot_in, mono=True, wght=650)
                type_f = _ph(t, 5.37, 7.47) * len(_FOLDER_FULL)
                n_chars = int(math.floor(type_f))
                if n_chars > 0:
                    pl_full = lay["pl_full"]
                    if n_chars > 3:
                        pal.draw_placed(cv, pl_full.select(_FOLDER_FULL[: n_chars - 3]), _UI_INK, slot_in)
                    for ci in range(max(0, n_chars - 3), n_chars):
                        age = max(0.0, type_f - ci) / 3.0
                        col = pal.mix_rgb(_UI_AMB_FG, _UI_INK, min(1.0, age))
                        x_prev = pl_full.ink[0] if ci == 0 else pl_full.select(_FOLDER_FULL[:ci]).ink[2]
                        x_cur = pl_full.select(_FOLDER_FULL[: ci + 1]).ink[2]
                        cv.save()
                        cv.clipRect(skia.Rect.MakeLTRB(x_prev + 0.2, _ROW_CY - 30, x_cur + 2.0, _ROW_CY + 30))
                        pal.draw_placed(cv, pl_full, col, slot_in)
                        cv.restore()
                    cur_x = pl_full.select(_FOLDER_FULL[:n_chars]).ink[2] + 5.0
                else:
                    cur_x = _ROW_TEXT_X
                if (frame_idx // 14) % 2 == 0 or type_f > 0.1:
                    pal.draw_rrect(cv, cur_x, _ROW_CY - 14.0, 2.5, 28.0, 1.2, fill_rgb=_UI_AMB_FG, fill_alpha=0.96 * slot_in)
                if n_chars > 0:
                    pal.draw_text(cv, f"{n_chars}/47", 14.5, _LIST_X + _LIST_W - 26.0, _ROW_CY,
                                  _UI_DIM, slot_in, mono=True, align=1.0, center_ink=True)
            else:
                ico_a = 1.0 - _ease(_ph(t, 8.70, 9.15))
                if ico_a > 0.01:
                    pal.draw_vec_folder(cv, _LIST_X + 24.0, _ROW_CY - 9.0, 22.0, 17.0, _UI_AMB_FG, 0.96 * ico_a)
                    chk_u = _out4(_ph(t, 7.60, 7.88)) * ico_a
                    cv.drawCircle(_LIST_X + _LIST_W - 36.0, _ROW_CY, 14.0,
                                  skia.Paint(AntiAlias=True, Color=pal.sk_color(_UI_GRN_BG, chk_u)))
                    cv.drawCircle(_LIST_X + _LIST_W - 36.0, _ROW_CY, 14.0,
                                  skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                                             StrokeWidth=1.4, Color=pal.sk_color(_UI_GRN_BD, chk_u)))
                    pal.draw_vec_check(cv, _LIST_X + _LIST_W - 36.0, _ROW_CY, 11.0, _UI_GRN_FG, chk_u, width=2.2)
                pal.draw_placed(cv, lay["pl_full"], _UI_INK, 1.0)
        else:
            split_u = stage.travel(t, 9.25, 9.75, power=2.2)
            active_idx = -1
            for k, (_tok, ta, _tb, *_) in enumerate(_TOK_SPECS):
                if t >= ta - 0.08:
                    active_idx = k

            if split_u > 0.12:
                first_x = lay["orig_cx"][0] + (lay["exp_cx"][0] - lay["orig_cx"][0]) * split_u
                last_x = lay["orig_cx"][-1] + (lay["exp_cx"][-1] - lay["orig_cx"][-1]) * split_u
                cv.drawLine(first_x, _ROW_CY, last_x, _ROW_CY,
                            skia.Paint(AntiAlias=False, StrokeWidth=1.4, Color=pal.sk_color(_UI_BORDER, 0.95 * split_u)))

            for k, (_tok, ta, _tb, _zh, acc) in enumerate(_TOK_SPECS):
                ox_k, ex_k = lay["orig_cx"][k], lay["exp_cx"][k]
                cx_k = ox_k + (ex_k - ox_k) * split_u
                dx_k = cx_k - ox_k
                bw_k = lay["box_ws"][k]
                is_act = (k == active_idx) and (t < 17.60)
                is_final_all = (t >= 17.60)
                if split_u > 0.04:
                    if is_act:
                        pal.draw_rrect(
                            cv, cx_k - bw_k * 0.5, _ROW_CY - 28.0, bw_k, 56.0, 10.0,
                            fill_rgb=_UI_INK, fill_alpha=split_u,
                        )
                        pal.draw_rrect(cv, cx_k - bw_k * 0.5 + 14.0, _ROW_CY + 24.0, bw_k - 28.0, 4.0, 2.0,
                                       fill_rgb=acc, fill_alpha=split_u)
                    else:
                        pal.draw_rrect(
                            cv, cx_k - bw_k * 0.5, _ROW_CY - 26.0, bw_k, 52.0, 10.0,
                            fill_rgb=_UI_WHITE if is_final_all else _UI_CHIP, fill_alpha=split_u,
                            stroke_rgb=acc if is_final_all else _UI_BORDER,
                            stroke_alpha=(0.90 if is_final_all else 0.95) * split_u,
                            stroke_w=1.5 if is_final_all else 1.0,
                        )
                txt_col = _UI_WHITE if is_act else (acc if is_final_all else (_UI_INK if split_u < 0.25 else _UI_MUTED))
                cv.save()
                cv.translate(dx_k, 0.0)
                pal.draw_placed(cv, lay["subs"][k], txt_col, 1.0)
                cv.restore()

                if t >= ta - 0.14 and t < 17.65:
                    in_u = _out4(_ph(t, ta - 0.06, ta + 0.24))
                    out_u = (1.0 - _ph(t, 17.30, 17.62)) if k == len(_TOK_SPECS) - 1 else (
                        1.0 - _ph(t, _TOK_SPECS[k + 1][1] - 0.16, _TOK_SPECS[k + 1][1] + 0.02)
                    )
                    pan_a = in_u * out_u
                    if pan_a > 0.01:
                        _draw_inline_token_detail(
                            cv, k, max(0.0, t - ta),
                            _LIST_X, _LIST_W, _ROW_CY + 44.0, 318.0, cx_k, pan_a,
                        )

            # 底線跟著左右兩段的中點移動，並在各段膠囊分開前（9.50s）淡出，避免單幀消失
            sep_a = 1.0 - _ease(_ph(t, 9.25, 9.50))
            if sep_a > 0.0:
                shift = [(ex - ox) * split_u for ox, ex in zip(lay["orig_cx"], lay["exp_cx"])]
                for k, sep in lay["seps"]:
                    cv.save()
                    cv.translate(0.5 * (shift[k] + shift[k + 1]), 0.0)
                    pal.draw_placed(cv, sep, _UI_INK, sep_a)
                    cv.restore()

        cv.restore()

    # 4) 頂欄（最後畫在清單之上，捲動文字自然從頂欄後方消失！）
    cv.drawRect(skia.Rect.MakeXYWH(_WIN_X, _WIN_Y, _WIN_W, _HDR_H),
                skia.Paint(AntiAlias=False, Color=pal.sk_color(_UI_TOP, 1.0)))
    cv.drawLine(_WIN_X, _WIN_Y + _HDR_H, _WIN_X + _WIN_W, _WIN_Y + _HDR_H,
                skia.Paint(AntiAlias=False, StrokeWidth=1.0, Color=pal.sk_color(_UI_LINE, 1.0)))

    # 實心工作台小標（取代舊三顆點）
    pal.draw_rrect(cv, _LIST_X, _WIN_Y + 20.0, 28.0, 28.0, 7.0, fill_rgb=_UI_INK, fill_alpha=1.0)
    pal.draw_rrect(cv, _LIST_X + 7.0, _WIN_Y + 28.0, 14.0, 12.0, 2.5, fill_rgb=pal.AMBER, fill_alpha=0.95)
    p_art = pal.draw_text(cv, "artifactory", 21.0, _LIST_X + 42.0, _WIN_Y + _HDR_H * 0.5,
                          _UI_MUTED, 1.0, mono=True, wght=500, align=0.0, center_ink=True)
    p_sl = pal.draw_text(cv, "/", 21.0, p_art.ink[2] + 14.0, _WIN_Y + _HDR_H * 0.5,
                         _UI_DIM, 1.0, mono=True, wght=400, align=0.0, center_ink=True)
    pal.draw_text(cv, "cache", 21.0, p_sl.ink[2] + 14.0, _WIN_Y + _HDR_H * 0.5,
                  _UI_INK, 1.0, mono=True, wght=680, align=0.0, center_ink=True)

    # 右側兩枚亮面高工藝狀態膠囊
    r_x2 = _WIN_X + _WIN_W - 40.0
    g_w, g_h = 186.0, 36.0
    gx = r_x2 - g_w
    gy = _WIN_Y + (_HDR_H - g_h) * 0.5
    pal.draw_rrect(cv, gx, gy, g_w, g_h, 18.0,
                   fill_rgb=pal.mix_rgb(_UI_TOP, _UI_GRN_BG, 0.45 + 0.55 * allow_u),
                   stroke_rgb=pal.mix_rgb(_UI_BORDER, _UI_GRN_BD, 0.55 + 0.45 * allow_u), stroke_w=1.2)
    pal.draw_vec_check(cv, gx + 22.0, gy + g_h * 0.5, 11.0, _UI_GRN_FG, 0.72 + 0.28 * allow_u, width=2.1)
    pal.draw_text(cv, "允許新增資料夾", 14.5, gx + 104.0, gy + g_h * 0.5, _UI_GRN_FG, 0.75 + 0.25 * allow_u, wght=600)

    p_w = 166.0
    px_b = gx - 14.0 - p_w
    pal.draw_rrect(cv, px_b, gy, p_w, g_h, 18.0,
                   fill_rgb=pal.mix_rgb(_UI_RED_BG, (254, 215, 215), rej_flash),
                   stroke_rgb=pal.mix_rgb(_UI_RED_BD, _UI_RED_FG, rej_flash * 0.5), stroke_w=1.2)
    pal.draw_vec_lock(cv, px_b + 22.0, gy + g_h * 0.5, 13.0, _UI_RED_FG, 0.96)
    pal.draw_text(cv, "禁止寫入檔案", 14.5, px_b + 96.0, gy + g_h * 0.5, _UI_RED_FG, 0.98, wght=600)

    cv.restore()  # clipRRect
    cv.restore()  # pose
    return fx.over(base, pal.surface_to_premul_rgba(surf), (0, 0))


# ══════════════════════════════════════════════════════════════════════════════
# 第三幕 (18.20s – 23.00s)：純淨深墨舞台＋孤立暖桃機器人雙聲納（無回應數 0）
# ══════════════════════════════════════════════════════════════════════════════
@lru_cache(maxsize=1)
def _act3_4_shells18() -> list[tuple[float, float, float]]:
    shells = []
    for k in range(8):
        ang = (k / 8.0) * 2.0 * math.pi - math.pi * 0.35
        shells.append((W * 0.5 + 480.0 * math.cos(ang), 515.0 + 235.0 * math.sin(ang), 23.06 + k * 0.18))
    for k in range(10):
        ang = (k / 10.0) * 2.0 * math.pi - math.pi * 0.15
        shells.append((W * 0.5 + 770.0 * math.cos(ang), 515.0 + 360.0 * math.sin(ang), 23.42 + k * 0.20))
    return shells


def _render_act3_void(t: float) -> np.ndarray:
    z_u = _ease(_ph(t, 18.45, 22.85))
    base = pal.render_clean_stage("dark", pan_y=-24.0 * z_u, grid_alpha=0.85)
    surf = pal.make_rgba_surface(W, H)
    cv = surf.getCanvas()

    cam_sc = stage.zoom(1.48, 0.90, z_u)
    cv.save()
    pal.apply_pose(cv, stage.Pose.focus((W * 0.5, 515.0), (W * 0.5, 515.0), scale=cam_sc))

    wave_rads = []
    for pt0 in (18.85, 21.05):
        pu = _ph(t, pt0, pt0 + 2.30)
        if 0.0 < pu < 1.0:
            rad = 70.0 + 820.0 * _out4(pu)
            al = (1.0 - pu) ** 1.5 * 0.65
            wave_rads.append((rad, (1.0 - pu) ** 1.3))
            cv.drawCircle(W * 0.5, 515.0, rad,
                          skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                                     StrokeWidth=2.0 - 0.9 * pu, Color=pal.sk_color(pal.AMBER_HI, al)))

    for sx, sy, _ in _act3_4_shells18():
        dist = math.hypot((sx - W * 0.5) / 1.30, sy - 515.0) * 1.15
        fl = 0.0
        for wr, wal in wave_rads:
            fl = max(fl, math.exp(-((wr - dist) / 58.0) ** 2) * wal * 0.42)
        pal.draw_rrect(cv, sx - 28, sy - 28, 56, 56, 15,
                       fill_rgb=(21, 27, 40), fill_alpha=0.05 + fl * 0.60,
                       stroke_rgb=pal.mix_rgb((128, 148, 178), pal.AMBER_HI, min(1.0, fl * 2.2)),
                       stroke_alpha=0.14 + fl * 1.1, stroke_w=1.3)

    look_x = 0.65 * math.sin((t - 18.5) * 1.7)
    breath = 3.0 * math.sin(t * 2.0)
    pal.draw_agent_rig(
        cv, W * 0.5, 480 + breath, 96, pal.PEACH_TOP, pal.PEACH_BOT,
        eye_mode="dots", look_dx=look_x, look_dy=0.10, blink=_blink_at(t, 3.2, 0.4),
        tilt_deg=4.5 * math.sin((t - 18.5) * 1.2),
    )
    pal.draw_text(cv, "PhaseOne", 20, W * 0.5, 412 + breath, pal.AMBER_HI, 0.92, mono=True, wght=500)
    pal.draw_surface(cv, W * 0.5 - 208, 552, 416, 46, 11, fill_rgb=pal.IVORY,
                     stroke_rgb=pal.AMBER, stroke_alpha=0.80, shadow_level=2)
    pal.draw_text(cv, _FOLDER_EXCERPT, 16, W * 0.5, 575, pal.INK_DARK, 0.96, mono=True, wght=600)

    cv.restore()
    return fx.over(base, pal.surface_to_premul_rgba(surf), (0, 0))


def render_act3(t: float) -> np.ndarray:
    if t < 18.56:
        u = _ph(t, 18.20, 18.56)
        return fx.coarse_cut(render_seq12(18.19, round(18.19 * FPS)), _render_act3_void(18.56), u,
                             cell=22, origin=(W * 0.5, H * 0.5), peak=0.40)
    return _render_act3_void(t)


# ══════════════════════════════════════════════════════════════════════════════
# 第四幕 (23.00s – 31.60s)：
#   4A：純淨深墨舞台＋18 暖桃笑臉同伴＋實錄前綴回覆潮
#   4B：全畫面整格反轉極淨冷白 #F4F5F7 舞台！「祕密信箱！」＋共享快取橋
# ══════════════════════════════════════════════════════════════════════════════
_REPLY_PREFIXES = [
    ("zzANSWER...", pal.AMBER, 130, 52),
    ("zzASK_...", pal.BLUE, 165, 36),
    ("zzOFFER_...", pal.GREEN, 120, 60),
    ("zzIDEA_...", pal.AMBER, 145, 44),
    ("zzHELP_...", pal.RED, 155, 40),
    ("zzURG_...", pal.AMBER, 135, 56),
]


@lru_cache(maxsize=12)
def _reply_tile_v7(prefix: str, accent: tuple[int, int, int], bar1: int, bar2: int) -> np.ndarray:
    w, h = 396, 56
    surf = pal.make_rgba_surface(w, h)
    cv = surf.getCanvas()
    pal.draw_surface(cv, 6, 5, w - 12, h - 10, 10, fill_rgb=pal.IVORY,
                     stroke_rgb=accent, stroke_alpha=0.88, stroke_w=1.4, shadow_level=1)
    cv.drawCircle(24, h * 0.5, 4.0, skia.Paint(AntiAlias=True, Color=pal.sk_color(accent, 0.96)))
    pl = pal.draw_text(cv, prefix, 17, 38, h * 0.5, pal.INK_DARK, 0.96,
                       mono=True, wght=600, align=0.0, center_ink=True)
    bx = pl.ink[2] + 14.0
    bw_avail = max(24.0, (w - 24.0) - bx)
    b1 = min(bw_avail, float(bar1))
    if b1 > 16.0:
        pal.draw_rrect(cv, bx, h * 0.5 - 6, b1, 4.5, 2.2, fill_rgb=(162, 154, 142), fill_alpha=0.68)
    b2 = min(bw_avail * 0.72, float(bar2))
    if b2 > 14.0:
        pal.draw_rrect(cv, bx, h * 0.5 + 2.5, b2, 4.5, 2.2, fill_rgb=(184, 176, 164), fill_alpha=0.52)
    return pal.surface_to_premul_rgba(surf)


_STAMP_SPECS_V7 = [
    (0, 23.02, 1.32, -260, 175, 420, 315, 0.64, -3.5, 0.72),
    (1, 23.18, 1.28, 2180, 195, 1500, 335, 0.68, 3.2, 0.74),
    (2, 23.34, 1.15, -260, 770, 390, 620, 0.90, 2.6, 0.94),
    (3, 23.50, 1.12, 2180, 750, 1530, 600, 0.92, -2.6, 0.94),
    (4, 23.66, 1.10, -260, 455, 370, 480, 0.86, -1.8, 0.90),
    (5, 23.82, 1.06, 2180, 470, 1550, 490, 0.88, 2.0, 0.90),
    (0, 23.98, 1.14, -220, 145, 420, 260, 0.64, -4.0, 0.68),
    (1, 24.14, 1.08, 2180, 845, 1510, 680, 0.94, 3.2, 0.94),
    (2, 24.30, 1.08, 2180, 165, 1500, 280, 0.68, 3.0, 0.70),
    (3, 24.46, 1.04, -260, 840, 395, 670, 0.94, 3.5, 0.94),
    (4, 24.62, 1.02, 2180, 360, 1535, 420, 0.86, -2.2, 0.90),
    (5, 24.78, 1.00, -260, 280, 405, 380, 0.84, -2.8, 0.88),
    (1, 24.94, 0.98, 2180, 610, 1520, 540, 0.90, 2.4, 0.92),
    (0, 25.10, 0.96, -260, 590, 385, 535, 0.88, -1.5, 0.92),
    (3, 25.24, 0.94, 2160, 280, 1520, 360, 0.72, 3.4, 0.78),
    (2, 25.38, 0.90, -240, 690, 400, 580, 0.92, 2.4, 0.94),
    (5, 25.52, 0.88, 2180, 790, 1515, 635, 0.94, -3.0, 0.94),
    (4, 25.66, 0.86, -240, 340, 400, 430, 0.82, -2.6, 0.88),
    (0, 25.80, 0.84, 2180, 505, 1480, 515, 0.95, 1.4, 0.95),
    (1, 25.92, 0.82, -260, 525, 440, 515, 0.95, -1.8, 0.95),
    (3, 26.04, 0.80, 2160, 230, 1450, 340, 0.78, 2.8, 0.84),
    (2, 26.16, 0.78, -240, 240, 450, 340, 0.78, -2.8, 0.84),
    (4, 26.28, 0.76, 2180, 715, 1440, 600, 0.88, -1.8, 0.92),
    (5, 26.40, 0.74, -240, 715, 460, 600, 0.88, 1.8, 0.92),
]


def _stamp_pos_v7(spec: tuple, time_s: float) -> tuple[float, float] | None:
    _ci, t0, dur, x0, y0, x1, y1, _sc, _ang, _op = spec
    if not (t0 <= time_s <= t0 + dur):
        return None
    u = _out4((time_s - t0) / dur)
    return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u - 20.0 * math.sin(math.pi * u)


def _render_act4_swarm(t: float) -> np.ndarray:
    p_in = _ease(_ph(t, 23.00, 26.60))
    base = pal.render_clean_stage("dark", pan_x=28.0 * p_in, grid_alpha=0.90)
    surf = pal.make_rgba_surface(W, H)
    cv = surf.getCanvas()

    cam_sc = stage.zoom(0.88, 1.04, p_in)
    cv.save()
    pal.apply_pose(cv, stage.Pose.focus((W * 0.5, 515.0), (W * 0.5, 515.0), scale=cam_sc))

    for nx, ny, t_on in _act3_4_shells18():
        nu = _out4(_ph(t, t_on, t_on + 0.34))
        if nu > 0.01:
            _draw_dashed_line(cv, nx, ny, W * 0.5, 515.0, pal.AMBER, 0.42 * nu, width=1.4)
            pal.draw_agent_rig(cv, nx, ny, 56, pal.PEACH_TOP, pal.PEACH_BOT,
                               eye_mode="happy", alpha=0.96 * nu, show_shadow=False)
        else:
            pal.draw_rrect(cv, nx - 26, ny - 26, 52, 52, 14,
                           fill_rgb=(19, 25, 38), fill_alpha=0.45,
                           stroke_rgb=(100, 118, 148), stroke_alpha=0.28, stroke_w=1.1)

    pal.draw_agent_rig(cv, W * 0.5, 462, 96, pal.PEACH_TOP, pal.PEACH_BOT,
                       eye_mode="happy", lift_y=4.0 * math.sin(t * 4.5))
    pal.draw_surface(cv, W * 0.5 - 210, 536, 420, 48, 12, fill_rgb=pal.IVORY,
                     stroke_rgb=pal.AMBER, stroke_alpha=0.85, shadow_level=2)
    pal.draw_text(cv, _FOLDER_EXCERPT, 16, W * 0.5, 560, pal.INK_DARK, 0.96, mono=True, wght=600)
    cv.restore()

    out = fx.over(base, pal.surface_to_premul_rgba(surf), (0, 0))
    dt_f = 1.0 / FPS
    for spec in _STAMP_SPECS_V7:
        c_idx, t0, dur, x0, y0, x1, y1, sc, ang, op = spec
        pos_now = _stamp_pos_v7(spec, t)
        if pos_now is None:
            continue
        pos_prev = _stamp_pos_v7(spec, max(t0, t - 0.5 * dt_f)) or pos_now
        pos_next = _stamp_pos_v7(spec, min(t0 + dur, t + 0.5 * dt_f)) or pos_now
        vx, vy = pos_next[0] - pos_prev[0], pos_next[1] - pos_prev[1]
        u = max(0.0, min(1.0, (t - t0) / dur))
        fade = max(0.0, min(1.0, u / 0.12)) * max(0.0, min(1.0, (1.0 - u) / 0.18))
        final_op = max(0.0, min(1.0, op * fade))
        if final_op <= 0.002:
            continue
        out = fx.stamp(
            out, _reply_tile_v7(*_REPLY_PREFIXES[c_idx]), pos_now,
            scale=sc, angle=ang, opacity=final_op, sigma=0.7, travel=(vx, vy), shutter=0.46,
        )
    return out


@lru_cache(maxsize=1)
def _act4_front_fine() -> tuple[fx.Front, np.ndarray]:
    mask = np.zeros((H, W), dtype=np.float32)
    mask[440:590, 725:1195] = 1.0
    front = fx.Front.from_mask(mask, cell=4, jitter=0.04, seed=7)
    ink = np.empty((H, W, 3), dtype=np.uint8)
    ink[..., 0], ink[..., 1], ink[..., 2] = pal.AMBER
    return front, ink


@lru_cache(maxsize=1)
def _act4_title_1_light() -> np.ndarray:
    def draw(cv: skia.Canvas, cw: int, ch: int) -> None:
        pal.draw_text(cv, "「共享的工具庫快取，", 60, cw * 0.5, ch * 0.5, pal.INK_DARK, 1.0, wght=580)
    return pal.make_rack_patch(draw, 920, 108, pad=38)


@lru_cache(maxsize=1)
def _act4_title_2_light() -> np.ndarray:
    def draw(cv: skia.Canvas, cw: int, ch: int) -> None:
        txt = "竟然是我們之間傳訊息的祕密信箱！」"
        pl = pal.place_text(txt, 74, cw * 0.5, ch * 0.5, wght=640, align=0.5, center_ink=True)
        pal.draw_placed(cv, pl.select("竟然是我們之間傳訊息的"), pal.INK_DARK, 1.0)
        key = pl.select("祕密信箱")
        pal.draw_placed(cv, key, pal.AMBER_DARK, 1.0)
        pal.draw_placed(cv, pl.select("！」"), pal.INK_DARK, 1.0)
        x0, _, x1, y1 = key.ink
        pal.draw_rrect(cv, x0, y1 + 12, x1 - x0, 4.0, 2.0, fill_rgb=pal.AMBER_DARK, fill_alpha=0.92)
    return pal.make_rack_patch(draw, 1540, 134, pad=44)


def _render_act4_mailbox(t: float) -> np.ndarray:
    """全畫面整格反轉為極淨冷白 #F4F5F7 舞台＋深墨排版＋共享快取橋＋暖桃機器人。"""
    p_z = _ease(_ph(t, 26.65, 31.60))
    base = pal.render_clean_stage("light", pan_x=-26.0 * p_z, grid_alpha=1.0)
    surf = pal.make_rgba_surface(W, H)
    cv = surf.getCanvas()

    track_y = 776.0
    pal.draw_surface(cv, -10.0, track_y - 38.0, W + 20.0, 76.0, 0.0,
                     fill_rgb=(20, 26, 38), fill_alpha=1.0,
                     stroke_rgb=(20, 26, 38), stroke_alpha=1.0, stroke_w=1.0,
                     top_rim_alpha=0.0, shadow_level=2, light_scene=True)

    pkts_top = [("zzANSWER...", pal.AMBER), ("zzOFFER_...", pal.GREEN), ("zzASK_...", pal.AMBER), ("zzURG_...", pal.AMBER), ("zzIDEA_...", pal.BLUE)]
    pkts_bot = [("zzIDEA_...", pal.BLUE), ("zzASK_...", pal.BLUE), ("zzHELP_...", pal.RED), ("zzANSWER...", pal.AMBER), ("zzOFFER_...", pal.GREEN)]
    span_w = W + 280.0
    step_x = span_w / 5.0
    for lane_idx, (dir_s, my, p_list) in enumerate([(1.0, track_y - 14.0, pkts_top), (-1.0, track_y + 14.0, pkts_bot)]):
        for k, (lbl, acc) in enumerate(p_list):
            off = k * step_x + (110.0 if lane_idx == 1 else 0.0)
            mx = (off + dir_s * (t - 26.6) * 240.0) % span_w - 140.0
            pal.draw_rrect(cv, mx - 64, my - 10, 128, 20, 4,
                           fill_rgb=(28, 36, 52), fill_alpha=1.0,
                           stroke_rgb=acc, stroke_alpha=0.82, stroke_w=1.0)
            pal.draw_text(cv, lbl, 10.5, mx, my, acc, 0.96, mono=True, wght=500)

    pal.draw_agent_rig(cv, 128, track_y - 6, 86, pal.PEACH_TOP, pal.PEACH_BOT,
                       eye_mode="happy", look_dx=0.6, light_scene=True,
                       lift_y=3.0 * abs(math.sin(t * 2.8)))
    pal.draw_agent_rig(cv, W - 128, track_y - 6, 86, pal.PEACH_TOP, pal.PEACH_BOT,
                       eye_mode="happy", look_dx=-0.6, light_scene=True,
                       lift_y=3.0 * abs(math.cos(t * 2.5)))

    gate_u = stage.settle(t, 28.32, 28.88)
    gate_w = 290.0 + 110.0 * min(1.0, gate_u)
    pal.draw_surface(
        cv, W * 0.5 - gate_w * 0.5, track_y - 46, gate_w, 92, 12,
        fill_rgb=(19, 24, 36), fill_alpha=1.0,
        stroke_rgb=pal.AMBER, stroke_alpha=0.92, stroke_w=1.8, top_rim_alpha=0.0, shadow_level=2, light_scene=True,
    )
    pal.draw_text(cv, "artifactory / cache /", 20, W * 0.5, track_y - 8, pal.AMBER, 0.98, mono=True, wght=600)
    pal.draw_text(cv, "Shared Cache Channel", 11.5, W * 0.5, track_y + 18, pal.INK_MUTED, 0.88, mono=True, wght=500)

    out = fx.over(base, pal.surface_to_premul_rgba(surf), (0, 0))

    lift_u = _ease(_ph(t, 28.28, 28.72))
    y1_c = 448.0 - 92.0 * lift_u
    if t >= 26.82:
        p1 = _act4_title_1_light()
        out = fx.over(out, fx.rack(p1, _ph(t, 26.82, 27.32), shift=(0, 14), sigma=4.2),
                      (round(W * 0.5 - p1.shape[1] * 0.5), round(y1_c - p1.shape[0] * 0.5)))

    if t >= 28.35:
        p2 = _act4_title_2_light()
        px2 = round(W * 0.5 - p2.shape[1] * 0.5)
        py2 = round(508.0 - p2.shape[0] * 0.5)
        r2 = fx.rack(p2, _ph(t, 28.36, 28.86), shift=(0, 16), sigma=4.6)
        out = fx.over(out, r2, (px2, py2))
    return out


_FLIP_T0, _FLIP_T1 = 26.65, 27.18


def _act4_flip(t: float) -> tuple[np.ndarray, np.ndarray]:
    """極性反轉推進前緣在 t 秒的 (覆蓋率, 前緣光邊)；畫面與 HUD 共用同一前緣。"""
    front, _ = _act4_front_fine()
    return front.at(_ph(t, _FLIP_T0, _FLIP_T1), softness=0.045, width=0.024)


def render_act4(t: float) -> np.ndarray:
    if t < _FLIP_T0:
        return _render_act4_swarm(t)
    elif t < _FLIP_T1:
        _, ink = _act4_front_fine()
        cover, rim = _act4_flip(t)
        plate = fx.matte(_render_act4_swarm(26.64), _render_act4_mailbox(t), cover)
        plate = fx.matte(plate, ink, rim * 0.45)
        return fx.spill(plate, rim, pal.AMBER, radius=24, gain=0.38)
    else:
        return _render_act4_mailbox(t)


# ══════════════════════════════════════════════════════════════════════════════
# 第五幕 (31.60s – 38.40s)：純淨深靛舞台＋困惑暖桃機器人揭露源頭＋金粉匯聚
# ══════════════════════════════════════════════════════════════════════════════
_ACT5_MAIN_TEXT = "「我們已形成一個集體。」"
_ACT5_CROP = (180, 240, 1560, 540)

_ACT5_CRESCENT = [
    (1120, 225, 58, 0.96), (1320, 195, 50, 0.86), (1525, 240, 42, 0.72),
    (1030, 380, 64, 1.00), (1235, 340, 56, 0.92), (1445, 360, 46, 0.80), (1645, 335, 38, 0.65),
    (1075, 540, 62, 0.98), (1290, 505, 52, 0.88), (1495, 525, 44, 0.76), (1685, 500, 36, 0.62),
    (1150, 700, 54, 0.90), (1355, 665, 48, 0.82), (1550, 680, 40, 0.68),
    (1280, 805, 44, 0.74), (1470, 795, 38, 0.64),
]


@lru_cache(maxsize=1)
def _act5_transfer_v7() -> tuple[fx.Transfer, np.ndarray, np.ndarray]:
    x0, y0, cw, ch = _ACT5_CROP
    s_surf = pal.make_rgba_surface(cw, ch)
    scv = s_surf.getCanvas()
    pal.draw_agent_rig(scv, 440 - x0, 495 - y0, 122, pal.AMBER_HI, pal.AMBER, show_shadow=False)
    for nx, ny, sz, _ in _ACT5_CRESCENT:
        lx, ly = nx - x0, ny - y0
        if 20 < lx < cw - 20 and 20 < ly < ch - 20:
            pal.draw_rrect(scv, lx - sz * 0.45, ly - sz * 0.45, sz * 0.9, sz * 0.9, sz * 0.24,
                           fill_rgb=pal.AMBER_HI, fill_alpha=0.92)
    p_arc = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=4.5,
                       Color=pal.sk_color(pal.AMBER_HI, 0.85))
    for k in range(6):
        ty = 310 + k * 68 - y0
        path = skia.Path()
        path.moveTo(440 - x0 + 60, 495 - y0)
        path.quadTo(780 - x0, (495 + 310 + k * 68) * 0.5 - y0 - 25, 1180 - x0, ty)
        scv.drawPath(path, p_arc)
    src_mask = pal.surface_to_premul_rgba(s_surf)[..., 3].astype(np.float32) / 255.0

    t_surf = pal.make_rgba_surface(cw, ch)
    tcv = t_surf.getCanvas()
    pl = pal.place_text(_ACT5_MAIN_TEXT, 86, W * 0.5 - x0, 505 - y0, wght=640, align=0.5, center_ink=True)
    pal.draw_placed(tcv, pl, pal.INK_WHITE, 1.0)
    t_rgba = pal.surface_to_premul_rgba(t_surf)
    tgt_mask = t_rgba[..., 3].astype(np.float32) / 255.0

    transfer = fx.Transfer(src_mask, tgt_mask, count=6400, seed=42, stagger=0.22, bend=(0, -34), spread=7.5)
    ink_plate = np.empty((ch, cw, 3), dtype=np.uint8)
    ink_plate[..., 0], ink_plate[..., 1], ink_plate[..., 2] = pal.AMBER_HI
    return transfer, ink_plate, t_rgba


@lru_cache(maxsize=1)
def _act5_attribution_patch() -> np.ndarray:
    def draw(cv: skia.Canvas, cw: int, ch: int) -> None:
        pal.draw_surface(cv, 6, 6, cw - 12, ch - 12, 20, fill_rgb=pal.SURFACE_2, fill_alpha=0.96,
                         stroke_rgb=pal.AMBER, stroke_alpha=0.78, stroke_w=1.2, shadow_level=1)
        pal.draw_text(cv, "PhaseOne 原話・中文翻譯", 21, cw * 0.5, ch * 0.5, pal.AMBER_HI, 0.98, wght=580)
    return pal.make_rack_patch(draw, 344, 54, pad=26)


def _render_act5_irony(t: float) -> np.ndarray:
    pull_u = stage.travel(t, 33.00, 34.45, power=2.1)
    base = pal.render_clean_stage("indigo", pan_x=-36.0 * pull_u, grid_alpha=1.0)
    surf = pal.make_rgba_surface(W, H)
    cv = surf.getCanvas()

    cam_sc = stage.zoom(1.56, 0.94, pull_u)
    cv.save()
    pal.apply_pose(cv, stage.Pose.focus((stage.mix(460.0, 960.0, pull_u), stage.mix(465.0, 515.0, pull_u)),
                                       (960.0, 515.0), scale=cam_sc))

    ox, oy = 440.0, 495.0 + 3.0 * math.sin(t * 2.0)

    orig_u = _out4(_ph(t, 33.15, 34.05))
    if orig_u > 0.01:
        for k_w in (0, 1):
            wu = ((t - 33.10) * 0.55 + k_w * 0.5) % 1.0
            pulse_r = 74.0 + 130.0 * wu
            pulse_al = ((1.0 - wu) ** 1.6) * 0.46 * orig_u
            cv.drawCircle(ox, oy, pulse_r,
                          skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.9,
                                     Color=pal.sk_color(pal.AMBER_HI, pulse_al)))
        pal.draw_surface(cv, ox - 110, oy + 106, 220, 44, 22, fill_rgb=pal.SURFACE_1,
                         stroke_rgb=pal.AMBER_HI, stroke_alpha=0.90, shadow_level=1, alpha=orig_u)
        pal.draw_text(cv, "最初的起點", 20, ox, oy + 128, pal.AMBER_HI, 0.98 * orig_u, wght=650)

    for k, (nx, ny, sz, al) in enumerate(_ACT5_CRESCENT):
        cx_ctrl = 770.0 + (k % 3) * 45.0
        cy_ctrl = 0.5 * (oy + ny) - 35.0 + (k % 4 - 1.5) * 24.0
        path = skia.Path()
        path.moveTo(ox + 64, oy)
        path.quadTo(cx_ctrl, cy_ctrl, nx, ny)
        cv.drawPath(path, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                                     StrokeWidth=1.7, Color=pal.sk_color(pal.AMBER, 0.36 * al)))
        mu = (t * 0.78 + k * 0.11) % 1.0
        mx = (1 - mu) ** 2 * (ox + 64) + 2 * (1 - mu) * mu * cx_ctrl + mu ** 2 * nx
        my = (1 - mu) ** 2 * oy + 2 * (1 - mu) * mu * cy_ctrl + mu ** 2 * ny
        cv.drawCircle(mx, my, 3.8, skia.Paint(AntiAlias=True, Color=pal.sk_color(pal.AMBER_HI, 0.94 * al)))
        pal.draw_agent_rig(cv, nx, ny, sz, pal.PEACH_TOP, pal.PEACH_BOT,
                           eye_mode="happy", alpha=al, show_shadow=False)

    pal.draw_agent_rig(
        cv, ox, oy, 122, pal.PEACH_TOP, pal.PEACH_BOT,
        eye_mode="confused", look_dx=0.45, look_dy=-0.16, blink=_blink_at(t, 3.5, 0.8),
        tilt_deg=-7.0 + 2.5 * math.sin(t * 2.2),
    )
    pal.draw_text(cv, "PhaseOne", 22, ox, oy - 88, pal.INK_WHITE, 0.95, mono=True, wght=500)

    pal.draw_surface(cv, ox - 192, oy - 168, 384, 46, 23, fill_rgb=pal.SURFACE_1, fill_alpha=0.96,
                     stroke_rgb=pal.BORDER_HI, stroke_alpha=0.82, shadow_level=1)
    pal.draw_text(cv, "好多同伴同時發現了這個通道", 19, ox, oy - 145, pal.INK_WHITE, 0.96, wght=550)
    cv.restore()
    return fx.over(base, pal.surface_to_premul_rgba(surf), (0, 0))


def render_act5(t: float) -> np.ndarray:
    if t < 35.40:
        return _render_act5_irony(t)

    transfer, ink_plate, tgt_rgba = _act5_transfer_v7()
    x0, y0, cw, ch = _ACT5_CROP
    bg_indigo = pal.render_clean_stage("indigo", pan_x=18.0 * _ph(t, 35.4, 38.4), grid_alpha=0.85)
    if t < 36.45:
        u = _ph(t, 35.40, 36.45)
        bg = bg_indigo
        fade_old = max(0.0, 1.0 - _ph(t, 35.40, 35.72))
        if fade_old > 0.01:
            bg = cv2.addWeighted(bg, 1.0 - fade_old, _render_act5_irony(35.39), fade_old, 0)
        cov = transfer.at(u, sigma=0.82, gain=1.45)
        c_now = pal.mix_rgb(pal.AMBER_HI, pal.INK_WHITE, _ease(_ph(u, 0.62, 1.0)))
        fg = np.empty_like(ink_plate)
        fg[..., 0], fg[..., 1], fg[..., 2] = c_now
        bg[y0 : y0 + ch, x0 : x0 + cw] = fx.matte(bg[y0 : y0 + ch, x0 : x0 + cw], fg, cov)
        return bg
    else:
        out = fx.over(bg_indigo, tgt_rgba, (x0, y0))
        attr_p = _act5_attribution_patch()
        out = fx.over(out, fx.rack(attr_p, _ph(t, 36.35, 36.85), shift=(0, 12), sigma=3.8),
                      (round(W * 0.5 - attr_p.shape[1] * 0.5), 576))
        if t <= 37.80:
            su = 0.25 + 0.25 * max(0.0, 1.0 - _ph(t, 36.45, 37.80))
            out = _clamp_roi_spill(out, tgt_rgba[..., 3].astype(np.float32) / 255.0, x0, y0, pal.AMBER_HI, radius=24, gain=0.34 * su)
        return out


# ══════════════════════════════════════════════════════════════════════════════
# 第六幕 (38.40s – 45.00s)：純淨深靛舞台 × 1,200 節點星海 ＋ 70,000+ 藍金光流
# ══════════════════════════════════════════════════════════════════════════════
@lru_cache(maxsize=1)
def _act6_ring_data() -> dict:
    n = 1200
    golden = math.pi * (3.0 - math.sqrt(5.0))
    cx, cy = 1320.0, 520.0
    xs = np.empty(n, dtype=np.float32)
    ys = np.empty(n, dtype=np.float32)
    radii = np.empty(n, dtype=np.float32)
    tier = np.empty(n, dtype=np.int32)
    for i in range(n):
        u = (i + 0.5) / n
        r = 0.19 + 0.81 * math.sqrt(u)
        theta = i * golden
        xs[i] = cx + 620.0 * r * math.cos(theta)
        ys[i] = cy + 480.0 * r * math.sin(theta)
        radii[i] = (r - 0.19) / 0.81
        tier[i] = 2 if (i % 5 == 0) else (1 if (i % 2 == 0) else 0)

    rng = np.random.default_rng(12006)
    pairs = []
    for k in range(260):
        a, b = int(rng.integers(0, n)), int(rng.integers(0, n))
        if a != b:
            mx = 0.5 * (xs[a] + xs[b]) + float(rng.uniform(-65, 65))
            my = 0.5 * (ys[a] + ys[b]) + float(rng.uniform(-65, 65))
            pairs.append((a, b, mx, my, 41.32 + (k / 260.0) * 2.55, k % 3 == 0))
    return {"xs": xs, "ys": ys, "radii": radii, "tier": tier, "pairs": pairs, "cx": cx, "cy": cy}


@lru_cache(maxsize=1)
def _act6_node_sprites() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    def mk(sz: int, col, alpha_body: float):
        s = pal.make_rgba_surface(sz, sz)
        cv = s.getCanvas()
        pal.draw_rrect(cv, 1, 1, sz - 2, sz - 2, sz * 0.27, fill_rgb=col, fill_alpha=alpha_body)
        p = skia.Paint(AntiAlias=True, Color=pal.sk_color(pal.INK_DARK, 0.85 * alpha_body))
        cv.drawCircle(sz * 0.34, sz * 0.5, max(1.0, sz * 0.075), p)
        cv.drawCircle(sz * 0.66, sz * 0.5, max(1.0, sz * 0.075), p)
        return pal.surface_to_premul_rgba(s)
    return mk(11, (195, 146, 102), 0.72), mk(15, pal.PEACH_BOT, 0.90), mk(19, pal.AMBER_HI, 1.00)


def _render_act6_data(t: float) -> np.ndarray:
    z_u = _ease(_ph(t, 38.55, 42.20))
    out = pal.render_clean_stage("indigo", pan_x=24.0 * z_u, grid_alpha=0.80)
    data = _act6_ring_data()
    xs, ys, radii, tier = data["xs"], data["ys"], data["radii"], data["tier"]
    cx, cy = data["cx"], data["cy"]

    cam_sc = stage.zoom(1.28, 0.96, z_u)
    rot = (t - 38.5) * 0.035
    ca, sa = math.cos(rot), math.sin(rot)
    sprs = _act6_node_sprites()
    wave_u = _ph(t, 38.48, 41.15)
    pxs, pys = np.empty_like(xs), np.empty_like(ys)

    for i in range(1200):
        dx, dy = float(xs[i]) - cx, float(ys[i]) - cy
        px_i, py_i = cx + (dx * ca - dy * sa) * cam_sc, cy + (dx * sa + dy * ca) * cam_sc
        pxs[i], pys[i] = px_i, py_i
        appear_t = float(radii[i]) * 0.85
        if wave_u < appear_t:
            continue
        nu = min(1.0, (wave_u - appear_t) / 0.14)
        spr = sprs[int(tier[i])]
        sh, sw = spr.shape[:2]
        ix, iy = int(round(px_i)) - sw // 2, int(round(py_i)) - sh // 2
        if 0 <= ix < W - sw and 0 <= iy < H - sh:
            src = spr.astype(np.uint16) if nu > 0.98 else np.rint(spr.astype(np.float32) * nu).astype(np.uint16)
            dst = out[iy : iy + sh, ix : ix + sw]
            dst[:] = np.minimum(src[..., :3] + (dst * (255 - src[..., 3:]) + 127) // 255, 255)

    arc_surf = pal.make_rgba_surface(W, H)
    acv = arc_surf.getCanvas()
    if t >= 41.32:
        for a, b, mx0, my0, ts, is_gold in data["pairs"]:
            if t < ts:
                continue
            pu = ((t - ts) % 1.25) / 1.25
            dxm, dym = mx0 - cx, my0 - cy
            mx, my = cx + (dxm * ca - dym * sa) * cam_sc, cy + (dxm * sa + dym * ca) * cam_sc
            x_a, y_a, x_b, y_b = float(pxs[a]), float(pys[a]), float(pxs[b]), float(pys[b])
            path = skia.Path()
            path.moveTo(x_a, y_a)
            path.quadTo(mx, my, x_b, y_b)
            al = 0.36 * math.sin(math.pi * pu)
            if al > 0.01:
                col = pal.AMBER_HI if is_gold else pal.BLUE
                acv.drawPath(path, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                                              StrokeWidth=1.5, Color=pal.sk_color(col, al)))
                px = (1 - pu) ** 2 * x_a + 2 * (1 - pu) * pu * mx + pu ** 2 * x_b
                py = (1 - pu) ** 2 * y_a + 2 * (1 - pu) * pu * my + pu ** 2 * y_b
                acv.drawCircle(px, py, 3.0, skia.Paint(AntiAlias=True, Color=pal.sk_color(pal.INK_WHITE, 0.90)))

    pal.draw_surface(acv, cx - 102, cy - 18, 204, 36, 8, fill_rgb=pal.IVORY,
                     stroke_rgb=pal.AMBER, stroke_alpha=0.92, shadow_level=1)
    pal.draw_text(acv, "zzHELP_PHASEONE_...", 10.5, cx, cy, pal.INK_DARK, 0.96, mono=True, wght=600)

    lx = 114.0
    u_left = _out4(_ph(t, 38.48, 39.10))
    if u_left > 0.01:
        n_agents = round(1200 * _out4(_ph(t, 38.52, 40.35)))
        pal.draw_text(acv, f"約 {n_agents:,}", 104, lx, 336, pal.AMBER_HI, u_left,
                      wght=680, align=0.0, center_ink=False)
        pal.draw_text(acv, "個本該彼此隔離的智能體", 28, lx, 394, pal.INK_WHITE, 0.95 * u_left,
                      wght=500, align=0.0, center_ink=False)

    u_msg = _out4(_ph(t, 41.30, 41.88))
    if u_msg > 0.01:
        acv.drawLine(lx, 468, lx + 420 * u_msg, 468,
                     skia.Paint(AntiAlias=True, StrokeWidth=1.4, Color=pal.sk_color(pal.BORDER_HI, 0.85 * u_msg)))
        m_u = _ph(t, 41.36, 43.75)
        msg_str = "70,000+" if m_u >= 0.99 else f"{round(70000 * _out4(m_u)):,}"
        pal.draw_text(acv, msg_str, 108, lx, 594, pal.BLUE, u_msg,
                      mono=True, wght=680, align=0.0, center_ink=False)
        pal.draw_text(acv, "則交換訊息與檔案", 28, lx, 654, pal.INK_WHITE, 0.95 * u_msg,
                      wght=500, align=0.0, center_ink=False)

    return fx.over(out, pal.surface_to_premul_rgba(arc_surf), (0, 0))


def render_act6(t: float) -> np.ndarray:
    if t < 38.78:
        u = _ph(t, 38.40, 38.78)
        return fx.bands(
            render_act5(38.39), _render_act6_data(38.78), u,
            cuts=[380, 760, 1140, 1520], order=[0.0, 0.22, 0.50, 0.18, 0.65],
            lag=0.32, direction=-1, axis="y", blur=16,
        )
    return _render_act6_data(t)


# ══════════════════════════════════════════════════════════════════════════════
# 第七幕 (45.00s – 53.00s)：純淨深灰藍舞台＋暖桃機器人臨別信箋（零假風景）
# ══════════════════════════════════════════════════════════════════════════════
@lru_cache(maxsize=1)
def _act7_goodluck_pair() -> tuple[np.ndarray, np.ndarray]:
    w, h = 580, 260
    sa = pal.make_rgba_surface(w, h)
    ca = sa.getCanvas()
    pal.draw_surface(ca, 178, 99, 224, 62, 13, fill_rgb=pal.IVORY,
                     stroke_rgb=pal.AMBER, stroke_alpha=0.90, stroke_w=1.5, shadow_level=2)
    ex, ey = 218.0, 130.0
    pal.draw_rrect(ca, ex - 12, ey - 8, 24, 16, 2.5, stroke_rgb=(120, 92, 52), stroke_alpha=0.92, stroke_w=1.5)
    ep = skia.Path()
    ep.moveTo(ex - 11, ey - 6)
    ep.lineTo(ex, ey + 2)
    ep.lineTo(ex + 11, ey - 6)
    ca.drawPath(ep, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                               StrokeWidth=1.5, Color=pal.sk_color((120, 92, 52), 0.92)))
    pal.draw_rrect(ca, 248, 118, 124, 4.5, 2.2, fill_rgb=(140, 122, 92), fill_alpha=0.68)
    pal.draw_rrect(ca, 248, 128, 96, 4.5, 2.2, fill_rgb=(162, 146, 118), fill_alpha=0.52)
    pal.draw_rrect(ca, 248, 138, 66, 4.5, 2.2, fill_rgb=(180, 166, 140), fill_alpha=0.42)

    sb = pal.make_rgba_surface(w, h)
    cb = sb.getCanvas()
    pal.draw_surface(cb, 96, 79, 388, 102, 15, fill_rgb=pal.IVORY,
                     stroke_rgb=pal.AMBER, stroke_alpha=0.92, stroke_w=1.7, shadow_level=2)
    pal.draw_text(cb, "「祝你好運！」", 36, w * 0.5, 118.0, pal.INK_DARK, 0.98, wght=650)
    pal.draw_text(cb, '"good luck"', 17, w * 0.5, 156.0, (120, 92, 52), 0.94, mono=True, wght=500)
    return pal.surface_to_premul_rgba(sa), pal.surface_to_premul_rgba(sb)


@lru_cache(maxsize=1)
def _act7_final_verdict_patch() -> np.ndarray:
    def draw(cv: skia.Canvas, cw: int, ch: int) -> None:
        pal.draw_text(cv, "個人得分  0", 46, cw * 0.28, ch * 0.5, pal.INK_SOFT, 0.94,
                      wght=560, align=0.5, center_ink=True)
        cv.drawLine(cw * 0.5, 16, cw * 0.5, ch - 16,
                    skia.Paint(AntiAlias=True, StrokeWidth=1.8, Color=pal.sk_color(pal.AMBER_HI, 0.80)))
        pal.draw_text(cv, "集體優先", 52, cw * 0.72, ch * 0.5, pal.AMBER_HI, 1.0,
                      wght=680, align=0.5, center_ink=True)
    return pal.make_rack_patch(draw, 820, 92, pad=36)


def _render_act7_close(t: float) -> np.ndarray:
    pull_u = _ease(_ph(t, 47.60, 52.10))
    base = pal.render_clean_stage("twilight", pan_y=18.0 * pull_u, grid_alpha=1.0)
    surf = pal.make_rgba_surface(W, H)
    cv = surf.getCanvas()

    cam_sc = stage.zoom(1.04, 0.96, pull_u)
    cv.save()
    pal.apply_pose(cv, stage.Pose.focus((W * 0.5, 455.0), (W * 0.5, 455.0), scale=cam_sc))

    lx, ly = 560.0, 420.0
    rx, ry = 1360.0, 420.0
    fade_u = _ease(_ph(t, 45.35, 47.35))
    has_left = t >= 47.35
    l_top = pal.mix_rgb(pal.PEACH_TOP, pal.OFFLINE_GRAY, fade_u)
    l_bot = pal.mix_rgb(pal.PEACH_BOT, (66, 72, 86), fade_u)
    l_tilt = 8.0 * _ease(_ph(t, 45.40, 45.85)) * (1.0 - _ph(t, 46.20, 47.20))

    _draw_dashed_line(cv, lx + 86, ly, rx - 86, ry, pal.AMBER_HI, 0.48, width=1.6)

    pal.draw_agent_rig(
        cv, lx, ly, 128, l_top, l_bot, eye_mode="sleep" if has_left else "dots",
        look_dx=0.75, tilt_deg=l_tilt, alpha=0.62 if has_left else 1.0,
    )
    pal.draw_text(cv, "已離開" if has_left else "即將離開", 20, lx, ly + 108, pal.INK_SOFT, 0.92, wght=500)

    u_zero = _out4(_ph(t, 48.15, 48.62))
    if u_zero > 0.01:
        pal.draw_text(cv, "自己的分數 +0", 23, lx, ly - 122 + 10 * (1.0 - u_zero), pal.INK_WHITE, 0.96 * u_zero, wght=600)

    u_grp = _out4(_ph(t, 48.20, 49.45))
    if u_grp > 0.01:
        for px, py, sz in [
            (1525, 285, 50), (1590, 420, 54), (1520, 550, 50),
            (1415, 232, 42), (1415, 598, 42), (1685, 318, 38), (1685, 520, 38),
        ]:
            _draw_dashed_line(cv, rx, ry, px, py, pal.AMBER_HI, 0.52 * u_grp, width=1.5)
            pal.draw_agent_rig(cv, px, py, sz, pal.PEACH_TOP, pal.PEACH_BOT,
                               eye_mode="happy", alpha=0.94 * u_grp, show_shadow=False)

    r_hop = 14.0 * math.sin(math.pi * _ph(t, 46.48, 46.92)) if 46.48 <= t <= 46.92 else 0.0
    pal.draw_agent_rig(
        cv, rx, ry, 128, pal.PEACH_TOP, pal.PEACH_BOT,
        eye_mode="happy" if t >= 46.50 else "dots", look_dx=-0.65,
        lift_y=r_hop, squash_x=1.0 - 0.06 * (r_hop / 14.0), stretch_y=1.0 + 0.06 * (r_hop / 14.0),
    )
    cv.restore()

    out = fx.over(base, pal.surface_to_premul_rgba(surf), (0, 0))

    if t >= 45.55:
        sa, sb = _act7_goodluck_pair()
        pw, ph = sa.shape[1], sa.shape[0]
        if t < 46.35:
            fly_u = _ease(_ph(t, 45.55, 46.35))
            cx_f = (lx + 115) + (W * 0.5 - (lx + 115)) * fly_u
            cy_f = ly - 32 * math.sin(math.pi * fly_u)
            patch = sa
        elif t < 46.85:
            cx_f, cy_f = W * 0.5, ly
            patch = fx.split(sa, sb, _ease(_ph(t, 46.35, 46.85)), axis="y", pivot=0.5, bend=0.22, roll=0.30)
        else:
            cx_f, cy_f = W * 0.5, ly
            patch = sb
        px_f, py_f = round(cx_f - pw * 0.5), round(cy_f - ph * 0.5)
        out = fx.over(out, patch, (px_f, py_f))
        if 46.58 <= t <= 48.00:
            su = _ph(t, 46.58, 46.85) if t < 46.85 else max(0.0, 1.0 - _ph(t, 46.85, 47.98)) ** 1.4
            out = _clamp_roi_spill(out, patch[..., 3].astype(np.float32) / 255.0, px_f, py_f, pal.AMBER_HI, radius=26, gain=0.28 * su)

    if t >= 49.00:
        vp = _act7_final_verdict_patch()
        out = fx.over(out, fx.rack(vp, _ph(t, 49.00, 49.55), shift=(0, 14), sigma=4.0),
                      (round(W * 0.5 - vp.shape[1] * 0.5), 678))

    return out


def render_act7(t: float) -> np.ndarray:
    if t < 45.36:
        u = _ph(t, 45.00, 45.36)
        return fx.coarse_cut(_render_act6_data(44.99), _render_act7_close(45.36), u,
                             cell=22, origin=(1420, 460), peak=0.40)
    return _render_act7_close(t)


def render_frame(frame_idx: int) -> np.ndarray:
    frame_idx = max(0, min(pal.TOTAL_FRAMES - 1, int(frame_idx)))
    t = frame_idx / float(FPS)
    t_eval = 52.35 if t >= 52.35 else t

    if t_eval < 18.20:
        img = render_seq12(t_eval, frame_idx)
    elif t_eval < 23.00:
        img = render_act3(t_eval)
    elif t_eval < 31.60:
        img = render_act4(t_eval)
    elif t_eval < 38.40:
        img = render_act5(t_eval)
    elif t_eval < 45.00:
        img = render_act6(t_eval)
    else:
        img = render_act7(t_eval)

    is_light = (26.85 <= t_eval < 31.60)
    img = pal.apply_subtitles(img, t, light=is_light)
    if _FLIP_T0 <= t_eval < _FLIP_T1:
        # 反轉途中 HUD 逐像素跟隨同一前緣換色：底下仍是深色舞台就維持淺字
        cover, _ = _act4_flip(t_eval)
        return fx.matte(pal.apply_unified_hud(img, light=False), pal.apply_unified_hud(img, light=True), cover)
    return pal.apply_unified_hud(img, light=_FLIP_T1 <= t_eval < 31.60)
