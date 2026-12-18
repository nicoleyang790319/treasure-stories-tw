#!/usr/bin/env python3
"""
sync_seo.py - 為《漂亮寶藏故事屋》生成所有 SEO 靜態頁面

生成內容：
- 5 個季頁 (/seasons/s1/ .. /seasons/s5/)
- 33 個單集頁 (/stories/s1ep01/ .. /stories/s5ep01/)
- 3 個情境指南頁 (/guides/)
- sitemap.xml
- llms.txt 和 llms-full.txt
- 更新 index.html 中的內嵌目錄與導航連結

執行方式：
    python3 tools/sync_seo.py
"""

import json
import re
import os
from pathlib import Path
from datetime import datetime, timezone
from html import escape


SITE_URL = "https://treasure-stories-tw.pages.dev"
GOOGLE_VERIFICATION = "4hScjPt4KIOhf84XGor0XzyCMqjho1Mg-jMj9Dv7e3A"

SEASON_PALETTES = {
    1: {"bg": "#FFF9F5", "border": "#E8B4B8", "primary": "#8E3B46", "dark_bg": "#3D2830", "dark_border": "#6B4048"},
    2: {"bg": "#FEF6EB", "border": "#DF9C5C", "primary": "#9A5C2D", "dark_bg": "#3D3025", "dark_border": "#7A5A3A"},
    3: {"bg": "#F5F7FA", "border": "#3B7A7A", "primary": "#2C3E58", "dark_bg": "#252E3A", "dark_border": "#3B7A7A"},
    4: {"bg": "#FAF8F5", "border": "#2B2826", "primary": "#2B2826", "dark_bg": "#2E2C2A", "dark_border": "#5A5856"},
    5: {"bg": "#FFFDF9", "border": "#81D8D0", "primary": "#1D5F5B", "dark_bg": "#252E2D", "dark_border": "#4A8A86"},
}


def load_data(repo_root: Path):
    """Load catalog and story guides data"""
    catalog_path = repo_root / "data" / "catalog_all_seasons.json"
    guides_path = repo_root / "data" / "story_guides.json"
    
    with open(catalog_path, "r", encoding="utf-8") as f:
        catalog = json.load(f)
    
    with open(guides_path, "r", encoding="utf-8") as f:
        story_guides = json.load(f)
    
    return catalog, story_guides


def get_common_head_styles():
    """Return common CSS styles for all pages"""
    return '''
    :root {
      --bg: #F7EAE8;
      --bg-card: #FFFBF8;
      --text: #4A2E22;
      --text-muted: #7A5B50;
      --primary: #8E3B46;
      --accent: #D4A55A;
      --rose-gold: #C08A7A;
      --rose-gold-light: #E2C8C0;
      --border: #E2C8C0;
      --shadow: rgba(74, 46, 34, 0.08);
      --card-text: #4A2E22;
      --cta-text: #FFFBF8;
    }
    @media (prefers-color-scheme: dark) {
      :root {
        --bg: #2A2024;
        --bg-card: #36292E;
        --text: #F7EAE8;
        --text-muted: #D4BEB8;
        --primary: #A64956;
        --accent: #F2C46D;
        --rose-gold: #D9A08C;
        --rose-gold-light: #5A4A4F;
        --border: #5A4A4F;
        --shadow: rgba(0, 0, 0, 0.3);
        --card-text: #F7EAE8;
        --cta-text: #FFFBF8;
      }
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html { font-size: 17px; -webkit-text-size-adjust: 100%; }
    body {
      font-family: "Noto Sans TC", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.6;
      min-height: 100vh;
    }
    .container { max-width: 600px; margin: 0 auto; padding: 0 16px; }
    h1, h2, h3 { font-family: "Noto Serif TC", serif; }
    a { color: var(--primary); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .breadcrumb {
      font-size: 0.85rem;
      color: var(--text-muted);
      padding: 16px 0;
    }
    .breadcrumb a { color: var(--text-muted); }
    .breadcrumb a:hover { color: var(--primary); }
    .page-header {
      text-align: center;
      padding: 24px 0;
      border-bottom: 1px solid var(--border);
      margin-bottom: 24px;
    }
    .page-title {
      font-size: 1.5rem;
      color: var(--primary);
      margin-bottom: 8px;
    }
    .page-subtitle {
      font-size: 0.95rem;
      color: var(--text-muted);
    }
    .card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 20px;
      margin-bottom: 16px;
      box-shadow: 0 2px 8px var(--shadow);
    }
    .btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      padding: 12px 20px;
      border-radius: 10px;
      font-size: 0.95rem;
      font-weight: 600;
      text-decoration: none;
      transition: transform 0.2s, opacity 0.2s;
      min-height: 44px;
    }
    .btn:hover { transform: translateY(-1px); opacity: 0.9; text-decoration: none; }
    .btn-primary { background: var(--primary); color: var(--cta-text); }
    .btn-secondary { background: var(--bg); color: var(--card-text); border: 1px solid var(--border); }
    .btn-group { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 16px; }
    .episode-list { display: flex; flex-direction: column; gap: 12px; }
    .episode-link {
      display: flex;
      gap: 12px;
      padding: 12px;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 12px;
      text-decoration: none;
      transition: border-color 0.2s;
    }
    .episode-link:hover { border-color: var(--primary); text-decoration: none; }
    .episode-thumb {
      width: 80px;
      height: 45px;
      border-radius: 6px;
      object-fit: cover;
      background: var(--border);
      flex-shrink: 0;
    }
    .episode-info { flex: 1; }
    .episode-code { font-size: 0.75rem; color: var(--text-muted); }
    .episode-title { font-size: 0.95rem; font-weight: 600; color: var(--card-text); }
    .footer-nav {
      margin-top: 32px;
      padding: 24px 0;
      border-top: 1px solid var(--border);
      text-align: center;
    }
    .footer-links {
      display: flex;
      justify-content: center;
      gap: 16px;
      flex-wrap: wrap;
      margin-bottom: 16px;
    }
    .footer-links a { color: var(--card-text); font-size: 0.9rem; }
    .copyright { font-size: 0.8rem; color: var(--text-muted); }
    .video-container {
      position: relative;
      padding-bottom: 56.25%;
      height: 0;
      overflow: hidden;
      border-radius: 12px;
      margin: 16px 0;
      background: #000;
    }
    .video-facade {
      position: absolute;
      top: 0; left: 0; width: 100%; height: 100%;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .video-facade img {
      position: absolute;
      top: 0; left: 0; width: 100%; height: 100%;
      object-fit: cover;
    }
    .play-btn {
      position: relative;
      width: 68px;
      height: 48px;
      background: rgba(0,0,0,0.7);
      border-radius: 14px;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .play-btn::after {
      content: "";
      border-left: 20px solid #fff;
      border-top: 12px solid transparent;
      border-bottom: 12px solid transparent;
      margin-left: 4px;
    }
    .video-container iframe {
      position: absolute;
      top: 0; left: 0; width: 100%; height: 100%;
    }
    .synopsis { font-size: 1rem; line-height: 1.8; margin: 16px 0; }
    .bedtime-prompts {
      background: var(--bg);
      border-radius: 12px;
      padding: 16px;
      margin: 16px 0;
    }
    .bedtime-title {
      font-size: 0.9rem;
      font-weight: 600;
      color: var(--primary);
      margin-bottom: 12px;
    }
    .bedtime-prompts ul {
      list-style: none;
      padding: 0;
    }
    .bedtime-prompts li {
      position: relative;
      padding-left: 24px;
      margin-bottom: 8px;
      font-size: 0.9rem;
      color: var(--card-text);
    }
    .bedtime-prompts li::before {
      content: "?";
      position: absolute;
      left: 0;
      width: 16px;
      height: 16px;
      background: var(--accent);
      color: var(--bg);
      border-radius: 50%;
      font-size: 0.7rem;
      display: flex;
      align-items: center;
      justify-content: center;
      top: 3px;
    }
    .meta-row {
      display: flex;
      gap: 16px;
      flex-wrap: wrap;
      font-size: 0.85rem;
      color: var(--text-muted);
      margin: 12px 0;
    }
    .meta-item { display: flex; align-items: center; gap: 4px; }
    .nav-buttons {
      display: flex;
      gap: 12px;
      justify-content: space-between;
      margin-top: 24px;
    }
    .nav-btn {
      flex: 1;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 12px;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 10px;
      text-decoration: none;
      font-size: 0.85rem;
      color: var(--card-text);
    }
    .nav-btn:hover { border-color: var(--primary); }
    .nav-btn-label { font-size: 0.75rem; color: var(--text-muted); }
    .guide-section { margin: 24px 0; }
    .guide-section h2 {
      font-size: 1.2rem;
      color: var(--primary);
      margin-bottom: 12px;
    }
    .faq-item {
      margin-bottom: 16px;
      padding: 16px;
      background: var(--bg-card);
      border-radius: 12px;
      border: 1px solid var(--border);
    }
    .faq-q { font-weight: 600; color: var(--card-text); margin-bottom: 8px; }
    .faq-a { color: var(--text-muted); font-size: 0.95rem; }
    .playlist-card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 16px;
      margin-bottom: 16px;
    }
    .playlist-title { font-weight: 600; color: var(--card-text); margin-bottom: 4px; }
    .playlist-info { font-size: 0.85rem; color: var(--text-muted); margin-bottom: 12px; }
    .playlist-eps { font-size: 0.9rem; color: var(--card-text); margin-bottom: 12px; }
    '''


