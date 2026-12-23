"""v7 純淨 Cinetic 舞台底層（零壁紙背景 × 精密 80px 座標格線 × 雙極性統一 HUD × 暖桃機器人）。

核心規範（嚴格遵循 Cinetic skill taste.md 與 worlds.md）：
1. 徹底移除所有圖片／影片底板、暗角、柔光霧氣與模糊舊 UI 背景。
2. 提供四種純淨平塗色面舞台 render_clean_stage：
   - "dark"     : #0D1119 深墨藍 + 80px 細格線與小十字交點
   - "light"    : #F4F5F7 極淨冷白 + 80px 細灰格線與小十字交點（Act 4B 極性反轉）
   - "indigo"   : #0B101C 深靛 + 80px 細座標點陣
   - "twilight" : #0F1420 沉靜深灰藍 + 極淡 80px 水平基準線
3. 完整保留標誌性暖桃圓角方塊機器人 draw_agent_rig 與原生 Skia 向量圖示（零缺字風險）。
4. 雙極性統一左上角 HUD apply_unified_hud（鎖定 1080p (100, 33)，深淺舞台皆清晰可讀）。
5. 明確使用 kRGBA_8888_ColorType + kPremul_AlphaType，杜絕 Windows BGR/RGB 色偏。
"""
from __future__ import annotations

from functools import lru_cache
import json
import math
import os
from pathlib import Path
import sys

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
if str(CINETIC_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(CINETIC_SCRIPTS))

import fx  # noqa: E402
import lettering  # noqa: E402
import stage  # noqa: E402

W, H = 1920, 1080
FPS = 60
TOTAL_FRAMES = 3180  # 53.00s
T0_MASTER = 289.0


def _resolve_font(env_key: str, candidates: list[str], fallback: str) -> str:
    env_val = os.environ.get(env_key)
    if env_val and Path(env_val).exists():
        return env_val
    for c in candidates:
        if Path(c).exists():
            return c
    return fallback


