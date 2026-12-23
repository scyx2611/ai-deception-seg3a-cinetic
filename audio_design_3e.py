"""幕 3E 混音：旁白（zh-CN-YunxiNeural）＋本機合成的克制音效＋接續 3D 的和弦底音。

工具函式沿用 audio_design_3b.py。旁白已存成 assets/tts_3e/*.mp3，執行本檔不需要連網。
兩句引言稍慢（-10%、-6%），是照母版字幕長度選的。引言出現時音效幾乎全停，只留聲音。
"""
from __future__ import annotations

import hashlib
import json
import wave

import numpy as np

import audio_design_3b as a3
from audio_design_3b import A, SR, VOICE_GAIN, clack, glide, rms, scratch, take, thump, tick, tone

DUR = 32.75
N = round(SR * DUR)
TAKES = {"a": 0.29, "b": 9.23, "c": 13.25, "d": 17.22, "e": 22.04, "f": 28.67}


def build_sfx() -> np.ndarray:
    a3.rng = np.random.default_rng(462)
    r = a3.rng
    o = np.zeros((N, 2))

    def add(t0, x, g, pan=0.0):
        i = round(t0 * SR)
        x = x[:max(0, N - i)]
        a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        o[i:i + len(x), 0] += x * g * np.cos(a) * 1.414
        o[i:i + len(x), 1] += x * g * np.sin(a) * 1.414
    # 終端機吐出一張紙，傳回留言板
    for i in range(6):
        add(0.26 + 0.05 * i, tick(1250 + 60 * (i % 2), 0.03), 0.032, 0.0)
    add(0.28, scratch(0.30, 2100, 60), 0.030)
    add(0.60, thump(104, 0.13), 0.040, -0.6)
    add(0.62, glide(0.60, 260, 1000, 0.5), 0.085, -0.2)
    add(1.22, tick(1700), 0.080)
    add(1.23, thump(92, 0.16), 0.075)
    for i in range(3):
        add(1.44 + 0.05 * i, thump(110 + 10 * i, 0.12), 0.035, (-0.7, -0.5, 0.7)[i])
    # 拉遠：700 個
    add(1.80, glide(0.76, 760, 170, 0.35), 0.090)
    for i in range(34):
        u = i / 33
        add(1.90 + 0.56 * u + 0.015 * r.random(), tick(1300 + 900 * r.random(), 0.025), 0.013 + 0.010 * u, r.uniform(-0.85, 0.85))
    # 湧進去
    add(3.18, glide(1.08, 190, 1150, 0.55), 0.120, 0.2)
    for i in range(44):
        u = i / 43
        add(3.46 + 0.80 * u + 0.02 * r.random(), thump(118 + 60 * r.random(), 0.08), 0.012 + 0.010 * np.sin(np.pi * u), 0.8 - 1.5 * u)
    # 伺服器一台台亮，再一起執行
    for i in range(20):
        add(4.44 + 1.05 * i / 19, tick(1500 + 40 * i, 0.025), 0.022, -0.7 + 1.4 * i / 19)
    add(4.44, tone(1.20, 110, 146.8, 0.6), 0.030)
    add(5.70, thump(64, 0.30), 0.090)
    for i in range(16):
        add(5.72 + 0.036 * i, tick(1900 + 500 * r.random(), 0.02), 0.018, r.uniform(-0.6, 0.6))
    # 拿下一台
    add(6.60, glide(0.66, 190, 880, 0.6), 0.095)
    add(7.08, glide(0.34, 500, 1200, 0.7), 0.038)
    add(7.44, thump(96, 0.18), 0.080)
    add(7.52, glide(0.28, 1500, 700, 0.85), 0.034)
    add(7.80, clack(), 0.110)
    add(7.80, thump(56, 0.40), 0.120)
    for f, g in ((293.7, 0.034), (440.0, 0.026), (587.3, 0.018)):
        add(7.81, tone(0.95, f, f, 3.4), g)
    # 回到沙盒邊
    add(8.82, glide(0.74, 900, 230, 0.45), 0.085, -0.2)
    add(9.50, thump(106, 0.14), 0.055, 0.4)
    add(10.62, tone(0.62, 880, 880, 6), 0.022, -0.6)
    for i in range(9):                              # 一個接一個回頭
        add(11.70 + 0.055 * i, tick(760 + 26 * i, 0.04), 0.030, -0.4 + 0.15 * i)
    add(11.76, tone(0.80, 73.4, 73.4, 2.6), 0.050)
    add(12.98, thump(48, 0.40), 0.060)
    add(13.60, thump(98, 0.14), 0.040, -0.4)
    add(15.78, tone(0.60, 880, 880, 6), 0.016, -0.6)
    # 大家都這麼做
    for i in range(8):
        t0 = 19.16 + 0.08 * i
        for h in range(3):
            add(t0 + 0.30 * (h + 1), thump(104 + 9 * (i % 4), 0.09), 0.022 * (1 - 0.22 * h), 0.7 - 0.12 * i + 0.25 * h)
    add(21.19, thump(98, 0.13), 0.045, -0.1)
    add(21.36, glide(0.70, 230, 960, 0.5), 0.085, 0.2)
    for i, k in enumerate((21.52, 21.83, 22.13, 22.42)):
        add(k, thump(100 + 5 * i, 0.12), 0.040 - 0.005 * i, 0.05 + 0.08 * i)
    # 有一個停下來
    for i, k in enumerate((22.18, 22.40, 22.62)):
        add(k, thump(92, 0.13), 0.034 + 0.010 * i, -0.8 + 0.08 * i)
    add(22.76, glide(0.26, 700, 1300), 0.034, -0.6)
    add(22.98, tick(1100, 0.04), 0.040, -0.6)
    for i in range(8):
        add(23.74 + 0.082 * i, tick(1500 + 45 * i, 0.025), 0.018, -0.5 + 0.06 * i)
    add(24.71, clack(), 0.060, -0.2)
    add(24.73, glide(0.34, 900, 260, 0.6), 0.040, -0.2)
    # 折成信
    add(25.58, scratch(0.20, 1900, 40), 0.044, -0.6)
    add(25.82, scratch(0.20, 2300, 40), 0.044, -0.5)
    add(26.05, tick(900, 0.05), 0.048, -0.3)
    add(25.72, glide(0.74, 880, 240, 0.45), 0.075, -0.1)
    for i, k in enumerate((26.03, 26.30, 26.56)):
        add(k, thump(94, 0.13), 0.034, -0.4 + 0.2 * i)
    # 伸進投信口，又收回來
    add(27.08, glide(0.48, 500, 900), 0.028, -0.1)
    add(27.62, scratch(0.32, 1500, 30), 0.040, -0.25)
    add(27.98, tick(620, 0.06), 0.045, -0.25)
    add(28.76, scratch(0.30, 1300, 30), 0.036, -0.25)
    # 放下，走掉
    add(31.22, glide(0.28, 800, 380, 0.8), 0.026, -0.2)
    add(31.50, thump(126, 0.12), 0.060, -0.2)
    add(31.50, tick(1000, 0.04), 0.040, -0.2)
    for i, k in enumerate((31.63, 31.82, 32.01)):
        add(k, thump(96, 0.12), 0.040 - 0.010 * i, 0.15 + 0.3 * i)
    return o                                        # 32.2 秒之後不加音效


