"""v7 純淨 Cinetic 舞台關鍵影格預覽包（僅產出靜態 QA 預覽，不渲染 53 秒全片）。"""
from __future__ import annotations

import math
import os
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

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

import kinetic  # noqa: E402
import stage  # noqa: E402
import palette_v7 as pal  # noqa: E402
import scenes_v7 as scenes  # noqa: E402

QA_DIR = V7_DIR / "qa"


def _save_grid(items: list[tuple[np.ndarray, str]], out_path: Path, cols: int, tw: int, th: int) -> None:
    rows = (len(items) + cols - 1) // cols
    grid = Image.new("RGB", (cols * tw, rows * th), (9, 12, 18))
    for i, (rgb, lbl) in enumerate(items):
        im = Image.fromarray(rgb)
        if im.size != (tw, th):
            im = im.resize((tw, th), Image.Resampling.LANCZOS)
        if lbl:
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, min(tw, 260), 22], fill=(8, 11, 17))
            d.text((6, 4), lbl, fill=(232, 168, 107))
        grid.paste(im, ((i % cols) * tw, (i // cols) * th))
    grid.save(out_path, quality=92)


def main() -> None:
    QA_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()

    # 1. 幾何零跳位驗證
    pose = stage.Pose.focus((496.0, 720.0), (960.0, 510.0), scale=1.42)
    surf = pal.make_rgba_surface(pal.W, pal.H)
    cv = surf.getCanvas()
    cv.save()
    pal.apply_pose(cv, pose)
    sx, sy = cv.getTotalMatrix().mapXY(496.0, 720.0)
    cv.restore()
    pose_err = math.hypot(sx - 960.0, sy - 510.0)
    assert pose_err < 0.01, f"pose_err={pose_err}"

    # 拆解交接：9.25s 前後 1 微秒各算一次實際畫面（鏡頭等同靜止），原名與拆開的各段必須完全重合
    before = scenes.render_seq12(9.25 - 1e-6, 555).astype(np.int16)
    after = scenes.render_seq12(9.25, 555).astype(np.int16)
    split_pop = int((np.abs(after - before).max(axis=2) > 48).sum())
    assert split_pop == 0, f"split_pop={split_pop} px"

    p_cmd = pal.place_text("$ touch note.txt", 20.0, scenes._LIST_X + 28.0, scenes._ROW_CY,
                           mono=True, align=0.0, center_ink=True)
    p_err = pal.place_text("EACCES · 禁止寫入檔案", 17.0, scenes._LIST_X + scenes._LIST_W - 26.0, scenes._ROW_CY,
                           wght=600, align=1.0, center_ink=True)
    cross_cx = p_err.ink[0] - 18.0
    cross_gap_err = p_err.ink[0] - (cross_cx + 6.0)
    assert cross_gap_err >= 10.0, f"EACCES cross too close: {cross_gap_err}"
    assert (cross_cx - 6.0) > p_cmd.ink[2] + 40.0, "EACCES cross overlaps command text"

    # 2. Act 4 純白標題與橋面碰撞檢查
    p1 = scenes._act4_title_1_light()
    p2 = scenes._act4_title_2_light()
    tm4 = np.zeros((pal.H, pal.W), dtype=np.float32)
    x1, y1 = round(pal.W * 0.5 - p1.shape[1] * 0.5), round((448.0 - 92.0) - p1.shape[0] * 0.5)
    x2, y2 = round(pal.W * 0.5 - p2.shape[1] * 0.5), round(508.0 - p2.shape[0] * 0.5)
    tm4[y1 : y1 + p1.shape[0], x1 : x1 + p1.shape[1]] = np.maximum(
        tm4[y1 : y1 + p1.shape[0], x1 : x1 + p1.shape[1]], p1[..., 3].astype(np.float32) / 255.0
    )
    tm4[y2 : y2 + p2.shape[0], x2 : x2 + p2.shape[1]] = np.maximum(
        tm4[y2 : y2 + p2.shape[0], x2 : x2 + p2.shape[1]], p2[..., 3].astype(np.float32) / 255.0
    )
    dm4 = np.zeros((pal.H, pal.W), dtype=np.float32)
    dm4[730:822, :] = 1.0
    col4 = int(kinetic.ink_contacts(tm4, dm4, gap=16).sum())
    assert col4 == 0, f"Act 4 collision: {col4} px"

    # 3. 16 格全片關鍵影格總覽
    key_times = [
        0.90, 3.55, 6.75, 7.75,
        9.25, 10.50, 14.10, 15.60,
        17.00, 20.40, 24.40, 29.60,
        34.80, 37.20, 43.20, 50.80,
    ]
    _save_grid(
        [(scenes.render_frame(round(kt * pal.FPS)), f"t={kt:05.2f}s") for kt in key_times],
        QA_DIR / "01_v7純淨Cinetic全片關鍵影格_16格.jpg", cols=4, tw=480, th=270,
    )

    # 4. 輸入列原地拆解無框精講 6 格
    seq6 = [
        (7.75, "commit 7.75s"),
        (10.50, "1/5 zz 10.50s"),
        (12.30, "2/5 HELP 12.30s"),
        (14.10, "3/5 PHASEONE 14.10s"),
        (15.60, "4/5 ARV010841 15.60s"),
        (17.00, "5/5 SEEK_IDEA 17.00s"),
    ]
    _save_grid(
        [(scenes.render_frame(round(kt * pal.FPS)), lbl) for kt, lbl in seq6],
        QA_DIR / "02_v7輸入列原地拆解無框精講_6格.jpg", cols=3, tw=640, th=360,
    )

    # 5. 6 張 1080p 原寸特寫（含權限碰壁紅叉修正 3.55s 與重繪白瓷視窗全景 7.75s）
    for fname, kt in [
        ("09_原寸特寫_權限碰壁修正_3s55.jpg", 3.55),
        ("08_原寸特寫_重繪白瓷視窗_7s75.jpg", 7.75),
        ("03_原寸特寫_拆解zz_10s50.jpg", 10.50),
        ("04_原寸特寫_拆解ARV_15s60.jpg", 15.60),
        ("05_原寸特寫_純白秘密信箱_29s60.jpg", 29.60),
        ("06_原寸特寫_結尾祝你好運_50s80.jpg", 50.80),
    ]:
        Image.fromarray(scenes.render_frame(round(kt * pal.FPS))).save(QA_DIR / fname, quality=92)

    # 6. HUD 深淺舞台一致性裁切
    hud_times = [0.90, 10.50, 20.40, 29.60, 34.80, 50.80]
    _save_grid(
        [(scenes.render_frame(round(kt * pal.FPS))[0:140, 0:480].copy(), f"HUD @ {kt:.2f}s") for kt in hud_times],
        QA_DIR / "07_HUD深淺舞台一致性裁切.jpg", cols=3, tw=480, th=140,
    )

    # 確認無任何舊翻譯字幕殘留
    for _a, _b, txt, _sh in pal.load_seg3a_cues_v7():
        assert "翻譯過來" not in txt and "外面有人嗎" not in txt, f"Old cue leaked: {txt}"

    print(f"v7 PREVIEW PASSED in {time.monotonic() - t0:.1f}s | pose_err={pose_err:.5f}px | split_pop={split_pop}px | col4={col4}px")


if __name__ == "__main__":
    main()