FONT_ZH = _resolve_font(
    "FONT_ZH",
    [
        r"C:\Windows\Fonts\NotoSansTC-VF.ttf",
        "/Library/Fonts/NotoSansTC-VF.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ],
    r"C:\Windows\Fonts\NotoSansTC-VF.ttf",
)
FONT_MONO = _resolve_font(
    "FONT_MONO",
    [
        r"C:\Windows\Fonts\CascadiaMono.ttf",
        "/Library/Fonts/CascadiaMono.ttf",
        "/System/Library/Fonts/SFNSMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ],
    r"C:\Windows\Fonts\CascadiaMono.ttf",
)


def _resolve_master_subs() -> Path:
    env_val = os.environ.get("MASTER_SUBS_PATH")
    if env_val:
        return Path(env_val)
    local_asset = V7_DIR / "assets" / "master_subs.json"
    if local_asset.exists():
        return local_asset
    return Path(r"D:\01\重構工程_1212\master_chain\master_subs.json")


MASTER_SUBS_PATH = _resolve_master_subs()
AUDIO_META_PATH = V7_DIR / "assets" / "seg3A_v7_audio_meta.json"

# ── 純淨舞台色彩規範 (RGB uint8) ────────────────────────────────────────────
STAGE_DARK = (13, 17, 25)         # #0D1119
STAGE_LIGHT = (244, 245, 247)     # #F4F5F7
STAGE_INDIGO = (11, 16, 28)       # #0B101C
STAGE_TWILIGHT = (15, 20, 32)     # #0F1420

SURFACE_1 = (19, 24, 36)          # #131824
SURFACE_2 = (26, 33, 48)
SURFACE_3 = (34, 43, 62)
BORDER_SUB = (34, 44, 62)
BORDER = (40, 51, 71)             # #283347
BORDER_HI = (84, 102, 134)

INK_WHITE = (244, 245, 247)
INK_SOFT = (206, 214, 228)
INK_MUTED = (148, 160, 182)
INK_DIM = (96, 108, 130)
INK_DARK = (20, 26, 38)           # #141A26 純白舞台高對比深墨
IVORY = (244, 245, 247)

AMBER = (232, 168, 107)           # #E8A86B (統一暖金主強調)
AMBER_HI = (255, 216, 158)
AMBER_BORN = (255, 213, 158)
AMBER_DARK = (184, 102, 30)       # #B8661E 純白舞台高對比暖琥珀褐
PEACH_TOP = (252, 201, 146)
PEACH_BOT = (229, 157, 94)
BLUE = (77, 142, 255)
RED = (229, 83, 83)
GREEN = (74, 204, 138)
OFFLINE_GRAY = (86, 94, 110)

HUD_TEXT_DARK = (186, 200, 220)
HUD_SEP_DARK = (92, 104, 124)
HUD_SEP_LIGHT = (180, 188, 200)


def sk_color(rgb: tuple[int, int, int], alpha: float = 1.0) -> int:
    a = max(0, min(255, round(alpha * 255)))
    return skia.ColorSetARGB(a, int(rgb[0]), int(rgb[1]), int(rgb[2]))


def mix_rgb(c0: tuple[int, int, int], c1: tuple[int, int, int], u: float) -> tuple[int, int, int]:
    u = max(0.0, min(1.0, float(u)))
    return (
        round(c0[0] + (c1[0] - c0[0]) * u),
        round(c0[1] + (c1[1] - c0[1]) * u),
        round(c0[2] + (c1[2] - c0[2]) * u),
    )


def ease_cubic(x: float) -> float:
    x = max(0.0, min(1.0, float(x)))
    return x * x * (3.0 - 2.0 * x)


def ease_out_quart(x: float) -> float:
    x = max(0.0, min(1.0, float(x)))
    return 1.0 - (1.0 - x) ** 4


def phase(t: float, a: float, b: float) -> float:
    if b <= a:
        return 1.0 if t >= b else 0.0
    return max(0.0, min(1.0, (float(t) - float(a)) / (float(b) - float(a))))


def make_rgba_surface(w: int, h: int) -> skia.Surface:
    info = skia.ImageInfo.Make(
        int(w), int(h), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType
    )
    surf = skia.Surface.MakeRaster(info)
    surf.getCanvas().clear(skia.Color4f(0, 0, 0, 0))
    return surf


def surface_to_premul_rgba(surf: skia.Surface) -> np.ndarray:
    w, h = surf.width(), surf.height()
    snap = surf.makeImageSnapshot()
    return np.frombuffer(snap.tobytes(), dtype=np.uint8).reshape(h, w, 4).copy()


def apply_pose(canvas: skia.Canvas, pose: stage.Pose) -> None:
    canvas.translate(float(pose.x), float(pose.y))
    if abs(pose.angle) > 1e-9:
        canvas.rotate(math.degrees(float(pose.angle)))
    canvas.scale(float(pose.scale), float(pose.scale))


def _is_pure_ascii(text: str) -> bool:
    return all(ord(ch) < 128 for ch in text)


@lru_cache(maxsize=1024)
def _shape_cached(font_path: str, text: str, tracking: float, wght: int) -> lettering.Line:
    return lettering.shape(font_path, text, tracking=tracking, axes={"wght": float(wght)})


def place_text(
    text: str, size: float, x: float, y: float, *,
    mono: bool = False, wght: int = 500, align: float = 0.5, center_ink: bool = True, tracking: float = 0.0,
) -> lettering.Placed:
    use_mono = bool(mono) and _is_pure_ascii(text)
    font_path = FONT_MONO if use_mono else FONT_ZH
    return _shape_cached(font_path, text, float(tracking), int(wght)).place(
        float(size), float(x), float(y), align=float(align), center_ink=center_ink
    )


def draw_placed(canvas: skia.Canvas, placed: lettering.Placed, rgb: tuple[int, int, int], alpha: float = 1.0) -> None:
    if alpha <= 0.002:
        return
    canvas.drawPath(placed.path, skia.Paint(AntiAlias=True, Color=sk_color(rgb, alpha)))


def draw_text(
    canvas: skia.Canvas, text: str, size: float, x: float, y: float,
    rgb: tuple[int, int, int] = INK_WHITE, alpha: float = 1.0, *,
    mono: bool = False, wght: int = 500, align: float = 0.5, center_ink: bool = True, tracking: float = 0.0,
) -> lettering.Placed:
    p = place_text(text, size, x, y, mono=mono, wght=wght, align=align, center_ink=center_ink, tracking=tracking)
    draw_placed(canvas, p, rgb, alpha)
    return p


def draw_rrect(
    canvas: skia.Canvas, x: float, y: float, w: float, h: float, r: float,
    fill_rgb: tuple[int, int, int] | None = None, fill_alpha: float = 1.0,
    stroke_rgb: tuple[int, int, int] | None = None, stroke_alpha: float = 1.0, stroke_w: float = 1.2,
) -> None:
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)
    if fill_rgb is not None and fill_alpha > 0.002:
        canvas.drawRRect(rr, skia.Paint(AntiAlias=True, Color=sk_color(fill_rgb, fill_alpha)))
    if stroke_rgb is not None and stroke_alpha > 0.002:
        canvas.drawRRect(rr, skia.Paint(
            AntiAlias=True, Style=skia.Paint.kStroke_Style,
            StrokeWidth=stroke_w, Color=sk_color(stroke_rgb, stroke_alpha),
        ))


def draw_surface(
    canvas: skia.Canvas, x: float, y: float, w: float, h: float, r: float, *,
    fill_rgb: tuple[int, int, int] = SURFACE_1, fill_alpha: float = 1.0,
    stroke_rgb: tuple[int, int, int] | None = BORDER, stroke_alpha: float = 0.90,
    stroke_w: float = 1.15, top_rim_alpha: float = 0.14, shadow_level: int = 1, alpha: float = 1.0,
    light_scene: bool = False,
) -> None:
    fa = fill_alpha * alpha
    if fa <= 0.003:
        return
    if shadow_level > 0:
        sh_rgb = (18, 24, 38) if light_scene else (3, 5, 11)
        layers = (
            [(2.0, 4.0, 0.12), (8.0, 16.0, 0.08)]
            if light_scene and shadow_level == 1
            else [(3.0, 6.0, 0.14), (10.0, 22.0, 0.10)]
            if light_scene
            else [(2.0, 4.5, 0.24), (7.0, 14.0, 0.20)]
            if shadow_level == 1
            else [(3.0, 6.0, 0.28), (11.0, 22.0, 0.22)]
        )
        for dy, blur, op in layers:
            sp = skia.Paint(AntiAlias=True, Color=sk_color(sh_rgb, op * alpha))
            sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
            canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y + dy, w, h), r, r), sp)

    draw_rrect(canvas, x, y, w, h, r, fill_rgb=fill_rgb, fill_alpha=fa,
               stroke_rgb=stroke_rgb, stroke_alpha=stroke_alpha * alpha, stroke_w=stroke_w)
    if top_rim_alpha > 0.005 and w > r * 2 + 10:
        canvas.drawLine(
            x + r, y + 0.9, x + w - r, y + 0.9,
            skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                       StrokeWidth=1.0, Color=sk_color((255, 255, 255), top_rim_alpha * alpha)),
        )