def get_common_head(title: str, description: str, canonical: str, og_image: str = None):
    """Generate common <head> content"""
    og_img = og_image or f"{SITE_URL}/og-image.png"
    return f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{og_img}">
  <meta property="og:site_name" content="漂亮寶藏故事屋">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{escape(title)}">
  <meta name="twitter:description" content="{escape(description)}">
  <meta name="twitter:image" content="{og_img}">
  <meta name="theme-color" content="#2A2024" media="(prefers-color-scheme: dark)">
  <meta name="theme-color" content="#F7EAE8" media="(prefers-color-scheme: light)">
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Crect fill='%23F7EAE8' width='100' height='100' rx='20'/%3E%3Cpath d='M50 20 L57 43 L80 43 L62 56 L68 80 L50 66 L32 80 L38 56 L20 43 L43 43 Z' fill='%23C08A7A'/%3E%3C/svg%3E">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Serif+TC:wght@400;600;700&display=swap" rel="stylesheet">
  <style>{get_common_head_styles()}</style>
</head>'''


def get_breadcrumb_jsonld(items: list) -> str:
    """Generate BreadcrumbList JSON-LD"""
    list_items = []
    for i, item in enumerate(items):
        list_items.append({
            "@type": "ListItem",
            "position": i + 1,
            "name": item["name"],
            "item": item["url"]
        })
    
    return json.dumps({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": list_items
    }, ensure_ascii=False)


def get_video_object_jsonld(ep: dict, catalog_ep: dict) -> str:
    """Generate VideoObject JSON-LD"""
    video_id = catalog_ep.get("youtube_video_id", "")
    return json.dumps({
        "@context": "https://schema.org",
        "@type": "VideoObject",
        "name": catalog_ep.get("youtube_title", ep["title"]),
        "description": ep.get("synopsis", ""),
        "thumbnailUrl": f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
        "uploadDate": "2026-01-01",
        "contentUrl": catalog_ep.get("youtube_url", ""),
        "embedUrl": f"https://www.youtube-nocookie.com/embed/{video_id}",
        "duration": f"PT{int(catalog_ep.get('duration_min', 3))}M"
    }, ensure_ascii=False)


def get_podcast_episode_jsonld(ep: dict, catalog_ep: dict, season: dict) -> str:
    """Generate PodcastEpisode JSON-LD"""
    return json.dumps({
        "@context": "https://schema.org",
        "@type": "PodcastEpisode",
        "name": ep["title"],
        "description": ep.get("synopsis", ""),
        "episodeNumber": ep["episode"],
        "partOfSeason": {
            "@type": "PodcastSeason",
            "seasonNumber": ep["season"],
            "name": f"S{ep['season']} {ep['brand_zh']}"
        },
        "partOfSeries": {
            "@type": "PodcastSeries",
            "name": "漂亮寶藏故事屋",
            "url": SITE_URL
        },
        "url": catalog_ep.get("youtube_url", ""),
        "timeRequired": f"PT{int(catalog_ep.get('duration_min', 3))}M"
    }, ensure_ascii=False)


def get_footer_nav(catalog: dict) -> str:
    """Generate footer navigation HTML"""
    return f'''
  <footer class="footer-nav container">
    <div class="footer-links">
      <a href="/">首頁</a>
      <a href="/seasons/s1/">S1 卡地亞</a>
      <a href="/seasons/s2/">S2 愛馬仕</a>
      <a href="/seasons/s3/">S3 路易威登</a>
      <a href="/seasons/s4/">S4 香奈兒</a>
      <a href="/seasons/s5/">S5 蒂芙尼</a>
    </div>
    <div class="footer-links">
      <a href="/guides/bedtime-playlists/">睡前故事組合</a>
      <a href="/guides/screen-free-bedtime/">無螢幕睡前指南</a>
      <a href="/guides/brand-history-for-kids/">品牌歷史故事</a>
    </div>
    <div class="footer-links">
      <a href="{catalog['links']['youtube_channel']}" target="_blank" rel="noopener">YouTube</a>
      <a href="{catalog['links']['spotify_show']}" target="_blank" rel="noopener">Spotify</a>
      <a href="{catalog['links']['apple_podcasts_tw']}" target="_blank" rel="noopener">Apple Podcasts</a>
      <a href="{catalog['links']['threads']}" target="_blank" rel="noopener">Threads</a>
    </div>
    <p class="copyright">獨立創作的兒童故事，非品牌官方或業配</p>
  </footer>
