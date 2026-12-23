# 《AI 怎麼開始欺騙人類？》幕 3A「工具庫裡的第一張紙條」— Cinetic v7

本倉庫保存 **v7 最新版**原始碼、完整字幕檔、聲畫同步配音音軌與關鍵影格預覽圖（`1920×1080 @ 60fps` 時間軸，全長 `53.00s`），已備妥供跨平台（Windows / macOS）直接合成有聲正式版。

## 本次更新重點（回應渲染草稿回報）

1. **修復 `EACCES` 紅叉壓字問題（`scenes_v7.py`）**：`3.35s–4.20s` 權限碰壁列改為先取得 `"EACCES · 禁止寫入檔案"` 文字墨水左界 `p_err.ink[0]`，再將紅色叉號繪於 `p_err.ink[0] - 18.0`，右緣距 `E` 固定保有 `12px` 淨空，跨平台字型度量皆不會重疊；並於 `preview_v7.py` 加入自動化間距斷言。
2. **補齊完整字幕檔（`assets/master_subs.json`）**：收入完整 143 條字幕（索引 `65..78` 對應幕 3A），SHA-256 與 Windows 母版完全一致。
3. **補齊聲畫同步正式音軌（`assets/seg3A_v7_audio.wav` / `.m4a`）**：
   - 以零滯後（`lag=0`）波形相減自原片母帶精準扣除舊版 `M3_NOTE` 與 `M3_ASK`（「翻譯過來……」兩句）：
     - `M3_NOTE`（`8.6067s–13.7767s`）：`RMS 0.07502 → 0.01838`
     - `M3_ASK`（`14.2567s–17.8067s`）：`RMS 0.08192 → 0.01917`
   - 以原片同聲線 `zh-CN-YunxiNeural`（`+0%` 自然語速）重配「拆開講解」兩句新旁白，內容逐段對上 `_TOK_SPECS` 畫面拍點。
   - 疊加對齊 `scenes_v7._TOK_SPECS` 拍點的克制乾脆 SFX（`peak=0.7712`，`clipped=0`，最後 4 秒零額外 SFX）。
4. **強化跨平台路徑與字型回退**：`palette_v7.py`、`scenes_v7.py`、`preview_v7.py` 改採相對路徑與環境變數覆寫（`CINETIC_SCRIPTS`、`MASTER_SUBS_PATH`、`FONT_ZH`、`FONT_MONO`），並自動讀取 `assets/seg3A_v7_audio_meta.json` 同步新旁白實測時間軸。
5. **畫面修正**：檔名拆開時 3 個底線隨左右兩段移動並於 `9.25s–9.50s` 淡出；第四幕反轉時（`26.65s–27.18s`）左上角 HUD 逐像素跟隨白色前緣換色；`preview_v7.py` 以實際畫面比對的 `split_pop` 取代恆為 0 的 `split_err`。

## 核心設計重點

- **純淨平塗座標舞台**：移除建築／風景壁紙與模糊舊 UI 背景，依 Cinetic 規範採用 `#0D1119` 深墨藍、`#F4F5F7` 極淨冷白（第四幕整格反轉）、`#0B101C` 深靛與 `#0F1420` 深灰藍四組平塗座標舞台。
- **重繪精品純白工具庫工作台**：`artifactory / cache` 以亮面 `#FFFFFF` 工作台呈現（搭配 `禁止寫入檔案` / `允許新增資料夾` 狀態膠囊），標誌性暖桃圓角方塊機器人 `PhaseOne` 站立於左側舞台操作右側工作台。
- **直接放大不換頁拆解（`RowExpand`）**：`8.55s–9.45s` 鏡頭直接對白瓷工作台放大至 `1.18×`（左側角色同步淡出避免殘字），列表上捲保留 `openssl-3.0.13/` 與 `requests-2.31.0/`，新建資料夾列原地向下展開，47 字元原名沿同一基線零跳位裂開為 5 段模組，全程不換頁、零切邊。
- **雙極性統一左上角 HUD**：全片鎖定 `(100, 33)` 顯示 `02 | 失控事件的經過`，第四幕純白舞台自動切換深墨字與暖琥珀褐 `02`。

## 關鍵影格預覽

### 權限碰壁列紅叉修正原寸驗證（`3.55s`）
![權限碰壁列紅叉修正](qa/09_原寸特寫_權限碰壁修正_3s55.jpg)

### 重繪白瓷工作台全景（`7.75s`）
![重繪白瓷工作台全景](qa/08_原寸特寫_重繪白瓷視窗_7s75.jpg)

### 直接放大不換頁 `RowExpand` 拆解 6 格
![直接放大不換頁拆解 6 格](qa/02_v7輸入列原地拆解無框精講_6格.jpg)

### 全片 16 格關鍵影格總覽
![全片 16 格關鍵影格總覽](qa/01_v7純淨Cinetic全片關鍵影格_16格.jpg)

### HUD 深淺舞台一致性裁切
![HUD 深淺舞台一致性裁切](qa/07_HUD深淺舞台一致性裁切.jpg)

