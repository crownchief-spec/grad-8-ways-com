# 畢業照網站 SEO、社群分享與技術驗收

## 現況與這次調整

- 盤點 1,285 個既有追蹤檔案，包含 57 個可路由 HTML、3 個共用片段及 1 個作品模板。公開內容混用手寫 HTML、文章與作品產生器、客戶專案產生器，以及舊址相容頁。
- 原先已有可逐頁維護的 `seo-map.json`。原批次工具會重寫整個 head，可能覆蓋頁面樣式或腳本，並用未使用過的全站照片補缺圖。舊作品模板與文章產生器重建後也可能失去 Twitter 與 Schema 資訊。
- 修改前有 1 個頁面未設分享圖，4 個頁面共用 `graduation-hero-06.jpg`。重複處位在畢業照方案、拍攝須知、攝影經歷及舊版服務流程等頁面的 head，沒有全站共用同一張圖的 head partial。
- 修改前 title、description 各自無重複。照片交付舊入口與正式說明刻意共用 canonical。另有部分舊版入口仍使用 `.html` canonical，且舊版服務流程被允許索引。
- favicon、SVG favicon、manifest、Apple 圖示連結、robots、sitemap、404、llms.txt 均已存在。原 manifest 為同一張 PNG 標示兩種尺寸，現改用實際尺寸的圖示檔。
- 優先處理現行服務頁、後製流程、文章及作品卡。57 個頁面均輸出專屬分享圖。保留原始照片及站內素材路徑，以免外部舊連結失效。
- [逐頁總表](seo-maintenance.md) 含每頁網址、title、description、canonical、主圖、OG、Schema 與索引狀態。[機器驗收結果](assets/data/seo-audit.json) 由 `npm run seo:check` 產生。
- [檔案清單](seo-changes.txt) 按實際異動列出，含 HTML、產生器、設定、圖檔及文件。

## Canonical、舊網址與客戶專案

公開內容統一採 HTTPS 正式網域。首頁與資料夾索引用尾斜線，單一 HTML 頁採無副檔名的網址。查詢參數與頁面錨點不進 canonical。已知 8 個舊版相容入口在 `_redirects` 對應正式頁，Cloudflare 上以永久轉址處理。原本網址被截斷的 Montessori 兩種形式保留既有臨時轉址。

舊址備援 HTML、照片交付舊入口與客戶頁為 noindex，允許搜尋爬蟲讀取 noindex。相容頁的 canonical 指向現行頁，因此 **noindex 舊址有預期的 canonical 重複**。正式索引頁不重複。客戶專屬頁的分享圖與 metadata 使用通用交付說明，不加入未公開的相簿照片或姓名。

## 後續待補與風險

- **主照**：未設獨立首屏照片的公開文字頁暫用同主題照片，聯絡頁、常見問題、方案比較與畢業照資訊總覽使用各自的品牌標題卡。需要新增頁內主照時可指定 `heroImage`，詳列於配置與逐頁 JSON 的 `todo` 欄位。
- **LocalBusiness**：已提供 Organization 與 WebSite。需先核實對外營業地址與可公開的營業資訊，才新增 LocalBusiness。先不把拍攝服務區或露營區地址當作攝影團隊的營業地址。
- **社群快取**：LINE、Facebook 與 X 可能保留舊縮圖一段時間。新圖使用獨立 JPEG 路徑並在最終 HTML 提供正確 MIME 與尺寸，正式 HTTP 驗證只代表入口可抓取，不能保證第三方即時更新快取。大幅換圖時可換新的實體檔名，並改 `ogImage`。若 Facebook 分享仍顯示舊圖，可由業主帳號使用 Sharing Debugger 重新擷取正式網址。
- **私有內容**：noindex 與通用分享圖用於避免搜尋與社群揭露。若園方要求存取權限，需另外以伺服器或 Cloudflare Access 驗證。此批次保留原有客戶存取方式。
- **效能風險**：首屏輪播的次要照片、原作品相簿的大圖、第三方 YouTube iframe、影片素材體積、共用頁尾額外載入 JSON，以及在網路較慢時的首頁字體及 CSS。這次壓縮公開首圖、補本徵尺寸和優先載入屬性，保留圖片與影片原件。後續以 Search Console 的公開頁實際使用者資料或可取得的 Lighthouse 測量 LCP、INP、CLS，不以靜態檢查代替分數。
- **追蹤**：每頁 head 預留插入點。正式 GA4／GTM／Meta Pixel ID 與同意管理方式待業主提供或核對，本次未啟用額外追蹤。
- **外部驗證**：搜尋結果收錄、平台圖卡快取及 FAQ rich result eligibility 由各平台決定。網站輸出 Schema，但不保證搜尋端展示。