def build_bed() -> np.ndarray:
    r = np.random.default_rng(4625)
    t = np.arange(N) / SR
    D = ((73.4, 1.0), (146.8, 0.52), (220.0, 0.42), (261.6, 0.36), (293.7, 0.10))
    B = ((58.3, 1.0), (116.5, 0.62), (174.6, 0.46), (233.1, 0.34), (293.7, 0.14))
    F = ((87.3, 1.0), (174.6, 0.34), (220.0, 0.46), (261.6, 0.42), (349.2, 0.12))
    s = lambda a, b: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
    u, v, w, x = s(3.2, 4.6), s(8.8, 10.0), s(25.6, 26.9), s(30.9, 32.2)
    o = np.zeros((N, 2))
    for chord, env in ((D, np.sqrt(1 - u)), (B, np.sqrt(u * (1 - v))), (D, np.sqrt(v * (1 - w))), (F, np.sqrt(w * (1 - x))), (D, np.sqrt(x))):
        for j, (f, g) in enumerate(chord):
            for ch in (0, 1):
                p0, dt = r.uniform(0, 0.9), (-0.11 if ch else 0.11) * (1 + 0.2 * j)
                am = 1 + 0.22 * np.sin(2 * np.pi * (0.07 + 0.017 * j) * t + r.uniform(0, 6.28))
                o[:, ch] += env * g * am * np.sin(2 * np.pi * (f + dt) * t + p0)
    o *= 10 ** (-36.5 / 20) / rms(o)
    return o + r.normal(size=(N, 2)) * 10 ** (-66 / 20)


def main():
    voice, info = np.zeros(N), {}
    for k, t0 in TAKES.items():
        y, i = take(A / "tts_3e" / f"{k}.mp3"), round(t0 * SR)
        assert i + len(y) <= N, k
        voice[i:i + len(y)] += y * VOICE_GAIN
        info[k] = [t0, round(t0 + len(y) / SR, 3)]
    ends = list(info.values())
    assert all(a[1] < b[0] for a, b in zip(ends, ends[1:])), "旁白互相重疊"
    sfx, bed = build_sfx(), build_bed()
    mix = voice[:, None] + sfx + bed
    prev = A / "seg3D_audio.wav"                    # 和上一段的最後一個取樣對齊，接起來才沒有「喀」聲
    if prev.exists():
        with wave.open(str(prev), "rb") as w:
            w.setpos(w.getnframes() - 1)
            last = np.frombuffer(w.readframes(1), "<i2") / 32767
        mix += (last - mix[0]) * np.exp(-np.arange(N) / SR / 0.03)[:, None]
    peak = float(np.abs(mix).max())
    assert np.isfinite(mix).all() and peak <= 0.92, peak
    out = A / "seg3E_audio.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.rint(mix * 32767).astype("<i2").tobytes())
    db = lambda x: round(20 * np.log10(rms(x) + 1e-9), 1)
    meta = {"voice": "zh-CN-YunxiNeural", "rate": "+0%（引言 -10%、-6%）", "duration_s": DUR, "t0_master": 462.55, "takes": info, "peak": round(peak, 4),
            "sfx_last_0_5s_db": db(sfx[-round(0.5 * SR):]), "bed_db": db(bed), "wav_sha256": hashlib.sha256(out.read_bytes()).hexdigest()}
    (A / "seg3E_audio_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False))
    for a, b in ((0.3, 8.5), (9.2, 12.8), (13.2, 16.8), (17.2, 21.4), (22.0, 28.2), (28.7, 32.2)):
        m = slice(round(a * SR), round(b * SR))
        print(f"{a}-{b}s 旁白 {db(voice[m])} dB，音效 {db(sfx[m])} dB，底音 {db(bed[m])} dB，最大音效 {round(float(np.abs(sfx[m]).max()), 3)}")


if __name__ == "__main__":
    main()
