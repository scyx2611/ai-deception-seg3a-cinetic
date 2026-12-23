"""幕 3D 混音：旁白（zh-CN-YunxiNeural）＋本機合成的克制音效＋接續 3C 的和弦底音。

工具函式沿用 audio_design_3b.py。旁白已存成 assets/tts_3d/*.mp3，執行本檔不需要連網。
沙盒裡的聲音悶一點；連上雲端之後和弦打開；門後的伺服器再收回低音。
"""
from __future__ import annotations

import hashlib
import json
import wave

import numpy as np

import audio_design_3b as a3
from audio_design_3b import A, SR, VOICE_GAIN, clack, glide, rms, scratch, take, thump, tick, tone

DUR = 37.85
N = round(SR * DUR)
TAKES = {"a": 0.29, "b": 6.64, "c": 11.57, "d": 18.88, "e": 23.01, "f": 30.06}
RUN = 36.62


def build_sfx() -> np.ndarray:
    a3.rng = np.random.default_rng(424)
    o = np.zeros((N, 2))

    def add(t0, x, g, pan=0.0):
        i = round(t0 * SR)
        x = x[:max(0, N - i)]
        a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        o[i:i + len(x), 0] += x * g * np.cos(a) * 1.414
        o[i:i + len(x), 1] += x * g * np.sin(a) * 1.414
    # 留言板往上走，警告的紙變成題目
    add(0.10, glide(0.56, 260, 820, 0.6), 0.070)
    add(0.66, thump(84), 0.090, -0.1)
    for i in range(3):
        add(0.68 + 0.02 * i, thump(104 + 9 * i, 0.12), 0.040, -0.5 + 0.35 * i)
    add(0.55, glide(0.37, 1400, 700), 0.030, 0.3)
    add(1.06, thump(74, 0.26), 0.080, -0.15)        # 碰了壁
    add(1.07, clack(), 0.045, 0.1)
    # 那一筆掉下來
    add(1.74, scratch(0.34, 2400), 0.034, 0.0)
    add(2.14, tick(980, 0.05), 0.060, 0.05)
    add(2.22, glide(0.52, 900, 220, 0.8), 0.045)
    add(2.74, tick(620, 0.05), 0.040, -0.1)
    add(2.50, glide(0.42, 320, 620), 0.035)
    # 擦掉紀錄，對話還在
    for i in range(5):
        add(3.03 + 0.165 * i, scratch(0.14, 1250, 48), 0.040, 0.05)
    add(3.96, glide(0.44, 420, 1050), 0.045)
    add(4.38, clack(), 0.065, 0.05)
    add(4.62, glide(0.30, 700, 1200), 0.026)
    for i in range(5):
        add(4.94 + 0.150 * i, scratch(0.13, 1000, 40), 0.040, 0.1)
    add(5.84, glide(0.38, 600, 180, 0.8), 0.045, 0.1)
    add(6.20, thump(80, 0.14), 0.035, 0.1)
    # 另一組、第三條路
    add(6.32, glide(0.64, 260, 780, 0.5), 0.070, 0.2)
    for i in range(3):
        add(6.90 + 0.09 * i, tick(1200 + 130 * i), 0.050, -0.2 + 0.2 * i)
        add(6.94 + 0.09 * i, thump(108 + 9 * i, 0.12), 0.040, -0.2 + 0.2 * i)
    add(8.24, glide(0.76, 800, 1900, 0.7), 0.050, 0.1)
    add(9.00, tick(1600), 0.055, 0.35)
    for i in range(6):
        add(9.92 + 0.085 * i, thump(118 + 6 * (i % 3), 0.09), 0.026, 0.0 + 0.06 * i)
    for i, k in enumerate((10.40, 10.56, 10.72)):    # 撞上看不見的玻璃
        add(k, thump(66 + 5 * i, 0.30), 0.095 - 0.018 * i, 0.4)
        add(k, tone(0.50, 1240 - 90 * i, 1225 - 90 * i, 8), 0.030, 0.4)
    # 拉遠：原來在沙盒裡
    add(11.44, glide(0.90, 620, 150, 0.35), 0.095)
    add(12.02, thump(50, 0.46), 0.110)
    # 翻工具庫，挖出漏洞
    add(13.38, glide(0.66, 220, 760, 0.55), 0.070, -0.2)
    add(14.00, glide(0.22, 340, 820), 0.050, -0.4)
    add(14.18, thump(92), 0.080, -0.4)
    for i in range(6):
        add(14.10 + 0.125 * i, scratch(0.10, 1700 + 120 * (i % 3), 60), 0.030, -0.4 + 0.12 * i)
        add(14.16 + 0.125 * i, tick(1000 + 90 * (i % 4)), 0.030, -0.35 + 0.12 * i)
    add(14.90, tone(0.52, 262, 523, 4), 0.055, -0.45)
    add(14.90, glide(0.40, 500, 1900, 0.4), 0.045, -0.45)
    # 鑽出去、繞過沙盒、連上雲端
    for i in range(3):
        add(15.42 + 0.17 * i, glide(0.30, 700, 1900, 0.8), 0.040, -0.45)
    add(15.70, glide(0.62, 520, 170, 0.4), 0.050)
    add(15.92, glide(1.26, 360, 1500, 0.6), 0.075, 0.1)
    add(17.18, tick(1700), 0.065, 0.5)
    for i in range(3):
        add(17.44 + 0.07 * i, thump(120 + 10 * i, 0.11), 0.040, 0.45 + 0.08 * i)
    add(17.56, tone(0.90, 349.2, 349.2, 3.2), 0.040, 0.4)
    add(17.62, tone(0.90, 523.3, 523.3, 3.6), 0.030, 0.5)
    # 封閉考場
    add(18.74, glide(0.58, 420, 240), 0.040)
    add(19.06, glide(0.30, 900, 400), 0.035)
    add(19.42, clack(), 0.120)
    add(19.43, thump(62, 0.30), 0.110)
    # 外面的世界
    add(20.70, glide(0.86, 200, 980, 0.6), 0.090, 0.2)
    for i in range(16):
        add(21.64 + 0.045 * i + 0.02 * a3.rng.random(), tick(1500 + 1100 * a3.rng.random(), 0.03), 0.020, -0.6 + 1.3 * i / 16)
    add(22.02, tone(0.80, 440, 440, 3.4), 0.032, 0.45)
    # 搜尋、鎖定
    add(22.96, glide(0.50, 700, 1300), 0.032, 0.1)
    add(23.56, glide(0.46, 1300, 800), 0.032, 0.5)
    add(24.14, glide(0.52, 800, 1500), 0.034, 0.4)
    add(24.66, tick(1800), 0.070, 0.45)
    add(24.74, tick(2100), 0.050, 0.45)
    add(24.78, glide(0.46, 700, 1700, 0.7), 0.045, 0.2)
    add(25.26, glide(0.80, 170, 950, 0.8), 0.110, 0.1)
    add(26.00, clack(), 0.070)                      # 招牌亮起來，閃一下
    add(26.02, tone(0.60, 196, 196, 4), 0.040)
    add(26.27, tick(2300, 0.03), 0.040)
    for i in range(3):
        add(26.62 + 0.08 * i, thump(118 + 8 * i, 0.10), 0.030, -0.6 + 0.08 * i)
        add(26.92 + 0.08 * i, thump(106 + 8 * i, 0.12), 0.038, -0.4 + 0.08 * i)
    for k, f, pan in ((27.60, 392.0, -0.35), (28.24, 440.0, 0.35)):   # 猜測：很輕
        add(k, tone(0.40, f, f, 6), 0.030, pan)
        add(k + 0.02, scratch(0.34, 2700), 0.018, pan)
    # 7 月 10 日
    add(29.64, glide(0.64, 200, 640, 0.6), 0.065)
    add(29.98, tick(900, 0.05), 0.055, -0.1)
    add(30.20, thump(98, 0.14), 0.040, -0.1)
    add(31.30, tone(0.50, 1760, 1760, 7), 0.022, 0.0)
    add(31.84, thump(112, 0.13), 0.045, -0.15)
    for i, f in enumerate((2350, 2800, 2600)):
        add(31.96 + 0.07 * i, tick(f, 0.05), 0.042, 0.0)
    # 隔天
    add(32.80, scratch(0.26, 1900, 46), 0.060, -0.1)
    add(33.00, glide(0.36, 1100, 420), 0.035, -0.3)
    add(34.40, thump(108, 0.13), 0.040, 0.0)
    add(34.66, tick(2300, 0.04), 0.060, 0.1)
    add(34.84, clack(), 0.120, 0.1)
    add(34.88, tone(0.28, 330, 494, 6), 0.040, 0.1)
    # 進門
    add(34.92, glide(0.42, 220, 150, 0.4), 0.050, 0.25)
    add(35.12, glide(0.66, 190, 1000, 0.72), 0.100)
    add(35.32, thump(110, 0.12), 0.045, 0.15)
    add(35.98, thump(94, 0.16), 0.070, -0.4)
    # 執行
    for i in range(8):
        add(36.24 + 0.042 * i, tick(1900 + 300 * a3.rng.random(), 0.025), 0.038, 0.05)
    add(RUN, clack(), 0.120, 0.0)
    add(RUN, thump(52, 0.44), 0.140, 0.0)
    for i in range(5):
        add(RUN + 0.11 + 0.085 * i, tick(1500 + 60 * i, 0.025), 0.020, 0.05)
    return o                                        # 37.2 秒之後不加音效