## 新增或維護頁面

1. HTML 內容或文章 Markdown 先寫明確主標、正文摘要、主圖 alt 及服務／聯絡入口。
2. 在 `scripts/seo.config.json` 的 `pages` 新增頁面。欄位包含 `title`、`description`、`canonical`、`heroImage`、`ogImage`、`ogSource`、`ogAlt`、`schemaType`、`noindex`。Canonical 填不含網域或參數的站內路徑。品牌、網域、圖示與主色在同一檔頂層維護。
3. `ogSource` 可用指定照片，留空時採 `heroImage`。若兩者皆空，程式會以該頁標題產生品牌卡。要手工指定專用成品，將 JPEG 或 PNG 路徑放在 `ogImage` 並設定 `generateOg: false`。可用 `ogFocus` 微調橫式原照裁切位置，或以 `ogLabel` 指定短卡面標題。
4. 安裝 `requirements.txt` 的 Pillow，準備可顯示繁體中文的字型。在 macOS 可用內建黑體，其他執行環境可用 Noto Sans CJK 或設定 `GRAD_SEO_FONT`。執行 `npm run seo:build`，將產生的 HTML、圖檔、sitemap 與頁面總表一併檢入。
5. 建置文章、作品、專案的 npm 命令會在產生 HTML 後重新套用 SEO，預設重用已產出的圖。新增頁或更換圖時先註冊頁面設定，再執行完整 SEO 建置。舊指令 `node scripts/seo-batch-fix.js` 與 `node scripts/verify-static-site.js` 仍分別對應新版建置與驗收。
6. 跑 `npm run seo:check`。部署後抽看實際頁面，確認所有 OG 圖可以公開讀取。新頁無須改用 React 或客戶端 head 注入。

## 100 項驗收

「完成」代表可在專案或正式靜態輸出核實。「待補」列明外部資料或後續實測。「保留」代表符合既有策略或原始素材刻意保留。