def draw_select_frame(
    canvas: skia.Canvas, x: float, y: float, w: float, h: float,
    accent: tuple[int, int, int], *, alpha: float = 1.0, stroke_w: float = 1.8, corner: float = 10.0, pad: float = 4.0,
) -> None:
    if alpha <= 0.004:
        return
    fx0, fy0, fw, fh = x - pad, y - pad, w + 2 * pad, h + 2 * pad
    draw_rrect(canvas, fx0, fy0, fw, fh, 6.0, stroke_rgb=accent, stroke_alpha=0.52 * alpha, stroke_w=1.2)
    p = skia.Paint(
        AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=stroke_w,
        StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color=sk_color(accent, 0.96 * alpha),
    )
    c = min(corner, fw * 0.35, fh * 0.35)
    for px, py, dx, dy in [(fx0, fy0, 1, 1), (fx0 + fw, fy0, -1, 1), (fx0, fy0 + fh, 1, -1), (fx0 + fw, fy0 + fh, -1, -1)]:
        path = skia.Path()
        path.moveTo(px, py + dy * c)
        path.lineTo(px, py)
        path.lineTo(px + dx * c, py)
        canvas.drawPath(path, p)


# ── 原生 Skia 銳利向量圖示（零缺字風險） ────────────────────────────────────
def draw_vec_cross(canvas: skia.Canvas, cx: float, cy: float, half: float, rgb: tuple[int, int, int], alpha: float = 1.0, width: float = 2.0) -> None:
    if alpha <= 0.005:
        return
    p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=width,
                   StrokeCap=skia.Paint.kRound_Cap, Color=sk_color(rgb, alpha))
    canvas.drawLine(cx - half, cy - half, cx + half, cy + half, p)
    canvas.drawLine(cx + half, cy - half, cx - half, cy + half, p)