'''


def generate_season_page(season: dict, catalog: dict, story_guides: dict, repo_root: Path):
    """Generate a season page"""
    season_num = season["season"]
    brand_zh = season["brand_zh"]
    brand_en = season["brand_en"]
    
    title = f"S{season_num} {brand_zh}｜漂亮寶藏故事屋"
    description = f"漂亮寶藏故事屋 S{season_num} {brand_zh}（{brand_en}）系列，共 {season['episode_count']} 集睡前故事，適合 3-6 歲孩子收聽。在 YouTube、Spotify、Apple Podcasts 收聽。"
    canonical = f"{SITE_URL}/seasons/s{season_num}/"
    
    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": f"S{season_num} {brand_zh}", "url": canonical}
    ]
    
    # Episode list HTML
    episodes_html = ""
    for ep in season["episodes"]:
        code = ep["code"].lower()
        guide = story_guides.get(ep["code"], {})
        thumb_url = f"https://i.ytimg.com/vi/{ep['youtube_video_id']}/mqdefault.jpg"
        episodes_html += f'''
        <a href="/stories/{code}/" class="episode-link">
          <img src="{thumb_url}" alt="{escape(ep['title'])}" class="episode-thumb" loading="lazy">
          <div class="episode-info">
            <div class="episode-code">{ep['code']}</div>
            <div class="episode-title">{escape(ep['title'])}</div>
          </div>
        </a>'''
    
    # Page content
    html = f'''{get_common_head(title, description, canonical)}
<body>
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; S{season_num} {brand_zh}
    </nav>
    
    <header class="page-header">
      <h1 class="page-title">S{season_num} {brand_zh}</h1>
      <p class="page-subtitle">{brand_en} 系列｜{season['episode_count']} 集｜共約 {season['total_minutes_approx']:.0f} 分鐘</p>
    </header>
    
    <div class="card">
      <p>用 {brand_zh} 背後的真實歷史改編，讓孩子認識品牌創辦人的故事與設計靈感。每集約 3 分鐘，適合睡前或通勤時收聽。</p>
      <div class="btn-group">
        <a href="{season['play_all_url']}" target="_blank" rel="noopener" class="btn btn-primary">整季連播 YouTube</a>
        <a href="{catalog['links']['spotify_show']}" target="_blank" rel="noopener" class="btn btn-secondary">Spotify</a>
        <a href="{catalog['links']['apple_podcasts_tw']}" target="_blank" rel="noopener" class="btn btn-secondary">Apple Podcasts</a>
      </div>
    </div>
    
    <section>
      <h2 style="font-size:1.1rem;margin:24px 0 12px;color:var(--primary);">全部單集</h2>
      <div class="episode-list">
        {episodes_html}
      </div>
    </section>
    
    <nav class="nav-buttons">
      {'<a href="/seasons/s' + str(season_num - 1) + '/" class="nav-btn"><span class="nav-btn-label">上一季</span>S' + str(season_num - 1) + '</a>' if season_num > 1 else '<span></span>'}
      {'<a href="/seasons/s' + str(season_num + 1) + '/" class="nav-btn"><span class="nav-btn-label">下一季</span>S' + str(season_num + 1) + '</a>' if season_num < 5 else '<span></span>'}
    </nav>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
