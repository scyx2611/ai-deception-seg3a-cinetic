"""幕 3B 混音：旁白（zh-CN-YunxiNeural，+0%）＋本機合成的克制音效＋接續 3A 的和弦底音。

旁白已存成 assets/tts_3b/*.mp3，執行本檔不需要連網。每段放回母版字幕的原始時間（全片秒數減 342）。
處理方式與 audio_design_v7.py 相同：修剪、65 Hz 高通、RMS 0.119 正規化、增益 0.8599。
底音是依 3A 實測頻譜（D 段 73/147/220/262 Hz，F 段 87/175/220/262 Hz，約 -36 dB）重新合成的近似版，不是原片音軌。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import wave

import imageio_ffmpeg
import numpy as np

HERE = Path(__file__).resolve().parent
A = HERE / "assets"
SR, DUR = 48000, 43.0
N = round(SR * DUR)
VOICE_GAIN = 0.8599
TAKES = {"a": 0.27, "b": 7.53, "c": 11.76, "d": 17.93, "e": 22.71, "f": 30.38, "g": 33.23, "h": 38.59}
FF = imageio_ffmpeg.get_ffmpeg_exe()


def rms(x):
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64))))


def _ff(args, data=None):
    return np.frombuffer(subprocess.run([FF, "-v", "error", *args], input=data, capture_output=True, check=True).stdout, np.float32).copy()


def take(path: Path) -> np.ndarray:
    x = _ff(["-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"])
    hop = SR // 100
    lv = np.sqrt(np.mean(np.pad(x, (0, -len(x) % hop)).reshape(-1, hop) ** 2, axis=1))
    act = np.flatnonzero(lv > max(0.0009, lv.max() * 0.013))
    x = x[max(0, act[0] * hop - 1920):(act[-1] + 1) * hop + 2400]
    pad = np.zeros(SR, np.float32)
    raw = np.concatenate([pad, x, pad]).astype(np.float32).tobytes()
    y = _ff(["-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0", "-af", "highpass=f=65", "-f", "f32le", "pipe:1"], raw)[SR:SR + len(x)]
    y *= min(3.0, 0.119 / rms(y[np.abs(y) > 0.005]), 0.88 / float(np.abs(y).max()))
    f = np.linspace(0, 1, 480, dtype=np.float32)
    y[:480] *= f
    y[-480:] *= f[::-1]
    return y


# ── 音效 ────────────────────────────────────────────────────────────────────
rng = np.random.default_rng(342)


def _t(d):
    return np.arange(round(d * SR)) / SR


def _norm(x):
    return x / max(1e-9, float(np.abs(x).max()))


def _band(d, f0, f1, q=0.55):
    """中心頻率由 f0 滑到 f1 的帶通雜訊（逐塊頻域濾波、重疊相加）。"""
    n, win = round(d * SR), 2048
    x, o = rng.normal(size=n + 2 * win), np.zeros(n + 2 * win)
    w, fr = np.hanning(win), np.fft.rfftfreq(win, 1 / SR)
    for i in range(0, n + win, win // 2):
        c = f0 * (f1 / f0) ** min(1, i / max(1, n))
        g = np.exp(-(np.log2(np.maximum(fr, 1) / c) / q) ** 2)
        o[i:i + win] += np.fft.irfft(np.fft.rfft(x[i:i + win] * w) * g, win)
    return o[win // 2:win // 2 + n]


def glide(d, f0, f1, peak=0.45):
    u = np.linspace(0, 1, round(d * SR))
    e = np.where(u < peak, np.sin(0.5 * np.pi * u / peak) ** 2, np.cos(0.5 * np.pi * (u - peak) / (1 - peak)) ** 2)
    return _norm(_band(d, f0, f1) * e)


def thump(f=92.0, d=0.20):
    t = _t(d)
    return _norm(np.sin(2 * np.pi * (f * t + 26 * (1 - np.exp(-t * 34)) / 34 * 3)) * np.exp(-t * 26) + 0.16 * _band(d, 420, 260) / 0.3 * np.exp(-t * 90))


def tick(f=1500.0, d=0.035):
    t = _t(d)
    return _norm(np.sin(2 * np.pi * f * t) * np.exp(-t * 210) + 0.5 * rng.normal(size=len(t)) * np.exp(-t * 520))


def clack(d=0.07):
    t = _t(d)
    x = np.sin(2 * np.pi * 310 * t) * np.exp(-t * 90) + 0.7 * rng.normal(size=len(t)) * np.exp(-t * 330)
    k = round(0.022 * SR)
    x[k:] += 0.6 * (np.sin(2 * np.pi * 240 * t[:-k]) * np.exp(-t[:-k] * 110) + 0.5 * rng.normal(size=len(t) - k) * np.exp(-t[:-k] * 400))
    return _norm(x)


def scratch(d, f=2600.0, rough=34.0):
    t = _t(d)
    e = np.minimum(1, np.minimum(t, d - t) / 0.02)
    return _norm(_band(d, f, f * 0.8, 0.5) * e * (0.6 + 0.4 * np.sin(2 * np.pi * rough * t + 3 * np.sin(2 * np.pi * 5 * t))))


def tone(d, f0, f1, dec=3.0):
    t = _t(d)
    f = f0 * (f1 / f0) ** (t / d)
    p = 2 * np.pi * np.cumsum(f) / SR
    return _norm((np.sin(p) + 0.28 * np.sin(2 * p)) * np.minimum(1, t / 0.012) * np.minimum(1, (d - t) / 0.05) * np.exp(-t * dec))


def build_sfx() -> np.ndarray:
    o = np.zeros((N, 2))

    def add(t0, x, g, pan=0.0):
        i = round(t0 * SR)
        x = x[:max(0, N - i)]
        a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        o[i:i + len(x), 0] += x * g * np.cos(a) * 1.414
        o[i:i + len(x), 1] += x * g * np.sin(a) * 1.414
    # 信沉回抽屜、舉起捷徑卡、每人一張
    add(0.02, glide(0.42, 700, 240), 0.075)
    add(0.42, thump(84), 0.09)
    add(0.86, glide(0.22, 600, 1900), 0.07, -0.06)
    add(2.04, glide(0.34, 500, 1500), 0.06)
    for i, x in enumerate((1440, 180, 1720, 330, 1590, 560, 1352, 706)):
        add(2.42 + 0.03 * i, tick(1250 + 60 * (i % 3)), 0.045, (x - 960) / 1200)
    # 四小時
    add(3.16, glide(0.34, 380, 1100), 0.06, -0.1)
    for i in range(12):
        add(3.54 + i * 0.082, tick(1900 if i % 2 else 1650), 0.042, -0.12)
    # 換到層板
    add(4.60, glide(0.56, 520, 170), 0.10)
    add(5.12, thump(72, 0.24), 0.12, 0.2)
    add(5.16, thump(104), 0.06, -0.15)
    # 描出規則、倒著飛回來
    add(5.60, scratch(0.52, 3100), 0.030, 0.35)
    add(6.24, glide(0.62, 1500, 380, 0.7), 0.085, 0.1)
    add(6.86, tick(900), 0.05, 0.1)
    # 推開題目
    add(8.00, glide(0.62, 210, 130, 0.35), 0.11, -0.45)
    # 剪下、塞進去、過關
    for k in (9.03, 9.19, 9.35):
        add(k, scratch(0.12, 3600, 60), 0.045, 0.05)
    add(9.50, tick(700, 0.05), 0.07, 0.05)
    add(9.92, glide(0.50, 420, 1300), 0.07, 0.2)
    add(10.46, clack(), 0.13, 0.25)
    add(10.62, tone(0.16, 620, 620, 14), 0.045, 0.3)
    add(10.98, thump(120, 0.12), 0.05, -0.5)
    add(11.10, thump(132, 0.12), 0.05, -0.35)
    # 熄燈、有人醒了、探照燈
    add(12.49, clack(), 0.14)
    add(12.52, tone(0.55, 150, 58, 4), 0.07)
    add(13.66, tick(820, 0.05), 0.045, -0.35)
    add(15.28, clack(), 0.07, 0.35)
    add(16.04, tone(1.05, 88, 132, 0.6), 0.055, 0.2)
    add(16.14, glide(0.92, 300, 620, 0.75), 0.055, 0.0)
    add(16.86, thump(78, 0.24), 0.09, -0.3)
    # 推進考卷、寫 42、找算式
    add(17.42, glide(0.58, 180, 1000, 0.7), 0.095)
    for a, b in ((19.74, 19.92), (19.94, 20.03), (20.05, 20.24)):
        add(a, scratch(b - a, 2100, 26), 0.055, -0.3)
    add(20.50, clack(0.05), 0.045, -0.3)
    add(20.56, glide(1.16, 900, 700, 0.5), 0.028)
    # 縮成標籤、算力見底
    add(22.10, glide(0.66, 1050, 190, 0.35), 0.095)
    add(24.26, tick(760, 0.05), 0.04, 0.15)
    for k in (25.74, 25.98, 26.20):
        add(k, clack(0.05), 0.05, -0.1)
    add(25.60, tone(0.85, 170, 62, 2.2), 0.075, -0.1)
    # 新成員
    add(26.64, glide(0.66, 260, 520), 0.05)
    add(27.12, glide(0.24, 320, 760), 0.06, 0.35)
    add(27.32, thump(96), 0.09, 0.35)
    add(28.30, tick(1100), 0.045, 0.25)
    add(28.56, tick(1350), 0.055, 0.25)
    for i in range(10):
        add(29.42 + 0.05 * i, tick(760 + 62 * i, 0.05), 0.040, 0.45)
    # 遺言與接手
    add(30.20, glide(0.80, 240, 420), 0.045)
    for i in range(4):
        add(31.48 + 0.25 * i, scratch(0.22 if i < 3 else 0.13, 2500, 30), 0.040, -0.25)
    add(32.62, glide(0.34, 900, 380), 0.05, -0.25)
    add(37.04, glide(0.50, 340, 1050), 0.085)
    add(37.52, thump(92), 0.10, 0.2)
    # 歸零、跨代流傳
    add(39.84, clack(), 0.08, -0.35)
    add(40.04, glide(0.30, 420, 200), 0.05, -0.35)
    add(40.34, thump(70, 0.26), 0.13, -0.35)
    add(40.46, glide(1.02, 210, 760, 0.55), 0.085)
    for k, pan in ((40.74, 0.0), (41.04, 0.25), (41.34, 0.5)):
        add(k, glide(0.26, 520, 1300), 0.045, pan)
        add(k + 0.29, thump(108, 0.14), 0.07, pan + 0.1)
        add(k + 0.52, thump(74, 0.16), 0.05, pan - 0.1)
    return o                                        # 42 秒之後不加音效


def build_bed() -> np.ndarray:
    t = np.arange(N) / SR
    F = ((87.3, 1.0), (174.6, 0.34), (220.0, 0.46), (261.6, 0.42), (349.2, 0.08))
    D = ((73.4, 1.0), (146.8, 0.52), (220.0, 0.42), (261.6, 0.36), (293.7, 0.10))
    o = np.zeros((N, 2))
    s = lambda a, b: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
    env_d = s(11.6, 13.4) * (1 - s(36.4, 38.4))
    for chord, env in ((F, np.sqrt(1 - env_d)), (D, np.sqrt(env_d))):
        for j, (f, g) in enumerate(chord):
            for ch in (0, 1):
                ph0, dt = rng.uniform(0, 0.9), (-0.11 if ch else 0.11) * (1 + 0.2 * j)
                am = 1 + 0.22 * np.sin(2 * np.pi * (0.07 + 0.017 * j) * t + rng.uniform(0, 6.28))
                o[:, ch] += env * g * am * np.sin(2 * np.pi * (f + dt) * t + ph0)
    o *= 10 ** (-36.5 / 20) / rms(o)
    return o + rng.normal(size=(N, 2)) * 10 ** (-66 / 20)


def main():
    voice, info = np.zeros(N), {}
    for k, t0 in TAKES.items():
        y, i = take(A / "tts_3b" / f"{k}.mp3"), round(t0 * SR)
        assert i + len(y) <= N
        voice[i:i + len(y)] += y * VOICE_GAIN
        info[k] = [t0, round(t0 + len(y) / SR, 3)]
    ends = list(info.values())
    assert all(a[1] < b[0] for a, b in zip(ends, ends[1:])), "旁白互相重疊"
    sfx, bed = build_sfx(), build_bed()
    mix = voice[:, None] + sfx + bed
    peak = float(np.abs(mix).max())
    assert np.isfinite(mix).all() and peak <= 0.92, peak
    pcm = np.rint(mix * 32767).astype("<i2")
    out = A / "seg3B_audio.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    db = lambda x: round(20 * np.log10(rms(x) + 1e-9), 1)
    meta = {"voice": "zh-CN-YunxiNeural", "rate": "+0%", "duration_s": DUR, "t0_master": 342.0, "takes": info, "peak": round(peak, 4),
            "sfx_last_1s_db": db(sfx[-SR:]), "bed_db": db(bed), "wav_sha256": hashlib.sha256(out.read_bytes()).hexdigest()}
    (A / "seg3B_audio_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False))
    for a, b in ((0, 7.2), (7.5, 11.3), (11.7, 17.6), (17.9, 22.1), (22.7, 30.1), (33.2, 38.1), (38.5, 42.4)):
        m = slice(round(a * SR), round(b * SR))
        print(f"{a}-{b}s 旁白 {db(voice[m])} dB，音效 {db(sfx[m])} dB，最大音效 {round(float(np.abs(sfx[m]).max()), 3)}")


if __name__ == "__main__":
    main()