def draw_vec_check(canvas: skia.Canvas, cx: float, cy: float, size: float, rgb: tuple[int, int, int], alpha: float = 1.0, width: float = 2.2) -> None:
    if alpha <= 0.005:
        return
    p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=width,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color=sk_color(rgb, alpha))
    path = skia.Path()
    path.moveTo(cx - size * 0.45, cy + size * 0.04)
    path.lineTo(cx - size * 0.12, cy + size * 0.36)
    path.lineTo(cx + size * 0.48, cy - size * 0.32)
    canvas.drawPath(path, p)


def draw_vec_arrow_down(canvas: skia.Canvas, cx: float, cy: float, length: float, rgb: tuple[int, int, int], alpha: float = 1.0, width: float = 2.0) -> None:
    if alpha <= 0.005:
        return
    p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=width,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color=sk_color(rgb, alpha))
    y0, y1 = cy - length * 0.5, cy + length * 0.5
    canvas.drawLine(cx, y0, cx, y1, p)
    canvas.drawLine(cx - length * 0.30, y1 - length * 0.30, cx, y1, p)
    canvas.drawLine(cx + length * 0.30, y1 - length * 0.30, cx, y1, p)


def draw_vec_arrow_right(canvas: skia.Canvas, cx: float, cy: float, length: float, rgb: tuple[int, int, int], alpha: float = 1.0, width: float = 2.0) -> None:
    if alpha <= 0.005:
        return
    p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=width,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color=sk_color(rgb, alpha))
    x0, x1 = cx - length * 0.5, cx + length * 0.5
    canvas.drawLine(x0, cy, x1, cy, p)
    canvas.drawLine(x1 - length * 0.30, cy - length * 0.30, x1, cy, p)
    canvas.drawLine(x1 - length * 0.30, cy + length * 0.30, x1, cy, p)


def draw_vec_folder(canvas: skia.Canvas, x: float, y: float, w: float, h: float, rgb: tuple[int, int, int], alpha: float = 1.0) -> None:
    if alpha <= 0.005:
        return
    path = skia.Path()
    r, tab_w, tab_h = 2.5, w * 0.40, h * 0.24
    path.moveTo(x, y + r)
    path.lineTo(x, y + tab_h)
    path.lineTo(x + tab_w, y + tab_h)
    path.lineTo(x + tab_w + 3.0, y + tab_h + 2.5)
    path.lineTo(x + w - r, y + tab_h + 2.5)
    path.lineTo(x + w, y + tab_h + 2.5 + r)
    path.lineTo(x + w, y + h - r)
    path.lineTo(x + w - r, y + h)
    path.lineTo(x + r, y + h)
    path.lineTo(x, y + h - r)
    path.close()
    canvas.drawPath(path, skia.Paint(AntiAlias=True, Color=sk_color(rgb, 0.20 * alpha)))
    canvas.drawPath(path, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                                     StrokeWidth=1.4, StrokeJoin=skia.Paint.kRound_Join, Color=sk_color(rgb, 0.88 * alpha)))