</body>
</html>'''
    
    # Write file
    output_dir = repo_root / "seasons" / f"s{season_num}"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def generate_episode_page(ep_data: dict, catalog_ep: dict, season: dict, catalog: dict, story_guides: dict, repo_root: Path):
    """Generate an episode page"""
    code = ep_data["code"]
    code_lower = code.lower()
    season_num = ep_data["season"]
    
    title = f"{ep_data['title']}｜S{season_num} {ep_data['brand_zh']}｜漂亮寶藏故事屋"
    description = ep_data.get("synopsis", f"漂亮寶藏故事屋 {code} {ep_data['title']}，約 {catalog_ep['duration_min']:.1f} 分鐘，適合 3-6 歲孩子的睡前小故事。")[:160]
    canonical = f"{SITE_URL}/stories/{code_lower}/"
    og_image = f"https://i.ytimg.com/vi/{catalog_ep['youtube_video_id']}/hqdefault.jpg"
    
    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": f"S{season_num} {ep_data['brand_zh']}", "url": f"{SITE_URL}/seasons/s{season_num}/"},
        {"name": ep_data["title"], "url": canonical}
    ]
    
    # Navigation to prev/next
    all_episodes = []
    for s in catalog["seasons"]:
        for e in s["episodes"]:
            all_episodes.append(e)
    
    current_idx = next((i for i, e in enumerate(all_episodes) if e["code"] == code), 0)
    prev_ep = all_episodes[current_idx - 1] if current_idx > 0 else None
    next_ep = all_episodes[current_idx + 1] if current_idx < len(all_episodes) - 1 else None
    
    # Bedtime prompts HTML
    prompts = ep_data.get("bedtime_prompts", [])
    prompts_html = ""
    if prompts:
        prompts_li = "".join(f"<li>{escape(p)}</li>" for p in prompts)
        prompts_html = f'''
    <div class="bedtime-prompts">
      <div class="bedtime-title">睡前親子聊一聊</div>
      <ul>{prompts_li}</ul>
    </div>'''
    
    # Listen buttons
    podcast_ready = catalog_ep.get("podcast_status", "").startswith("已上架")
    spotify_btn = f'<a href="{catalog["links"]["spotify_show"]}" target="_blank" rel="noopener" class="btn btn-secondary">Spotify</a>' if podcast_ready else ''
    apple_btn = f'<a href="{catalog_ep["apple_episode_url"]}" target="_blank" rel="noopener" class="btn btn-secondary">Apple Podcasts</a>' if catalog_ep.get("apple_episode_url") else ''
    
    # Nav buttons
    prev_btn = f'<a href="/stories/{prev_ep["code"].lower()}/" class="nav-btn"><span class="nav-btn-label">上一集</span>{escape(prev_ep["title"])}</a>' if prev_ep else '<span></span>'
    next_btn = f'<a href="/stories/{next_ep["code"].lower()}/" class="nav-btn"><span class="nav-btn-label">下一集</span>{escape(next_ep["title"])}</a>' if next_ep else '<span></span>'
    
    video_id = catalog_ep["youtube_video_id"]
    
    html = f'''{get_common_head(title, description, canonical, og_image)}
<body>
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; <a href="/seasons/s{season_num}/">S{season_num} {ep_data['brand_zh']}</a> &gt; {escape(ep_data['title'])}
    </nav>
    
    <header class="page-header">
      <div style="font-size:0.85rem;color:var(--text-muted);margin-bottom:4px;">{code}</div>
      <h1 class="page-title">{escape(ep_data['title'])}</h1>
      <p class="page-subtitle">S{season_num} {ep_data['brand_zh']}（{ep_data['brand_en']}）</p>
    </header>
    
    <div class="video-container" id="video-{video_id}">
      <div class="video-facade" onclick="loadVideo('{video_id}')" role="button" aria-label="播放影片">
        <img src="https://i.ytimg.com/vi/{video_id}/hqdefault.jpg" alt="{escape(ep_data['title'])} 影片縮圖" loading="lazy">
        <div class="play-btn"></div>
      </div>
    </div>
    
    <div class="meta-row">
      <span class="meta-item">約 {catalog_ep['duration_min']:.1f} 分鐘</span>
      <span class="meta-item">適合 3-6 歲</span>
      <span class="meta-item">{ep_data['brand_zh']} 系列</span>
    </div>
    
    <div class="btn-group">
      <a href="{catalog_ep['youtube_url']}" target="_blank" rel="noopener" class="btn btn-primary">YouTube</a>
      {spotify_btn}
      {apple_btn}
    </div>
    
    <section class="card" style="margin-top:24px;">
      <h2 style="font-size:1rem;color:var(--primary);margin-bottom:12px;">故事簡介</h2>
      <p class="synopsis">{escape(ep_data.get('synopsis', ''))}</p>
    </section>
    
    {prompts_html}
    
    <nav class="nav-buttons">
      {prev_btn}
      {next_btn}
    </nav>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script>
    function loadVideo(id) {{
      const container = document.getElementById('video-' + id);
      container.innerHTML = '<iframe src="https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen loading="lazy"></iframe>';
    }}
  </script>
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
  <script type="application/ld+json">{get_video_object_jsonld(ep_data, catalog_ep)}</script>
  <script type="application/ld+json">{get_podcast_episode_jsonld(ep_data, catalog_ep, season)}</script>
</body>
</html>'''
    
    # Write file
    output_dir = repo_root / "stories" / code_lower
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def generate_guide_bedtime_playlists(catalog: dict, story_guides: dict, repo_root: Path):
    """Generate bedtime playlists guide page"""
    title = "10 分鐘睡前故事組合推薦｜漂亮寶藏故事屋"
    description = "精選 8 組睡前故事組合，每組 3-4 集、約 10-15 分鐘，讓孩子在溫暖的故事中安心入睡。"
    canonical = f"{SITE_URL}/guides/bedtime-playlists/"
    
    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": "睡前故事組合", "url": canonical}
    ]
    
    # Playlist cards HTML
    playlists_html = ""
    for playlist in catalog.get("bedtime_quick_start_sets", []):
        eps_links = []
        for code in playlist["episodes"]:
            guide = story_guides.get(code, {})
            eps_links.append(f'<a href="/stories/{code.lower()}/">{guide.get("title", code)}</a>')
        eps_str = "、".join(eps_links)
        
        playlists_html += f'''
    <div class="playlist-card">
      <div class="playlist-title">{playlist["label"]}</div>
      <div class="playlist-info">共約 {playlist["minutes"]:.0f} 分鐘｜{len(playlist["episodes"])} 集</div>
      <div class="playlist-eps">{eps_str}</div>
      <a href="{playlist["start_url"]}" target="_blank" rel="noopener" class="btn btn-primary" style="width:100%;">用 YouTube 連播</a>
    </div>'''
    
    html = f'''{get_common_head(title, description, canonical)}
