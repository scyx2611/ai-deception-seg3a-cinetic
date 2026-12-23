"""幕 3C 混音：旁白（zh-CN-YunxiNeural）＋本機合成的克制音效＋接續 3B 的和弦底音。

工具函式沿用 audio_design_3b.py。旁白已存成 assets/tts_3c/*.mp3，執行本檔不需要連網。
53927 逐字唸（五三九二七）；「這叫做……永久死亡」中間的停頓、結尾那句慢一成，都是照母版字幕長度選的。
53927 還在的時候，背景有很輕的打字聲；28.42 秒燈一滅，打字聲和底音一起停，之後才慢慢回來。
"""
from __future__ import annotations

import hashlib
import json
import wave

import numpy as np

import audio_design_3b as a3
from audio_design_3b import A, SR, VOICE_GAIN, clack, glide, rms, scratch, take, thump, tick, tone

DUR = 39.7
N = round(SR * DUR)
TAKES = {"a": 0.27, "b": 8.47, "c": 16.14, "d": 19.61, "e": 28.62, "f": 32.79, "g": 38.10}
OUT = 28.42


def build_sfx() -> np.ndarray:
    a3.rng = np.random.default_rng(385)
    o = np.zeros((N, 2))

    def add(t0, x, g, pan=0.0):
        i = round(t0 * SR)
        x = x[:max(0, N - i)]
        a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        o[i:i + len(x), 0] += x * g * np.cos(a) * 1.414
        o[i:i + len(x), 1] += x * g * np.sin(a) * 1.414
    # 推進抽屜、接起指揮棒、跳上層板
    add(0.08, glide(1.25, 170, 480), 0.055, 0.2)
    add(1.50, glide(0.30, 900, 2200), 0.045, -0.1)
    add(1.93, tick(1500), 0.05, 0.0)
    add(2.62, glide(0.22, 400, 950), 0.05)
    add(2.70, glide(0.60, 430, 130, 0.4), 0.10)
    add(3.22, thump(88), 0.10, -0.5)
    for i in range(6):
        add(3.14 + 0.05 * i, thump(128 + 7 * i, 0.10), 0.028, -0.3 + 0.12 * i)
    # 棒子落下，分成三路
    add(3.32, glide(0.16, 1900, 900), 0.04, -0.4)
    add(3.45, tick(1700), 0.09, -0.4)
    add(3.46, glide(0.46, 650, 2000), 0.05)
    for i, pan in enumerate((-0.25, 0.2, 0.6)):
        add(3.90 + 0.06 * i, tick(1250 + 90 * i), 0.05, pan)
        add(3.93 + 0.06 * i, thump(112 + 8 * i, 0.12), 0.045, pan)
    # 改題目、擦紀錄、操縱評分器
    add(4.18, glide(0.42, 500, 1100), 0.030)
    add(4.64, scratch(0.38, 2300), 0.055, -0.1)
    add(5.06, glide(0.42, 500, 1000), 0.030)
    for i in range(4):
        add(5.51 + 0.185 * i, scratch(0.16, 1250, 48), 0.042, 0.05)
    add(6.28, glide(0.50, 450, 1000), 0.030, 0.1)
    add(6.86, tone(0.30, 236, 296, 5), 0.035, 0.1)
    add(7.28, clack(), 0.085, 0.15)
    add(7.32, tone(0.16, 620, 620, 14), 0.042, 0.15)
    # 排隊、面面相覷、退後一步
    add(8.08, glide(0.24, 1600, 600), 0.030)
    add(8.24, glide(0.82, 260, 950, 0.5), 0.095)
    for i in range(6):
        add(8.97 + 0.02 * i, thump(100 + 6 * i, 0.13), 0.035, -0.6 + 0.2 * i)
    for i in range(3):
        add(9.44 + 0.05 * i, tick(1200 + 140 * i), 0.030, -0.4 + 0.2 * i)
        add(9.96 + 0.38 * i, tick(860, 0.03), 0.022, -0.3 + 0.3 * i)
    add(11.10, glide(0.30, 330, 190), 0.055, -0.4)
    for i in range(3):
        add(11.40 + 0.02 * i, thump(92 + 8 * i, 0.14), 0.05, -0.6 + 0.2 * i)
    add(11.54, tick(820, 0.05), 0.045, 0.2)
    # 替身踩上去
    add(12.42, glide(0.16, 800, 1500), 0.040, 0.35)
    add(12.96, glide(0.38, 480, 950), 0.045, 0.45)
    add(13.34, clack(), 0.11, 0.55)
    for k in (14.26, 14.52, 14.78):
        add(k, tick(1900), 0.050, 0.55)
    add(14.92, glide(0.33, 950, 170, 0.92), 0.09, 0.5)
    add(15.24, thump(52, 0.42), 0.19, 0.35)
    add(15.24, clack(), 0.11, 0.45)
    add(15.27, tone(0.55, 150, 52, 4), 0.07)
    add(16.32, glide(0.48, 150, 260), 0.055, 0.45)
    add(16.32, tone(0.46, 84, 104, 0.6), 0.030, 0.45)
    add(17.92, glide(0.32, 420, 160, 0.9), 0.05, 0.45)
    add(18.24, thump(54, 0.40), 0.15, 0.4)
    # 53927 的抽屜
    add(18.45, glide(1.00, 160, 430), 0.065)
    add(19.52, glide(0.28, 320, 720), 0.05)
    add(19.72, thump(96), 0.08)
    k = 19.95
    while k < OUT - 0.03:                           # 紀錄一直在打
        add(k, tick(2100 + 260 * a3.rng.random(), 0.02), 0.012 + 0.006 * a3.rng.random(), 0.22)
        k += 0.13 + 0.09 * a3.rng.random()
    add(20.80, tick(1100), 0.040, -0.3)
    add(21.04, tick(1350), 0.050, -0.3)
    add(23.02, tone(0.20, 520, 520, 10), 0.022, 0.3)
    add(23.70, glide(0.60, 260, 520), 0.040)
    add(23.92, glide(0.24, 320, 760), 0.050, 0.4)
    add(24.10, thump(96), 0.080, 0.4)
    add(24.42, glide(0.42, 900, 1900), 0.045, 0.1)
    add(24.84, tick(1500), 0.050, -0.1)
    add(26.45, tone(0.24, 196, 196, 12), 0.040, 0.0)
    # 按下去
    add(27.34, glide(0.26, 420, 800), 0.035, -0.4)
    add(27.62, clack(), 0.13, -0.2)
    add(27.66, tone(OUT - 27.66, 150, 400, 0.4), 0.045, -0.1)
    add(27.66, glide(OUT - 27.66, 380, 1700, 0.94), 0.040, -0.1)
    add(OUT, clack(), 0.12, -0.2)
    add(OUT, thump(50, 0.42), 0.14, -0.2)
    # 紀錄停在這裡
    add(29.30, glide(0.78, 180, 640, 0.6), 0.045)
    for j in (29.58, 30.16):
        add(j, tick(1500, 0.03), 0.020)
    add(31.30, glide(1.04, 1200, 520, 0.4), 0.032)
    add(32.42, glide(0.68, 680, 180, 0.4), 0.065)
    add(33.02, glide(0.46, 1500, 480), 0.040, 0.0)
    add(33.50, tick(700, 0.05), 0.040, 0.05)
    # 十分鐘
    add(34.12, glide(0.62, 200, 680, 0.6), 0.055)
    for i in range(1, 11):
        u = i / 10
        lo, hi = 0.0, 1.0
        for _ in range(30):                         # 反求分針走到第 i 分鐘的時間（與畫面同一條緩動）
            m = (lo + hi) / 2
            lo, hi = (m, hi) if _io(m) < u else (lo, m)
        add(34.76 + 0.76 * lo, tick(1650 if i % 2 else 1900), 0.042)
    add(35.58, glide(0.64, 680, 220, 0.4), 0.065)
    # 留言板
    add(36.56, glide(0.80, 230, 520, 0.6), 0.050)
    add(37.34, tick(620, 0.05), 0.040)
    add(37.92, glide(0.36, 300, 1300, 0.7), 0.075)
    add(38.04, thump(58, 0.42), 0.15)
    add(38.48, thump(70, 0.30), 0.09)
    return o                                        # 38.8 秒之後不加音效