def draw_vec_lock(canvas: skia.Canvas, cx: float, cy: float, sz: float, rgb: tuple[int, int, int], alpha: float = 1.0) -> None:
    if alpha <= 0.005:
        return
    p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.6,
                   StrokeCap=skia.Paint.kRound_Cap, Color=sk_color(rgb, alpha))
    bw, bh = sz * 0.78, sz * 0.56
    draw_rrect(canvas, cx - bw * 0.5, cy - bh * 0.12, bw, bh, 2.0, stroke_rgb=rgb, stroke_alpha=alpha, stroke_w=1.6)
    canvas.drawArc(skia.Rect.MakeXYWH(cx - sz * 0.23, cy - sz * 0.44, sz * 0.46, sz * 0.54), 180.0, 180.0, False, p)


# ── 標誌性暖桃圓角機器人（完整保留原片靈魂＋一光三調立體綁定） ────────────────
def draw_agent_rig(
    canvas: skia.Canvas,
    cx: float, cy: float, size: float,
    body_top_rgb: tuple[int, int, int] = PEACH_TOP,
    body_bot_rgb: tuple[int, int, int] = PEACH_BOT,
    *,
    eye_mode: str = "dots",
    look_dx: float = 0.0, look_dy: float = 0.0, blink: float = 0.0,
    tilt_deg: float = 0.0, squash_x: float = 1.0, stretch_y: float = 1.0,
    lift_y: float = 0.0, alpha: float = 1.0, show_shadow: bool = True, light_scene: bool = False,
) -> None:
    if alpha <= 0.003:
        return
    draw_y = cy - lift_y

    if show_shadow and size >= 24:
        lift_u = max(0.0, min(1.0, abs(lift_y) / max(1.0, size * 0.6)))
        sw = size * (0.86 - 0.24 * lift_u) * squash_x
        sh_ct = size * (0.16 - 0.04 * lift_u)
        gy = cy + size * 0.56
        sh_rgb = (18, 24, 38) if light_scene else (3, 5, 11)
        sh_op_amb = 0.16 if light_scene else 0.30
        sh_op_ct = 0.24 if light_scene else 0.44
        p_amb = skia.Paint(AntiAlias=True, Color=sk_color(sh_rgb, (sh_op_amb - 0.06 * lift_u) * alpha))
        p_amb.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(5.0, size * 0.18)))
        canvas.drawOval(skia.Rect.MakeXYWH(cx - sw * 0.72 + 4, gy - sh_ct * 0.9 + 5, sw * 1.44, sh_ct * 1.9), p_amb)
        p_ct = skia.Paint(AntiAlias=True, Color=sk_color(sh_rgb, (sh_op_ct - 0.12 * lift_u) * alpha))
        p_ct.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(2.0, size * 0.05)))
        canvas.drawOval(skia.Rect.MakeXYWH(cx - sw * 0.48 + 2, gy - sh_ct * 0.5 + 2, sw * 0.96, sh_ct), p_ct)

    canvas.save()
    canvas.translate(cx, draw_y + size * 0.48)
    if abs(tilt_deg) > 0.01:
        canvas.rotate(float(tilt_deg))
    canvas.scale(float(squash_x), float(stretch_y))
    canvas.translate(0.0, -size * 0.48)

    r = size * 0.27
    x, y = -size * 0.5, -size * 0.5
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, size, size), r, r)

    hi_rgb = mix_rgb(body_top_rgb, (255, 248, 232), 0.24)
    sh = skia.GradientShader.MakeLinear(
        [(x, y), (x + size * 0.85, y + size)],
        [sk_color(hi_rgb, alpha), sk_color(body_top_rgb, alpha), sk_color(body_bot_rgb, alpha)],
        [0.0, 0.38, 1.0], skia.TileMode.kClamp,
    )
    canvas.drawRRect(rr, skia.Paint(AntiAlias=True, Shader=sh))

    if size >= 24:
        canvas.save()
        canvas.clipRRect(rr, skia.ClipOp.kIntersect, True)
        canvas.drawRRect(
            skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x + 1.0, y + 1.0, size + 2.0, size + 2.0), r, r),
            skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                       StrokeWidth=max(1.2, size * 0.022), Color=sk_color((255, 255, 255), 0.46 * alpha)),
        )
        canvas.drawRRect(
            skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 2.0, y - 2.0, size + 1.0, size + 1.0), r, r),
            skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                       StrokeWidth=max(1.4, size * 0.028), Color=sk_color((28, 18, 10), 0.34 * alpha)),
        )
        canvas.restore()

    ex_off = size * 0.175
    lx = look_dx * size * 0.068
    ly = look_dy * size * 0.065
    eye_y = size * 0.02 + ly
    eye_paint = skia.Paint(AntiAlias=True, Color=sk_color(INK_DARK, alpha))
    glint_paint = skia.Paint(AntiAlias=True, Color=sk_color((255, 255, 255), 0.86 * alpha))

    if blink > 0.55 and eye_mode in ("dots", "confused"):
        p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=max(1.6, size * 0.055),
                       StrokeCap=skia.Paint.kRound_Cap, Color=sk_color(INK_DARK, alpha))
        ew = size * 0.095
        for side in (-1, 1):
            ec = side * ex_off + lx
            canvas.drawLine(ec - ew, eye_y, ec + ew, eye_y, p)
    elif eye_mode == "dots":
        rad = max(1.7, size * 0.064)
        for side in (-1, 1):
            ecx = side * ex_off + lx
            canvas.drawCircle(ecx, eye_y, rad, eye_paint)
            if size >= 40:
                canvas.drawCircle(ecx - rad * 0.30, eye_y - rad * 0.32, rad * 0.30, glint_paint)
    elif eye_mode == "confused":
        r_l = max(1.6, size * 0.054)
        r_r = max(2.1, size * 0.072)
        canvas.drawCircle(-ex_off + lx, eye_y + size * 0.022, r_l, eye_paint)
        canvas.drawCircle(ex_off + lx, eye_y - size * 0.028, r_r, eye_paint)
        if size >= 40:
            canvas.drawCircle(-ex_off + lx - r_l * 0.28, eye_y + size * 0.022 - r_l * 0.30, r_l * 0.28, glint_paint)
            canvas.drawCircle(ex_off + lx - r_r * 0.28, eye_y - size * 0.028 - r_r * 0.30, r_r * 0.28, glint_paint)
        if size >= 48:
            bp = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                            StrokeWidth=max(1.6, size * 0.032), StrokeCap=skia.Paint.kRound_Cap,
                            Color=sk_color(INK_DARK, 0.72 * alpha))
            canvas.drawLine(-ex_off + lx - size * 0.08, eye_y - size * 0.14, -ex_off + lx + size * 0.05, eye_y - size * 0.11, bp)
            canvas.drawLine(ex_off + lx - size * 0.06, eye_y - size * 0.15, ex_off + lx + size * 0.08, eye_y - size * 0.22, bp)
    elif eye_mode == "happy":
        p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=max(1.8, size * 0.062),
                       StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color=sk_color(INK_DARK, alpha))
        ew, eh = size * 0.105, size * 0.075
        for side in (-1, 1):
            ec = side * ex_off + lx
            path = skia.Path()
            path.moveTo(ec - ew, eye_y + eh * 0.5)
            path.lineTo(ec, eye_y - eh * 0.68)
            path.lineTo(ec + ew, eye_y + eh * 0.5)
            canvas.drawPath(path, p)
    elif eye_mode == "sleep":
        p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=max(1.6, size * 0.056),
                       StrokeCap=skia.Paint.kRound_Cap, Color=sk_color(INK_DARK, alpha))
        ew = size * 0.095
        for side in (-1, 1):
            ec = side * ex_off
            canvas.drawLine(ec - ew, eye_y + size * 0.01, ec + ew, eye_y + size * 0.01, p)

    canvas.restore()