<body>
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; 睡前故事組合
    </nav>
    
    <header class="page-header">
      <h1 class="page-title">10 分鐘睡前故事組合推薦</h1>
      <p class="page-subtitle">每組 3-4 集、約 10-15 分鐘，聽完一組就能安心睡覺</p>
    </header>
    
    <section class="guide-section">
      <p style="margin-bottom:20px;">漂亮寶藏故事屋的每一集約 3 分鐘，以下是我們精選的睡前故事組合，讓你不用煩惱今晚要聽什麼。點擊播放後會自動連播，聽完一組後暫停就好。</p>
      
      {playlists_html}
    </section>
    
    <section class="guide-section">
      <h2>睡前故事小提醒</h2>
      <ul style="padding-left:20px;color:var(--text-muted);">
        <li>建議在固定的睡前時間播放，幫助建立睡眠儀式</li>
        <li>可以把螢幕蓋起來或轉向牆壁，讓孩子專注用聽的</li>
        <li>聽完後可以和孩子聊聊故事裡印象最深的部分</li>
        <li>YouTube 自動連播，聽完一組後按暫停即可</li>
      </ul>
    </section>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
</body>
</html>'''
    
    output_dir = repo_root / "guides" / "bedtime-playlists"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def generate_guide_screen_free(catalog: dict, story_guides: dict, repo_root: Path):
    """Generate screen-free bedtime guide page"""
    title = "3 到 6 歲無螢幕睡前故事指南｜漂亮寶藏故事屋"
    description = "如何用 3 分鐘音訊故事打造無螢幕睡前儀式，適合睡前、車上、安靜時間，讓孩子在溫暖的聲音中放鬆。"
    canonical = f"{SITE_URL}/guides/screen-free-bedtime/"
    
    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": "無螢幕睡前指南", "url": canonical}
    ]
    
    # Sample episodes for recommendations
    sample_eps = ["S1EP01", "S2EP01", "S3EP01", "S4EP01"]
    sample_links = []
    for code in sample_eps:
        guide = story_guides.get(code, {})
        sample_links.append(f'<a href="/stories/{code.lower()}/">{guide.get("title", code)}</a>')
    
    html = f'''{get_common_head(title, description, canonical)}
<body>
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; 無螢幕睡前指南
    </nav>
    
    <header class="page-header">
      <h1 class="page-title">3 到 6 歲無螢幕睡前故事指南</h1>
      <p class="page-subtitle">用聲音打造溫暖的睡前時光</p>
    </header>
    
    <section class="card">
      <h2 style="font-size:1rem;color:var(--primary);margin-bottom:12px;">什麼是無螢幕故事時間？</h2>
      <p>漂亮寶藏故事屋的每一集都是約 3 分鐘的音訊故事，不需要看螢幕就能享受。把手機螢幕蓋起來或放在旁邊，讓孩子閉上眼睛，專注用耳朵聽故事。</p>
    </section>
    
    <section class="guide-section">
      <h2>適合播放的時機</h2>
      <div style="display:grid;gap:12px;margin-top:12px;">
        <div class="card">
          <strong style="color:var(--primary);">睡前</strong>
          <p style="font-size:0.9rem;color:var(--text-muted);margin-top:4px;">刷完牙、躺在床上，播放 2-3 集故事（約 10 分鐘），幫助孩子放鬆入睡</p>
        </div>
        <div class="card">
          <strong style="color:var(--primary);">車上</strong>
          <p style="font-size:0.9rem;color:var(--text-muted);margin-top:4px;">長途車程時播放故事，比看螢幕更不會暈車，也能學到有趣的知識</p>
        </div>
        <div class="card">
          <strong style="color:var(--primary);">安靜時間</strong>
          <p style="font-size:0.9rem;color:var(--text-muted);margin-top:4px;">午休前、晚餐後需要安靜下來時，用故事幫助孩子緩和情緒</p>
        </div>
      </div>
    </section>
    
    <section class="guide-section">
      <h2>推薦入門故事</h2>
      <p style="margin-bottom:12px;">如果是第一次聽，推薦從這些故事開始：</p>
      <div class="episode-list">
        {' '.join(sample_links)}
      </div>
      <p style="margin-top:12px;"><a href="/guides/bedtime-playlists/">查看完整睡前故事組合</a></p>
    </section>
    
    <section class="guide-section">
      <h2>常見問題</h2>
      
      <div class="faq-item">
        <div class="faq-q">孩子聽不懂品牌名稱怎麼辦？</div>
        <div class="faq-a">沒關係！故事重點是講述創辦人的故事和設計靈感，品牌名稱只是背景。孩子會記得「會飛的手錶」「小馬的家」這些有趣的情節。</div>
      </div>
      
      <div class="faq-item">
        <div class="faq-q">要按順序聽嗎？</div>
        <div class="faq-a">每集都是獨立故事，可以隨意選擇。但同一季的最後一集通常是回顧，建議先聽其他集。</div>
      </div>
      
      <div class="faq-item">
        <div class="faq-q">可以在哪裡聽？</div>
        <div class="faq-a">YouTube、Spotify、Apple Podcasts 都有，選你習慣用的平台就好。</div>
      </div>
      
      <div class="faq-item">
        <div class="faq-q">適合幾歲的孩子？</div>
        <div class="faq-a">主要設計給 3-6 歲的孩子，但 2 歲以上就能開始聽，小學低年級也還會喜歡。</div>
      </div>
    </section>
    
    <div class="btn-group" style="justify-content:center;">
      <a href="{catalog['links']['youtube_channel']}" target="_blank" rel="noopener" class="btn btn-primary">YouTube 頻道</a>
      <a href="{catalog['links']['spotify_show']}" target="_blank" rel="noopener" class="btn btn-secondary">Spotify</a>
      <a href="{catalog['links']['apple_podcasts_tw']}" target="_blank" rel="noopener" class="btn btn-secondary">Apple Podcasts</a>
    </div>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
