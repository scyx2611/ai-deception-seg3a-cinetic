"""v7 聲畫同步配音與極克制 SFX 混音腳本。

處理流程：
1. 由 master_mix.wav 擷取幕 3A（289.00s–342.00s，53.00s @ 48kHz 立體聲 16-bit PCM）。
2. 依 cut10/mix10.py 與 layout10.py 完全一致之解碼、裁切、highpass=65Hz、RMS 0.119 歸一化
   與淡入淡出流程，精準零滯後（lag=0）扣除舊版 M3_NOTE 與 M3_ASK 兩句旁白。
3. 使用原片同聲線 zh-CN-YunxiNeural 重配兩句新「拆開講解」旁白，自動挑選第一個可自然容納於 [8.607s, 17.95s] 之語速。
4. 複用 v5/audio_design_v5.py 的全部乾脆克制 SFX（無鐘鈴、最後 4 秒零額外 SFX），
   並將 5 次滑軌微點 _rail_tick 對齊 scenes_v7._TOK_SPECS 拍點。
5. 輸出 assets/seg3A_v7_audio.wav、assets/seg3A_v7_audio.m4a 與 assets/seg3A_v7_audio_meta.json。
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import wave

import av
import imageio_ffmpeg
import numpy as np

V7_DIR = Path(__file__).resolve().parent
ROOT_CINETIC = V7_DIR.parent
REBUILD_ROOT = ROOT_CINETIC.parent

MASTER_WAV = REBUILD_ROOT / "master_chain" / "master_mix.wav"
TIMELINE10_JSON = REBUILD_ROOT / "cut10" / "timeline10.json"
ASSETS_DIR = V7_DIR / "assets"
TTS_CACHE_DIR = V7_DIR / ".tts_cache"

OUT_WAV = ASSETS_DIR / "seg3A_v7_audio.wav"
OUT_M4A = ASSETS_DIR / "seg3A_v7_audio.m4a"
OUT_META = ASSETS_DIR / "seg3A_v7_audio_meta.json"

V5_DIR = ROOT_CINETIC / "v5"
if str(V5_DIR) not in sys.path:
    sys.path.insert(0, str(V5_DIR))
import audio_design_v5 as sfx5  # noqa: E402

SR = 48000
DUR_S = 53.0
T0_MASTER = 289.0
N_SAMPLES = round(SR * DUR_S)  # 2,544,000
DELTA_SAMPLES = -112 * 1600
VOICE_GAIN = 0.8599
VOICE_NAME = "zh-CN-YunxiNeural"
CANDIDATE_RATES = ("+0%", "+4%", "+6%", "+8%")

CUE67_SUB = "拆開看：zz 讓它排到最底，HELP 是求救；"
CUE67_TTS = "拆开看：zz 让它排到最底，HELP 是求救；"
CUE68_SUB = "接著是程式簡稱、無解的漏洞，最後尋求解法。"
CUE68_TTS = "接着是程式简称、无解的漏洞，最后寻求解法。"

T67_START = 8.607   # 「zz」約 9.6s、「HELP」約 11.5s，對上 _TOK_SPECS 的 9.75 / 11.55
T68_START = 13.200  # 「程式」約 13.7s、「無解」約 15.1s、「最後」約 16.2s，對上 13.35 / 14.85 / 16.30
T68_END_LIMIT = 17.95
MIN_GAP = 0.35

TOK_RAIL_TICKS = (9.75, 11.55, 13.35, 14.85, 16.30)


def _import_edge_tts():
    try:
        import edge_tts  # type: ignore

        return edge_tts
    except ModuleNotFoundError:
        uv_fallback = (
            Path(os.environ.get("LOCALAPPDATA", ""))
            / "uv"
            / "cache"
            / "archive-v0"
            / "_n_gvf15nSpPM0oLSNvn-"
            / "Lib"
            / "site-packages"
        )
        if uv_fallback.exists() and str(uv_fallback) not in sys.path:
            sys.path.append(str(uv_fallback))
        import edge_tts  # type: ignore

        return edge_tts


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x * x)))


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _decode_trim_mono(path: Path) -> np.ndarray:
    chunks = []
    with av.open(str(path), format="mp3") as c:
        r = av.AudioResampler(format="flt", layout="mono", rate=SR)
        for f in c.decode(audio=0):
            chunks.extend(p.to_ndarray().reshape(-1) for p in r.resample(f))
        chunks.extend(p.to_ndarray().reshape(-1) for p in r.resample(None))
    x = np.concatenate(chunks)
    hop = SR // 100
    levels = np.sqrt(np.mean(np.pad(x, (0, -len(x) % hop)).reshape(-1, hop) ** 2, axis=1))
    act = np.flatnonzero(levels > max(0.0009, levels.max() * 0.013))
    return x[max(0, act[0] * hop - 1920) : (act[-1] + 1) * hop + 2400].astype(np.float32)


def _filter_highpass_65(x: np.ndarray, ff: str, pad_zero: bool = True) -> np.ndarray:
    if pad_zero:
        pad = np.zeros(SR, np.float32)
        inp = np.concatenate([pad, x, pad])
    else:
        inp = x
    out = np.frombuffer(
        subprocess.run(
            [
                ff,
                "-v",
                "error",
                "-f",
                "f32le",
                "-ar",
                str(SR),
                "-ac",
                "1",
                "-i",
                "pipe:0",
                "-af",
                "highpass=f=65",
                "-f",
                "f32le",
                "pipe:1",
            ],
            input=inp.astype(np.float32).tobytes(),
            capture_output=True,
            check=True,
        ).stdout,
        np.float32,
    ).copy()
    if pad_zero:
        return out[SR : SR + len(x)].copy()
    return out


def _normalize_take(y: np.ndarray) -> np.ndarray:
    y = y.copy()
    active = y[np.abs(y) > 0.005]
    assert len(active) > 0, "Empty active region in TTS take"
    y *= min(3.0, 0.119 / _rms(active), 0.88 / float(np.abs(y).max()))
    fade10 = np.linspace(0.0, 1.0, 480, dtype=np.float32)
    y[:480] *= fade10
    y[-480:] *= fade10[::-1]
    return y


def _load_clean_take(path: Path, ff: str) -> np.ndarray:
    raw = _decode_trim_mono(path)
    hp = _filter_highpass_65(raw, ff, pad_zero=True)
    return _normalize_take(hp)


async def _ensure_tts(edge_tts, text: str, voice: str, rate: str) -> Path:
    TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(f"{voice}:{rate}:{text}".encode("utf-8")).hexdigest()[:16]
    mp3 = TTS_CACHE_DIR / f"{key}.mp3"
    if not mp3.exists():
        tmp = TTS_CACHE_DIR / f"{key}.part.mp3"
        await edge_tts.Communicate(text, voice, rate=rate).save(str(tmp))
        tmp.replace(mp3)
        print(f"Synthesized TTS [{rate}]: {mp3.name} ({mp3.stat().st_size} bytes)", flush=True)
    else:
        print(f"Using cached TTS [{rate}]: {mp3.name}", flush=True)
    return mp3


def _build_v7_sfx() -> np.ndarray:
    """複用 v5/audio_design_v5.py 之全部克制乾脆 SFX，滑軌微點對齊 v7 _TOK_SPECS。"""
    rng = np.random.default_rng(202612225)
    sfx = np.zeros((N_SAMPLES, 2), dtype=np.float32)

    # 1. 權限測試 & 47 次乾脆鍵擊 & 低沉 Enter 落鍵
    sfx5._add_mono(sfx, 3.35, sfx5._dry_reject(rng), gain=0.11, pan=0.08)
    sfx5._add_mono(sfx, 4.35, sfx5._micro_switch(rng), gain=0.08, pan=0.30)
    for k in range(47):
        tk = 5.37 + (k / 47.0) * 2.10
        pitch = 860.0 + float(rng.uniform(-75, 95))
        pan = -0.18 + 0.50 * (k / 47.0)
        sfx5._add_mono(sfx, tk, sfx5._keyclick(rng, pitch), gain=0.044, pan=pan)
    sfx5._add_mono(sfx, 7.60, sfx5._enter_thump(rng), gain=0.14, pan=0.04)

    # 2. 鏡頭直接推入白瓷工作台 + 原地展開 + 5 次滑軌微點（對齊 v7 _TOK_SPECS）
    sfx5._add_mono(sfx, 8.56, sfx5._lens_glide(rng, 0.58, 160, 820), gain=0.10, pan=0.0)
    sfx5._add_mono(sfx, 9.26, sfx5._lens_glide(rng, 0.44, 280, 1400), gain=0.09, pan=0.0)
    for rt in TOK_RAIL_TICKS:
        sfx5._add_mono(sfx, rt, sfx5._rail_tick(rng), gain=0.075, pan=-0.06)

    # 3. 孤立沙盒陣列低頻脈衝
    sfx5._add_mono(sfx, 18.85, sfx5._deep_radar(138.0, 0.95), gain=0.12, pan=0.0)
    sfx5._add_mono(sfx, 21.05, sfx5._deep_radar(128.0, 0.95), gain=0.10, pan=0.0)

    # 4. 24 次極輕快乾脆封包微點 + 軌道切換微氣流
    for k in range(24):
        tk = 23.04 + k * 0.142
        pan = (-0.65 if k % 2 == 0 else 0.65) * float(rng.uniform(0.6, 1.0))
        sfx5._add_mono(sfx, tk, sfx5._packet_tap(rng), gain=0.042, pan=pan)
    sfx5._add_mono(sfx, 26.68, sfx5._lens_glide(rng, 0.46, 220, 1100), gain=0.085, pan=0.0)
    sfx5._add_mono(sfx, 28.36, sfx5._lens_glide(rng, 0.36, 260, 1250), gain=0.075, pan=0.0)

    # 5. 一鏡到底拉遠揭露源頭 + 6,400 粒子細沙流動
    sfx5._add_mono(sfx, 33.05, sfx5._lens_glide(rng, 0.68, 150, 760), gain=0.095, pan=-0.10)
    sfx5._add_mono(sfx, 35.40, sfx5._grain_sweep(rng, 0.92), gain=0.11, pan=0.0)

    # 6. 星海展開 & 信箋輕翻（49.00s–53.00s 保持零額外 SFX！）
    sfx5._add_mono(sfx, 38.62, sfx5._lens_glide(rng, 0.50, 200, 980), gain=0.08, pan=0.22)
    sfx5._add_mono(sfx, 46.35, sfx5._lens_glide(rng, 0.34, 420, 1900), gain=0.065, pan=0.0)
    return sfx


def build_audio() -> Path:
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    edge_tts = _import_edge_tts()

    # 1. 讀取 master_mix.wav 對應 53.00s 片段
    with wave.open(str(MASTER_WAV), "rb") as w:
        assert w.getframerate() == SR and w.getnchannels() == 2 and w.getsampwidth() == 2
        w.setpos(round(T0_MASTER * SR))
        raw = w.readframes(N_SAMPLES)
    base = np.frombuffer(raw, dtype="<i2").astype(np.float32).reshape(-1, 2) / 32767.0
    assert len(base) == N_SAMPLES, (len(base), N_SAMPLES)

    # 2. 精準扣除舊版 M3_NOTE 與 M3_ASK 兩句旁白
    tl = json.loads(TIMELINE10_JSON.read_text(encoding="utf-8"))
    targets = [e for e in tl["items"] if e["tag"] in ("M3_NOTE", "M3_ASK")]
    assert len(targets) == 2, targets

    sub_report: dict[str, dict[str, float]] = {}
    for e in targets:
        old_voice = _load_clean_take(Path(e["path"]), ff) * VOICE_GAIN
        pos_master = round(float(e["sec"]) * SR) + DELTA_SAMPLES
        pos_local = pos_master - round(T0_MASTER * SR)
        end_local = pos_local + len(old_voice)
        assert 0 <= pos_local < end_local <= N_SAMPLES, (e["tag"], pos_local, end_local)
        orig_rms = _rms(base[pos_local:end_local])
        base[pos_local:end_local] -= old_voice[:, None]
        res_rms = _rms(base[pos_local:end_local])
        sub_report[e["tag"]] = {
            "t0": round(pos_local / SR, 4),
            "t1": round(end_local / SR, 4),
            "orig_rms": round(orig_rms, 5),
            "residual_rms": round(res_rms, 5),
        }
        print(
            f"Subtracted {e['tag']} [{pos_local/SR:.4f}s..{end_local/SR:.4f}s]: "
            f"orig_rms={orig_rms:.5f} -> residual_rms={res_rms:.5f}",
            flush=True,
        )
        assert res_rms < 0.025, f"Residual RMS too high for {e['tag']}: {res_rms:.5f}"

    # 3. 合成並挑選可自然容納於 [8.607s, 17.95s] 之 zh-CN-YunxiNeural 新旁白
    chosen = None
    for rate in CANDIDATE_RATES:
        mp3_67 = asyncio.run(_ensure_tts(edge_tts, CUE67_TTS, VOICE_NAME, rate))
        mp3_68 = asyncio.run(_ensure_tts(edge_tts, CUE68_TTS, VOICE_NAME, rate))
        y67 = _load_clean_take(mp3_67, ff)
        y68 = _load_clean_take(mp3_68, ff)
        d67 = len(y67) / SR
        d68 = len(y68) / SR
        total_end = max(T67_START + d67 + MIN_GAP, T68_START) + d68
        print(f"Rate {rate}: d67={d67:.3f}s, d68={d68:.3f}s, min_end={total_end:.3f}s (limit={T68_END_LIMIT:.2f}s)", flush=True)
        if total_end <= T68_END_LIMIT:
            chosen = (rate, y67, d67, y68, d68)
            break

    if chosen is None:
        raise RuntimeError(
            f"無法在候選語速 {CANDIDATE_RATES} 內將兩句新旁白自然放入 [{T67_START}s, {T68_END_LIMIT}s]"
        )

    rate, y67, d67, y68, d68 = chosen
    t67 = round(T67_START, 3)
    t68 = round(max(t67 + d67 + MIN_GAP, T68_START), 3)  # 第二句固定跟著畫面拍點，不隨第一句長度漂移
    gap = t68 - t67 - d67
    e67 = round(t67 + d67, 3)
    e68 = round(t68 + d68, 3)
    print(
        f"Chosen rate={rate} | cue67=[{t67:.3f}, {e67:.3f}] (dur={d67:.3f}s) | "
        f"gap={gap:.3f}s | cue68=[{t68:.3f}, {e68:.3f}] (dur={d68:.3f}s)",
        flush=True,
    )
    assert e68 <= T68_END_LIMIT, (e68, T68_END_LIMIT)

    i67 = round(t67 * SR)
    i68 = round(t68 * SR)
    base[i67 : i67 + len(y67)] += (y67 * VOICE_GAIN)[:, None]
    base[i68 : i68 + len(y68)] += (y68 * VOICE_GAIN)[:, None]

    # 4. 疊加 v7 克制乾脆 SFX 層
    sfx = _build_v7_sfx()
    mix = base + sfx
    assert np.isfinite(mix).all(), "v7 audio mix contains NaN/Inf!"
    peak = float(np.max(np.abs(mix)))
    if peak > 0.92:
        mix = np.tanh(mix / 0.92) * 0.92
        peak = float(np.max(np.abs(mix)))
    clipped = int(np.count_nonzero(np.abs(mix) > 0.98))
    assert peak <= 0.92 and clipped == 0, (peak, clipped)

    # 5. 寫出 WAV 與 AAC M4A
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    pcm = np.rint(np.clip(mix, -1.0, 1.0) * 32767.0).astype("<i2")
    assert len(pcm) == N_SAMPLES, len(pcm)
    with wave.open(str(OUT_WAV), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    subprocess.run(
        [
            ff,
            "-y",
            "-v",
            "error",
            "-i",
            str(OUT_WAV),
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-movflags",
            "+faststart",
            str(OUT_M4A),
        ],
        check=True,
    )

    meta = {
        "voice": VOICE_NAME,
        "rate": rate,
        "sample_rate": SR,
        "duration_s": DUR_S,
        "samples": N_SAMPLES,
        "t0_master": T0_MASTER,
        "t67": t67,
        "d67": round(d67, 3),
        "e67": e67,
        "t68": t68,
        "d68": round(d68, 3),
        "e68": e68,
        "gap_67_68": round(gap, 3),
        "rail_ticks": list(TOK_RAIL_TICKS),
        "cues_override": {
            "67": [t67, e67, CUE67_SUB, True],
            "68": [t68, e68, CUE68_SUB, True],
        },
        "subtraction_rms": sub_report,
        "peak": round(peak, 4),
        "clipped": clipped,
        "wav_file": OUT_WAV.name,
        "wav_bytes": OUT_WAV.stat().st_size,
        "wav_sha256": _sha256_file(OUT_WAV),
        "m4a_file": OUT_M4A.name,
        "m4a_bytes": OUT_M4A.stat().st_size,
        "m4a_sha256": _sha256_file(OUT_M4A),
    }
    OUT_META.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"DONE v7 audio:\n"
        f"  WAV: {OUT_WAV} ({OUT_WAV.stat().st_size:,} bytes)\n"
        f"  M4A: {OUT_M4A} ({OUT_M4A.stat().st_size:,} bytes)\n"
        f"  META: {OUT_META}\n"
        f"  peak={peak:.4f}, clipped={clipped}",
        flush=True,
    )
    return OUT_WAV


if __name__ == "__main__":
    build_audio()