# ── 純淨 Cinetic 平塗座標舞台（零壁紙、零暗角、零發散光斑） ────────────────────
def render_clean_stage(
    theme: str = "dark", *,
    pan_x: float = 0.0,
    pan_y: float = 0.0,
    grid_alpha: float = 1.0,
) -> np.ndarray:
    if theme == "light":
        bg_rgb = STAGE_LIGHT
        line_rgb = INK_DARK
        line_a, cross_a = 0.048 * grid_alpha, 0.11 * grid_alpha
        mode = "grid"
    elif theme == "indigo":
        bg_rgb = STAGE_INDIGO
        line_rgb = (255, 255, 255)
        line_a, cross_a = 0.0, 0.055 * grid_alpha
        mode = "dots"
    elif theme == "twilight":
        bg_rgb = STAGE_TWILIGHT
        line_rgb = (255, 255, 255)
        line_a, cross_a = 0.032 * grid_alpha, 0.0
        mode = "hlines"
    else:
        bg_rgb = STAGE_DARK
        line_rgb = (255, 255, 255)
        line_a, cross_a = 0.042 * grid_alpha, 0.095 * grid_alpha
        mode = "grid"

    surf = make_rgba_surface(W, H)
    cv = surf.getCanvas()
    cv.clear(sk_color(bg_rgb, 1.0))

    pitch = 80.0
    ox = float(pan_x) % pitch
    oy = float(pan_y) % pitch

    if mode in ("grid", "hlines") and line_a > 0.002:
        p_line = skia.Paint(AntiAlias=False, StrokeWidth=1.0, Color=sk_color(line_rgb, line_a))
        y = oy
        while y < H + 1.0:
            cv.drawLine(0.0, y, float(W), y, p_line)
            y += pitch
        if mode == "grid":
            x = ox
            while x < W + 1.0:
                cv.drawLine(x, 0.0, x, float(H), p_line)
                x += pitch

    if mode == "grid" and cross_a > 0.002:
        p_cr = skia.Paint(AntiAlias=False, StrokeWidth=1.0, Color=sk_color(line_rgb, cross_a))
        half = 4.5
        y = oy
        while y < H + 1.0:
            x = ox
            while x < W + 1.0:
                cv.drawLine(x - half, y, x + half, y, p_cr)
                cv.drawLine(x, y - half, x, y + half, p_cr)
                x += pitch
            y += pitch
    elif mode == "dots" and cross_a > 0.002:
        p_dot = skia.Paint(AntiAlias=True, Color=sk_color(line_rgb, cross_a))
        y = oy
        while y < H + 1.0:
            x = ox
            while x < W + 1.0:
                cv.drawCircle(x, y, 1.4, p_dot)
                x += pitch
            y += pitch

    rgba = surface_to_premul_rgba(surf)
    return np.ascontiguousarray(rgba[..., :3])