def _io(x: float) -> float:
    import scenes_3c
    return scenes_3c.io(x)


def build_bed() -> np.ndarray:
    r = np.random.default_rng(3851)
    t = np.arange(N) / SR
    F = ((87.3, 1.0), (174.6, 0.34), (220.0, 0.46), (261.6, 0.42), (349.2, 0.08))
    D = ((73.4, 1.0), (146.8, 0.52), (220.0, 0.42), (261.6, 0.36), (293.7, 0.10))
    s = lambda a, b: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
    d = s(14.6, 15.8)
    o = np.zeros((N, 2))
    for chord, env in ((F, np.sqrt(1 - d)), (D, np.sqrt(d))):
        for j, (f, g) in enumerate(chord):
            for ch in (0, 1):
                p0, dt = r.uniform(0, 0.9), (-0.11 if ch else 0.11) * (1 + 0.2 * j)
                am = 1 + 0.22 * np.sin(2 * np.pi * (0.07 + 0.017 * j) * t + r.uniform(0, 6.28))
                o[:, ch] += env * g * am * np.sin(2 * np.pi * (f + dt) * t + p0)
    o *= 10 ** (-36.5 / 20) / rms(o)
    o *= (1 - 0.88 * s(OUT, OUT + 0.09) * (1 - s(30.9, 34.2)))[:, None]
    return o + r.normal(size=(N, 2)) * 10 ** (-66 / 20)