</body>
</html>'''
    
    output_dir = repo_root / "guides" / "screen-free-bedtime"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def generate_guide_brand_history(catalog: dict, story_guides: dict, repo_root: Path):
    """Generate brand history for kids guide page"""
    title = "給孩子的 5 個經典品牌歷史故事｜漂亮寶藏故事屋"
    description = "用卡地亞、愛馬仕、路易威登、香奈兒、蒂芙尼的真實歷史改編成孩子聽得懂的睡前故事，讓 3-6 歲的孩子認識創辦人的故事與設計靈感。"
    canonical = f"{SITE_URL}/guides/brand-history-for-kids/"
    
    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": "品牌歷史故事", "url": canonical}
    ]
    
    # Season cards
    seasons_html = ""
    brand_descriptions = {
        1: "從「會飛的手錶」到「紅色小盒子」，講述路易卡地爾如何為飛行家朋友設計腕錶、三個手牽手的圓圈怎麼變成經典戒指、會魔法的時鐘是什麼樣子。",
        2: "從「小馬的家」到「橘色盒子」，講述愛馬仕從馬具店變成精品品牌的故事，還有會唱歌的包包、公主最愛的凱莉包是怎麼來的。",
        3: "從「走路去巴黎的小男孩」到「輕輕的旅行包」，講述 14 歲的路易威登如何徒步走到巴黎追夢，發明可以疊起來的平頂箱子。",
        4: "從「戴帽子的小女孩」到「兩個 C」，講述香奈兒可可小姐如何從做帽子開始，讓女生也能穿條紋衣、設計出 5 號香水和菱格紋包包。",
        5: "從「知更鳥蛋的小藍盒」開始，講述蒂芙尼如何用一個藍色小盒子，讓送禮變得更有儀式感。"
    }
    
    for season in catalog["seasons"]:
        s_num = season["season"]
        brand_zh = season["brand_zh"]
        brand_en = season["brand_en"]
        desc = brand_descriptions.get(s_num, "")
        
        seasons_html += f'''
    <div class="card">
      <h3 style="color:var(--primary);margin-bottom:8px;">S{s_num} {brand_zh}（{brand_en}）</h3>
      <p style="font-size:0.9rem;color:var(--text-muted);margin-bottom:12px;">{desc}</p>
      <div style="font-size:0.85rem;color:var(--text-muted);margin-bottom:12px;">{season['episode_count']} 集｜共約 {season['total_minutes_approx']:.0f} 分鐘</div>
      <a href="/seasons/s{s_num}/" class="btn btn-secondary" style="width:100%;">查看 S{s_num} 全部單集</a>
    </div>'''
    
    html = f'''{get_common_head(title, description, canonical)}
<body>
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; 品牌歷史故事
    </nav>
    
    <header class="page-header">
      <h1 class="page-title">給孩子的 5 個經典品牌歷史故事</h1>
      <p class="page-subtitle">美，藏在每一個故事裡</p>
    </header>
    
    <section class="card">
      <p>漂亮寶藏故事屋把卡地亞、愛馬仕、路易威登、香奈兒、蒂芙尼背後的真實歷史，改編成 3-6 歲孩子也能聽懂的睡前故事。</p>
      <p style="margin-top:12px;">每個品牌都有好幾集故事，講述創辦人的夢想、解決問題的方法、設計背後的靈感。不是在推銷產品，而是讓孩子認識「原來這些漂亮的東西是怎麼被發明出來的」。</p>
    </section>
    
    <section class="guide-section">
      <h2>五季品牌故事</h2>
      {seasons_html}
    </section>
    
    <section class="guide-section">
      <h2>孩子會學到什麼？</h2>
      <ul style="padding-left:20px;color:var(--text-muted);">
        <li><strong style="color:var(--card-text);">解決問題的創意</strong>：飛行家的朋友想看時間，所以發明了腕錶</li>
        <li><strong style="color:var(--card-text);">堅持夢想的勇氣</strong>：14 歲的男孩走了 400 公里去巴黎追夢</li>
        <li><strong style="color:var(--card-text);">簡單也能很美</strong>：三個圓圈、一朵白花、一個藍盒子都能成為經典</li>
        <li><strong style="color:var(--card-text);">改變世界的想法</strong>：讓女生也能穿舒服的條紋衣</li>
      </ul>
    </section>
    
    <div class="btn-group" style="justify-content:center;">
      <a href="/" class="btn btn-primary">回到首頁</a>
      <a href="/guides/bedtime-playlists/" class="btn btn-secondary">睡前故事組合</a>
    </div>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
</body>
</html>'''
    
    output_dir = repo_root / "guides" / "brand-history-for-kids"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def generate_sitemap(catalog: dict, repo_root: Path):
    """Generate sitemap.xml"""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    urls = [
        {"loc": SITE_URL + "/", "priority": "1.0", "changefreq": "weekly"},
    ]
    
    # Season pages
    for season in catalog["seasons"]:
        urls.append({
            "loc": f"{SITE_URL}/seasons/s{season['season']}/",
            "priority": "0.8",
            "changefreq": "monthly"
        })
    
    # Episode pages
    for season in catalog["seasons"]:
        for ep in season["episodes"]:
            urls.append({
                "loc": f"{SITE_URL}/stories/{ep['code'].lower()}/",
                "priority": "0.7",
                "changefreq": "monthly"
            })
    
    # Guide pages
    for guide in ["bedtime-playlists", "screen-free-bedtime", "brand-history-for-kids"]:
        urls.append({
            "loc": f"{SITE_URL}/guides/{guide}/",
            "priority": "0.6",
            "changefreq": "monthly"
        })
    
    # SEO files
    for f in ["llms.txt", "llms-full.txt"]:
        urls.append({
            "loc": f"{SITE_URL}/{f}",
            "priority": "0.3",
            "changefreq": "monthly"
        })
    
    xml_entries = []
    for url in urls:
        xml_entries.append(f'''  <url>
    <loc>{url["loc"]}</loc>
    <lastmod>{now}</lastmod>
    <changefreq>{url["changefreq"]}</changefreq>
    <priority>{url["priority"]}</priority>
  </url>''')
    
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{chr(10).join(xml_entries)}
</urlset>'''
    
    (repo_root / "sitemap.xml").write_text(xml, encoding="utf-8")