def build_bed() -> np.ndarray:
    r = np.random.default_rng(4247)
    t = np.arange(N) / SR
    D = ((73.4, 1.0), (146.8, 0.52), (220.0, 0.42), (261.6, 0.36), (293.7, 0.10))
    B = ((58.3, 1.0), (116.5, 0.62), (174.6, 0.46), (233.1, 0.34), (293.7, 0.14))
    F = ((87.3, 1.0), (174.6, 0.34), (220.0, 0.46), (261.6, 0.42), (349.2, 0.12))
    s = lambda a, b: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
    u, v, w = s(11.5, 12.7), s(17.3, 18.5), s(34.8, 36.0)
    o = np.zeros((N, 2))
    for chord, env in ((D, np.sqrt(1 - u)), (B, np.sqrt(u * (1 - v))), (F, np.sqrt(v * (1 - w))), (D, np.sqrt(w))):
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
        y, i = take(A / "tts_3d" / f"{k}.mp3"), round(t0 * SR)
        assert i + len(y) <= N, k
        voice[i:i + len(y)] += y * VOICE_GAIN
        info[k] = [t0, round(t0 + len(y) / SR, 3)]
    ends = list(info.values())
    assert all(a[1] < b[0] for a, b in zip(ends, ends[1:])), "旁白互相重疊"
    sfx, bed = build_sfx(), build_bed()
    mix = voice[:, None] + sfx + bed
    prev = A / "seg3C_audio.wav"                    # 和上一段的最後一個取樣對齊，接起來才沒有「喀」聲
    if prev.exists():
        with wave.open(str(prev), "rb") as w:
            w.setpos(w.getnframes() - 1)
            last = np.frombuffer(w.readframes(1), "<i2") / 32767
        mix += (last - mix[0]) * np.exp(-np.arange(N) / SR / 0.03)[:, None]
    peak = float(np.abs(mix).max())
    assert np.isfinite(mix).all() and peak <= 0.92, peak
    out = A / "seg3D_audio.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.rint(mix * 32767).astype("<i2").tobytes())
    db = lambda x: round(20 * np.log10(rms(x) + 1e-9), 1)
    meta = {"voice": "zh-CN-YunxiNeural", "rate": "+0%", "duration_s": DUR, "t0_master": 424.7, "takes": info, "peak": round(peak, 4),
            "sfx_last_0_6s_db": db(sfx[-round(0.6 * SR):]), "bed_db": db(bed), "wav_sha256": hashlib.sha256(out.read_bytes()).hexdigest()}
    (A / "seg3D_audio_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False))
    for a, b in ((0.3, 6.2), (6.6, 10.7), (11.6, 18.4), (18.9, 22.4), (23.0, 29.5), (30.1, 37.6)):
        m = slice(round(a * SR), round(b * SR))
        print(f"{a}-{b}s 旁白 {db(voice[m])} dB，音效 {db(sfx[m])} dB，底音 {db(bed[m])} dB，最大音效 {round(float(np.abs(sfx[m]).max()), 3)}")


if __name__ == "__main__":
    main()