def make_rack_patch(draw_fn, content_w: int, content_h: int, pad: int = 44) -> np.ndarray:
    w, h = int(content_w + 2 * pad), int(content_h + 2 * pad)
    surf = make_rgba_surface(w, h)
    cv = surf.getCanvas()
    cv.save()
    cv.translate(pad, pad)
    draw_fn(cv, content_w, content_h)
    cv.restore()
    return surface_to_premul_rgba(surf)


# ── 雙極性統一左上角段落提示 HUD（鎖定頂層 (100, 33)） ────────────────────────
@lru_cache(maxsize=2)
def _unified_hud_patch(light: bool) -> tuple[np.ndarray, int, int]:
    pw, ph = 380, 72
    surf = make_rgba_surface(pw, ph)
    cv = surf.getCanvas()
    num_col = AMBER_DARK if light else AMBER
    sep_col = HUD_SEP_LIGHT if light else HUD_SEP_DARK
    lbl_col = INK_DARK if light else HUD_TEXT_DARK
    p_num = place_text("02", 27, 14, ph * 0.5, wght=580 if light else 550, align=0.0, center_ink=True)
    draw_placed(cv, p_num, num_col, 0.98)
    sep_x = p_num.ink[2] + 14.0
    cv.drawLine(
        sep_x, ph * 0.5 - 14.0, sep_x, ph * 0.5 + 14.0,
        skia.Paint(AntiAlias=False, StrokeWidth=1.5, Color=sk_color(sep_col, 0.92)),
    )
    p_lbl = place_text("失控事件的經過", 27, sep_x + 14.0, ph * 0.5, wght=500 if light else 450, align=0.0, center_ink=True)
    draw_placed(cv, p_lbl, lbl_col, 0.96)
    return surface_to_premul_rgba(surf), 100, 33


