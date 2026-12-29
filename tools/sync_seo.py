#!/usr/bin/env python3
"""
sync_seo.py - 為《漂亮寶藏故事屋》生成所有 SEO 靜態頁面

生成內容：
- 5 個季頁 (/seasons/s1/ .. /seasons/s5/)
- 33 個單集頁 (/stories/s1ep01/ .. /stories/s5ep01/)
- 8 個情境指南頁 (/guides/)
- 404.html
- sitemap.xml (47 個 HTML URLs)
- llms.txt 和 llms-full.txt
- 更新 index.html 中的內嵌目錄、全部集數一覽與導航連結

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
OG_IMAGE_BASE = f"{SITE_URL}/assets/og"
# 填入 GA4 Measurement ID（例如 G-XXXXXXXX）後才會輸出 gtag.js；空白則不輸出任何追蹤碼。
GA4_MEASUREMENT_ID = "G-QYEE7RVW69"

SEASON_PALETTES = {
    1: {"bg": "#FFF9F5", "border": "#E8B4B8", "primary": "#8E3B46", "dark_bg": "#3D2830", "dark_border": "#6B4048"},
    2: {"bg": "#FEF6EB", "border": "#DF9C5C", "primary": "#9A5C2D", "dark_bg": "#3D3025", "dark_border": "#7A5A3A"},
    3: {"bg": "#F5F7FA", "border": "#3B7A7A", "primary": "#2C3E58", "dark_bg": "#252E3A", "dark_border": "#3B7A7A"},
    4: {"bg": "#FAF8F5", "border": "#2B2826", "primary": "#2B2826", "dark_bg": "#2E2C2A", "dark_border": "#5A5856"},
    5: {"bg": "#FFFDF9", "border": "#81D8D0", "primary": "#1D5F5B", "dark_bg": "#252E2D", "dark_border": "#4A8A86"},
}

ALL_GUIDES = [
    {"slug": "bedtime-playlists", "name": "睡前故事組合"},
    {"slug": "screen-free-bedtime", "name": "無螢幕睡前指南"},
    {"slug": "brand-history-for-kids", "name": "品牌歷史故事"},
    {"slug": "3-year-old-bedtime-stories", "name": "3 歲睡前故事"},
    {"slug": "4-to-6-bedtime-stories", "name": "4 到 6 歲睡前故事"},
    {"slug": "car-ride-kids-stories", "name": "搭車聽的故事"},
    {"slug": "kids-podcast-3-to-6", "name": "幼兒 Podcast 推薦"},
    {"slug": "kids-history-biography-stories", "name": "兒童歷史人物故事"},
]


def load_data(repo_root: Path):
    """Load catalog, story guides, and season guides"""
    catalog_path = repo_root / "data" / "catalog_all_seasons.json"
    guides_path = repo_root / "data" / "story_guides.json"
    season_guides_path = repo_root / "data" / "season_guides.json"
    
    with open(catalog_path, "r", encoding="utf-8") as f:
        catalog = json.load(f)
    
    with open(guides_path, "r", encoding="utf-8") as f:
        story_guides = json.load(f)

    with open(season_guides_path, "r", encoding="utf-8") as f:
        season_guides = json.load(f)
    
    return catalog, story_guides, season_guides


def get_ga4_snippet() -> str:
    """Return the standard async GA4 snippet only when a Measurement ID is set."""
    measurement_id = (GA4_MEASUREMENT_ID or "").strip()
    if not measurement_id:
        return ""
    safe_id = escape(measurement_id)
    return (
        f'<script async src="https://www.googletagmanager.com/gtag/js?id={safe_id}"></script>\n'
        "  <script>\n"
        "    window.dataLayer = window.dataLayer || [];\n"
        "    function gtag(){dataLayer.push(arguments);}\n"
        "    gtag('js', new Date());\n"
        f"    gtag('config', '{safe_id}');\n"
        "  </script>"
    )


def guide_name(slug: str) -> str:
    for guide in ALL_GUIDES:
        if guide["slug"] == slug:
            return guide["name"]
    return slug


def episode_lookup(catalog: dict) -> dict:
    lookup = {}
    for season in catalog["seasons"]:
        for ep in season["episodes"]:
            lookup[ep["code"]] = ep
    return lookup


def catalog_episode_title(catalog: dict, story_guides: dict, code: str) -> str:
    """Return the catalog title for an episode, falling back to story_guides."""
    lookup = episode_lookup(catalog)
    catalog_ep = lookup.get(code, {})
    if catalog_ep.get("title"):
        return catalog_ep["title"]
    return story_guides.get(code, {}).get("title", code)


def catalog_episode_link(catalog: dict, story_guides: dict, code: str) -> str:
    """Internal story link whose label comes from catalog_all_seasons.json."""
    title = catalog_episode_title(catalog, story_guides, code)
    return f'<a href="/stories/{code.lower()}/">{escape(title)}</a>'


def format_duration_min(duration_min: float) -> str:
    """Format catalog duration_min without a trailing .0."""
    value = float(duration_min)
    if value.is_integer():
        return str(int(value))
    return f"{value:g}"


def catalog_episode_duration_min(catalog: dict, code: str) -> float:
    lookup = episode_lookup(catalog)
    return float(lookup.get(code, {}).get("duration_min", 3))


def catalog_duration_span_text(catalog: dict) -> str:
    """Return the catalog min-to-max episode length, e.g. '2.5 到 6'."""
    durations = [
        float(ep["duration_min"])
        for season in catalog["seasons"]
        for ep in season["episodes"]
        if ep.get("duration_min") is not None
    ]
    if not durations:
        return "3"
    return f"{format_duration_min(min(durations))} 到 {format_duration_min(max(durations))}"


def catalog_episode_link_with_duration(catalog: dict, story_guides: dict, code: str) -> str:
    """Story link plus the catalog duration, for parent-facing recommendations."""
    title = catalog_episode_title(catalog, story_guides, code)
    duration = format_duration_min(catalog_episode_duration_min(catalog, code))
    return (
        f'<a href="/stories/{code.lower()}/">{escape(title)}</a>'
        f'（約 {duration} 分鐘）'
    )


def get_common_head_styles():
    """Return common CSS styles for all pages"""
    return '''
    @font-face {
      font-family: "Noto Serif TC";
      src: url("/assets/fonts/noto-serif-tc.woff2") format("woff2");
      font-weight: 400 700;
      font-style: normal;
      font-display: swap;
    }
    @font-face {
      font-family: "Noto Serif TC Fallback";
      src: local("Songti TC"), local("STSong"), local("PMingLiU"), local("Noto Serif CJK TC"), local("Times New Roman");
      size-adjust: 100%;
      ascent-override: 115.1%;
      descent-override: 28.6%;
      line-gap-override: 0%;
    }
    :root {
      --bg: #F7EAE8;
      --bg-card: #FFFBF8;
      --text: #4A2E22;
      --text-muted: #7A5B50;
      --primary: #8E3B46;
      --primary-fill: #8E3B46;
      --accent: #D4A55A;
      --rose-gold: #C08A7A;
      --rose-gold-light: #E2C8C0;
      --border: #E2C8C0;
      --shadow: rgba(74, 46, 34, 0.08);
      --card-text: #4A2E22;
      --cta-text: #FFFBF8;
      color-scheme: light;
    }
    @media (prefers-color-scheme: dark) {
      :root:not([data-theme="light"]) {
        --bg: #2A2024;
        --bg-card: #36292E;
        --text: #F7EAE8;
        --text-muted: #D4BEB8;
        --primary: #E8B4B8;
        --primary-fill: #A64956;
        --accent: #F2C46D;
        --rose-gold: #D9A08C;
        --rose-gold-light: #5A4A4F;
        --border: #5A4A4F;
        --shadow: rgba(0, 0, 0, 0.3);
        --card-text: #F7EAE8;
        --cta-text: #FFFBF8;
        color-scheme: dark;
      }
    }
    [data-theme="light"] {
      --bg: #F7EAE8;
      --bg-card: #FFFBF8;
      --text: #4A2E22;
      --text-muted: #7A5B50;
      --primary: #8E3B46;
      --primary-fill: #8E3B46;
      --accent: #D4A55A;
      --rose-gold: #C08A7A;
      --rose-gold-light: #E2C8C0;
      --border: #E2C8C0;
      --shadow: rgba(74, 46, 34, 0.08);
      --card-text: #4A2E22;
      --cta-text: #FFFBF8;
      color-scheme: light;
    }
    [data-theme="dark"] {
      --bg: #2A2024;
      --bg-card: #36292E;
      --text: #F7EAE8;
      --text-muted: #D4BEB8;
      --primary: #E8B4B8;
      --primary-fill: #A64956;
      --accent: #F2C46D;
      --rose-gold: #D9A08C;
      --rose-gold-light: #5A4A4F;
      --border: #5A4A4F;
      --shadow: rgba(0, 0, 0, 0.3);
      --card-text: #F7EAE8;
      --cta-text: #FFFBF8;
      color-scheme: dark;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html { font-size: 17px; -webkit-text-size-adjust: 100%; background: var(--bg); color: var(--text); }
    body {
      font-family: "Noto Sans TC", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.6;
      min-height: 100vh;
    }
    .subpage-topbar {
      max-width: 600px;
      margin: 0 auto;
      padding: 12px 16px 0;
      min-height: 56px;
      display: flex;
      justify-content: flex-end;
      align-items: center;
    }
    .theme-toggle {
      width: 44px;
      height: 44px;
      border: 2px solid var(--border);
      background: var(--bg-card);
      border-radius: 50%;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 2px 8px var(--shadow);
    }
    .theme-toggle:hover { border-color: var(--rose-gold); }
    .theme-toggle svg { width: 20px; height: 20px; fill: var(--text); }
    .theme-toggle .icon-moon { display: none; }
    [data-theme="dark"] .theme-toggle .icon-sun { display: none; }
    [data-theme="dark"] .theme-toggle .icon-moon { display: block; }
    [data-theme="light"] .theme-toggle .icon-sun { display: block; }
    [data-theme="light"] .theme-toggle .icon-moon { display: none; }
    @media (prefers-color-scheme: dark) {
      :root:not([data-theme="light"]) .theme-toggle .icon-sun { display: none; }
      :root:not([data-theme="light"]) .theme-toggle .icon-moon { display: block; }
    }
    .container { max-width: 600px; margin: 0 auto; padding: 0 16px; }
    h1, h2, h3 { font-family: "Noto Serif TC", "Noto Serif TC Fallback", serif; }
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
    .btn-primary { background: var(--primary-fill); color: var(--cta-text); }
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
      color: #4A2E22;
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
    .guide-nav {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 24px 0;
      padding: 16px;
      background: var(--bg-card);
      border-radius: 12px;
      border: 1px solid var(--border);
    }
    .guide-nav-title {
      width: 100%;
      font-size: 0.9rem;
      font-weight: 600;
      color: var(--primary);
      margin-bottom: 8px;
    }
    .guide-nav a {
      font-size: 0.85rem;
      padding: 6px 12px;
      border-radius: 6px;
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--card-text);
    }
    .guide-nav a:hover { border-color: var(--primary); text-decoration: none; }
    .guide-nav a.active { background: var(--primary-fill); color: var(--cta-text); border-color: var(--primary-fill); }
    .download-section {
      background: var(--bg-card);
      border: 2px solid var(--accent);
      border-radius: 16px;
      padding: 20px;
      margin: 24px 0;
      text-align: center;
    }
    .download-section picture {
      display: block;
    }
    .download-section img {
      width: 100%;
      max-width: 280px;
      height: auto;
      aspect-ratio: 4 / 5;
      border-radius: 12px;
      margin: 0 auto 16px;
      box-shadow: 0 4px 12px var(--shadow);
    }
    .tag-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 12px 0 4px;
    }
    .tag {
      font-size: 0.8rem;
      padding: 4px 10px;
      border-radius: 999px;
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--card-text);
    }
    .related-list {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .related-list a {
      display: block;
      padding: 10px 12px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      color: var(--card-text);
    }
    .related-list a:hover { border-color: var(--primary); text-decoration: none; }
    .section-title {
      font-size: 1rem;
      color: var(--primary);
      margin-bottom: 12px;
    }
    .listen-links { font-size: 0.85rem; margin-top: 8px; }
    .listen-links a { margin-right: 8px; }
    '''


def get_theme_boot_script():
    """Apply saved theme before first paint. Key and values match index.html."""
    return '''<script>
(function(){try{var s=localStorage.getItem('theme');if(s==='dark'||s==='light'){document.documentElement.setAttribute('data-theme',s);}}catch(e){}})();
</script>'''


def get_body_open():
    """Open body with a lightweight theme toggle matching index.html."""
    return '''<body>
  <div class="subpage-topbar">
    <button type="button" class="theme-toggle" aria-label="切換深淺色模式" onclick="toggleTheme()">
      <svg class="icon-sun" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 7c-2.76 0-5 2.24-5 5s2.24 5 5 5 5-2.24 5-5-2.24-5-5-5zM2 13h2c.55 0 1-.45 1-1s-.45-1-1-1H2c-.55 0-1 .45-1 1s.45 1 1 1zm18 0h2c.55 0 1-.45 1-1s-.45-1-1-1h-2c-.55 0-1 .45-1 1s.45 1 1 1zM11 2v2c0 .55.45 1 1 1s1-.45 1-1V2c0-.55-.45-1-1-1s-1 .45-1 1zm0 18v2c0 .55.45 1 1 1s1-.45 1-1v-2c0-.55-.45-1-1-1s-1 .45-1 1zM5.99 4.58a.996.996 0 00-1.41 0 .996.996 0 000 1.41l1.06 1.06c.39.39 1.03.39 1.41 0s.39-1.03 0-1.41L5.99 4.58zm12.37 12.37a.996.996 0 00-1.41 0 .996.996 0 000 1.41l1.06 1.06c.39.39 1.03.39 1.41 0a.996.996 0 000-1.41l-1.06-1.06zm1.06-10.96a.996.996 0 000-1.41.996.996 0 00-1.41 0l-1.06 1.06c-.39.39-.39 1.03 0 1.41s1.03.39 1.41 0l1.06-1.06zM7.05 18.36a.996.996 0 000-1.41.996.996 0 00-1.41 0l-1.06 1.06c-.39.39-.39 1.03 0 1.41s1.03.39 1.41 0l1.06-1.06z"/></svg>
      <svg class="icon-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 109 9c0-.46-.04-.92-.1-1.36a5.389 5.389 0 01-4.4 2.26 5.403 5.403 0 01-3.14-9.8c-.44-.06-.9-.1-1.36-.1z"/></svg>
    </button>
  </div>'''


def get_theme_toggle_script():
    """Theme toggle that writes the same localStorage key as index.html."""
    return '''<script>
function getPreferredTheme(){var s=localStorage.getItem('theme');if(s==='dark'||s==='light')return s;return window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}
function toggleTheme(){var c=document.documentElement.getAttribute('data-theme')||getPreferredTheme();var n=c==='dark'?'light':'dark';document.documentElement.setAttribute('data-theme',n);try{localStorage.setItem('theme',n);}catch(e){}}
</script>'''


def get_common_head(title: str, description: str, canonical: str, og_image: str = None, robots: str = None):
    """Generate common <head> content"""
    og_img = og_image or f"{OG_IMAGE_BASE}/home.png"
    robots_tag = f'\n  <meta name="robots" content="{escape(robots)}">' if robots else ""
    return f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  {get_theme_boot_script()}
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">{robots_tag}
  <link rel="canonical" href="{canonical}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{og_img}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:site_name" content="漂亮寶藏故事屋">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{escape(title)}">
  <meta name="twitter:description" content="{escape(description)}">
  <meta name="twitter:image" content="{og_img}">
  <meta name="theme-color" content="#2A2024" media="(prefers-color-scheme: dark)">
  <meta name="theme-color" content="#F7EAE8" media="(prefers-color-scheme: light)">
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Crect fill='%23F7EAE8' width='100' height='100' rx='20'/%3E%3Cpath d='M50 20 L57 43 L80 43 L62 56 L68 80 L50 66 L32 80 L38 56 L20 43 L43 43 Z' fill='%23C08A7A'/%3E%3C/svg%3E">
  <link rel="preload" href="/assets/fonts/noto-serif-tc.woff2" as="font" type="font/woff2" crossorigin>
  {get_ga4_snippet()}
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


def get_article_faqpage_jsonld(title: str, description: str, url: str, faqs: list) -> str:
    """Generate Article + FAQPage JSON-LD"""
    faq_items = []
    for faq in faqs:
        faq_items.append({
            "@type": "Question",
            "name": faq["q"],
            "acceptedAnswer": {
                "@type": "Answer",
                "text": re.sub(r"<[^>]+>", "", faq["a"])
            }
        })
    
    return json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "headline": title,
                "description": description,
                "url": url,
                "author": {"@type": "Organization", "name": "漂亮寶藏故事屋"},
                "publisher": {"@type": "Organization", "name": "漂亮寶藏故事屋"}
            },
            {
                "@type": "FAQPage",
                "mainEntity": faq_items
            }
        ]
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


def get_guide_nav_html(current_slug: str) -> str:
    """Generate navigation between all guide pages"""
    links = []
    for guide in ALL_GUIDES:
        active_class = ' class="active"' if guide["slug"] == current_slug else ''
        links.append(f'<a href="/guides/{guide["slug"]}/"{active_class}>{guide["name"]}</a>')
    
    return f'''
    <nav class="guide-nav">
      <div class="guide-nav-title">更多家長指南</div>
      {" ".join(links)}
    </nav>'''


def get_footer_nav(catalog: dict) -> str:
    """Generate footer navigation HTML"""
    guide_links = " ".join([f'<a href="/guides/{g["slug"]}/">{g["name"]}</a>' for g in ALL_GUIDES])
    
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
    <div class="footer-links" style="font-size:0.85rem;">
      {guide_links}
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


def get_season_collection_jsonld(season: dict, season_guide: dict, canonical: str) -> str:
    """Generate CollectionPage JSON-LD for a season page."""
    return json.dumps({
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": f"S{season['season']} {season['brand_zh']}｜漂亮寶藏故事屋",
        "description": season_guide.get("meta_description", ""),
        "url": canonical,
        "inLanguage": "zh-Hant-TW",
        "isPartOf": {"@type": "WebSite", "name": "漂亮寶藏故事屋", "url": SITE_URL + "/"},
        "about": {
            "@type": "PodcastSeason",
            "seasonNumber": season["season"],
            "name": f"第 {season['season']} 季：{season['brand_zh']}",
            "numberOfEpisodes": season["episode_count"],
        },
    }, ensure_ascii=False)


def generate_season_page(season: dict, catalog: dict, story_guides: dict, season_guides: dict, repo_root: Path):
    """Generate a season page with deepened co-reading copy."""
    season_num = season["season"]
    brand_zh = season["brand_zh"]
    brand_en = season["brand_en"]
    season_guide = season_guides.get(str(season_num), {})

    title = f"S{season_num} {brand_zh}｜漂亮寶藏故事屋"
    description = season_guide.get("meta_description") or (
        f"漂亮寶藏故事屋 S{season_num} {brand_zh}（{brand_en}）系列，共 {season['episode_count']} 集睡前故事，適合 3 到 6 歲孩子收聽。"
    )
    canonical = f"{SITE_URL}/seasons/s{season_num}/"
    og_image = f"{OG_IMAGE_BASE}/s{season_num}.png"

    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": f"S{season_num} {brand_zh}", "url": canonical}
    ]

    highlights = season_guide.get("highlights", {})
    episodes_html = ""
    highlight_list = ""
    for ep in season["episodes"]:
        code = ep["code"].lower()
        guide = story_guides.get(ep["code"], {})
        thumb_url = f"https://i.ytimg.com/vi/{ep['youtube_video_id']}/mqdefault.jpg"
        highlight = highlights.get(ep["code"]) or guide.get("season_highlight") or guide.get("synopsis", "")
        episodes_html += f'''
        <a href="/stories/{code}/" class="episode-link">
          <img src="{thumb_url}" alt="{escape(ep['title'])}" class="episode-thumb" width="320" height="180" loading="lazy" decoding="async">
          <div class="episode-info">
            <div class="episode-code">{ep['code']}</div>
            <div class="episode-title">{escape(ep['title'])}</div>
          </div>
        </a>'''
        highlight_list += f'''
        <li>
          <a href="/stories/{code}/">{escape(ep['code'])} {escape(ep['title'])}</a>
          ：{escape(highlight)}
        </li>'''

    podcast_buttons = ""
    if season_num < 5:
        podcast_buttons = f'''
        <a href="{catalog['links']['spotify_show']}" target="_blank" rel="noopener" class="btn btn-secondary">Spotify</a>
        <a href="{catalog['links']['apple_podcasts_tw']}" target="_blank" rel="noopener" class="btn btn-secondary">Apple Podcasts</a>'''

    html = f'''{get_common_head(title, description, canonical, og_image)}
{get_body_open()}
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; S{season_num} {brand_zh}
    </nav>

    <header class="page-header">
      <h1 class="page-title">S{season_num} {brand_zh}</h1>
      <p class="page-subtitle">{brand_en} 系列｜{season['episode_count']} 集｜共約 {season['total_minutes_approx']:.0f} 分鐘</p>
    </header>

    <div class="card">
      <h2 class="section-title">這一季在說什麼</h2>
      <p>{escape(season_guide.get("overview", ""))}</p>
      <div class="btn-group">
        <a href="{season['play_all_url']}" target="_blank" rel="noopener" class="btn btn-primary">整季連播 YouTube</a>
        {podcast_buttons}
      </div>
    </div>

    <section class="card" style="margin-top:16px;">
      <h2 class="section-title">適合誰、什麼時候聽</h2>
      <p>{escape(season_guide.get("who_fits", ""))}</p>
    </section>

    <section class="card" style="margin-top:16px;">
      <h2 class="section-title">怎麼陪孩子聽完這一季</h2>
      <p>{escape(season_guide.get("how_to_listen", ""))}</p>
    </section>

    <section>
      <h2 class="section-title" style="margin:24px 0 12px;">每一集的一句話重點</h2>
      <ol style="padding-left:20px;color:var(--card-text);">
        {highlight_list}
      </ol>
    </section>

    <section>
      <h2 class="section-title" style="margin:24px 0 12px;">全部單集</h2>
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
  <script type="application/ld+json">{get_season_collection_jsonld(season, season_guide, canonical)}</script>
  {get_theme_toggle_script()}
</body>
</html>'''

    output_dir = repo_root / "seasons" / f"s{season_num}"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def generate_episode_page(ep_data: dict, catalog_ep: dict, season: dict, catalog: dict, story_guides: dict, repo_root: Path):
    """Generate a deepened episode page with co-reading guidance and internal links."""
    code = ep_data["code"]
    code_lower = code.lower()
    season_num = ep_data["season"]
    lookup = episode_lookup(catalog)

    title = f"{ep_data['title']}｜S{season_num} {ep_data['brand_zh']}｜漂亮寶藏故事屋"
    description = ep_data.get("meta_description") or ep_data.get("synopsis", "")
    canonical = f"{SITE_URL}/stories/{code_lower}/"
    og_image = f"{OG_IMAGE_BASE}/s{season_num}.png"

    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": f"S{season_num} {ep_data['brand_zh']}", "url": f"{SITE_URL}/seasons/s{season_num}/"},
        {"name": ep_data["title"], "url": canonical}
    ]

    all_episodes = []
    for s in catalog["seasons"]:
        for e in s["episodes"]:
            all_episodes.append(e)

    current_idx = next((i for i, e in enumerate(all_episodes) if e["code"] == code), 0)
    prev_ep = all_episodes[current_idx - 1] if current_idx > 0 else None
    next_ep = all_episodes[current_idx + 1] if current_idx < len(all_episodes) - 1 else None

    tags = []
    for tag in ep_data.get("theme_tags", []):
        tags.append(f'<span class="tag">{escape(tag)}</span>')
    if ep_data.get("age_fit"):
        tags.append(f'<span class="tag">{escape(ep_data["age_fit"])}</span>')
    for scene in ep_data.get("listen_scenes", []):
        tags.append(f'<span class="tag">{escape(scene)}</span>')
    tags_html = "".join(tags)

    prompts = ep_data.get("bedtime_prompts", [])
    prompts_html = ""
    if prompts:
        prompts_li = "".join(f"<li>{escape(p)}</li>" for p in prompts)
        prompts_html = f'''
    <div class="bedtime-prompts">
      <div class="bedtime-title">睡前親子聊一聊</div>
      <ul>{prompts_li}</ul>
    </div>'''

    related_guides_html = ""
    for slug in ep_data.get("related_guides", [])[:3]:
        related_guides_html += f'<a href="/guides/{slug}/">{escape(guide_name(slug))}</a>'

    related_eps_html = ""
    for rel_code in ep_data.get("related_episodes", [])[:3]:
        rel_guide = story_guides.get(rel_code, {})
        rel_ep = lookup.get(rel_code, {})
        rel_title = rel_guide.get("title") or rel_ep.get("title") or rel_code
        related_eps_html += f'<a href="/stories/{rel_code.lower()}/">{escape(rel_code)} {escape(rel_title)}</a>'

    podcast_ready = catalog_ep.get("podcast_status", "").startswith("已上架")
    spotify_btn = f'<a href="{catalog["links"]["spotify_show"]}" target="_blank" rel="noopener" class="btn btn-secondary">Spotify</a>' if podcast_ready else ''
    apple_btn = f'<a href="{catalog_ep["apple_episode_url"]}" target="_blank" rel="noopener" class="btn btn-secondary">Apple Podcasts</a>' if catalog_ep.get("apple_episode_url") else ''

    prev_btn = f'<a href="/stories/{prev_ep["code"].lower()}/" class="nav-btn"><span class="nav-btn-label">上一集</span>{escape(prev_ep["title"])}</a>' if prev_ep else '<span></span>'
    next_btn = f'<a href="/stories/{next_ep["code"].lower()}/" class="nav-btn"><span class="nav-btn-label">下一集</span>{escape(next_ep["title"])}</a>' if next_ep else '<span></span>'

    video_id = catalog_ep["youtube_video_id"]
    full_summary = ep_data.get("full_summary") or ep_data.get("synopsis", "")
    parent_notes = ep_data.get("parent_notes", "")

    html = f'''{get_common_head(title, description, canonical, og_image)}
{get_body_open()}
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
        <img src="https://i.ytimg.com/vi/{video_id}/hqdefault.jpg" alt="{escape(ep_data['title'])} 影片縮圖" width="480" height="360" loading="lazy" decoding="async">
        <div class="play-btn"></div>
      </div>
    </div>

    <div class="meta-row">
      <span class="meta-item">約 {catalog_ep['duration_min']:.1f} 分鐘</span>
      <span class="meta-item">{escape(ep_data.get("age_fit", "適合 3 到 6 歲"))}</span>
      <span class="meta-item">{ep_data['brand_zh']} 系列</span>
    </div>

    <div class="btn-group">
      <a href="{catalog_ep['youtube_url']}" target="_blank" rel="noopener" class="btn btn-primary">YouTube</a>
      {spotify_btn}
      {apple_btn}
    </div>

    <section class="card" style="margin-top:24px;">
      <h2 class="section-title">完整故事摘要</h2>
      <p class="synopsis">{escape(full_summary)}</p>
    </section>

    <section class="card" style="margin-top:16px;">
      <h2 class="section-title">本集主題與適讀情境標籤</h2>
      <div class="tag-row">{tags_html}</div>
      <p style="margin-top:12px;">{escape(ep_data.get("synopsis", ""))}</p>
    </section>

    <section class="card" style="margin-top:16px;">
      <h2 class="section-title">家長共讀觀察與陪伴建議</h2>
      <p>{escape(parent_notes)}</p>
    </section>

    {prompts_html}

    <section class="card" style="margin-top:16px;">
      <h2 class="section-title">延伸閱讀指南</h2>
      <div class="related-list">
        {related_guides_html}
      </div>
    </section>

    <section class="card" style="margin-top:16px;">
      <h2 class="section-title">你可能也會喜歡的故事</h2>
      <div class="related-list">
        {related_eps_html}
      </div>
    </section>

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
  {get_theme_toggle_script()}
</body>
</html>'''

    output_dir = repo_root / "stories" / code_lower
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")

def generate_guide_bedtime_playlists(catalog: dict, story_guides: dict, repo_root: Path):
    """Generate bedtime playlists guide page"""
    title = "10 分鐘睡前故事組合推薦｜漂亮寶藏故事屋"
    description = "精選睡前故事組合，每組約 10 到 15 分鐘，並附上全部 33 集的故事介紹頁，讓孩子在溫暖的故事中安心入睡。"
    canonical = f"{SITE_URL}/guides/bedtime-playlists/"
    
    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": "睡前故事組合", "url": canonical}
    ]
    
    playlists_html = ""
    for playlist in catalog.get("bedtime_quick_start_sets", []):
        eps_links = []
        for code in playlist["episodes"]:
            guide = story_guides.get(code, {})
            eps_links.append(
                f'<a href="/stories/{code.lower()}/">{guide.get("title", code)}</a>'
                f'（<a href="{playlist["start_url"]}" target="_blank" rel="noopener">連播</a>）'
            )
        eps_str = "、".join(
            f'<a href="/stories/{code.lower()}/">{story_guides.get(code, {}).get("title", code)}</a>'
            for code in playlist["episodes"]
        )
        
        playlists_html += f'''
    <div class="playlist-card">
      <div class="playlist-title">{playlist["label"]}</div>
      <div class="playlist-info">共約 {playlist["minutes"]:.0f} 分鐘｜{len(playlist["episodes"])} 集</div>
      <div class="playlist-eps">{eps_str}</div>
      <a href="{playlist["start_url"]}" target="_blank" rel="noopener" class="btn btn-primary" style="width:100%;">用 YouTube 連播</a>
    </div>'''

    all_eps_html = ""
    for season in catalog["seasons"]:
        all_eps_html += f'<h3 style="font-size:0.95rem;color:var(--primary);margin:16px 0 8px;">S{season["season"]} {season["brand_zh"]}</h3><ul style="padding-left:20px;">'
        for ep in season["episodes"]:
            guide = story_guides.get(ep["code"], {})
            all_eps_html += f'<li><a href="/stories/{ep["code"].lower()}/">{escape(ep["code"])} {escape(guide.get("title", ep["title"]))}</a></li>'
        all_eps_html += "</ul>"

    faqs = [
        {"q": "睡前故事組合一次聽幾集比較好？", "a": "每組大約 10 到 15 分鐘。聽完一組後暫停，讓孩子慢慢安靜下來，不必把整季一次聽完。"},
        {"q": "為什麼有一組叫跨季補齊？", "a": "<a href=\"/stories/s1ep04/\">珠寶店裡的小豹</a>、<a href=\"/stories/s2ep04/\">海邊的鍊子寶藏</a>與<a href=\"/stories/s5ep01/\">知更鳥蛋的小藍盒</a>，原先沒有放進快速組。現在收在這一組，33 集都能從本頁找到故事介紹。"},
        {"q": "聽完可以去哪裡看共讀提問？", "a": "每一集標題都會連到故事介紹頁，頁內有完整摘要、適讀標籤與三個睡前親子提問。"},
        {"q": "睡前故事聽多久比較剛好？", "a": "本頁組合每組 3 到 4 集，大約 10 到 15 分鐘。聽完一組就暫停，讓房間安靜下來。若孩子還想聽，可以隔天再從喜歡的那一集繼續，不必一次聽完整季。"},
        {"q": "聽完一組還想繼續聽怎麼辦？", "a": "可以先停下來，問孩子今晚最記得哪一個畫面。若他還很有精神，隔天再聽下一組就好。睡前把「聽完就休息」說清楚，比一直加播更容易收心。"},
    ]
    faqs_html = "".join(
        f'<div class="faq-item"><div class="faq-q">{faq["q"]}</div><div class="faq-a">{faq["a"]}</div></div>'
        for faq in faqs
    )
    
    download_section = f'''
    <section class="download-section">
      <h2 style="font-size:1.1rem;color:var(--primary);margin-bottom:12px;">每週睡前故事表（可存手機）</h2>
      <picture>
        <source type="image/webp" srcset="/assets/bedtime-weekly-menu-280.webp 280w, /assets/bedtime-weekly-menu-560.webp 560w, /assets/bedtime-weekly-menu-840.webp 840w" sizes="280px">
        <img src="/assets/bedtime-weekly-menu.png" alt="每週睡前故事表" width="280" height="350" loading="lazy" decoding="async">
      </picture>
      <p style="font-size:0.9rem;color:var(--text-muted);margin-bottom:16px;">精選一週七天的故事，存到手機方便查看</p>
      <a href="/assets/bedtime-weekly-menu.png" download="漂亮寶藏故事屋_每週睡前故事表.png" class="btn btn-primary">下載每週睡前故事表</a>
    </section>'''
    
    html = f'''{get_common_head(title, description, canonical)}
{get_body_open()}
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; 睡前故事組合
    </nav>
    
    <header class="page-header">
      <h1 class="page-title">10 分鐘睡前故事組合推薦</h1>
      <p class="page-subtitle">每組 3-4 集、約 10-15 分鐘，聽完一組就能安心睡覺</p>
    </header>
    
    <section class="card">
      <p>今晚睡前要聽什麼？可以從下面的故事組合開始，每組約 10 到 15 分鐘。漂亮寶藏故事屋的每一集約 3 分鐘，點擊播放後會自動連播，聽完一組後暫停就好。每一集標題都會連到故事介紹與共讀提問。</p>
    </section>
    
    {get_guide_nav_html("bedtime-playlists")}
    
    <section class="guide-section">
      {playlists_html}
    </section>
    
    {download_section}

    <section class="guide-section">
      <h2>全部 33 集故事介紹</h2>
      <p style="margin-bottom:12px;">想先看摘要再播放時，可以從這裡進入每一集的介紹頁。</p>
      {all_eps_html}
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

    <section class="guide-section">
      <h2>常見問題</h2>
      {faqs_html}
    </section>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
  <script type="application/ld+json">{get_article_faqpage_jsonld(title, description, canonical, faqs)}</script>
  {get_theme_toggle_script()}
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
    
    sample_eps = ["S1EP01", "S2EP01", "S3EP01", "S4EP01", "S5EP01"]
    sample_links = []
    for code in sample_eps:
        guide = story_guides.get(code, {})
        sample_links.append(f'<a href="/stories/{code.lower()}/">{guide.get("title", code)}</a>')

    faqs = [
        {"q": "孩子聽不懂品牌名稱怎麼辦？", "a": "沒關係！故事重點是講述創辦人的故事和設計靈感，品牌名稱只是背景。孩子會記得<a href=\"/stories/s1ep01/\">會飛的手錶</a>、<a href=\"/stories/s2ep01/\">小馬的家</a>這些有趣的情節。"},
        {"q": "要按順序聽嗎？", "a": "每集都是獨立故事，可以隨意選擇。但同一季的最後一集通常是回顧，建議先聽其他集。"},
        {"q": "可以在哪裡聽？", "a": "YouTube、Spotify、Apple Podcasts 都有，選你習慣用的平台就好。第五季目前先在 YouTube 收聽。"},
        {"q": "適合幾歲的孩子？", "a": "主要設計給 3 到 6 歲的孩子，但 2 歲以上就能開始聽，小學低年級也還會喜歡。"},
        {"q": "孩子聽完故事還不想睡怎麼辦？", "a": "先把播放停下來，把燈光再調暗一點，用平靜的聲音說故事時間結束了。可以抱抱、拍拍背，或請孩子說一個最喜歡的畫面，然後就休息。若他還很興奮，隔天可以把聽故事的時間提前幾分鐘，讓身體有空檔慢慢安靜。"},
        {"q": "用 YouTube 播放還算無螢幕嗎？", "a": "可以。播放後把手機螢幕蓋起來、轉向牆壁，或把裝置放在孩子看不到的地方，讓他只聽聲音。若孩子一直想看畫面，第一到第四季也可以改用 Apple Podcasts 或 Spotify，比較容易維持只聽不看。"},
    ]
    
    html = f'''{get_common_head(title, description, canonical)}
{get_body_open()}
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; 無螢幕睡前指南
    </nav>
    
    <header class="page-header">
      <h1 class="page-title">3 到 6 歲無螢幕睡前故事指南</h1>
      <p class="page-subtitle">用聲音打造溫暖的睡前時光</p>
    </header>
    
    <section class="card">
      <p>不想讓孩子睡前看螢幕，可以聽什麼？漂亮寶藏故事屋每集約 3 分鐘，是用耳朵聽的故事。把手機螢幕蓋起來或放在旁邊，孩子閉上眼睛，也能聽完整個故事。</p>
      <h2 style="font-size:1rem;color:var(--primary);margin:16px 0 12px;">什麼是無螢幕故事時間？</h2>
      <p>漂亮寶藏故事屋的每一集都是約 3 分鐘的音訊故事，不需要看螢幕就能享受。把手機螢幕蓋起來或放在旁邊，讓孩子閉上眼睛，專注用耳朵聽故事。</p>
    </section>
    
    {get_guide_nav_html("screen-free-bedtime")}
    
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
      <div class="related-list">
        {' '.join(sample_links)}
      </div>
      <p style="margin-top:12px;"><a href="/guides/bedtime-playlists/">查看完整睡前故事組合</a></p>
    </section>
    
    <section class="guide-section">
      <h2>常見問題</h2>
      {''.join(f'<div class="faq-item"><div class="faq-q">{faq["q"]}</div><div class="faq-a">{faq["a"]}</div></div>' for faq in faqs)}
    </section>
    
    <div class="btn-group" style="justify-content:center;">
      <a href="{catalog['links']['youtube_channel']}" target="_blank" rel="noopener" class="btn btn-primary">YouTube 頻道</a>
      <a href="{catalog['links']['spotify_show']}" target="_blank" rel="noopener" class="btn btn-secondary">Spotify</a>
      <a href="{catalog['links']['apple_podcasts_tw']}" target="_blank" rel="noopener" class="btn btn-secondary">Apple Podcasts</a>
    </div>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
  <script type="application/ld+json">{get_article_faqpage_jsonld(title, description, canonical, faqs)}</script>
  {get_theme_toggle_script()}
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
    
    seasons_html = ""
    brand_descriptions = {
        1: "從會飛的手錶到紅色小盒子，講述路易卡地爾如何為飛行家朋友設計腕錶、三個手牽手的圓圈怎麼變成經典戒指、神祕時鐘的秘密藏在哪裡。",
        2: "從小馬的家到橘色盒子，講述愛馬仕從馬具店慢慢長大的故事，還有會唱歌的包包、公主最愛的包包是怎麼來的。",
        3: "從走路去巴黎的小男孩到輕輕的旅行包，講述 14 歲的路易威登如何徒步走到巴黎追夢，發明可以疊起來的平頂箱子。",
        4: "從戴帽子的小女孩到兩個 C，講述香奈兒可可小姐如何從做帽子開始，讓人穿上舒服的條紋衣，並做出 5 號香水與能背在肩上的包包。",
        5: "從知更鳥蛋的小藍盒開始，講述蒂芙尼如何用一個藍色小盒子，讓送禮變得更有儀式感。"
    }
    brand_story_links = {
        1: ["S1EP01", "S1EP02", "S1EP03", "S1EP08"],
        2: ["S2EP01", "S2EP02", "S2EP05", "S2EP06"],
        3: ["S3EP01", "S3EP02", "S3EP07"],
        4: ["S4EP01", "S4EP02", "S4EP04", "S4EP05", "S4EP07"],
        5: ["S5EP01"],
    }
    
    for season in catalog["seasons"]:
        s_num = season["season"]
        brand_zh = season["brand_zh"]
        brand_en = season["brand_en"]
        desc = brand_descriptions.get(s_num, "")
        story_links = "、".join(
            f'<a href="/stories/{code.lower()}/">{escape(story_guides.get(code, {}).get("title", code))}</a>'
            for code in brand_story_links.get(s_num, [])
        )
        
        seasons_html += f'''
    <div class="card">
      <h3 style="color:var(--primary);margin-bottom:8px;">S{s_num} {brand_zh}（{brand_en}）</h3>
      <p style="font-size:0.9rem;color:var(--text-muted);margin-bottom:12px;">{desc}</p>
      <p class="listen-links" style="margin-bottom:12px;">故事介紹：{story_links}</p>
      <div style="font-size:0.85rem;color:var(--text-muted);margin-bottom:12px;">{season['episode_count']} 集｜共約 {season['total_minutes_approx']:.0f} 分鐘</div>
      <a href="/seasons/s{s_num}/" class="btn btn-secondary" style="width:100%;">查看 S{s_num} 全部單集</a>
    </div>'''

    faqs = [
        {"q": "孩子需要先認識這些品牌嗎？", "a": "不需要。故事用孩子聽得懂的畫面，例如<a href=\"/stories/s1ep01/\">會飛的手錶</a>、<a href=\"/stories/s3ep01/\">走路去巴黎的小男孩</a>，讓他們先被情節吸引。"},
        {"q": "這些故事是在介紹商品嗎？", "a": "不是。故事說的是創辦人遇到的困難、友情與點子，讓孩子認識漂亮的東西是怎麼被想出來的。"},
        {"q": "第一次聽建議從哪一集開始？", "a": "可以從<a href=\"/stories/s1ep01/\">會飛的手錶</a>、<a href=\"/stories/s2ep01/\">小馬的家</a>或<a href=\"/stories/s3ep01/\">走路去巴黎的小男孩</a>開始，這三集情節清楚，也方便聽完一起聊。"},
        {"q": "聽完這些故事，孩子會不會吵著要買東西？", "a": "故事重點是創辦人怎麼想點子、怎麼幫助別人，不是介紹商品。聽完可以問孩子故事裡誰幫了誰，把話題留在情節和心意上。若孩子提到漂亮的東西，可以一起欣賞，不必答應購買。"},
    ]
    faqs_html = "".join(
        f'<div class="faq-item"><div class="faq-q">{faq["q"]}</div><div class="faq-a">{faq["a"]}</div></div>'
        for faq in faqs
    )
    
    html = f'''{get_common_head(title, description, canonical)}
{get_body_open()}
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
    
    {get_guide_nav_html("brand-history-for-kids")}
    
    <section class="guide-section">
      <h2>五季品牌故事</h2>
      {seasons_html}
    </section>
    
    <section class="guide-section">
      <h2>孩子會學到什麼？</h2>
      <ul style="padding-left:20px;color:var(--text-muted);">
        <li><strong style="color:var(--card-text);">解決問題的創意</strong>：飛行家的朋友想看時間，所以把錶戴上手腕。可先聽 <a href="/stories/s1ep01/">會飛的手錶</a></li>
        <li><strong style="color:var(--card-text);">堅持夢想的勇氣</strong>：14 歲的男孩走了很遠的路去巴黎追夢。可先聽 <a href="/stories/s3ep01/">走路去巴黎的小男孩</a></li>
        <li><strong style="color:var(--card-text);">簡單也能很美</strong>：三個圓圈、一朵白花、一個藍盒子都能成為經典。可聽 <a href="/stories/s1ep02/">三個手牽手的小圓圈</a>、<a href="/stories/s4ep06/">山茶花</a>、<a href="/stories/s5ep01/">知更鳥蛋的小藍盒</a></li>
        <li><strong style="color:var(--card-text);">舒服也能很自在</strong>：讓人跑跳也舒服的條紋衣。可先聽 <a href="/stories/s4ep02/">舒服的條紋衣</a></li>
      </ul>
    </section>

    <section class="guide-section">
      <h2>常見問題</h2>
      {faqs_html}
    </section>
    
    <div class="btn-group" style="justify-content:center;">
      <a href="/" class="btn btn-primary">回到首頁</a>
      <a href="/guides/bedtime-playlists/" class="btn btn-secondary">睡前故事組合</a>
    </div>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
  <script type="application/ld+json">{get_article_faqpage_jsonld(title, description, canonical, faqs)}</script>
  {get_theme_toggle_script()}
</body>
</html>'''
    
    output_dir = repo_root / "guides" / "brand-history-for-kids"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def generate_guide_3_year_old(catalog: dict, story_guides: dict, repo_root: Path):
    """Generate 3-year-old bedtime stories guide page"""
    title = "3 歲睡前故事推薦｜3 分鐘短篇睡前故事｜漂亮寶藏故事屋"
    description = "精選適合 3 歲孩子的睡前故事，每集約 3 分鐘的短篇故事，溫和的節奏與簡單的情節，幫助幼兒放鬆入睡。"
    canonical = f"{SITE_URL}/guides/3-year-old-bedtime-stories/"
    
    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": "3 歲睡前故事", "url": canonical}
    ]
    
    recommended_codes = ["S1EP01", "S1EP04", "S2EP05", "S3EP04", "S4EP06"]
    recommended_html = ""
    for code in recommended_codes:
        guide = story_guides.get(code, {})
        for season in catalog["seasons"]:
            for ep in season["episodes"]:
                if ep["code"] == code:
                    thumb_url = f"https://i.ytimg.com/vi/{ep['youtube_video_id']}/mqdefault.jpg"
                    recommended_html += f'''
        <a href="/stories/{code.lower()}/" class="episode-link">
          <img src="{thumb_url}" alt="{escape(guide.get('title', ep['title']))}" class="episode-thumb" width="320" height="180" loading="lazy" decoding="async">
          <div class="episode-info">
            <div class="episode-code">{code}｜約 {ep['duration_min']:.0f} 分鐘</div>
            <div class="episode-title">{escape(guide.get('title', ep['title']))}</div>
          </div>
        </a>'''
    
    faqs = [
        {"q": "3 歲的孩子聽得懂這些故事嗎？", "a": "我們的故事用簡單的詞彙和具體的畫面描述，像是<a href=\"/stories/s1ep01/\">會飛的手錶</a>、<a href=\"/stories/s2ep01/\">小馬的家</a>這樣的概念，3 歲孩子很容易理解和記住。"},
        {"q": "每集 3 分鐘會不會太短？", "a": "3 歲孩子的專注力約 5-10 分鐘，3 分鐘的短篇故事剛好能聽完整個情節，不會因為太長而分心或坐不住。"},
        {"q": "睡前應該聽幾集比較好？", "a": "建議從 1-2 集開始，觀察孩子的反應。如果孩子還想聽，可以慢慢增加到 3 集（約 10 分鐘）。"},
        {"q": "3 歲適合聽哪幾集？", "a": "建議從動物或簡單物品相關的故事開始，像是<a href=\"/stories/s1ep04/\">珠寶店裡的小豹</a>、<a href=\"/stories/s2ep01/\">小馬的家</a>、<a href=\"/stories/s4ep06/\">山茶花</a>等，情節溫和、節奏舒緩。"},
        {"q": "聽故事可以取代讀繪本嗎？", "a": "聽故事和讀繪本可以一起用，不必互相取代。繪本適合一起看圖、指著畫面慢慢聊；聽故事適合躺在床上、燈光調暗時用耳朵收心。有的晚上讀一本繪本，有的晚上聽一兩集，依孩子當天的精神來選就好。"},
        {"q": "3 歲可以聽比較長的那一集嗎？", "a": f"可以試試看，但不必勉強聽完。例如「{catalog_episode_title(catalog, story_guides, 'S1EP02')}」約 {episode_lookup(catalog)['S1EP02']['duration_min']:.0f} 分鐘，比多數集數稍長。若孩子中途想動，可以先停下來抱抱，隔天再聽。多數晚上從約 3 分鐘的短篇開始，會比較輕鬆。"},
    ]
    
    faqs_html = ""
    for faq in faqs:
        faqs_html += f'''
      <div class="faq-item">
        <div class="faq-q">{faq["q"]}</div>
        <div class="faq-a">{faq["a"]}</div>
      </div>'''
    
    html = f'''{get_common_head(title, description, canonical)}
{get_body_open()}
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; 3 歲睡前故事
    </nav>
    
    <header class="page-header">
      <h1 class="page-title">3 歲睡前故事推薦</h1>
      <p class="page-subtitle">3 分鐘短篇睡前故事，溫和節奏幫助幼兒入睡</p>
    </header>
    
    <section class="card">
      <p>3 歲的孩子開始喜歡聽故事，但專注力還在發展中。漂亮寶藏故事屋的每一集約 3 分鐘，用溫和的聲音、簡單的情節，幫助 3 歲孩子建立睡前聽故事的習慣。</p>
    </section>
    
    {get_guide_nav_html("3-year-old-bedtime-stories")}
    
    <section class="guide-section">
      <h2>3 歲適合聽哪幾集？</h2>
      <p style="margin-bottom:16px;">以下是我們特別推薦給 3 歲孩子的入門故事，節奏溫和、情節簡單：</p>
      <div class="episode-list">
        {recommended_html}
      </div>
    </section>
    
    <section class="guide-section">
      <h2>給 3 歲孩子家長的建議</h2>
      <div class="card">
        <ul style="padding-left:20px;color:var(--text-muted);">
          <li style="margin-bottom:8px;">睡前 10-15 分鐘開始播放，讓孩子躺在床上</li>
          <li style="margin-bottom:8px;">把螢幕蓋起來或轉向牆壁，專注用聽的</li>
          <li style="margin-bottom:8px;">聽完一集後問孩子「你最喜歡故事裡的什麼？」</li>
          <li style="margin-bottom:8px;">固定時間播放，幫助建立睡前儀式</li>
        </ul>
      </div>
    </section>
    
    <section class="guide-section">
      <h2>常見問題</h2>
      {faqs_html}
    </section>
    
    <div class="btn-group" style="justify-content:center;">
      <a href="/guides/bedtime-playlists/" class="btn btn-primary">查看睡前故事組合</a>
      <a href="{catalog['links']['youtube_channel']}" target="_blank" rel="noopener" class="btn btn-secondary">YouTube 頻道</a>
    </div>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
  <script type="application/ld+json">{get_article_faqpage_jsonld(title, description, canonical, faqs)}</script>
  {get_theme_toggle_script()}
</body>
</html>'''
    
    output_dir = repo_root / "guides" / "3-year-old-bedtime-stories"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def generate_guide_4_to_6(catalog: dict, story_guides: dict, repo_root: Path):
    """Generate 4-6 year old bedtime stories guide page"""
    title = "4 到 6 歲睡前故事推薦｜繁體中文短篇睡前故事｜漂亮寶藏故事屋"
    duration_span = catalog_duration_span_text(catalog)
    description = f"精選適合 4 歲、5 歲、6 歲孩子的繁體中文睡前故事，分齡推薦、每集約 {duration_span} 分鐘，幫助學齡前兒童在故事中學習與放鬆。"
    canonical = f"{SITE_URL}/guides/4-to-6-bedtime-stories/"
    
    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": "4 到 6 歲睡前故事", "url": canonical}
    ]
    
    age_recommendations = {
        4: {"codes": ["S1EP02", "S2EP02", "S3EP01"], "desc": "4 歲的孩子開始理解因果關係，推薦有簡單邏輯的故事"},
        5: {"codes": ["S1EP03", "S2EP07", "S4EP03"], "desc": "5 歲孩子好奇心旺盛，推薦有趣味知識的故事"},
        6: {"codes": ["S3EP03", "S4EP05", "S4EP07"], "desc": "6 歲孩子即將上小學，推薦有更多細節的故事"}
    }
    
    age_sections_html = ""
    for age, rec in age_recommendations.items():
        eps_html = ""
        for code in rec["codes"]:
            for season in catalog["seasons"]:
                for ep in season["episodes"]:
                    if ep["code"] == code:
                        episode_title = catalog_episode_title(catalog, story_guides, code)
                        duration = format_duration_min(ep.get("duration_min", 3))
                        eps_html += (
                            f'<a href="/stories/{code.lower()}/" class="btn btn-secondary" '
                            f'style="font-size:0.85rem;">{escape(episode_title)}（約 {duration} 分鐘）</a> '
                        )
        
        age_sections_html += f'''
    <div class="card">
      <h3 style="color:var(--primary);margin-bottom:8px;">{age} 歲睡前故事推薦</h3>
      <p style="font-size:0.9rem;color:var(--text-muted);margin-bottom:12px;">{rec["desc"]}</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        {eps_html}
      </div>
    </div>'''
    
    faqs = [
        {"q": "4 歲和 6 歲聽的故事有什麼不同？", "a": "4 歲適合節奏較慢、情節簡單的故事；6 歲可以聽有更多細節和小知識的故事。但每個孩子發展不同，可以讓孩子自己選喜歡的。"},
        {"q": "繁體中文的睡前故事有什麼好處？", "a": "繁體中文故事幫助孩子建立正確的語感和詞彙，睡前聽故事也是親子共讀的好時機。"},
        {"q": "每晚聽幾集比較好？", "a": "每集約 2.5 到 6 分鐘，多數大約 3 分鐘。睡前聽 3 到 4 集，大約 10 到 15 分鐘；若選到比較長的集數，2 到 3 集也可能接近這個長度。可以搭配睡前故事組合自動連播。"},
        {"q": "4 歲和 6 歲可以聽同一集嗎？", "a": "可以。同一集對不同年齡的孩子，聽進去的重點會不一樣。4 歲可能先記住畫面和聲音，6 歲比較能說出事情為什麼發生。讓孩子選喜歡的集數，比硬性分開聽更輕鬆。"},
    ]
    
    faqs_html = ""
    for faq in faqs:
        faqs_html += f'''
      <div class="faq-item">
        <div class="faq-q">{faq["q"]}</div>
        <div class="faq-a">{faq["a"]}</div>
      </div>'''
    
    rec_4 = "、".join(catalog_episode_link_with_duration(catalog, story_guides, code) for code in age_recommendations[4]["codes"][:2])
    rec_5 = "、".join(catalog_episode_link_with_duration(catalog, story_guides, code) for code in age_recommendations[5]["codes"][:2])
    rec_6 = "、".join(catalog_episode_link_with_duration(catalog, story_guides, code) for code in age_recommendations[6]["codes"][:2])

    html = f'''{get_common_head(title, description, canonical)}
{get_body_open()}
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; 4 到 6 歲睡前故事
    </nav>
    
    <header class="page-header">
      <h1 class="page-title">4 到 6 歲睡前故事推薦</h1>
      <p class="page-subtitle">繁體中文短篇睡前故事，分齡推薦</p>
    </header>
    
    <section class="card">
      <p>4 到 6 歲的孩子適合聽哪些睡前故事？漂亮寶藏故事屋準備了繁體中文短篇故事，每集約 {duration_span} 分鐘，並依 4 歲、5 歲、6 歲分別推薦。4 歲可以先聽{rec_4}；5 歲可以聽{rec_5}；6 歲可以聽{rec_6}。</p>
      <p style="margin-top:12px;">4 到 6 歲是孩子語言發展和想像力蓬勃的階段。漂亮寶藏故事屋的繁體中文短篇故事，用真實的歷史故事啟發孩子的好奇心，每集約 {duration_span} 分鐘，睡前可以依孩子當天的精神挑一集合適長度的來聽。</p>
    </section>
    
    {get_guide_nav_html("4-to-6-bedtime-stories")}
    
    <section class="guide-section">
      <h2>分齡推薦故事</h2>
      {age_sections_html}
    </section>
    
    <section class="guide-section">
      <h2>常見問題</h2>
      {faqs_html}
    </section>
    
    <div class="btn-group" style="justify-content:center;">
      <a href="/guides/bedtime-playlists/" class="btn btn-primary">查看睡前故事組合</a>
      <a href="{catalog['links']['apple_podcasts_tw']}" target="_blank" rel="noopener" class="btn btn-secondary">Apple Podcasts</a>
    </div>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
  <script type="application/ld+json">{get_article_faqpage_jsonld(title, description, canonical, faqs)}</script>
  {get_theme_toggle_script()}
</body>
</html>'''
    
    output_dir = repo_root / "guides" / "4-to-6-bedtime-stories"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def generate_guide_car_ride(catalog: dict, story_guides: dict, repo_root: Path):
    """Generate car ride kids stories guide page"""
    title = "搭車聽的兒童故事｜坐車聽的故事清單｜漂亮寶藏故事屋"
    description = "長途車程不給手機的兒童故事清單，適合搭車聽的 3 分鐘音訊故事，讓孩子在車上不無聊、不暈車、不看螢幕。"
    canonical = f"{SITE_URL}/guides/car-ride-kids-stories/"
    
    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": "搭車聽的故事", "url": canonical}
    ]
    
    playlists_html = ""
    for playlist in catalog.get("bedtime_quick_start_sets", []):
        item_bits = []
        for code in playlist["episodes"]:
            guide = story_guides.get(code, {})
            title_text = guide.get("title", code)
            item_bits.append(
                f'<a href="/stories/{code.lower()}/">{escape(title_text)}</a>'
                f'｜<a href="{playlist["start_url"]}" target="_blank" rel="noopener">車上連播</a>'
            )
        eps_str = "<br>".join(item_bits)
        
        playlists_html += f'''
    <div class="playlist-card">
      <div class="playlist-title">{playlist["label"]}</div>
      <div class="playlist-info">共約 {playlist["minutes"]:.0f} 分鐘｜{len(playlist["episodes"])} 集</div>
      <div class="playlist-eps">{eps_str}</div>
      <a href="{playlist["start_url"]}" target="_blank" rel="noopener" class="btn btn-primary" style="width:100%;">用 YouTube 連播</a>
    </div>'''
    
    faqs = [
        {"q": "搭車聽故事會暈車嗎？", "a": "聽音訊故事比看螢幕更不容易暈車！因為不需要盯著螢幕，眼睛可以看窗外或閉上，大幅減少暈車機率。"},
        {"q": "搭長途車不給手機，孩子會吵嗎？", "a": "試試看用藍牙音響播放故事，讓全車一起聽。故事每集 3 分鐘，節奏剛好，孩子通常會專心聽完。"},
        {"q": "適合在餐廳等餐時聽嗎？", "a": "當然可以！用耳機或小聲播放，讓孩子在等餐時專心聽故事，比給手機看影片更能減少螢幕時間。"},
        {"q": "短程搭車也適合聽故事嗎？", "a": "適合。一集約 3 分鐘，短程也可以聽完一集。出發前先選好要聽的故事，上車後再播放，孩子比較容易安靜坐著。到站後若故事還沒聽完，可以先暫停，下次再從同一集繼續。"},
    ]
    
    faqs_html = ""
    for faq in faqs:
        faqs_html += f'''
      <div class="faq-item">
        <div class="faq-q">{faq["q"]}</div>
        <div class="faq-a">{faq["a"]}</div>
      </div>'''
    
    html = f'''{get_common_head(title, description, canonical)}
{get_body_open()}
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; 搭車聽的故事
    </nav>
    
    <header class="page-header">
      <h1 class="page-title">搭車聽的兒童故事</h1>
      <p class="page-subtitle">長途車程不給手機的兒童故事清單</p>
    </header>
    
    <section class="card">
      <p>長途車程、等餐、旅行途中，孩子常常喊無聊想看手機。漂亮寶藏故事屋的音訊故事是最佳替代方案：不需要螢幕、不會暈車、每集 3 分鐘剛好適合車上聽。</p>
    </section>
    
    {get_guide_nav_html("car-ride-kids-stories")}
    
    <section class="guide-section">
      <h2>坐車聽的故事推薦組合</h2>
      <p style="margin-bottom:16px;">以下每組約 10 到 15 分鐘，適合一段車程。每一集都附上故事介紹頁與車上連播連結：</p>
      {playlists_html}
    </section>
    
    <section class="guide-section">
      <h2>車上聽故事的小技巧</h2>
      <div class="card">
        <ul style="padding-left:20px;color:var(--text-muted);">
          <li style="margin-bottom:8px;">用藍牙連接車上音響，全車一起聽更有氣氛</li>
          <li style="margin-bottom:8px;">出發前先下載到手機，避免山區沒網路</li>
          <li style="margin-bottom:8px;">準備一組「車上專用」的故事，增加期待感</li>
          <li style="margin-bottom:8px;">聽完問孩子「剛才故事裡發生什麼事？」促進對話</li>
        </ul>
      </div>
    </section>
    
    <section class="guide-section">
      <h2>常見問題</h2>
      {faqs_html}
    </section>
    
    <div class="btn-group" style="justify-content:center;">
      <a href="{catalog['links']['spotify_show']}" target="_blank" rel="noopener" class="btn btn-primary">Spotify（可離線下載）</a>
      <a href="{catalog['links']['apple_podcasts_tw']}" target="_blank" rel="noopener" class="btn btn-secondary">Apple Podcasts</a>
    </div>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
  <script type="application/ld+json">{get_article_faqpage_jsonld(title, description, canonical, faqs)}</script>
  {get_theme_toggle_script()}
</body>
</html>'''
    
    output_dir = repo_root / "guides" / "car-ride-kids-stories"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def generate_guide_kids_podcast(catalog: dict, story_guides: dict, repo_root: Path):
    """Generate kids podcast 3-6 guide page"""
    title = "3 到 6 歲兒童 Podcast 推薦｜睡前 10 分鐘收心儀式｜漂亮寶藏故事屋"
    description = "幼兒 Podcast 繁體中文推薦，教你如何用 3 集故事組成 10 分鐘的睡前收心儀式，在 Apple Podcasts、Spotify、YouTube 收聽。"
    canonical = f"{SITE_URL}/guides/kids-podcast-3-to-6/"
    
    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": "幼兒 Podcast 推薦", "url": canonical}
    ]
    
    routine_html = ""
    routine_sets = [
        {"label": "第一組：入門組合", "codes": ["S1EP01", "S1EP04", "S1EP05"], "time": "約 11 分鐘"},
        {"label": "第二組：動物主題", "codes": ["S1EP04", "S2EP01", "S2EP07"], "time": "約 11 分鐘"},
        {"label": "第三組：創意發明", "codes": ["S1EP01", "S3EP02", "S4EP05"], "time": "約 10 分鐘"},
    ]
    
    for routine in routine_sets:
        eps_html = ""
        for code in routine["codes"]:
            guide = story_guides.get(code, {})
            eps_html += f'<a href="/stories/{code.lower()}/">{guide.get("title", code)}</a>、'
        eps_html = eps_html.rstrip("、")
        
        routine_html += f'''
    <div class="card">
      <div style="font-weight:600;color:var(--primary);margin-bottom:8px;">{routine["label"]}（{routine["time"]}）</div>
      <p style="font-size:0.9rem;color:var(--card-text);">{eps_html}</p>
    </div>'''
    
    faqs = [
        {"q": "什麼是睡前 10 分鐘收心儀式？", "a": "在固定時間播放 3 集故事（約 10 分鐘），讓孩子從興奮的狀態慢慢平靜下來，建立「聽完故事就睡覺」的習慣。"},
        {"q": "幼兒 Podcast 和 YouTube 有什麼不同？", "a": "Podcast 是純音訊，沒有螢幕吸引孩子。在 Apple Podcasts 或 Spotify 播放時，可以把手機放旁邊或螢幕蓋起來。"},
        {"q": "推薦用哪個 App 聽？", "a": "Apple Podcasts 和 Spotify 都有漂亮寶藏故事屋，選你平常用的就好。兩個 App 都可以設定睡眠定時器。"},
        {"q": "如何設定睡眠定時器？", "a": "在 Apple Podcasts 點右上角月亮圖示，選擇「播完此集時」；Spotify 點右上角月亮圖示選擇「播完此集時停止」。"},
        {"q": "第五季可以在 Podcast 聽嗎？", "a": "第五季目前先在 YouTube 收聽。第一到第四季可以在 Apple Podcasts、Spotify 和 YouTube 聽。若今晚想聽第五季，請到 YouTube 播放，並把螢幕蓋起來，讓孩子用耳朵聽。"},
    ]
    
    faqs_html = ""
    for faq in faqs:
        faqs_html += f'''
      <div class="faq-item">
        <div class="faq-q">{faq["q"]}</div>
        <div class="faq-a">{faq["a"]}</div>
      </div>'''
    
    html = f'''{get_common_head(title, description, canonical)}
{get_body_open()}
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; 幼兒 Podcast 推薦
    </nav>
    
    <header class="page-header">
      <h1 class="page-title">3 到 6 歲兒童 Podcast 推薦</h1>
      <p class="page-subtitle">睡前 10 分鐘收心儀式，幼兒繁體中文 Podcast</p>
    </header>
    
    <section class="card">
      <p>漂亮寶藏故事屋是專為 3 到 6 歲孩子設計的繁體中文 Podcast。每集約 3 分鐘，組合 3 集剛好 10 分鐘，是最佳的睡前收心儀式長度。</p>
    </section>
    
    {get_guide_nav_html("kids-podcast-3-to-6")}
    
    <section class="guide-section">
      <h2>睡前 10 分鐘收心儀式組合</h2>
      <p style="margin-bottom:16px;">以下是我們推薦的 3 集組合，每組約 10 分鐘：</p>
      {routine_html}
    </section>
    
    <section class="guide-section">
      <h2>在哪裡聽？</h2>
      <div style="display:grid;gap:12px;">
        <a href="{catalog['links']['apple_podcasts_tw']}" target="_blank" rel="noopener" class="btn btn-primary" style="width:100%;">Apple Podcasts</a>
        <a href="{catalog['links']['spotify_show']}" target="_blank" rel="noopener" class="btn btn-secondary" style="width:100%;">Spotify</a>
        <a href="{catalog['links']['youtube_channel']}" target="_blank" rel="noopener" class="btn btn-secondary" style="width:100%;">YouTube（有畫面）</a>
      </div>
    </section>
    
    <section class="guide-section">
      <h2>常見問題</h2>
      {faqs_html}
    </section>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
  <script type="application/ld+json">{get_article_faqpage_jsonld(title, description, canonical, faqs)}</script>
  {get_theme_toggle_script()}
</body>
</html>'''
    
    output_dir = repo_root / "guides" / "kids-podcast-3-to-6"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def generate_guide_history_biography(catalog: dict, story_guides: dict, repo_root: Path):
    """Generate kids history biography stories guide page"""
    title = "給小孩聽的歷史故事｜兒童人物傳記故事｜漂亮寶藏故事屋"
    description = "幼兒歷史故事推薦，用卡地亞、愛馬仕、路易威登、香奈兒、蒂芙尼真實創辦人的故事，啟發 3-6 歲孩子的好奇心與毅力。"
    canonical = f"{SITE_URL}/guides/kids-history-biography-stories/"
    
    breadcrumb_items = [
        {"name": "首頁", "url": SITE_URL},
        {"name": "兒童歷史人物故事", "url": canonical}
    ]
    
    founders_html = ""
    founders = [
        {"season": 1, "brand": "卡地亞", "person": "路易卡地爾", "story": "會飛的手錶", "code": "S1EP01", "lesson": "為朋友解決問題，發明了腕錶"},
        {"season": 2, "brand": "愛馬仕", "person": "提耶里愛馬仕", "story": "小馬的家", "code": "S2EP01", "lesson": "從做馬具開始，一針一針建立百年品牌"},
        {"season": 3, "brand": "路易威登", "person": "路易威登", "story": "走路去巴黎的小男孩", "code": "S3EP01", "lesson": "14 歲走 400 公里追夢，永不放棄"},
        {"season": 4, "brand": "香奈兒", "person": "可可香奈兒", "story": "戴帽子的小女孩", "code": "S4EP01", "lesson": "從做帽子開始，改變女性穿著的歷史"},
        {"season": 5, "brand": "蒂芙尼", "person": "查爾斯蒂芙尼", "story": "知更鳥蛋的小藍盒", "code": "S5EP01", "lesson": "用一個藍色小盒子，創造送禮的儀式感"},
    ]
    
    for f in founders:
        founders_html += f'''
    <div class="card">
      <h3 style="color:var(--primary);margin-bottom:4px;">S{f["season"]} {f["brand"]}：{f["person"]}</h3>
      <p style="font-size:0.9rem;color:var(--text-muted);margin-bottom:8px;">{f["lesson"]}</p>
      <a href="/stories/{f["code"].lower()}/" class="btn btn-secondary" style="font-size:0.85rem;">聽「{f["story"]}」</a>
    </div>'''
    
    faqs = [
        {"q": "給小孩聽的歷史故事會不會太難？", "a": "我們把真實歷史改編成孩子聽得懂的故事，用<a href=\"/stories/s1ep01/\">會飛的手錶</a>、<a href=\"/stories/s3ep01/\">走路去巴黎的小男孩</a>這樣的標題，讓孩子先被故事吸引，自然學到歷史。"},
        {"q": "孩子能從這些故事學到什麼？", "a": "每個創辦人都展現了不同的品格：解決問題的創意、堅持夢想的勇氣、簡單也能很美的道理。這些價值觀會在故事中自然傳遞。"},
        {"q": "為什麼選這些品牌的故事？", "a": "這五個品牌都有超過百年歷史，創辦人的故事經過時間驗證，而且每個故事都有具體的物品（手錶、包包、箱子）讓孩子容易理解和記憶。"},
        {"q": "幼兒歷史故事推薦從哪一季開始？", "a": "建議從 S1 卡地亞或 S3 路易威登開始，前者有<a href=\"/stories/s1ep01/\">會飛的手錶</a>、<a href=\"/stories/s1ep03/\">會魔法的神奇時鐘</a>等有趣元素，後者講述 14 歲男孩追夢的勵志故事。"},
        {"q": "聽完要不要考孩子記住人名和年代？", "a": "不必考試。孩子能說出故事裡發生什麼事，或記得一個畫面，就很好。人名和年代可以之後慢慢補。睡前把氣氛放輕鬆，比記住細節更重要。"},
    ]
    
    faqs_html = ""
    for faq in faqs:
        faqs_html += f'''
      <div class="faq-item">
        <div class="faq-q">{faq["q"]}</div>
        <div class="faq-a">{faq["a"]}</div>
      </div>'''
    
    html = f'''{get_common_head(title, description, canonical)}
{get_body_open()}
  <main class="container">
    <nav class="breadcrumb" aria-label="麵包屑導航">
      <a href="/">首頁</a> &gt; 兒童歷史人物故事
    </nav>
    
    <header class="page-header">
      <h1 class="page-title">給小孩聽的歷史故事</h1>
      <p class="page-subtitle">兒童人物傳記故事，啟發好奇心與毅力</p>
    </header>
    
    <section class="card">
      <p>有沒有給小孩聽的歷史人物故事？有。漂亮寶藏故事屋用五個經典品牌創辦人的真實歷史，改編成 3-6 歲孩子聽得懂的睡前故事。每個故事都展現創辦人如何從零開始、解決問題、堅持夢想，讓孩子在聽故事的同時學習這些可貴的品格。</p>
    </section>
    
    {get_guide_nav_html("kids-history-biography-stories")}
    
    <section class="guide-section">
      <h2>五位創辦人的故事</h2>
      {founders_html}
    </section>
    
    <section class="guide-section">
      <h2>常見問題</h2>
      {faqs_html}
    </section>
    
    <div class="btn-group" style="justify-content:center;">
      <a href="/guides/brand-history-for-kids/" class="btn btn-primary">查看五季品牌故事</a>
      <a href="{catalog['links']['youtube_channel']}" target="_blank" rel="noopener" class="btn btn-secondary">YouTube 頻道</a>
    </div>
  </main>
  
  {get_footer_nav(catalog)}
  
  <script type="application/ld+json">{get_breadcrumb_jsonld(breadcrumb_items)}</script>
  <script type="application/ld+json">{get_article_faqpage_jsonld(title, description, canonical, faqs)}</script>
  {get_theme_toggle_script()}
</body>
</html>'''
    
    output_dir = repo_root / "guides" / "kids-history-biography-stories"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def generate_404_page(catalog: dict, repo_root: Path):
    """Generate a themed 404 page so Cloudflare Pages can return a real 404."""
    title = "找不到這個頁面｜漂亮寶藏故事屋"
    description = "這個網址目前沒有對應的故事頁。你可以回到首頁、第一季卡地亞，或睡前故事組合，繼續陪孩子聽故事。"
    canonical = f"{SITE_URL}/404.html"
    html = f'''{get_common_head(title, description, canonical, robots="noindex, follow")}
{get_body_open()}
  <main class="container">
    <header class="page-header">
      <h1 class="page-title">找不到這個頁面</h1>
      <p class="page-subtitle">這個網址目前沒有對應的故事</p>
    </header>
    <section class="card">
      <p>也許連結已經更新，或是網址打錯了一個字。沒關係，故事還在。你可以從下面三個地方重新出發，陪孩子聽一集三分鐘左右的睡前小故事。</p>
      <div class="btn-group">
        <a href="/" class="btn btn-primary">回到首頁</a>
        <a href="/seasons/s1/" class="btn btn-secondary">第一季卡地亞</a>
        <a href="/guides/bedtime-playlists/" class="btn btn-secondary">睡前故事組合</a>
      </div>
    </section>
  </main>
  {get_footer_nav(catalog)}
  {get_theme_toggle_script()}
</body>
</html>'''
    (repo_root / "404.html").write_text(html, encoding="utf-8")


def generate_sitemap(catalog: dict, repo_root: Path):
    """Generate sitemap.xml with 47 HTML URLs"""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    urls = [
        {"loc": SITE_URL + "/", "priority": "1.0", "changefreq": "weekly"},
    ]
    
    for season in catalog["seasons"]:
        urls.append({
            "loc": f"{SITE_URL}/seasons/s{season['season']}/",
            "priority": "0.8",
            "changefreq": "monthly"
        })
    
    for season in catalog["seasons"]:
        for ep in season["episodes"]:
            urls.append({
                "loc": f"{SITE_URL}/stories/{ep['code'].lower()}/",
                "priority": "0.7",
                "changefreq": "monthly"
            })
    
    for guide in ALL_GUIDES:
        urls.append({
            "loc": f"{SITE_URL}/guides/{guide['slug']}/",
            "priority": "0.6",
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
    return len(urls)


def generate_llms_txt(catalog: dict, story_guides: dict, repo_root: Path):
    """Generate llms.txt and llms-full.txt"""
    brand = catalog["brand"]
    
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


YT_ICON = '<svg viewBox="0 0 24 24"><path d="M19.615 3.184c-3.604-.246-11.631-.245-15.23 0-3.897.266-4.356 2.62-4.385 8.816.029 6.185.484 8.549 4.385 8.816 3.6.245 11.626.246 15.23 0 3.897-.266 4.356-2.62 4.385-8.816-.029-6.185-.484-8.549-4.385-8.816zm-10.615 12.816v-8l8 3.993-8 4.007z"/></svg>'
SPOTIFY_ICON = '<svg viewBox="0 0 24 24"><path d="M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.521 17.34c-.24.359-.66.48-1.021.24-2.82-1.74-6.36-2.101-10.561-1.141-.418.122-.779-.179-.899-.539-.12-.421.18-.78.54-.9 4.56-1.021 8.52-.6 11.64 1.32.42.18.479.659.301 1.02zm1.44-3.3c-.301.42-.841.6-1.262.3-3.239-1.98-8.159-2.58-11.939-1.38-.479.12-1.02-.12-1.14-.6-.12-.48.12-1.021.6-1.141C9.6 9.9 15 10.561 18.72 12.84c.361.181.54.78.241 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.301c-.6.179-1.2-.181-1.38-.721-.18-.601.18-1.2.72-1.381 4.26-1.26 11.28-1.02 15.721 1.621.539.3.719 1.02.419 1.56-.299.421-1.02.599-1.559.3z"/></svg>'
APPLE_ICON = '<svg viewBox="0 0 24 24"><path d="M5.34 0A5.328 5.328 0 000 5.34v13.32A5.328 5.328 0 005.34 24h13.32A5.328 5.328 0 0024 18.66V5.34A5.328 5.328 0 0018.66 0H5.34zm6.525 2.568c2.336 0 4.448.902 6.056 2.587 1.224 1.272 1.912 2.619 2.264 4.392.12.59.12 2.2.007 2.864-.36 2.07-1.2 3.73-2.6 5.136-1.608 1.608-3.504 2.47-5.735 2.616-1.368.096-2.639-.12-3.86-.65-.637-.277-1.6-.837-1.743-.977-.09-.096-.03-.264.18-.528.36-.45.47-.525.636-.45.084.037.503.233.924.425 1.4.645 2.747.9 4.272.78 1.656-.12 3.07-.69 4.356-1.746 1.056-.87 1.86-2.024 2.3-3.322.26-.764.4-1.5.436-2.396.08-1.903-.48-3.636-1.64-5.075-1.308-1.616-3.14-2.61-5.206-2.82-.48-.048-1.464-.024-1.952.048-1.344.204-2.556.684-3.6 1.428-.336.236-.412.258-.528.168-.36-.264-.48-.398-.396-.535.168-.264 1.116-.996 1.86-1.428 1.68-.985 3.6-1.49 5.472-1.46.312.004.608.016.797.034z"/></svg>'
PLAY_ICON = '<svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>'
SPARKLE_ICON = '<svg class="sparkle-icon" viewBox="0 0 24 24" style="width:16px;height:16px;fill:var(--accent)"><path d="M12 2L14.4 9.6L22 12L14.4 14.4L12 22L9.6 14.4L2 12L9.6 9.6L12 2Z"/></svg>'


def taipei_day_of_year() -> int:
    """Match the homepage JS day-of-year calculation in Asia/Taipei."""
    now = datetime.now(timezone.utc).astimezone(__import__("zoneinfo").ZoneInfo("Asia/Taipei"))
    start = datetime(now.year, 1, 1, tzinfo=now.tzinfo)
    return (now.date() - start.date()).days + 1


def render_home_hero_html(catalog: dict) -> str:
    sets = catalog.get("bedtime_quick_start_sets") or []
    if not sets:
        return '<div class="loading">載入中...</div>'
    set_index = taipei_day_of_year() % len(sets)
    current = sets[set_index]
    duration_text = round(current["minutes"])
    titles = "、".join(escape(t) for t in current.get("titles", []))
    return f'''
        <div class="hero-divider">
          <div class="hero-divider-line"></div>
          {SPARKLE_ICON}
          <div class="hero-divider-line"></div>
        </div>
        <div class="hero-label">今晚的睡前故事</div>
        <div class="hero-title">今晚的睡前故事｜約 {duration_text} 分鐘</div>
        <div class="hero-set-name">{escape(current["label"])}</div>
        <div class="hero-episodes">{titles}</div>
        <div class="hero-duration">共約 {current["minutes"]:.1f} 分鐘</div>
        <div class="hero-buttons">
          <a href="{escape(current["start_url"])}" target="_blank" rel="noopener" class="btn-primary">
            {PLAY_ICON}
            用 YouTube 播放
          </a>
          <div class="hero-secondary-buttons">
            <a href="{escape(catalog["links"]["spotify_show"])}" target="_blank" rel="noopener" class="btn-secondary">
              <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><path d="M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.521 17.34c-.24.359-.66.48-1.021.24-2.82-1.74-6.36-2.101-10.561-1.141-.418.122-.779-.179-.899-.539-.12-.421.18-.78.54-.9 4.56-1.021 8.52-.6 11.64 1.32.42.18.479.659.301 1.02zm1.44-3.3c-.301.42-.841.6-1.262.3-3.239-1.98-8.159-2.58-11.939-1.38-.479.12-1.02-.12-1.14-.6-.12-.48.12-1.021.6-1.141C9.6 9.9 15 10.561 18.72 12.84c.361.181.54.78.241 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.301c-.6.179-1.2-.181-1.38-.721-.18-.601.18-1.2.72-1.381 4.26-1.26 11.28-1.02 15.721 1.621.539.3.719 1.02.419 1.56-.299.421-1.02.599-1.559.3z"/></svg>
              用 Spotify 聽
            </a>
            <a href="{escape(catalog["links"]["apple_podcasts_tw"])}" target="_blank" rel="noopener" class="btn-secondary">
              <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><path d="M5.34 0A5.328 5.328 0 000 5.34v13.32A5.328 5.328 0 005.34 24h13.32A5.328 5.328 0 0024 18.66V5.34A5.328 5.328 0 0018.66 0H5.34zm6.525 2.568c2.336 0 4.448.902 6.056 2.587 1.224 1.272 1.912 2.619 2.264 4.392.12.59.12 2.2.007 2.864-.36 2.07-1.2 3.73-2.6 5.136-1.608 1.608-3.504 2.47-5.735 2.616-1.368.096-2.639-.12-3.86-.65-.637-.277-1.6-.837-1.743-.977-.09-.096-.03-.264.18-.528.36-.45.47-.525.636-.45.084.037.503.233.924.425 1.4.645 2.747.9 4.272.78 1.656-.12 3.07-.69 4.356-1.746 1.056-.87 1.86-2.024 2.3-3.322.26-.764.4-1.5.436-2.396.08-1.903-.48-3.636-1.64-5.075-1.308-1.616-3.14-2.61-5.206-2.82-.48-.048-1.464-.024-1.952.048-1.344.204-2.556.684-3.6 1.428-.336.236-.412.258-.528.168-.36-.264-.48-.398-.396-.535.168-.264 1.116-.996 1.86-1.428 1.68-.985 3.6-1.49 5.472-1.46.312.004.608.016.797.034z"/></svg>
              用 Apple Podcasts 聽
            </a>
          </div>
        </div>
        <button class="btn-shuffle" onclick="shuffleSet()">換一組</button>'''


def render_home_season_tabs_html(catalog: dict) -> str:
    tabs = []
    for index, season in enumerate(catalog.get("seasons", [])):
        active = " active" if index == 0 else ""
        selected = "true" if index == 0 else "false"
        tabs.append(
            f'<button class="season-tab{active}" role="tab" aria-selected="{selected}" onclick="switchSeason({index})">S{season["season"]} {escape(season["brand_zh"])}</button>'
        )
    return "".join(tabs)


def render_home_episode_card(ep: dict, catalog: dict) -> str:
    thumb_url = f"https://i.ytimg.com/vi/{ep['youtube_video_id']}/mqdefault.jpg"
    podcast_ready = "已上架" in (ep.get("podcast_status") or "")
    if podcast_ready:
        spotify_btn = f'<a href="{escape(catalog["links"]["spotify_show"])}" target="_blank" rel="noopener" class="btn-episode btn-spotify">{SPOTIFY_ICON} Spotify</a>'
    else:
        spotify_btn = f'<span class="btn-episode btn-spotify disabled" aria-disabled="true">{SPOTIFY_ICON} 即將上架</span>'
    if podcast_ready and ep.get("apple_episode_url"):
        apple_btn = f'<a href="{escape(ep["apple_episode_url"])}" target="_blank" rel="noopener" class="btn-episode btn-apple">{APPLE_ICON} Apple</a>'
    else:
        apple_btn = f'<span class="btn-episode btn-apple disabled" aria-disabled="true">{APPLE_ICON} 即將上架</span>'
    return f'''
            <div class="episode-card">
              <div class="episode-thumb">
                <img src="{thumb_url}" alt="{escape(ep["title"])}" width="320" height="180" loading="lazy" decoding="async" onerror="this.style.display='none'">
                <span class="episode-badge">{escape(ep["code"])}</span>
              </div>
              <div class="episode-info">
                <div class="episode-title">{escape(ep["title"])}</div>
                <div class="episode-duration">約 {ep["duration_min"]:.1f} 分鐘</div>
                <a class="episode-story-link" href="/stories/{ep["code"].lower()}/">閱讀故事介紹與共讀提問</a>
                <div class="episode-buttons">
                  <a href="{escape(ep["youtube_url"])}" target="_blank" rel="noopener" class="btn-episode btn-youtube">{YT_ICON} YouTube</a>
                  {spotify_btn}
                  {apple_btn}
                </div>
              </div>
            </div>'''


def render_home_season_content_html(catalog: dict) -> str:
    """Pre-render the default S1 panel so first paint matches the JS layout."""
    seasons = catalog.get("seasons") or []
    if not seasons:
        return ""
    season = seasons[0]
    status_text = season.get("status") or ""
    status_badge = f'<span class="status-badge">{escape(status_text)}</span>' if status_text else ""
    episodes_html = "".join(render_home_episode_card(ep, catalog) for ep in season.get("episodes", []))
    return f'''
        <div class="season-panel season-{season["season"]} active" role="tabpanel" id="season-{season["season"]}">
          <div class="season-summary">
            <div class="season-summary-header">
              <div class="season-summary-title">S{season["season"]} {escape(season["brand_zh"])}</div>
              {status_badge}
            </div>
            <div class="season-summary-info">{season["episode_count"]} 集，共約 {season["total_minutes_approx"]:.0f} 分鐘</div>
            <a href="{escape(season["play_all_url"])}" target="_blank" rel="noopener" class="btn-season-play">
              <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>
              整季連播
            </a>
          </div>
          <div class="episode-list">{episodes_html}
          </div>
        </div>'''


def replace_between(html: str, start_marker: str, end_marker: str, inner_html: str) -> str:
    start = html.find(start_marker)
    end = html.find(end_marker, start + len(start_marker) if start >= 0 else 0)
    if start < 0 or end < 0:
        print(f"Warning: Could not replace block starting at {start_marker}")
        return html
    return html[: start + len(start_marker)] + inner_html + html[end:]


def render_home_static_catalog(catalog: dict, story_guides: dict) -> str:
    """Render crawlable homepage catalog with internal story links."""
    totals = catalog.get("totals", {})
    episode_count = totals.get("long_episodes", 33)
    parts = [
        '    <h2>故事目錄</h2>',
        f'    <p>漂亮寶藏故事屋是給 3 到 6 歲孩子的睡前小故事，每集約 3 分鐘。目前共有 5 季、{episode_count} 集。每一集都有故事介紹與共讀提問。</p>',
        '    <h3>收聽平台</h3>',
        '    <ul>',
        f'      <li><a href="{catalog["links"]["youtube_channel"]}">YouTube 頻道</a></li>',
        f'      <li><a href="{catalog["links"]["spotify_show"]}">Spotify</a></li>',
        f'      <li><a href="{catalog["links"]["apple_podcasts_tw"]}">Apple Podcasts</a></li>',
        f'      <li><a href="{catalog["links"]["threads"]}">Threads</a></li>',
        '    </ul>',
    ]
    for season in catalog["seasons"]:
        s_num = season["season"]
        parts.append(f'    <article id="season-{s_num}-static">')
        parts.append(f'      <h3>第 {s_num} 季：{escape(season["brand_zh"])}（{escape(season["brand_en"])}）</h3>')
        parts.append(f'      <p>{season["episode_count"]} 集，共約 {season["total_minutes_approx"]:.0f} 分鐘。{escape(season.get("status") or "")}</p>')
        parts.append(f'      <p><a href="/seasons/s{s_num}/">查看第 {s_num} 季介紹</a>｜<a href="{season["playlist_url"]}">YouTube 播放清單</a></p>')
        parts.append('      <ol>')
        for ep in season["episodes"]:
            guide = story_guides.get(ep["code"], {})
            title = guide.get("title", ep["title"])
            apple = f' | <a href="{ep["apple_episode_url"]}">Apple Podcasts</a>' if ep.get("apple_episode_url") else ""
            parts.append(
                f'        <li id="{ep["code"]}"><a href="/stories/{ep["code"].lower()}/">{escape(title)}</a>'
                f'（約 {ep["duration_min"]:.1f} 分鐘） - <a href="{ep["youtube_url"]}">YouTube</a>{apple}</li>'
            )
        parts.append('      </ol>')
        parts.append('    </article>')

    parts.append('    <article id="bedtime-playlists-static">')
    parts.append('      <h3>睡前故事組合（約 10 到 15 分鐘）</h3>')
    parts.append('      <p>以下是建議的睡前故事組合，每組 3 到 4 集。每一集標題都會連到故事介紹頁。</p>')
    parts.append('      <ul>')
    for playlist in catalog.get("bedtime_quick_start_sets", []):
        titles = "、".join(
            f'<a href="/stories/{code.lower()}/">{escape(story_guides.get(code, {}).get("title", code))}</a>'
            for code in playlist["episodes"]
        )
        parts.append(
            f'        <li><a href="{playlist["start_url"]}">{escape(playlist["label"])}</a>'
            f'（約 {playlist["minutes"]:.0f} 分鐘）：{titles}</li>'
        )
    parts.append('      </ul>')
    parts.append('    </article>')
    return "\n".join(parts) + "\n  "


def render_home_episode_directory(catalog: dict, story_guides: dict) -> str:
    """Always-visible episode directory so internal links stay available after JS loads."""
    blocks = [
        '        <section id="episode-directory" class="episode-directory">',
        '    <h2>全部集數一覽</h2>',
        '    <p>每一集都有故事介紹、適讀標籤與睡前親子提問。也可以先看 <a href="/guides/bedtime-playlists/">睡前故事組合</a>。</p>',
    ]
    for season in catalog["seasons"]:
        s_num = season["season"]
        blocks.append(f'    <h3><a href="/seasons/s{s_num}/">S{s_num} {escape(season["brand_zh"])}</a></h3>')
        blocks.append('    <ul>')
        for ep in season["episodes"]:
            title = story_guides.get(ep["code"], {}).get("title", ep["title"])
            blocks.append(
                f'      <li><a href="/stories/{ep["code"].lower()}/">{escape(ep["code"])} {escape(title)}</a></li>'
            )
        blocks.append('    </ul>')
    blocks.append('    <p>家長指南：' + " ".join(
        f'<a href="/guides/{g["slug"]}/">{g["name"]}</a>' for g in ALL_GUIDES
    ) + '</p>')
    blocks.append('  </section>')
    return "\n".join(blocks)


def update_index_html(catalog: dict, story_guides: dict, repo_root: Path):
    """Update index.html with embedded catalog, navigation links, OG images, and download section"""
    html_path = repo_root / "index.html"
    
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    
    catalog_json = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))
    
    pattern = r"const EMBEDDED_CATALOG = .*?;"
    replacement = f"const EMBEDDED_CATALOG = {catalog_json};"
    new_html, count = re.subn(pattern, replacement, html_content, count=1)
    
    if count == 0:
        print("Warning: Could not find EMBEDDED_CATALOG in index.html")
        return
    
    if GOOGLE_VERIFICATION not in new_html:
        insert_pos = new_html.find('<meta name="viewport"')
        if insert_pos > 0:
            verification_tag = f'  <meta name="google-site-verification" content="{GOOGLE_VERIFICATION}" />\n'
            new_html = new_html[:insert_pos] + verification_tag + new_html[insert_pos:]
            print("Added Google Search Console verification meta tag")

    if "localStorage.getItem('theme')" not in new_html.split("<style>", 1)[0]:
        theme_boot = (
            "  <script>\n"
            "(function(){try{var s=localStorage.getItem('theme');if(s==='dark'||s==='light'){document.documentElement.setAttribute('data-theme',s);}}catch(e){}})();\n"
            "  </script>\n"
        )
        new_html = new_html.replace("<head>\n", "<head>\n" + theme_boot, 1)

    ga4_snippet = get_ga4_snippet()
    if ga4_snippet and "googletagmanager.com/gtag/js" not in new_html:
        new_html = new_html.replace("</head>", f"  {ga4_snippet}\n</head>", 1)
    
    old_og_pattern = r'<meta property="og:image" content="[^"]*">'
    new_og_tag = f'<meta property="og:image" content="{OG_IMAGE_BASE}/home.png">'
    new_html = re.sub(old_og_pattern, new_og_tag, new_html)
    
    if '<meta property="og:image:width"' not in new_html:
        insert_pos = new_html.find(new_og_tag) + len(new_og_tag)
        og_size_tags = '\n  <meta property="og:image:width" content="1200">\n  <meta property="og:image:height" content="630">'
        new_html = new_html[:insert_pos] + og_size_tags + new_html[insert_pos:]
    
    old_twitter_img_pattern = r'<meta name="twitter:image" content="[^"]*">'
    new_twitter_img = f'<meta name="twitter:image" content="{OG_IMAGE_BASE}/home.png">'
    new_html = re.sub(old_twitter_img_pattern, new_twitter_img, new_html)
    
    guide_links_html = " ".join([f'<a href="/guides/{g["slug"]}/" style="color:var(--card-text);font-size:0.85rem;">{g["name"]}</a>' for g in ALL_GUIDES])
    
    old_guide_nav_pattern = r'<div class="footer-links" style="margin-bottom:12px;">\s*<a href="/guides/bedtime-playlists/"[^>]*>.*?</div>'
    new_guide_nav = f'<div class="footer-links" style="margin-bottom:12px;">\n        {guide_links_html}\n      </div>'
    new_html = re.sub(old_guide_nav_pattern, new_guide_nav, new_html, flags=re.DOTALL)
    
    download_section_html = '''
  <section id="weekly-menu" style="margin:24px 0;background:var(--bg-card);border:2px solid var(--accent);border-radius:16px;padding:20px;text-align:center;">
    <h2 style="font-family:'Noto Serif TC','Noto Serif TC Fallback',serif;font-size:1.1rem;color:var(--primary);margin-bottom:12px;">每週睡前故事表（可存手機）</h2>
    <picture>
      <source type="image/webp" srcset="/assets/bedtime-weekly-menu-280.webp 280w, /assets/bedtime-weekly-menu-560.webp 560w, /assets/bedtime-weekly-menu-840.webp 840w" sizes="280px">
      <img src="/assets/bedtime-weekly-menu.png" alt="每週睡前故事表" width="280" height="350" fetchpriority="high" decoding="async">
    </picture>
    <p style="font-size:0.9rem;color:var(--text-muted);margin-bottom:16px;">精選一週七天的故事，存到手機方便查看</p>
    <a href="/assets/bedtime-weekly-menu.png" download="漂亮寶藏故事屋_每週睡前故事表.png" style="display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:12px 20px;border-radius:10px;font-size:0.95rem;font-weight:600;text-decoration:none;background:var(--primary-fill);color:var(--cta-text);min-height:44px;">下載每週睡前故事表</a>
  </section>'''
    
    if 'id="weekly-menu"' not in new_html:
        insert_marker = '<section id="faq"'
        if insert_marker in new_html:
            insert_pos = new_html.find(insert_marker)
            new_html = new_html[:insert_pos] + download_section_html + '\n\n    ' + new_html[insert_pos:]

    new_html = replace_between(
        new_html,
        '<section class="hero-card" id="heroCard">',
        '</section>',
        render_home_hero_html(catalog) + '\n    ',
    )
    new_html = replace_between(
        new_html,
        '<nav class="season-tabs" id="seasonTabs" role="tablist">',
        '</nav>',
        '\n      ' + render_home_season_tabs_html(catalog) + '\n    ',
    )
    season_start = new_html.find('<div class="season-content" id="seasonContent">')
    weekly_start = new_html.find('<section id="weekly-menu"')
    if season_start >= 0 and weekly_start > season_start:
        season_open_end = season_start + len('<div class="season-content" id="seasonContent">')
        new_html = (
            new_html[:season_open_end]
            + render_home_season_content_html(catalog)
            + '\n    </div>\n\n      \n  '
            + new_html[weekly_start:]
        )
    else:
        print("Warning: Could not pre-render homepage season content")

    static_start = new_html.find('<section id="static-catalog" class="static-catalog">')
    static_end = new_html.find("</section>", static_start)
    if static_start >= 0 and static_end > static_start:
        new_html = (
            new_html[:static_start]
            + '<section id="static-catalog" class="static-catalog">\n'
            + render_home_static_catalog(catalog, story_guides)
            + new_html[static_end:]
        )
    else:
        print("Warning: Could not replace homepage static catalog")

    directory_html = render_home_episode_directory(catalog, story_guides)
    if 'id="episode-directory"' in new_html:
        dir_start = new_html.find('<section id="episode-directory"')
        dir_end = new_html.find("</section>", dir_start)
        if dir_start >= 0 and dir_end > dir_start:
            line_start = new_html.rfind("\n", 0, dir_start) + 1
            new_html = new_html[:line_start] + directory_html + new_html[dir_end + len("</section>"):]
    else:
        main_close = new_html.find("</main>")
        if main_close >= 0:
            new_html = new_html[:main_close] + directory_html + "\n  " + new_html[main_close:]
        else:
            print("Warning: Could not insert homepage episode directory")
    
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(new_html)


def verify_output(repo_root: Path):
    """Verify generated files"""
    errors = []
    
    required_files = [
        "index.html",
        "404.html",
        "sitemap.xml",
        "llms.txt",
        "llms-full.txt",
        "data/story_guides.json",
        "data/season_guides.json",
        "assets/og/home.png",
        "assets/og/s1.png",
        "assets/og/s2.png",
        "assets/og/s3.png",
        "assets/og/s4.png",
        "assets/og/s5.png",
        "assets/bedtime-weekly-menu.png",
        "assets/bedtime-weekly-menu-280.webp",
        "assets/bedtime-weekly-menu-560.webp",
        "assets/bedtime-weekly-menu-840.webp",
        "assets/brand-avatar.webp",
        "assets/fonts/noto-serif-tc.woff2",
        "assets/fonts/OFL.txt",
    ]
    
    for f in required_files:
        if not (repo_root / f).exists():
            errors.append(f"Missing file: {f}")
    
    for s in range(1, 6):
        season_path = repo_root / "seasons" / f"s{s}" / "index.html"
        if not season_path.exists():
            errors.append(f"Missing season page: seasons/s{s}/index.html")
    
    for guide in ALL_GUIDES:
        guide_path = repo_root / "guides" / guide["slug"] / "index.html"
        if not guide_path.exists():
            errors.append(f"Missing guide page: guides/{guide['slug']}/index.html")

    theme_markers = [
        "localStorage.getItem('theme')",
        '[data-theme="dark"]',
        '[data-theme="light"]',
        ':root:not([data-theme="light"])',
        'class="theme-toggle"',
    ]
    subpage_paths = (
        list((repo_root / "seasons").glob("*/index.html"))
        + list((repo_root / "stories").glob("*/index.html"))
        + list((repo_root / "guides").glob("*/index.html"))
    )
    if len(subpage_paths) < 46:
        errors.append(f"Expected at least 46 generated subpages, found {len(subpage_paths)}")
    for page_path in subpage_paths:
        content = page_path.read_text(encoding="utf-8")
        for marker in theme_markers:
            if marker not in content:
                errors.append(f"Missing theme marker {marker!r} in {page_path.relative_to(repo_root)}")
        boot_pos = content.find("localStorage.getItem('theme')")
        style_pos = content.find("<style>")
        if boot_pos < 0 or style_pos < 0 or boot_pos > style_pos:
            errors.append(f"Theme boot script must appear before CSS in {page_path.relative_to(repo_root)}")
    
    index_content = (repo_root / "index.html").read_text(encoding="utf-8")
    if GOOGLE_VERIFICATION not in index_content:
        errors.append("Google Search Console verification meta tag missing from index.html")
    homepage_theme_markers = [
        ':root:not([data-theme="light"]) .theme-toggle .icon-moon',
        ':root:not([data-theme="light"]) .season-1 .season-summary',
        ':root:not([data-theme="light"]) .season-5 .status-badge',
        ':root:not([data-theme="light"]) .season-2 .btn-season-play',
    ]
    for marker in homepage_theme_markers:
        if marker not in index_content:
            errors.append(f"Homepage missing system dark-mode style {marker!r}")
    
    sitemap_content = (repo_root / "sitemap.xml").read_text(encoding="utf-8")
    if not sitemap_content.startswith('<?xml'):
        errors.append("sitemap.xml is not valid XML")
    
    sitemap_url_count = sitemap_content.count('<url>')
    if sitemap_url_count != 47:
        errors.append(f"sitemap.xml has {sitemap_url_count} URLs, expected 47")
    if "llms.txt" in sitemap_content or "llms-full.txt" in sitemap_content:
        errors.append("sitemap.xml should not include llms.txt or llms-full.txt")

    index_html = (repo_root / "index.html").read_text(encoding="utf-8")
    for season_num in range(1, 6):
        if f'href="/seasons/s{season_num}/"' not in index_html:
            errors.append(f"Homepage missing season link /seasons/s{season_num}/")
    for guide in ALL_GUIDES:
        if f'href="/guides/{guide["slug"]}/"' not in index_html:
            errors.append(f"Homepage missing guide link /guides/{guide['slug']}/")
    catalog_data = json.loads((repo_root / "data" / "catalog_all_seasons.json").read_text(encoding="utf-8"))
    story_codes = []
    for season in catalog_data["seasons"]:
        for ep in season["episodes"]:
            story_codes.append(ep["code"].lower())
            if f'href="/stories/{ep["code"].lower()}/"' not in index_html:
                errors.append(f"Homepage missing story link /stories/{ep['code'].lower()}/")
    if 'id="episode-directory"' not in index_html:
        errors.append("Homepage missing visible episode directory")
    if "閱讀故事介紹與共讀提問" not in index_html:
        errors.append("Homepage missing episode story intro links")

    not_found = (repo_root / "404.html").read_text(encoding="utf-8")
    for href in ['href="/"', 'href="/seasons/s1/"', 'href="/guides/bedtime-playlists/"']:
        if href not in not_found:
            errors.append(f"404.html missing {href}")

    car_ride = (repo_root / "guides" / "car-ride-kids-stories" / "index.html").read_text(encoding="utf-8")
    if car_ride.count('href="/stories/') < 1:
        errors.append("car-ride guide has no episode links")
    bedtime = (repo_root / "guides" / "bedtime-playlists" / "index.html").read_text(encoding="utf-8")
    for code in story_codes:
        if f'href="/stories/{code}/"' not in bedtime:
            errors.append(f"bedtime-playlists missing /stories/{code}/")

    import re as _re
    def cjk_count(html_text: str) -> int:
        main_match = _re.search(r"<main[\s\S]*?</main>", html_text)
        target = main_match.group(0) if main_match else html_text
        return len(_re.findall(r"[\u4e00-\u9fff]", target))

    episode_counts = []
    for code in story_codes:
        page = (repo_root / "stories" / code / "index.html").read_text(encoding="utf-8")
        desc_match = _re.search(r'<meta name="description" content="([^"]*)"', page)
        desc = desc_match.group(1) if desc_match else ""
        if len(desc) < 60:
            errors.append(f"{code} meta description too short: {len(desc)}")
        if "漂亮寶藏故事屋｜S" in desc or desc.strip() in {"小朋友，歡迎來到《漂亮寶藏故事屋》！"}:
            errors.append(f"{code} still has placeholder meta description")
        if "延伸閱讀指南" not in page or "你可能也會喜歡的故事" not in page:
            errors.append(f"{code} missing related guide or related episode section")
        if page.count('href="/guides/') < 2:
            errors.append(f"{code} has too few guide links")
        if page.count("/stories/") < 3:
            errors.append(f"{code} has too few related story links")
        if "FAQPage" in page:
            pass
        if '"@type": "VideoObject"' not in page and '"@type":"VideoObject"' not in page:
            errors.append(f"{code} missing VideoObject JSON-LD")
        episode_counts.append(cjk_count(page))
    if episode_counts:
        episode_counts_sorted = sorted(episode_counts)
        median = episode_counts_sorted[len(episode_counts_sorted) // 2]
        if median < 450:
            errors.append(f"Median episode main CJK count is {median}, expected >= 450")
        if min(episode_counts) < 450:
            errors.append(f"Shortest episode main CJK count is {min(episode_counts)}, expected >= 450")

    for season_num in range(1, 6):
        season_html = (repo_root / "seasons" / f"s{season_num}" / "index.html").read_text(encoding="utf-8")
        count = cjk_count(season_html)
        if count < 300:
            errors.append(f"Season s{season_num} main CJK count is {count}, expected >= 300")
        if "CollectionPage" not in season_html:
            errors.append(f"Season s{season_num} missing CollectionPage JSON-LD")
        desc_match = _re.search(r'<meta name="description" content="([^"]*)"', season_html)
        season_desc = desc_match.group(1) if desc_match else ""
        if "故事介紹" not in season_desc:
            errors.append(f"Season s{season_num} meta description should mention episode story intro links")
        for banned in ("共讀提問", "睡前提問", "頁面提問", "親子提問"):
            if banned in season_desc:
                errors.append(f"Season s{season_num} meta description claims missing section: {banned}")
        if "每一集的一句話重點" not in season_html or 'href="/stories/' not in season_html:
            errors.append(f"Season s{season_num} missing episode highlight links")

    for guide in ALL_GUIDES:
        guide_html = (repo_root / "guides" / guide["slug"] / "index.html").read_text(encoding="utf-8")
        if "FAQPage" not in guide_html or "Article" not in guide_html:
            errors.append(f"Guide {guide['slug']} missing Article/FAQPage JSON-LD")

    if "WebSite" not in index_html or "PodcastSeries" not in index_html:
        errors.append("Homepage missing WebSite/PodcastSeries JSON-LD")
    measurement_id = (GA4_MEASUREMENT_ID or "").strip()
    html_pages = (
        [repo_root / "index.html", repo_root / "404.html"]
        + list((repo_root / "seasons").glob("*/index.html"))
        + list((repo_root / "stories").glob("*/index.html"))
        + list((repo_root / "guides").glob("*/index.html"))
    )
    if len(html_pages) != 48:
        errors.append(f"Expected 48 HTML pages for GA4 check, found {len(html_pages)}")
    gtag_src = f"https://www.googletagmanager.com/gtag/js?id={measurement_id}"
    gtag_config = f"gtag('config', '{measurement_id}')"
    for page_path in html_pages:
        if not page_path.exists():
            errors.append(f"Missing HTML page for GA4 check: {page_path.relative_to(repo_root)}")
            continue
        page_html = page_path.read_text(encoding="utf-8")
        rel = page_path.relative_to(repo_root)
        if measurement_id:
            if page_html.count(gtag_src) != 1:
                errors.append(f"{rel} should contain exactly one GA4 gtag.js snippet for {measurement_id}")
            if page_html.count(gtag_config) != 1:
                errors.append(f"{rel} should contain exactly one gtag config for {measurement_id}")
            if page_html.count("googletagmanager.com/gtag/js") != 1:
                errors.append(f"{rel} should contain exactly one googletagmanager gtag.js tag")
        elif "googletagmanager.com/gtag/js" in page_html:
            errors.append(f"GA4 snippet should not be emitted in {rel} while GA4_MEASUREMENT_ID is empty")
    
    forbidden = ["AI", "仿聲", "生成"]
    files_to_check = list(repo_root.glob("**/*.html")) + [repo_root / "llms.txt", repo_root / "llms-full.txt"]
    for f in files_to_check:
        if f.exists():
            content = f.read_text(encoding="utf-8")
            for word in forbidden:
                if word in content:
                    errors.append(f"Forbidden word '{word}' found in {f.relative_to(repo_root)}")

    simplified_hits = ["着急"]
    source_and_html = (
        list((repo_root / "data").glob("*.json"))
        + list(repo_root.glob("**/*.html"))
        + [repo_root / "llms.txt", repo_root / "llms-full.txt"]
    )
    for f in source_and_html:
        if f.exists():
            content = f.read_text(encoding="utf-8")
            for word in simplified_hits:
                if word in content:
                    errors.append(f"Simplified Chinese '{word}' found in {f.relative_to(repo_root)}")
    
    import unicodedata
    for f in files_to_check:
        if f.exists():
            content = f.read_text(encoding="utf-8")
            for char in content:
                if unicodedata.category(char) == 'So' and ord(char) > 127:
                    if 0x1F300 <= ord(char) <= 0x1F9FF or 0x2600 <= ord(char) <= 0x26FF:
                        errors.append(f"Emoji found in {f.relative_to(repo_root)}: {char}")
                        break
    
    return errors


def main():
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent
    
    print("Loading data...")
    catalog, story_guides, season_guides = load_data(repo_root)
    
    print("Generating season pages...")
    for season in catalog["seasons"]:
        generate_season_page(season, catalog, story_guides, season_guides, repo_root)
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
    generate_guide_3_year_old(catalog, story_guides, repo_root)
    print("  Generated guides/3-year-old-bedtime-stories/index.html")
    generate_guide_4_to_6(catalog, story_guides, repo_root)
    print("  Generated guides/4-to-6-bedtime-stories/index.html")
    generate_guide_car_ride(catalog, story_guides, repo_root)
    print("  Generated guides/car-ride-kids-stories/index.html")
    generate_guide_kids_podcast(catalog, story_guides, repo_root)
    print("  Generated guides/kids-podcast-3-to-6/index.html")
    generate_guide_history_biography(catalog, story_guides, repo_root)
    print("  Generated guides/kids-history-biography-stories/index.html")
    
    print("Generating 404.html...")
    generate_404_page(catalog, repo_root)

    print("Generating sitemap.xml...")
    url_count = generate_sitemap(catalog, repo_root)
    print(f"  Generated sitemap.xml with {url_count} URLs")
    
    print("Generating llms.txt and llms-full.txt...")
    generate_llms_txt(catalog, story_guides, repo_root)
    
    print("Updating index.html...")
    update_index_html(catalog, story_guides, repo_root)
    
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
    print(f"  - 8 guide pages")
    print(f"  - sitemap.xml ({url_count} URLs)")
    print(f"  - 404.html")
    print(f"  - llms.txt, llms-full.txt")
    print(f"  - index.html updated")
    
    return 0


if __name__ == "__main__":
    exit(main())