| 項次 | 檢查項目 | 狀態與結果 |
| --- | --- | --- |
| 1 | favicon.ico | 完成。保留根目錄 ICO 並統一引用。 |
| 2 | SVG favicon | 完成。保留 SVG 圖示，與 ICO 同時支援。 |
| 3 | Favicon 標籤 | 完成。每頁輸出兩種 icon 標籤。 |
| 4 | Apple touch icon | 完成。產生並引用實際為 180×180 的 PNG。 |
| 5 | Manifest | 完成。沿用 manifest 與實際 192、512 PNG。 |
| 6 | Manifest 引用 | 完成。57 個頁面直接輸出連結。 |
| 7 | Theme color | 完成。使用品牌主色。 |
| 8 | Logo alt | 完成。共用頁首採品牌名稱。 |
| 9 | 品牌一致性 | 完成。Title、站名、組織 Schema、manifest 及 logo alt 一致。 |
| 10 | 品牌集中管理 | 完成。設於 SEO 配置頂層。 |
| 11 | 每頁 title | 完成。57 個頁面各自設定。 |
| 12 | 每頁 description | 完成。57 個頁面各自設定。 |
| 13 | 每頁 canonical | 完成。各頁標示正式網址或明確舊址對應。 |
| 14 | 每頁 og:url | 完成。與 canonical 對齊。 |
| 15 | 每頁 og:type | 完成。文章與案例使用 article，其餘 website。 |
| 16 | HTML lang | 完成。使用 zh-Hant。 |
| 17 | 每頁 H1 | 完成。每份路由 HTML 具有一個 H1。 |
| 18 | H2、H3 層級 | 完成。修正文章重複 H1、案例與森林服務頁的跳層。 |
| 19 | 重複 title | 完成。靜態驗證無重複。 |
| 20 | 重複 description | 完成。靜態驗證無重複。 |
| 21 | 每頁 og:title | 完成。直接輸出與頁面內容一致的標題。 |
| 22 | 每頁 og:description | 完成。直接輸出逐頁摘要。 |
| 23 | 每頁 og:image | 完成。每頁有專屬圖。 |
| 24 | og:url 對應 | 完成。和 canonical 一致，舊址使用正式目的頁。 |
| 25 | twitter:card | 完成。全站 summary_large_image。 |
| 26 | twitter:title | 完成。逐頁同步。 |
| 27 | twitter:description | 完成。逐頁同步。 |
| 28 | twitter:image | 完成。與同頁 OG 圖同步。 |
| 29 | 寫死共用 OG | 完成。正式 head 已改逐頁，產生器接回統一流程。 |
| 30 | 分享圖唯一 | 完成。驗證 URL 與圖片內容雜湊皆唯一。 |
| 31 | 優先使用主照 | 完成。以頁內主視覺為先，數個同首圖頁各用該頁其他主要照片。 |
| 32 | 專用 OG 可設定 | 完成。可指定來源、焦點或現成成品。 |
| 33 | 主要圖片選擇 | 完成。作品用封面、文章用內文主照、影片用海報。 |
| 34 | 絕對 OG 網址 | 完成。使用正式 HTTPS 網域。 |
| 35 | 可公開讀取 | 完成。OG 圖存放於部署站內公開資產目錄。 |
| 36 | OG 圖 404 | 完成。檢查位於實際部署目錄且以圖片格式輸出。 |
| 37 | 避免載入小圖 | 完成。使用完整主照或品牌卡，原照太窄時保留比例。 |
| 38 | 多主圖優先規則 | 完成。採首要主照，其次採同頁能代表主題的獨立畫面。 |
| 39 | 首頁專用 OG | 完成。以網站首屏主照製作專屬圖片。 |
| 40 | ogImage 欄位 | 完成。配置有 ogImage、ogSource 與 heroImage。 |
| 41 | 共用靜態 SEO | 完成。統一在產生階段寫入最終 head。 |
| 42 | 完整 SEO 欄位 | 完成。Title、摘要、canonical、OG、Twitter、robots、Schema。 |
| 43 | 逐頁 SEO 資料來源 | 完成。JSON 配置及產生的可讀總表。 |
| 44 | 逐頁 title 可調 | 完成。 |
| 45 | 逐頁 description 可調 | 完成。 |
| 46 | 逐頁主照、分享圖 | 完成。 |
| 47 | 逐頁 canonical 可調 | 完成。 |
| 48 | 逐頁 noindex 可調 | 完成。 |
| 49 | 逐頁 schemaType 可調 | 完成。 |
| 50 | 靜態維護清單 | 完成。提供流程、設定及輸出總表。 |
| 51 | 正式頁 canonical | 完成。 |
| 52 | 正式網域 | 完成。統一 grad.8-ways.com。 |
| 53 | www 統一 | 完成。Canonical 與站內連結採原正式網域。 |
| 54 | HTTPS | 完成。所有正式 metadata、OG 與 sitemap 均為 HTTPS。 |
| 55 | 尾斜線 | 完成。目錄有尾斜線，單頁無尾斜線。 |
| 56 | 類似頁策略 | 完成。以 noindex、canonical 和舊址對應區分。 |
| 57 | 站內連結格式 | 完成。將已知頁面連結正規化並保留參數與錨點。 |
| 58 | 舊網址轉址 | 完成。8 個已合併服務入口使用 301，保留既有特殊轉址。 |
| 59 | Sitemap 對應 canonical | 完成。由同一份配置產生並雙向驗證。 |
| 60 | 查詢參數 | 完成。Canonical 與 sitemap 未納入查詢參數。 |
| 61 | robots.txt | 完成。允許讀取正式網站及 noindex 標記。 |
| 62 | Robots sitemap URL | 完成。保留正式網址。 |
| 63 | sitemap.xml | 完成。由網站配置產生。 |
| 64 | Sitemap 排除測試與錯誤頁 | 完成。僅收錄正式索引頁。 |
| 65 | Sitemap 排除重複頁 | 完成。舊入口與客戶專案不收錄。 |
| 66 | noindex 支援 | 完成。配置與靜態標籤一致。 |
| 67 | 404 頁 | 完成。保留原客製 404，設 noindex。 |
| 68 | 薄內容頁 | 完成。舊版服務流程入口改 noindex，案例導覽與公開頁分別保留。 |
| 69 | 測試、交付資料隔離 | 完成。客戶與舊入口排除索引，分享圖使用通用卡。 |
| 70 | 站內資源與死連結 | 完成。驗證靜態 HTML 中的站內連結、圖片、腳本及影片來源。 |
| 71 | Organization | 完成。首頁輸出公司名稱與聯絡點。 |
| 72 | LocalBusiness | 待補。須核實可公開營業地址及商家資訊。 |
| 73 | WebSite | 完成。首頁輸出與 Organization 的連結。 |
| 74 | WebPage | 完成。一般頁使用 WebPage 或其 CollectionPage 子類。 |
| 75 | Service | 完成。正式服務、方案、成品及流程頁輸出。 |
| 76 | BreadcrumbList | 完成。主要頁、文章、作品提供對應層級。 |
| 77 | FAQPage | 完成。從公開 FAQ 及服務頁可展開內容抽取問題與答案。 |
| 78 | Article／BlogPosting | 完成。案例與部落格文章分別輸出。 |
| 79 | ImageObject | 完成。有主照的文章及攝影作品輸出主圖。 |
| 80 | Schema 與頁面一致 | 完成。使用實際顯示的標題、解答、照片及日期。 |
| 81 | 主圖 alt | 完成。公開代表性照片沿用或補主題說明。 |
| 82 | Hero alt | 完成。主圖及圖卡標明拍攝內容或用途。 |
| 83 | 原始圖片命名盤點 | 完成。有原始數字檔名的案例保留來源，另產生具語意的發布版本。 |
| 84 | 重要圖片英文命名 | 完成。依各頁主題命名 OG 與優化首圖。 |
| 85 | 圖片尺寸 | 完成。分享圖 1200×630，重要大圖產生縮小版本。 |
| 86 | 首圖載入 | 完成。主要首圖優先載入，保留次要圖片 lazy loading。 |
| 87 | Width、height | 完成。已量測的主要圖輸出本徵尺寸。 |
| 88 | 壞圖修正 | 完成。校驗本機站內引用與發布 OG 檔。 |
| 89 | WebP／AVIF | 完成。公開大型首圖採 WebP，社群分享使用相容 JPEG。 |
| 90 | 媒體來源維護 | 完成。配置、來源與成品分開記錄。 |
| 91 | llms.txt | 完成。保留於根目錄並補充導航。 |
| 92 | LLM 可讀性 | 完成。品牌、服務地區、聯絡及重要頁以純文字／Markdown 呈現。 |
| 93 | 前段文字摘要 | 完成。首頁及重要服務頁保留靜態可讀的前段摘要。 |
| 94 | 重要內容為 HTML | 完成。服務、FAQ、流程、聯絡及方案圖替代說明可由 HTML 讀取。 |
| 95 | 品牌與服務資訊 | 完成。首頁、服務與聯絡頁保有實際服務內容。 |
| 96 | 內部結構 | 完成。既有分類、流程、文章與案例連結使用正式路徑。 |
| 97 | 各裝置 head 一致 | 完成。直接輸出相同靜態 HTML。 |
| 98 | Core Web Vitals 風險 | 完成風險盤點與首圖優化。實際現場指標待數據。 |
| 99 | 分析追蹤插入點 | 完成。各頁預留正式 ID 插入位置，待提供設定。 |
| 100 | 維護總表 | 完成。逐頁 Markdown 及 JSON，另提供驗收工具。 |
