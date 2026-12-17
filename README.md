# 漂亮寶藏故事屋｜故事目錄頁

給 3 到 6 歲孩子的睡前小故事，一集三分鐘左右。

這是《漂亮寶藏故事屋》的故事目錄頁，收錄 S1 卡地亞、S2 愛馬仕、S3 路易威登、S4 香奈兒、S5 蒂芙尼等季別的所有集數，提供 YouTube、Spotify、Apple Podcasts 三個平台的連結。

## 功能

- **今晚連播**：依星期自動推薦一組睡前故事（約 10 分鐘），也可手動換一組
- **季別分頁**：按季別瀏覽所有集數，每集可直接開啟 YouTube 觀看或用 Podcast 收聽
- **深淺色模式**：自動偵測系統設定，也可手動切換，睡前不刺眼
- **加到主畫面**：提供 iPhone 和 Android 的加入主畫面步驟說明

## 啟用 GitHub Pages

1. 前往本 Repository 的 **Settings** 頁面
2. 點選左側選單的 **Pages**
3. 在 **Source** 區塊選擇 **Deploy from a branch**
4. 在 **Branch** 選擇 `main`，資料夾選擇 `/ (root)`
5. 點選 **Save**
6. 等待幾分鐘後，網站就會發布在 `https://<username>.github.io/treasure-stories-tw/`

## 更新故事資料

當有新集數上架時，只需更新 `data/catalog_all_seasons.json` 檔案：

1. 編輯 `data/catalog_all_seasons.json`
2. 在對應季別的 `episodes` 陣列中新增集數資料
3. 更新該季的 `episode_count` 和 `total_minutes_approx`
4. 如有新的快速組，更新 `bedtime_quick_start_sets` 陣列
5. commit 並 push 到 `main` 分支
6. GitHub Pages 會自動更新

### 資料格式範例

每集資料結構：

```json
{
  "code": "S5EP02",
  "season": 5,
  "episode": 2,
  "title": "集名",
  "youtube_video_id": "xxxxxxxxxxx",
  "youtube_url": "https://youtu.be/xxxxxxxxxxx",
  "youtube_in_playlist_url": "https://www.youtube.com/watch?v=xxxxxxxxxxx&list=PLRAD3Y6eyv2A",
  "apple_episode_url": "https://podcasts.apple.com/tw/podcast/id6845377325?i=xxxxx",
  "spotify_episode_url": null,
  "podcast_status": "已上架（Apple＋RSS 確認）",
  "duration_min": 3.5
}
```

快速組資料結構：

```json
{
  "label": "蒂芙尼 S5 EP01-EP03",
  "minutes": 10.5,
  "start_url": "https://www.youtube.com/watch?v=xxxxxxxxxxx&list=PLRAD3Y6eyv2A",
  "episodes": ["S5EP01", "S5EP02", "S5EP03"],
  "titles": ["集名一", "集名二", "集名三"]
}
```

## 本機開發

如需在本機測試，建議使用簡易 HTTP 伺服器：

```bash
# Python 3
python3 -m http.server 8000

# 然後開啟 http://localhost:8000
```

### 嵌入 catalog（選用）

如需讓網頁在直接開啟 HTML 檔案時也能運作（無 HTTP 伺服器），可執行：

```bash
python3 tools/embed_catalog.py
```

這會將 `data/catalog_all_seasons.json` 的內容嵌入 `index.html` 中作為備用資料。

## 檔案結構

```
treasure-stories-tw/
├── index.html              # 主頁面
├── data/
│   └── catalog_all_seasons.json  # 故事資料
├── tools/
│   └── embed_catalog.py    # 嵌入腳本
├── .nojekyll               # GitHub Pages 設定
└── README.md               # 本文件
```

## 連結

- [YouTube 頻道](https://www.youtube.com/@TreasureStoriesTW)
- [Threads](https://www.threads.com/@treasurestoriestw)
- [Spotify](https://open.spotify.com/show/0pCgIGGl8msMGOQjeJcT8G)
- [Apple Podcasts](https://podcasts.apple.com/tw/podcast/id6845377325)

---

獨立創作的兒童故事，非品牌官方或業配