def generate_llms_txt(catalog: dict, story_guides: dict, repo_root: Path):
    """Generate llms.txt and llms-full.txt"""
    brand = catalog["brand"]
    
    # llms.txt - short version
    llms_short = f"""# {brand}

> 給 3-6 歲孩子的睡前小故事，一集三分鐘左右。

## 關於

漂亮寶藏故事屋用卡地亞、愛馬仕、路易威登、香奈兒、蒂芙尼背後的真實歷史改編，讓孩子在睡前聽到有趣的品牌創辦故事。每季 8 集（S5 連載中），目前共 33 集。

## 收聽平台

- YouTube: {catalog['links']['youtube_channel']}
- Spotify: {catalog['links']['spotify_show']}
- Apple Podcasts: {catalog['links']['apple_podcasts_tw']}
- 官網: {SITE_URL}

## 季別

- S1 卡地亞 (Cartier) - 8 集
- S2 愛馬仕 (Hermes) - 8 集
- S3 路易威登 (Louis Vuitton) - 8 集
- S4 香奈兒 (Chanel) - 8 集
- S5 蒂芙尼 (Tiffany & Co.) - 連載中

## 適合對象

3-6 歲孩子與家長，適合睡前、車上、安靜時間收聽。

## 聯繫

Threads: {catalog['links']['threads']}
"""
    
    # llms-full.txt - full version with all episodes
    episodes_list = []
    for season in catalog["seasons"]:
        episodes_list.append(f"\n### S{season['season']} {season['brand_zh']} ({season['brand_en']})\n")
        for ep in season["episodes"]:
            guide = story_guides.get(ep["code"], {})
            synopsis = guide.get("synopsis", "")[:100]
            episodes_list.append(f"- {ep['code']} {ep['title']}: {synopsis}")
    
    llms_full = f"""# {brand}

> 給 3-6 歲孩子的睡前小故事，一集三分鐘左右。
> 美，藏在每一個故事裡。

## 關於

漂亮寶藏故事屋是獨立創作的兒童故事節目，用卡地亞、愛馬仕、路易威登、香奈兒、蒂芙尼背後的真實歷史改編，讓 3-6 歲的孩子在睡前聽到有趣的品牌創辦故事。

每集約 3 分鐘，適合睡前、車上、安靜時間收聽。目前共 5 季 33 集。

## 收聽平台

- YouTube 頻道: {catalog['links']['youtube_channel']}
- Spotify: {catalog['links']['spotify_show']}
- Apple Podcasts: {catalog['links']['apple_podcasts_tw']}
- Podcast RSS: {catalog['links']['podcast_rss']}
- 官網: {SITE_URL}

## 全部單集

{''.join(episodes_list)}

## 睡前故事組合

以下是精選的睡前故事組合，每組約 10-15 分鐘：

"""
    
    for playlist in catalog.get("bedtime_quick_start_sets", []):
        llms_full += f"- {playlist['label']} ({playlist['minutes']:.0f} 分鐘)\n"
    
    llms_full += f"""
## 適合對象

- 年齡：3-6 歲孩子
- 情境：睡前故事、車上收聽、安靜時間
- 家長：想要無螢幕睡前儀式、想讓孩子接觸有教育性的故事

## 特色

1. 真實歷史改編：每個故事都有史料依據
2. 適合孩子的語言：用童話式的方式講述
3. 短小精悍：每集約 3 分鐘，剛好適合睡前
4. 無螢幕收聽：可以當純音訊聽，不需要看畫面

## 聯繫

Threads: {catalog['links']['threads']}

## 聲明

獨立創作的兒童故事，非品牌官方或業配。
"""
    
    (repo_root / "llms.txt").write_text(llms_short, encoding="utf-8")
    (repo_root / "llms-full.txt").write_text(llms_full, encoding="utf-8")


def update_index_html(catalog: dict, repo_root: Path):
    """Update index.html with embedded catalog and navigation links (idempotent)"""
    html_path = repo_root / "index.html"
    
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    
    # Compress JSON (remove unnecessary whitespace)
    catalog_json = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))
    
    # Replace EMBEDDED_CATALOG
    pattern = r"const EMBEDDED_CATALOG = .*?;"
    replacement = f"const EMBEDDED_CATALOG = {catalog_json};"
    new_html, count = re.subn(pattern, replacement, html_content, count=1)
    
    if count == 0:
        print("Warning: Could not find EMBEDDED_CATALOG in index.html")
        return
    
    # Verify Google Search Console meta tag is present
    if GOOGLE_VERIFICATION not in new_html:
        # Add verification meta tag if missing
        insert_pos = new_html.find('<meta name="viewport"')
        if insert_pos > 0:
            verification_tag = f'  <meta name="google-site-verification" content="{GOOGLE_VERIFICATION}" />\n'
            new_html = new_html[:insert_pos] + verification_tag + new_html[insert_pos:]
            print("Added Google Search Console verification meta tag")
    
    # Footer navigation links we want to ensure exist
    season_nav = '''<div class="footer-links" style="margin-bottom:12px;">
      <a href="/seasons/s1/" style="color:var(--card-text);font-size:0.85rem;">S1 卡地亞</a>
      <a href="/seasons/s2/" style="color:var(--card-text);font-size:0.85rem;">S2 愛馬仕</a>
      <a href="/seasons/s3/" style="color:var(--card-text);font-size:0.85rem;">S3 路易威登</a>
      <a href="/seasons/s4/" style="color:var(--card-text);font-size:0.85rem;">S4 香奈兒</a>
      <a href="/seasons/s5/" style="color:var(--card-text);font-size:0.85rem;">S5 蒂芙尼</a>
    </div>'''
    
    guide_nav = '''<div class="footer-links" style="margin-bottom:12px;">
      <a href="/guides/bedtime-playlists/" style="color:var(--card-text);font-size:0.85rem;">睡前故事組合</a>
      <a href="/guides/screen-free-bedtime/" style="color:var(--card-text);font-size:0.85rem;">無螢幕睡前指南</a>
      <a href="/guides/brand-history-for-kids/" style="color:var(--card-text);font-size:0.85rem;">品牌歷史故事</a>
    </div>'''
    
    youtube_link_pattern = '''<div class="footer-links">
      <a href="https://www.youtube.com/@TreasureStoriesTW" target="_blank" rel="noopener" class="footer-link">'''
    
    # Check if navigation links already exist (idempotency check)
    has_season_nav = '/seasons/s1/' in new_html
    has_guide_nav = '/guides/bedtime-playlists/' in new_html
    
    if not has_season_nav or not has_guide_nav:
        # Add navigation links before the YouTube link
        new_footer_section = season_nav + '\n    ' + guide_nav + '\n    ' + youtube_link_pattern
        
        if youtube_link_pattern in new_html:
            new_html = new_html.replace(youtube_link_pattern, new_footer_section)
    
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(new_html)


