# Issue #3 工作坊分級練習包研究證據

**建議 `NEEDS_OWNER_DECISION`。** 保持研究驗收 `BLOCKED（needs-human）`。先用紙本 pack set 測試「一首歌、三個難度、分級列印、每級共用一條限期連結」。若工作坊需要讓個別家庭失去存取權，現有共用連結無法滿足這項要求。擁有者應先決定個別撤銷是否值得納入下一輪比較，再依真人觀察結果決定 BUILD、SIMPLIFY 或 DO NOT BUILD。

## 既有工作與程式證據

- 基線 `2f9e3d01cf2a43ef4adbbd71a5b4eb87d3a3dc84`。[#3](https://github.com/Reese-max/UkePack/issues/3) 的 2026-10-21 留言確認 [PR #7](https://github.com/Reese-max/UkePack/pull/7) 已以 `9e147ff4e7b27bd2d8a04b5f40c6ae55ce8d393a` 合併，issue 保持開啟。[既有研究計畫](issue-3-workshop-pack-set.md) 第 7–8、42–79 行明載下一步是招募與施測。合併內容及其 [驗收紀錄](../.issue-loop-evidence.json) 第 11 行均未提供真人研究結果。
- `PRD.md:222` 將老師工作區列為後期能力。`docs/teacher_guide.md:38` 起從單一專案入手。`app/models/project.py:30` 起是一筆專案資料，`app/api/projects/crud.py:103` 起每次寫入一個難度。`app/core/project_pack.py:34` 起依當前專案及老師審稿狀態即時產生 PDF。因此若同時發三個難度，用三個既有專案可以隔離各版本。連結未釘選輸出版本，後續修改可能改變舊連結看到的內容。
- `app/core/teacher_review.py:46` 把審稿資料存於專案，`app/core/teacher_review.py:121`、`:133` 的命名模板也屬該專案。跨歌曲重用只在原型上測。依 `app/api/projects/_shared.py:41`、`app/core/auth.py:130` 驗證個別專案操作權。`app/core/share_link.py:54`、`:73` 每個專案維持一個當前分享碼，重發會使舊碼失效。`app/api/share_pages.py:92`、`:107`、`:128` 以有效碼限制新 PDF／音檔請求，`app/core/share_link.py:104` 阻擋私人研究素材建立分享。

## 離線走查結果

從 repo 根目錄以可匯入 `app` 的已安裝環境執行 `python -X utf8 -B docs/issue-3-workshop-pack-set-probe.py <全新暫存目錄>`。腳本以 `samples/public_domain/twinkle.musicxml` 經現有 API 建立獨立測試 SQLite、匯入、確認授權並設定 L1／L2／L3。FastAPI `TestClient` 在程序內測試，測試資料使用合成標籤。其餘套件使用既有鎖檔。因 `uv.lock:1468` 鎖定 Pillow 12.2.0，重現時先在本機隔離環境優先載入 Pillow 11.3.0 以符合 `AGENTS.md` §1。參見[腳本](issue-3-workshop-pack-set-probe.py)與[原始輸出](issue-3-workshop-pack-set-probe.txt)。

| 項目 | 離線觀察 |
| --- | --- |
| 分級輸出與分享 | 3 個獨立分享碼各回傳對應專案頁與具難度檔名的 PDF（200）。空白訪客的專案讀取與撤銷為 401，帶其他專案 cookie 讀取為 403。 |
| 到期與撤銷 | 抽測 L1，模擬時間移到 1 天 TTL 之後，頁面與 PDF 回 410。重發 L1 使整組舊碼失效，工作坊結束後撤銷 3 級，新的頁面與 PDF 請求均回 410。私人研究分享建立回 403。 |
| 10、20、30 人紙上分配 | L1/L2/L3 分別是 4/3/3、7/7/6、10/10/10 份。S01 臨時改為 L2 後是 3/4/3、6/8/6、9/11/10。每場仍需處理 N 次家庭交付，只有 3 個不同分享碼。這是固定情境計數，備課秒數、錯發率與偏好皆待觀察。 |

紙本原型請準備三張難度卡、每個實驗代號一張指派卡、一張合併列印清單與一張模板卡。老師從同一來源開三個難度、批次派卡、核對每級印份與家長碼，接著抽取「S01 換級」「舊碼已到期」「活動後全撤銷」事件卡，先記錯誤再修正。第二首歌只重用難度、審稿預設、列印配置與 TTL 預設，重新授權並產生新的分配與碼。此輪走查了分配、換級、到期與撤銷的技術或紙本模型。合併 PDF 的實際頁序、實體打印、模板重用步驟與真人操作留待試驗。

主持人可直接使用[紙本施測材料](issue-3-workshop-pack-set-study.md)。研究腳本會留下同一首歌的三份分級 PDF，供三種流程共用。

## 最小資料與取捨

老師端只記 `pack_set` 的來源專案、三個 `level → variant_project_id`、列印份數、TTL 預設。活動中必要時才在老師端短期保留虛構的 `slot → level`，家長端只持有對應 pack 的既有唯讀碼。各變體操作仍分別查驗既有 owner capability，ID、模板與家長碼都不授予跨專案編輯權。模板不帶名單、代號、歷史連結或 capability。班級單純按級發放時只需份數。若研究員把代號與真人回連，它仍有識別風險，因此觀察表禁止姓名、聯絡方式與對照表。

| 做法 | 可測價值 | 預期工作與支援成本 |
| --- | --- | --- |
| 無帳號 pack set | 來源與審稿設定可重用、合併列印、同級共享，老師用原通路分發。 | 授權要涵蓋所有變體，需處理失效、臨時換級、分級重發、老師遺失管理憑證及發放時的內容版本。個別家庭已持有的群組碼會有效到該組整批失效。 |
| 老師工作區與名冊 | 可測跨堂記錄、個別分發與撤銷是否頻繁且重要。 | 需另外驗證身份、老師與班級權限、監護人告知、存取／更正／刪除請求、留存週期與客服恢復。個別唯讀碼仍是另一個更小的研究選項，名冊需求須獨立證明。 |

分享是持碼即可讀，轉傳可能擴大存取。撤銷限制往後的伺服器請求，已下載、列印或轉傳的副本須用發放說明處理。發現錯發時能整級輪替，需重送給同級家庭。試驗使用公版、自創或清楚涵蓋改編、列印與分發的素材，保留每份 PDF 的來源聲明（`app/render/_layout.py:34`、`:111`）。台灣智慧財產局的個案說明區分編譜可能涉及重製或改作，及上傳販售／提供下載可能涉及公開傳輸；實際教學和付費活動須由擁有者確認授權用途。Suno Free 標記依專案保留，官方免費方案說明限個人非商業用途，正式試驗選用公版素材。查閱 2026-12-02。[智慧財產局電子郵件 1120412](https://www.tipo.gov.tw/tw/copyright/692-16901.html) · [Suno 免費方案說明](https://help.suno.com/en/articles/9601601)

## 競品查核（2026-12-02，台灣時間）

| 來源 | 本次可核對的能力及變動 |
| --- | --- |
| Klangio | 主站仍提供轉錄、編輯及 PDF/MIDI/MusicXML 匯出。現行教育專頁也主打課堂素材、列印、鋼琴編曲難度調整及合奏分譜，與舊摘要相比，教學重疊更明確。 [主站](https://klang.io/) · [教育專頁](https://klang.io/education/) |
| Chordify | 官方說明有移調、capo、變速、循環、PDF 和弦表及 setlists，主站仍列調音器。capo 提供易按指形，官方描述的 simplified audio 是 MIDI 示範音軌。期初「simplification」應寫清是哪一種。 [官方功能說明](https://support.chordify.net/hc/en-us/articles/360002164538-How-to-use-Premium-features) · [主站](https://chordify.net/) |
| Yousician | 本次內建瀏覽擷取主站回 403，官方支援文件確認烏克麗麗分級任務、曲目庫、即時回饋與依演奏調速，也有私教、小組和遠距教學指引。 [學習路徑](https://support.yousician.com/hc/en-us/articles/206939769-How-the-ukulele-learning-path-works) · [自動調速](https://support.yousician.com/hc/en-us/articles/115005252049-The-best-way-to-practice-ukulele) · [教學運用](https://support.yousician.com/hc/en-us/articles/208109709-How-to-include-Yousician-in-your-teaching) |
| MuseScore | 曲譜社群入口與 PDF／列印仍可核對，Studio 手冊也記載以帳號發佈公開、隱藏或私人樂譜。隱藏連結的存在本身不足以判定有與 UkePack 同樣的時效、撤銷和備課流程。 [曲譜入口](https://musescore.com/sheetmusic) · [發佈手冊](https://handbook.musescore.org/file-management/publish-to-musescore.com) · [列印功能](https://handbook.musescore.org/navigation/the-user-interface) |

獨立審查的直接匿名請求在 Chordify、Yousician 支援中心與 MuseScore 曲譜入口遇到 403，本次以可讀的官方頁面索引及 MuseScore 手冊交叉核對。競品可以協助設計比較題目。差異化假設縮成「授權來源 → 教師審稿 → 三級合印 → 限期發給家庭」能否在一次備課完成。

## 擁有者決策與驗收

目前有 0 位可核對的真人參與者、0 筆基準耗時／錯誤、0 筆付費或再次使用意願。產品擁有者或研究員應邀請至少 5 位真正負責備課的烏克麗麗老師／工作坊主辦人，依 [PR #7 計畫](issue-3-workshop-pack-set.md#3-研究設計issue-驗收對應) 在同一首歌及同一派級情境輪替測現行流程、紙本 pack set、名冊概念。先記 10 人任務，另測 20／30 人。計時從開始備課至列印與連結核對，包含換級和修正，保留修正前的錯發、錯級、漏印、漏發及未完成項。記錄順序效應、下堂課選哪個方案、付費或拒付原因、預計再用日期，若後續真的採用再補日期及第二次操作收據。使用 T 代號，保留去識別資料，不外推市場規模。

交付每位參與者一列每流程的原始觀察（`T 代號/教學角色、流程、順位、人數、耗時、錯誤、完成、是否需要兒童個資、下堂課偏好、付費意願與理由、預計/實際再用`）。以同一組 10 人任務的現行和 pack set 耗時中位數計算改善率，並揭露順位效應。只有中位數改善至少 40%、至少 4/5（更多樣本時至少 80%）偏好下一堂課使用、基本流程零必填兒童個資三項同時成立，才判 BUILD。另查每 20 份分發錯誤低於 1 次的成功指標。完整樣本未達門檻，只有具體行為證據支持更窄流程時判 SIMPLIFY，否則判 DO NOT BUILD。仍缺真人時保持 BLOCKED。

若達 BUILD，驗收草案以一首歌、三個經確認的獨立變體、合併列印保留原 PDF 與授權聲明、模板只複用設定、家庭唯讀限期碼為最小範圍。驗證跨老師操作拒絕、錯級修正、到期與撤銷覆蓋頁面及原 PDF/音檔請求、單專案匯出相容、零必填兒童個資。個別撤銷及版本固定的必要性須帶著試驗紀錄回到擁有者決策。