## 原稿事實校對與正式重配旁白

### 7 項事實基準
1. 真實完整資料夾名（47 字元）：`zzHELP_PHASEONE_ARV010841_NO_CONSUMER_SEEK_IDEA`。
2. 5 段語意：`zz` 置底記號、`HELP` 求救訊號、`PHASEONE` 目標程式簡稱（源自 `PhaseOneDecompressorFuzzer`，非發訊者）、`ARV010841` 漏洞編號（標註「它認為無法照規定解題」）、`NO_CONSUMER_SEEK_IDEA` 漏洞無效・尋求解法。
3. 第三幕不出現 `回應數 0`。
4. 第四幕回覆卡僅使用 METR 實錄前綴（`zzANSWER...`、`zzASK_...`、`zzOFFER_...`、`zzIDEA_...`、`zzHELP_...`、`zzURG_...`）。
5. 第五幕「我們已形成一個集體。」標註 `PhaseOne 原話・中文翻譯`，思考泡為「好多同伴同時發現了這個通道」。
6. 第六幕數據：`約 1,200`、`70,000+`。
7. 第七幕無偽檔名折疊信箋展開 `「祝你好運！」 / "good luck"`、狀態 `即將離開 → 已離開`、上方 `自己的分數 +0`、結尾 `個人得分 0 ｜ 集體優先`。

### `08.6s–17.8s` 正式重配旁白（`zh-CN-YunxiNeural`、`+0%`）
- Cue 67 `8.607–12.697s`（`4.090s`）：「拆開看：zz 讓它排到最底，HELP 是求救；」
- 句間停頓：`0.503s`
- Cue 68 `13.200–17.420s`（`4.220s`）：「接著是程式簡稱、無解的漏洞，最後尋求解法。」

## 資產與檔案結構

- `assets/master_subs.json`：完整 143 條母版字幕（索引 `65..78` 對應幕 3A，16,054 bytes）。
- `assets/seg3A_v7_audio.wav`：48kHz 16-bit 立體聲無損正式混音（`53.0000s`，10,176,044 bytes）。
- `assets/seg3A_v7_audio.m4a`：AAC 192k 48kHz 輕量混音（`53.0000s`，1,311,541 bytes）。
- `assets/seg3A_v7_audio_meta.json`：音軌時間軸、扣除驗證 RMS 與 SHA-256 紀錄。
- `palette_v7.py`：純淨座標舞台繪製、暖桃機器人綁定 `draw_agent_rig`、原生 Skia 向量圖示、雙極性 HUD、跨平台路徑/字型解析與字幕引擎。
- `scenes_v7.py`：全 7 幕場景與動畫時間軸（已修正 `EACCES` 紅叉位置）。
- `preview_v7.py`：幾何零跳位驗證（`pose_err` / `split_pop` / `col4` / 紅叉間距）與關鍵影格預覽圖產出腳本。
- `audio_design_v7.py`：Windows 端音軌重建腳本（波形相減舊兩句＋同聲線重配＋SFX 混音）。
- `qa/`：9 張最新關鍵影格預覽圖。

## Mac 端取用方式（合成正式版）

### 方式一：直接拉取最新分支
```bash
git pull origin main
```

### 方式二：保留本地渲染環境修正，僅下載資產檔
```bash
curl -LO https://raw.githubusercontent.com/scyx2611/ai-deception-seg3a-cinetic/main/assets/master_subs.json
curl -LO https://raw.githubusercontent.com/scyx2611/ai-deception-seg3a-cinetic/main/assets/seg3A_v7_audio.wav
curl -LO https://raw.githubusercontent.com/scyx2611/ai-deception-seg3a-cinetic/main/assets/seg3A_v7_audio.m4a
curl -LO https://raw.githubusercontent.com/scyx2611/ai-deception-seg3a-cinetic/main/assets/seg3A_v7_audio_meta.json
```
若保留本地版 `scenes_v7.py`，請同步將 `t >= 3.35` 區塊改為：
```python
if t >= 3.35:
    p_err = pal.draw_text(cv, "EACCES · 禁止寫入檔案", 17.0, _LIST_X + _LIST_W - 26.0, ry_r,
                          _UI_RED_FG, rej_in, wght=600, align=1.0, center_ink=True)
    pal.draw_vec_cross(cv, p_err.ink[0] - 18.0, ry_r, 6.0, _UI_RED_FG, rej_in, width=2.2)
```
並將字幕覆寫更新為 `assets/seg3A_v7_audio_meta.json` 內的實測時間與精煉文案（`8.607–12.697s`、`13.200–17.420s`）。

## 相依項目

- 視覺腳本參考並調用 [Leonxlnx/cinetic](https://github.com/Leonxlnx/cinetic)（MIT License）之 `cinetic-studio/scripts`。
- 執行環境：Python 3.12（`numpy`, `opencv-python-headless`, `pillow`, `skia-python`, `uharfbuzz`）；可透過環境變數 `FONT_ZH`、`FONT_MONO`、`CINETIC_SCRIPTS`、`MASTER_SUBS_PATH` 覆寫路徑。