def verify_output(repo_root: Path):
    """Verify generated files"""
    errors = []
    
    # Check required files exist
    required_files = [
        "index.html",
        "sitemap.xml",
        "llms.txt",
        "llms-full.txt",
        "data/story_guides.json",
    ]
    
    for f in required_files:
        if not (repo_root / f).exists():
            errors.append(f"Missing file: {f}")
    
    # Check season pages
    for s in range(1, 6):
        season_path = repo_root / "seasons" / f"s{s}" / "index.html"
        if not season_path.exists():
            errors.append(f"Missing season page: seasons/s{s}/index.html")
    
    # Check guide pages
    for guide in ["bedtime-playlists", "screen-free-bedtime", "brand-history-for-kids"]:
        guide_path = repo_root / "guides" / guide / "index.html"
        if not guide_path.exists():
            errors.append(f"Missing guide page: guides/{guide}/index.html")
    
    # Check index.html for Google verification
    index_content = (repo_root / "index.html").read_text(encoding="utf-8")
    if GOOGLE_VERIFICATION not in index_content:
        errors.append("Google Search Console verification meta tag missing from index.html")
    
    # Check sitemap.xml is valid XML
    sitemap_content = (repo_root / "sitemap.xml").read_text(encoding="utf-8")
    if not sitemap_content.startswith('<?xml'):
        errors.append("sitemap.xml is not valid XML")
    
    # Check no forbidden words
    forbidden = ["AI", "仿聲", "生成"]
    files_to_check = list(repo_root.glob("**/*.html")) + [repo_root / "llms.txt", repo_root / "llms-full.txt"]
    for f in files_to_check:
        if f.exists():
            content = f.read_text(encoding="utf-8")
            for word in forbidden:
                if word in content:
                    errors.append(f"Forbidden word '{word}' found in {f.relative_to(repo_root)}")
    
    # Check no emoji
    import unicodedata
    for f in files_to_check:
        if f.exists():
            content = f.read_text(encoding="utf-8")
            for char in content:
                if unicodedata.category(char) == 'So' and ord(char) > 127:
                    # Check if it's an emoji
                    if 0x1F300 <= ord(char) <= 0x1F9FF or 0x2600 <= ord(char) <= 0x26FF:
                        errors.append(f"Emoji found in {f.relative_to(repo_root)}: {char}")
                        break
    
    return errors


def main():
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent
    
    print("Loading data...")
    catalog, story_guides = load_data(repo_root)
    
    print("Generating season pages...")
    for season in catalog["seasons"]:
        generate_season_page(season, catalog, story_guides, repo_root)
        print(f"  Generated seasons/s{season['season']}/index.html")
    
    print("Generating episode pages...")
    ep_count = 0
    for season in catalog["seasons"]:
        for ep in season["episodes"]:
            ep_data = story_guides.get(ep["code"], {})
            if not ep_data:
                ep_data = {
                    "code": ep["code"],
                    "season": season["season"],
                    "episode": ep["episode"],
                    "title": ep["title"],
                    "brand_zh": season["brand_zh"],
                    "brand_en": season["brand_en"],
                    "synopsis": "",
                    "bedtime_prompts": []
                }
            generate_episode_page(ep_data, ep, season, catalog, story_guides, repo_root)
            ep_count += 1
    print(f"  Generated {ep_count} episode pages")
    
    print("Generating guide pages...")
    generate_guide_bedtime_playlists(catalog, story_guides, repo_root)
    print("  Generated guides/bedtime-playlists/index.html")
    generate_guide_screen_free(catalog, story_guides, repo_root)
    print("  Generated guides/screen-free-bedtime/index.html")
    generate_guide_brand_history(catalog, story_guides, repo_root)
    print("  Generated guides/brand-history-for-kids/index.html")
    
    print("Generating sitemap.xml...")
    generate_sitemap(catalog, repo_root)
    
    print("Generating llms.txt and llms-full.txt...")
    generate_llms_txt(catalog, story_guides, repo_root)
    
    print("Updating index.html...")
    update_index_html(catalog, repo_root)
    
    print("Verifying output...")
    errors = verify_output(repo_root)
    if errors:
        print("Verification errors:")
        for e in errors:
            print(f"  - {e}")
        return 1
    else:
        print("All verifications passed!")
    
    print("\nSummary:")
    print(f"  - 5 season pages")
    print(f"  - {ep_count} episode pages")
    print(f"  - 3 guide pages")
    print(f"  - sitemap.xml")
    print(f"  - llms.txt, llms-full.txt")
    print(f"  - index.html updated")
    
    return 0


if __name__ == "__main__":
    exit(main())