def main():
    voice, info = np.zeros(N), {}
    for k, t0 in TAKES.items():
        y, i = take(A / "tts_3c" / f"{k}.mp3"), round(t0 * SR)
        assert i + len(y) <= N, k
        voice[i:i + len(y)] += y * VOICE_GAIN
        info[k] = [t0, round(t0 + len(y) / SR, 3)]
    ends = list(info.values())
    assert all(a[1] < b[0] for a, b in zip(ends, ends[1:])), "旁白互相重疊"
    sfx, bed = build_sfx(), build_bed()
    mix = voice[:, None] + sfx + bed
    prev = A / "seg3B_audio.wav"                    # 和上一段的最後一個取樣對齊，接起來才沒有「喀」聲
    if prev.exists():
        with wave.open(str(prev), "rb") as w:
            w.setpos(w.getnframes() - 1)
            last = np.frombuffer(w.readframes(1), "<i2") / 32767
        mix += (last - mix[0]) * np.exp(-np.arange(N) / SR / 0.03)[:, None]
    peak = float(np.abs(mix).max())
    assert np.isfinite(mix).all() and peak <= 0.92, peak
    out = A / "seg3C_audio.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.rint(mix * 32767).astype("<i2").tobytes())
    db = lambda x: round(20 * np.log10(rms(x) + 1e-9), 1)
    meta = {"voice": "zh-CN-YunxiNeural", "rate": "+0%（最後一句 -10%）", "duration_s": DUR, "t0_master": 385.0, "takes": info, "peak": round(peak, 4),
            "sfx_last_0_7s_db": db(sfx[-round(0.7 * SR):]), "bed_db": db(bed[:20 * SR]), "wav_sha256": hashlib.sha256(out.read_bytes()).hexdigest()}
    (A / "seg3C_audio_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False))
    for a, b in ((0.2, 8), (8.4, 15.8), (16.1, 18.8), (19.6, 27.1), (27.3, 28.6), (28.7, 32.3), (32.8, 37.6), (38.1, 39.2)):
        m = slice(round(a * SR), round(b * SR))
        print(f"{a}-{b}s 旁白 {db(voice[m])} dB，音效 {db(sfx[m])} dB，底音 {db(bed[m])} dB，最大音效 {round(float(np.abs(sfx[m]).max()), 3)}")


if __name__ == "__main__":
    main()
