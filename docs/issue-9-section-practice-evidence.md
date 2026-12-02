# Issue #9 分享頁段落練習研究證據

**建議 `NEEDS_OWNER_DECISION`，技術研究方向 `NARROW`，issue 維持 `NEEDS_EVIDENCE`。** 可用同來源 PDF 和 70% MP3 測試一鍵定位起點。擁有者要決定是否安排真人比較，以及純 MusicXML 或音檔對不上樂譜時，保留原流程是否足以接受。先觀察重播三次的實際操作，再判斷單純起點能否解決問題。自動循環需要另一個已證明的結束邊界。

## 既有工作與程式證據

- 基線 `2f9e3d01cf2a43ef4adbbd71a5b4eb87d3a3dc84`。[Issue #9](https://github.com/Reese-max/UkePack/issues/9) 仍開啟。2026-09-16 留言用合成 MIDI 重現首 BPM／拍號近似式的 2 秒偏差，明載真人效益仍待查。追蹤分支 `origin/research/issue-9-section-practice-prototype` 指到已合併的 #6 提交 `718d021f01472f39cc625532512938b0f3f1dcfd`，相對 `origin/master` 沒有獨有提交。[#6](https://github.com/Reese-max/UkePack/pull/6) 是舊專案權限交接，[#7](https://github.com/Reese-max/UkePack/pull/7) 是 #3 研究計畫，後續 [#13](https://github.com/Reese-max/UkePack/pull/13) 調整測試 hook 檢查。從 issue 所查 `56bcdb7` 到此基線，分享頁、段落偵測、`ScoreSection` 與練習音訊產生檔案無差異。
- 家庭分享頁從 `app/api/share_pages.py:67` 取得有效碼對應專案，`app/templates/share_preview.html:59` 起顯示各速度 MP3/MIDI 連結並內嵌 PDF，當下沒有段落播放控制。音檔請求和 PDF 都通過 `app/api/share_pages.py:128` 的到期、撤銷與授權檢查，音檔由 `FileResponse` 加檔名傳回（`:108`–`:125`）。現有 owner 練習頁有段落選擇（`app/templates/practice.html:1346`、`:1871`）與獨立跟彈載入／時間滑桿（`:2678`、`:2740`）。PDF 第 3 頁已有分段摘要和小節和弦網格（`app/render/pages/page3.py:26`、`:68`、`:88`）。
- `app/models/score.py:22` 的 `ScoreSection` 保留區間和標籤，`app/core/musicxml.py:54`、`:143`、`:152` 存第一個 BPM／拍號及小節事件。`app/arrangement/section_detector.py:17` 依重複和弦猜測段落，`app/core/teacher_review.py:148`、`:155` 可用手動和弦表修訂 PDF 用的段落。這些標籤可能是啟發式推測，老師重排後須重新對齊 PDF 與音訊。
- `app/api/project_uploads.py:50` 的 MusicXML 匯入只存譜，`app/api/projects/import_.py:67` 的附加 MIDI 上傳沒有檢查與譜同源。`app/core/practice_audio.py:60`、`:420` 需要已上傳 MIDI，會加一小節 count-in 並縮放 MIDI tempo（`:129`、`:258`、`:270`），再以合併軌時間合成 MP3（`:283`、`:292`、`:405`）。`app/models/practice_audio.py:14` 的 manifest 有變速與產物路徑，無小節到時間對照。現有 API 能得到段落範圍與音檔，兩份資料是否指向同一編排需要證據。

## 離線試驗

用 [研究腳本](issue-9-section-practice-probe.py) 從 repo 根目錄執行 `python -X utf8 -B docs/issue-9-section-practice-probe.py <全新暫存目錄>`。需可匯入 `app` 的隔離環境及本機 FFmpeg。Windows、Python 3.13.12、music21 9.9.1、mido 1.3.3、FFmpeg 9.0.2。其餘依賴來自鎖檔，Pillow 用獨立的 11.3.0 覆寫 `uv.lock:1468` 的 12.2.0，遵從專案上限。腳本唯讀 repo fixtures，把合成測試專案產物放入全新目錄，無網路與真實帳號操作。退出 0，音檔與 MusicXML 的可重現證據見[原始輸出](issue-9-section-practice-probe.txt)。

1. 由同一首 MusicXML 經現有解析器得到 `ScoreSection`，經 music21 從同譜產生 source MIDI，再用現有 PDF 及練習音訊產生器渲染。這一步是研究環境的同源控制；現行 MusicXML 上傳沒有自動配產 MIDI。
2. 取每段起始小節在 MusicXML 第一聲部的四分音符偏移，依 source MIDI ticks/beat 換算，確認該 tick 有非節拍器起音，並要求在產物加 count-in 後的 tick 也有起音。合併產物 MIDI 軌、積分各 `set_tempo` 區間取得秒數。多聲部、反覆記號、非連續小節號、無偏移或無起音可驗時，原型降級至原下載連結。實曲皆為一聲部且節拍穩定；有起音的同一 tick 對此同源樣本提供定位交叉檢查，不能當成任意上傳 MIDI 的身份驗證。
3. 每個已對齊起點附近，以正規化互相關比對產品 MIDI 合成 PCM 與 FFmpeg 解碼的實際 MP3 PCM（11,025 Hz、搜尋 ±100 ms，重跑的起點檢查條件為最佳位移 ≤20 ms 且相關係數 >0.85）。首次未正規化的對照為 Twinkle 50 BPM 產生 337 samples 的偏差候選。改用較長窗並正規化每個候選窗能量後，27 個比對皆為 0 samples，相關係數以四位小數輸出均為 1.0000。這是本解碼器與測試素材的取樣結果，瀏覽器播放位置仍須實測。

| Fixture | 70% 實際速度與拍號 | 副歌範圍及起點，含 count-in | 各速度驗到起點 |
| --- | --- | --- | --- |
| `twinkle.musicxml` | 70 BPM，4/4 | 1–4 為 3.429 s，9–12 為 30.857 s | 3/3 × 3 |
| `row_row_row_your_boat.musicxml` | 64 BPM，4/4 | 2–5 為 7.500 s，7–8 為 26.250 s | 4/4 × 3 |
| `happy_birthday.musicxml` | 77 BPM，3/4 | 1–6 為 2.338 s | 2/2 × 3 |

三首全部三個速度合計 27/27 起點。固定首 BPM 公式在這批簡譜的最大絕對差約 21 µs，幾個差值符合 MIDI tempo 整數化量級。合成控制用實際 `_build_practice_midi` 跑 4/4、第二小節變速 120 → 60 BPM，第三小節在 8.0 s，首 BPM 算 6.0 s。變速經秒數積分可辨識；反覆、弱起、變拍、多軌／分軌與審稿重排仍需各別驗證。腳本另以空映射確認三首皆不提供定位按鈕。

## 原型與尚缺的瀏覽器證據

腳本輸出每首歌的 `*-baseline.html`、`*-candidate.html`、`*-fallback.html`。三頁使用完全相同的 PDF 和原始各速度 MP3/MIDI 路徑，以及相同任務。Baseline 保有原流程的 PDF 及另開音訊連結。Candidate 使用原生 `<button>` 和 `<audio controls>`，顯示小節及速度，由同一個按鈕設定 `currentTime` 並呼叫 `play()`，重播由使用者再按。Fallback 顯示定位不可用並保留原始連結及 PDF。窄螢幕用 viewport、可縮放寬度和至少 44 px 高按鈕，鍵盤計畫驗 `Tab`／`Enter`／空白鍵、可見焦點與狀態公告。原型由靜態檔生成，未改專案資料或新增共用寫入介面。

本機靜態伺服器限 localhost，文件可取得 HTTP 200，Twinkle 70% MP3 的 0–99 位元組範圍請求回 206。內建瀏覽器回 `browser access host is unavailable`，Playwright CLI 啟動回 `spawn EPERM`，獨立無頭 Chromium 因本機程序權限無法啟動。證據涵蓋輸出 HTML、HTTP 靜態讀取與音檔解碼。瀏覽器聽感、seek／play、觸控、Tab 焦點與報讀未驗證，完整手機／真人操作仍待測。

## 外部訊號（2026-12-02，台灣時間）

- Soundslice 目前仍展示點譜跳到錄影位置、拖曳譜面選取循環，證明這類操作存在。 [官方練習頁](https://www.soundslice.com/music-practice/)
- Flat 的原始公告連結仍可讀，現顯示 2026-09-30 更新並列七項工具，包含譜旁的節拍器與調音器。2026-07-17 的專文說明四項練習工具。2026-05-21 為 issue 與 radar 記載的原公告日期。 [原文](https://blog.flat.io/the-tools-music-teachers-keep-open-in-other-tabs-are-now-built-into-flat-for-education/) · [四項練習工具](https://blog.flat.io/the-practice-tools-built-into-flat-for-education-metronome-tuner-tone-generator-sound-analysis/)
- OpenSheetMusicDisplay 網站 2026-06-17 發文介紹 2.0 及 lazy rendering，GitHub tag 的發佈日為 UTC 2026-06-15，官網另列 2026-10-02 的 2.2.0。這是瀏覽器 MusicXML 渲染的可行性資料。 [官方網站](https://opensheetmusicdisplay.org/) · [2.0 發佈紀錄](https://github.com/opensheetmusicdisplay/opensheetmusicdisplay/releases/tag/2.0.0)
- `autodev-ng` 歷史 radar 以唯讀 GitHub Contents API 查到正文與 blob `7631915054e5c81eb4df9afa0e3e5e2777dbdd1d`。兩串討論分別提到跨裝置／工具，以及作者自述的一體化原型，供研究任務設計參考。競品功能和這些自選樣本都無法估算 UkePack 的改善幅度或普及率。 [歷史 radar](https://github.com/Reese-max/autodev-ng/blob/main/docs/competitive-intelligence/2026-09-14T095918Z-external-radar.md) · [跨工具討論](https://www.reddit.com/r/musicians/comments/1q2otvm/do_you_use_multiple_appstools_when_practicing_or/) · [原型討論](https://www.reddit.com/r/musicians/comments/1tuct6m/a_lot_of_people_are_tired_of_jiggling_around/)

## 擁有者可採用的決策門檻

請研究員與 beta 老師安排目標學員／家庭做配對觀察，報告實際樣本數與裝置，兒童場次先由擁有者取得適當參與同意並採去識別標記。每首歌用同一張 PDF、同一 70% MP3、相同「找到最後一次副歌、練三次、回到同一段譜面」任務，輪替 baseline／candidate 順序，未完成也計入。每列保存 `參與代號、歌曲、模式、順序、裝置／瀏覽器、完成、切換頁面次數、seek 修正次數、重播次數、回到正確段、耗時、困惑／輔具障礙`。另加一個未知定位頁確認能在手機及鍵盤直接找到原始 PDF／音檔。實機驗 iOS Safari、Android Chrome、桌面鍵盤與螢幕閱讀器，含慢網路、尚未載入 metadata、播放失敗、seek 精度、離開後再回譜面及焦點。擁有者接受的證據包括去識別觀察表、版本與裝置、失敗案例、配對結果和退出理由。

- **NARROW**：真人比較顯示帶小節標籤的時間戳或起點按鈕即可減少找譜、拖曳與返回間的切換，且完成與可及性達標。最小上線候選是既有 share page 同一 70% MP3 的可證明起點、未知時原連結。可用量測草案為多數配對場次切換或 seek 修正下降、完成數不下降，無會阻止完成的可及性缺陷。擁有者需在試驗前設定判準與最低樣本數。
- **BUILD**：在起點方案仍有反覆手動定位的情況下，真人證據顯示需要段內循環，且起訖與瀏覽器播放都經驗證。先驗授權碼到期、失效與原音檔相容，針對新進、斷線重試及 Range seek 都維持既有授權邊界。若要停止或循環，另量測每次回到正確起點及段尾偏差。免帳號與原 PDF/MIDI/MP3 匯出維持可用。
- **REJECT**：原流程已足夠、譜與音檔難以可靠配對，或切換／錯誤／可及性成本抵銷改善。沒有真人資料時仍為 `NEEDS_EVIDENCE`（本輪可核對真人樣本為 0），`README.md:224` 的 30 分鐘北極星尚無新量測。