def apply_unified_hud(frame_rgb: np.ndarray, *, light: bool = False) -> np.ndarray:
    patch, px, py = _unified_hud_patch(bool(light))
    return fx.over(frame_rgb, patch, (px, py))


# ── 字幕載入與繪製（覆寫索引 67、68 為「拆開講解」新旁白，優先對齊音軌實測時間） ──
_NEW_SPLIT_CUES_DEFAULT = {
    67: (8.607, 12.697, "拆開看：zz 讓它排到最底，HELP 是求救；", True),
    68: (13.200, 17.420, "接著是程式簡稱、無解的漏洞，最後尋求解法。", True),
}


def _load_split_cues_override() -> dict[int, tuple[float, float, str, bool]]:
    if AUDIO_META_PATH.exists():
        meta = json.loads(AUDIO_META_PATH.read_text(encoding="utf-8"))
        ov = meta.get("cues_override", {})
        if "67" in ov and "68" in ov:
            return {
                int(k): (float(v[0]), float(v[1]), str(v[2]), bool(v[3]))
                for k, v in ov.items()
            }
    return dict(_NEW_SPLIT_CUES_DEFAULT)


_NEW_SPLIT_CUES = _load_split_cues_override()


@lru_cache(maxsize=1)
def load_seg3a_cues_v7() -> list[tuple[float, float, str, bool]]:
    raw = json.loads(MASTER_SUBS_PATH.read_text(encoding="utf-8"))
    ov = _load_split_cues_override()
    out = []
    for idx in range(65, 79):
        if idx in ov:
            out.append(ov[idx])
        else:
            out.append((float(raw[idx][0]) - T0_MASTER, float(raw[idx][1]) - T0_MASTER, str(raw[idx][2]), bool(raw[idx][3])))
    return out


@lru_cache(maxsize=32)
def _render_sub_capsule(text: str, light: bool) -> tuple[np.ndarray, int, int]:
    placed = place_text(text, 31, 0, 0, wght=500, align=0.5, center_ink=True)
    tw = placed.ink[2] - placed.ink[0]
    th = placed.ink[3] - placed.ink[1]
    bw = int(np.ceil(tw + 60))
    bh = int(max(52, np.ceil(th + 26)))
    surf = make_rgba_surface(bw + 8, bh + 8)
    cv = surf.getCanvas()
    fill = (20, 26, 38) if light else (13, 17, 25)
    stroke = (20, 26, 38) if light else BORDER
    draw_rrect(cv, 4, 4, bw, bh, bh * 0.5, fill_rgb=fill, fill_alpha=0.92,
               stroke_rgb=stroke, stroke_alpha=0.80, stroke_w=1.0)
    p_c = place_text(text, 31, 4 + bw * 0.5, 4 + bh * 0.5, wght=500, align=0.5, center_ink=True)
    draw_placed(cv, p_c, INK_WHITE, 1.0)
    rgba = surface_to_premul_rgba(surf)
    return rgba, int(round(W * 0.5 - (bw + 8) * 0.5)), int(round(H * 0.932 - (bh + 8) * 0.5))


def apply_subtitles(frame_rgb: np.ndarray, t: float, *, light: bool = False) -> np.ndarray:
    out = frame_rgb
    for a, b, text, show_bar in load_seg3a_cues_v7():
        if not show_bar:
            continue
        if a - 0.10 <= t <= b + 0.10:
            fi = min(1.0, max(0.0, (t - (a - 0.10)) / 0.10))
            fo = min(1.0, max(0.0, ((b + 0.10) - t) / 0.10))
            op = fi * fo
            if op > 0.01:
                patch, px, py = _render_sub_capsule(text, bool(light))
                if op < 0.995:
                    patch = np.rint(patch.astype(np.float32) * op).astype(np.uint8)
                out = fx.over(out, patch, (px, py))
    return out
