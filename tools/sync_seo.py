#!/usr/bin/env python3
"""
sync_seo.py - 從 catalog JSON 同步生成所有 SEO 與 GAIO 相關檔案

執行方式：
    python3 tools/sync_seo.py

會從 data/catalog_all_seasons.json 生成：
  1. index.html 中的靜態 HTML 目錄（供爬蟲索引）
  2. index.html 中的 JSON-LD 結構化資料
  3. index.html 中的 EMBEDDED_CATALOG
  4. llms.txt - 簡潔版 LLM 目錄
  5. llms-full.txt - 完整版 LLM 目錄
  6. sitemap.xml - 網站地圖
  7. robots.txt - 爬蟲指引
  8. _headers - Cloudflare Pages 標頭設定
"""

import json
import re
import html
from pathlib import Path
from datetime import datetime, timezone


SITE_URL = "https://treasure-stories-tw.pages.dev"
BRAND_NAME = "漂亮寶藏故事屋"
SLOGAN = "美，藏在每一個故事裡"
DESCRIPTION = "漂亮寶藏故事屋是給 3 到 6 歲孩子的睡前小故事，一集三分鐘左右。用卡地亞、愛馬仕、路易威登、香奈兒、蒂芙尼背後的歷史改編，在 YouTube、Spotify、Apple Podcasts 收聽。"
OG_IMAGE_URL = "https://yt3.googleusercontent.com/lM9Dtbq_XF96N-N0feT8X82WhPiAU2QX_Nuj07ZSDA4OjoyfWrWj-qaabe-scm1wbn7nVmqy7jM=s900-c-k-c0x00ffffff-no-rj"
GOOGLE_SITE_VERIFICATION = "4hScjPt4KIOhf84XGor0XzyCMqjho1Mg-jMj9Dv7e3A"


def load_catalog(repo_root: Path) -> dict:
    """載入 catalog JSON"""
    catalog_path = repo_root / "data" / "catalog_all_seasons.json"
    with open(catalog_path, "r", encoding="utf-8") as f:
        return json.load(f)


def generate_jsonld(catalog: dict) -> str:
    """生成 JSON-LD 結構化資料"""
    links = catalog.get("links", {})
    seasons = catalog.get("seasons", [])
    
    total_episodes = sum(s.get("episode_count", 0) for s in seasons)
    total_minutes = sum(s.get("total_minutes_approx", 0) for s in seasons)
    
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": f"{SITE_URL}/#website",
                "url": SITE_URL,
                "name": BRAND_NAME,
                "description": DESCRIPTION,
                "inLanguage": "zh-Hant-TW"
            },
            {
                "@type": "Organization",
                "@id": f"{SITE_URL}/#organization",
                "name": BRAND_NAME,
                "url": SITE_URL,
                "logo": {
                    "@type": "ImageObject",
                    "url": OG_IMAGE_URL
                },
                "sameAs": [
                    links.get("youtube_channel", ""),
                    links.get("threads", ""),
                    links.get("spotify_show", ""),
                    links.get("apple_podcasts_tw", "")
                ]
            },
            {
                "@type": "PodcastSeries",
                "@id": f"{SITE_URL}/#podcast",
                "name": BRAND_NAME,
                "description": DESCRIPTION,
                "inLanguage": "zh-Hant-TW",
                "author": {
                    "@type": "Organization",
                    "name": BRAND_NAME
                },
                "url": links.get("apple_podcasts_tw", ""),
                "webFeed": links.get("podcast_rss", ""),
                "numberOfEpisodes": total_episodes,
                "genre": ["兒童故事", "睡前故事", "親子"],
                "audience": {
                    "@type": "Audience",
                    "audienceType": "3 到 6 歲孩子與家長"
                }
            }
        ]
    }
    
    season_items = []
    for season in seasons:
        season_num = season.get("season", 0)
        brand_zh = season.get("brand_zh", "")
        
        episode_items = []
        for ep in season.get("episodes", []):
            episode_items.append({
                "@type": "PodcastEpisode",
                "name": ep.get("title", ""),
                "episodeNumber": ep.get("episode", 0),
                "url": ep.get("youtube_url", ""),
                "timeRequired": f"PT{int(ep.get('duration_min', 0) * 60)}S",
                "description": ep.get("youtube_title", ""),
                "partOfSeries": {"@id": f"{SITE_URL}/#podcast"},
                "partOfSeason": {"@id": f"{SITE_URL}/#season{season_num}"}
            })
        
        season_item = {
            "@type": "PodcastSeason",
            "@id": f"{SITE_URL}/#season{season_num}",
            "name": f"第 {season_num} 季：{brand_zh}",
            "seasonNumber": season_num,
            "numberOfEpisodes": season.get("episode_count", 0),
            "partOfSeries": {"@id": f"{SITE_URL}/#podcast"},
            "episode": episode_items
        }
        season_items.append(season_item)
    
    jsonld["@graph"].extend(season_items)
    
    faq_items = [
        {
            "@type": "Question",
            "name": "漂亮寶藏故事屋適合幾歲的孩子？",
            "acceptedAnswer": {
                "@type": "Answer",
                "text": "漂亮寶藏故事屋設計給 3 到 6 歲的孩子，每集約 3 分鐘，很適合睡前聆聽。"
            }
        },
        {
            "@type": "Question",
            "name": "可以在哪些平台收聽漂亮寶藏故事屋？",
            "acceptedAnswer": {
                "@type": "Answer",
                "text": "您可以在 YouTube 觀看影片版本，或在 Spotify、Apple Podcasts 收聽純音檔版本。"
            }
        },
        {
            "@type": "Question",
            "name": "漂亮寶藏故事屋有哪些季別？",
            "acceptedAnswer": {
                "@type": "Answer",
                "text": f"目前共有 5 季：第 1 季卡地亞、第 2 季愛馬仕、第 3 季路易威登、第 4 季香奈兒、第 5 季蒂芙尼。共計 {total_episodes} 集，總長約 {int(total_minutes)} 分鐘。"
            }
        },
        {
            "@type": "Question",
            "name": "每晚睡前應該聽幾集比較合適？",
            "acceptedAnswer": {
                "@type": "Answer",
                "text": "每集約 3 分鐘，建議每晚 2 到 4 集，約 10 到 15 分鐘。網站首頁有「今晚連播」功能，會自動推薦合適長度的故事組合。"
            }
        },
        {
            "@type": "Question",
            "name": "如何把網站加到手機主畫面？",
            "acceptedAnswer": {
                "@type": "Answer",
                "text": "iPhone 用戶請在 Safari 開啟網站，點下方分享按鈕，選擇「加入主畫面」。Android 用戶請在 Chrome 開啟網站，點右上角選單，選擇「加到主畫面」。"
            }
        }
    ]
    
    jsonld["@graph"].append({
        "@type": "FAQPage",
        "@id": f"{SITE_URL}/#faq",
        "mainEntity": faq_items
    })
    
    return json.dumps(jsonld, ensure_ascii=False, indent=2)


def generate_static_catalog_html(catalog: dict) -> str:
    """生成靜態 HTML 目錄（供爬蟲索引）"""
    seasons = catalog.get("seasons", [])
    links = catalog.get("links", {})
    bedtime_sets = catalog.get("bedtime_quick_start_sets", [])
    
    total_episodes = sum(s.get("episode_count", 0) for s in seasons)
    total_minutes = int(sum(s.get("total_minutes_approx", 0) for s in seasons))
    
    html_parts = []
    
    html_parts.append(f'''  <section id="static-catalog" class="static-catalog">
    <h2>故事目錄</h2>
    <p>{BRAND_NAME}是給 3 到 6 歲孩子的睡前小故事，每集約 3 分鐘。目前共有 5 季、{total_episodes} 集，總長約 {total_minutes} 分鐘。</p>
    
    <h3>收聽平台</h3>
    <ul>
      <li><a href="{links.get('youtube_channel', '')}">YouTube 頻道</a></li>
      <li><a href="{links.get('spotify_show', '')}">Spotify</a></li>
      <li><a href="{links.get('apple_podcasts_tw', '')}">Apple Podcasts</a></li>
      <li><a href="{links.get('threads', '')}">Threads</a></li>
    </ul>
''')
    
    for season in seasons:
        season_num = season.get("season", 0)
        brand_zh = season.get("brand_zh", "")
        brand_en = season.get("brand_en", "")
        episode_count = season.get("episode_count", 0)
        total_min = season.get("total_minutes_approx", 0)
        status = season.get("status", "")
        playlist_url = season.get("playlist_url", "")
        
        html_parts.append(f'''
    <article id="season-{season_num}-static">
      <h3>第 {season_num} 季：{brand_zh}（{brand_en}）</h3>
      <p>{episode_count} 集，共約 {total_min:.0f} 分鐘。{status}</p>
      <p><a href="{playlist_url}">YouTube 播放清單</a></p>
      <ol>''')
        
        for ep in season.get("episodes", []):
            title = html.escape(ep.get("title", ""))
            youtube_url = ep.get("youtube_url", "")
            duration = ep.get("duration_min", 0)
            code = ep.get("code", "")
            apple_url = ep.get("apple_episode_url", "")
            
            links_html = f'<a href="{youtube_url}">YouTube</a>'
            if apple_url:
                links_html += f' | <a href="{apple_url}">Apple Podcasts</a>'
            
            html_parts.append(f'''
        <li id="{code}">{title}（約 {duration:.1f} 分鐘） - {links_html}</li>''')
        
        html_parts.append('''
      </ol>
    </article>''')
    
    html_parts.append('''
    
    <article id="bedtime-playlists-static">
      <h3>睡前故事組合（約 10 到 15 分鐘）</h3>
      <p>以下是建議的睡前故事組合，每組 3 到 4 集，總長約 10 到 15 分鐘：</p>
      <ul>''')
    
    for bset in bedtime_sets:
        label = html.escape(bset.get("label", ""))
        minutes = bset.get("minutes", 0)
        start_url = bset.get("start_url", "")
        titles = "、".join(html.escape(t) for t in bset.get("titles", []))
        
        html_parts.append(f'''
        <li><a href="{start_url}">{label}</a>（約 {minutes:.0f} 分鐘）：{titles}</li>''')
    
    html_parts.append('''
      </ul>
    </article>
  </section>''')
    
    return "".join(html_parts)


def generate_faq_html() -> str:
    """生成 FAQ HTML 區塊"""
    return '''  <section id="faq" class="faq-section">
    <h2 class="faq-title">常見問題</h2>
    
    <details class="faq-item">
      <summary class="faq-question">漂亮寶藏故事屋適合幾歲的孩子？</summary>
      <p class="faq-answer">漂亮寶藏故事屋設計給 3 到 6 歲的孩子，每集約 3 分鐘，很適合睡前聆聽。</p>
    </details>
    
    <details class="faq-item">
      <summary class="faq-question">可以在哪些平台收聽漂亮寶藏故事屋？</summary>
      <p class="faq-answer">您可以在 YouTube 觀看影片版本，或在 Spotify、Apple Podcasts 收聽純音檔版本。</p>
    </details>
    
    <details class="faq-item">
      <summary class="faq-question">漂亮寶藏故事屋有哪些季別？</summary>
      <p class="faq-answer">目前共有 5 季：第 1 季卡地亞、第 2 季愛馬仕、第 3 季路易威登、第 4 季香奈兒、第 5 季蒂芙尼。</p>
    </details>
    
    <details class="faq-item">
      <summary class="faq-question">每晚睡前應該聽幾集比較合適？</summary>
      <p class="faq-answer">每集約 3 分鐘，建議每晚 2 到 4 集，約 10 到 15 分鐘。網站首頁有「今晚連播」功能，會自動推薦合適長度的故事組合。</p>
    </details>
    
    <details class="faq-item">
      <summary class="faq-question">如何把網站加到手機主畫面？</summary>
      <p class="faq-answer">iPhone 用戶請在 Safari 開啟網站，點下方分享按鈕，選擇「加入主畫面」。Android 用戶請在 Chrome 開啟網站，點右上角選單，選擇「加到主畫面」。</p>
    </details>
  </section>'''


def generate_llms_txt(catalog: dict) -> str:
    """生成 llms.txt（簡潔版）"""
    links = catalog.get("links", {})
    seasons = catalog.get("seasons", [])
    
    total_episodes = sum(s.get("episode_count", 0) for s in seasons)
    
    lines = [
        f"# {BRAND_NAME}",
        "",
        f"> {SLOGAN}",
        "",
        "## 簡介",
        "",
        f"{BRAND_NAME}是給 3 到 6 歲孩子的睡前小故事，每集約 3 分鐘。",
        "故事改編自卡地亞、愛馬仕、路易威登、香奈兒、蒂芙尼等品牌的歷史典故。",
        "",
        "## 收聽平台",
        "",
        f"- YouTube 頻道：{links.get('youtube_channel', '')}",
        f"- Spotify：{links.get('spotify_show', '')}",
        f"- Apple Podcasts：{links.get('apple_podcasts_tw', '')}",
        f"- Threads：{links.get('threads', '')}",
        "",
        "## 季別概覽",
        ""
    ]
    
    for season in seasons:
        season_num = season.get("season", 0)
        brand_zh = season.get("brand_zh", "")
        episode_count = season.get("episode_count", 0)
        total_min = int(season.get("total_minutes_approx", 0))
        
        lines.append(f"- 第 {season_num} 季：{brand_zh}（{episode_count} 集，約 {total_min} 分鐘）")
    
    lines.extend([
        "",
        f"共計 {total_episodes} 集。",
        "",
        "## 詳細目錄",
        "",
        f"完整單集目錄請參閱：{SITE_URL}/llms-full.txt",
        "",
        "## 官方網站",
        "",
        SITE_URL
    ])
    
    return "\n".join(lines)


def generate_llms_full_txt(catalog: dict) -> str:
    """生成 llms-full.txt（完整版）"""
    links = catalog.get("links", {})
    seasons = catalog.get("seasons", [])
    bedtime_sets = catalog.get("bedtime_quick_start_sets", [])
    
    total_episodes = sum(s.get("episode_count", 0) for s in seasons)
    total_minutes = int(sum(s.get("total_minutes_approx", 0) for s in seasons))
    
    lines = [
        f"# {BRAND_NAME}｜完整故事目錄",
        "",
        f"> {SLOGAN}",
        "",
        "## 簡介",
        "",
        f"{BRAND_NAME}是給 3 到 6 歲孩子的睡前小故事，每集約 3 分鐘。",
        "故事改編自卡地亞、愛馬仕、路易威登、香奈兒、蒂芙尼等品牌的歷史典故。",
        f"目前共有 5 季、{total_episodes} 集，總長約 {total_minutes} 分鐘。",
        "",
        "## 收聽平台",
        "",
        f"- YouTube 頻道：{links.get('youtube_channel', '')}",
        f"- Spotify：{links.get('spotify_show', '')}",
        f"- Apple Podcasts：{links.get('apple_podcasts_tw', '')}",
        f"- Threads：{links.get('threads', '')}",
        f"- Podcast RSS：{links.get('podcast_rss', '')}",
        "",
        "---",
        ""
    ]
    
    for season in seasons:
        season_num = season.get("season", 0)
        brand_zh = season.get("brand_zh", "")
        brand_en = season.get("brand_en", "")
        episode_count = season.get("episode_count", 0)
        total_min = season.get("total_minutes_approx", 0)
        status = season.get("status", "")
        playlist_url = season.get("playlist_url", "")
        
        lines.extend([
            f"## 第 {season_num} 季：{brand_zh}（{brand_en}）",
            "",
            f"- 集數：{episode_count} 集",
            f"- 總長：約 {total_min:.0f} 分鐘",
            f"- 狀態：{status}",
            f"- YouTube 播放清單：{playlist_url}",
            "",
            "### 單集列表",
            ""
        ])
        
        for ep in season.get("episodes", []):
            code = ep.get("code", "")
            title = ep.get("title", "")
            duration = ep.get("duration_min", 0)
            youtube_url = ep.get("youtube_url", "")
            apple_url = ep.get("apple_episode_url", "")
            
            lines.append(f"#### {code}：{title}")
            lines.append(f"- 長度：約 {duration:.1f} 分鐘")
            lines.append(f"- YouTube：{youtube_url}")
            if apple_url:
                lines.append(f"- Apple Podcasts：{apple_url}")
            lines.append("")
        
        lines.append("---")
        lines.append("")
    
    lines.extend([
        "## 睡前故事推薦組合",
        "",
        "以下是建議的睡前故事組合，每組 3 到 4 集，總長約 10 到 15 分鐘：",
        ""
    ])
    
    for i, bset in enumerate(bedtime_sets, 1):
        label = bset.get("label", "")
        minutes = bset.get("minutes", 0)
        start_url = bset.get("start_url", "")
        titles = bset.get("titles", [])
        
        lines.append(f"### 組合 {i}：{label}")
        lines.append(f"- 總長：約 {minutes:.0f} 分鐘")
        lines.append(f"- 連播網址：{start_url}")
        lines.append(f"- 故事：{' / '.join(titles)}")
        lines.append("")
    
    lines.extend([
        "---",
        "",
        "## 常見問題",
        "",
        "### 漂亮寶藏故事屋適合幾歲的孩子？",
        "漂亮寶藏故事屋設計給 3 到 6 歲的孩子，每集約 3 分鐘，很適合睡前聆聽。",
        "",
        "### 可以在哪些平台收聽？",
        "您可以在 YouTube 觀看影片版本，或在 Spotify、Apple Podcasts 收聽純音檔版本。",
        "",
        "### 每晚睡前應該聽幾集比較合適？",
        "每集約 3 分鐘，建議每晚 2 到 4 集，約 10 到 15 分鐘。",
        "",
        "---",
        "",
        f"官方網站：{SITE_URL}",
        "",
        "獨立創作的兒童故事，非品牌官方或業配"
    ])
    
    return "\n".join(lines)


def generate_sitemap(catalog: dict) -> str:
    """生成 sitemap.xml"""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{SITE_URL}/</loc>
    <lastmod>{now}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>{SITE_URL}/llms.txt</loc>
    <lastmod>{now}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.8</priority>
  </url>
  <url>
    <loc>{SITE_URL}/llms-full.txt</loc>
    <lastmod>{now}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.8</priority>
  </url>
</urlset>'''


def generate_robots_txt() -> str:
    """生成 robots.txt"""
    return f'''User-agent: *
Allow: /

User-agent: Googlebot
Allow: /

User-agent: Bingbot
Allow: /

User-agent: GPTBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: Applebot
Allow: /

User-agent: CCBot
Allow: /

Sitemap: {SITE_URL}/sitemap.xml
'''


def generate_headers() -> str:
    """生成 Cloudflare Pages _headers"""
    return '''/*
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  X-XSS-Protection: 1; mode=block
  Referrer-Policy: strict-origin-when-cross-origin

/llms.txt
  Content-Type: text/plain; charset=utf-8
  Cache-Control: public, max-age=86400

/llms-full.txt
  Content-Type: text/plain; charset=utf-8
  Cache-Control: public, max-age=86400

/sitemap.xml
  Content-Type: application/xml; charset=utf-8
  Cache-Control: public, max-age=86400

/robots.txt
  Content-Type: text/plain; charset=utf-8
  Cache-Control: public, max-age=86400
'''


def update_index_html(repo_root: Path, catalog: dict, jsonld: str, static_catalog: str, faq_html: str):
    """更新 index.html（冪等執行）"""
    html_path = repo_root / "index.html"
    
    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    content = content.replace('lang="zh-Hant"', 'lang="zh-Hant-TW"')
    
    meta_tags = f'''<meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>漂亮寶藏故事屋｜給 3 到 6 歲孩子的睡前小故事</title>
  <meta name="description" content="{DESCRIPTION}">
  <link rel="canonical" href="{SITE_URL}/">
  <meta name="robots" content="index, follow">
  <meta name="theme-color" content="#2A2024" media="(prefers-color-scheme: dark)">
  <meta name="theme-color" content="#F7EAE8" media="(prefers-color-scheme: light)">
  <meta name="google-site-verification" content="{GOOGLE_SITE_VERIFICATION}" />
  
  <meta property="og:type" content="website">
  <meta property="og:url" content="{SITE_URL}/">
  <meta property="og:title" content="{BRAND_NAME}｜給 3 到 6 歲孩子的睡前小故事">
  <meta property="og:description" content="{DESCRIPTION}">
  <meta property="og:image" content="{OG_IMAGE_URL}">
  <meta property="og:locale" content="zh_TW">
  <meta property="og:site_name" content="{BRAND_NAME}">
  
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{BRAND_NAME}｜給 3 到 6 歲孩子的睡前小故事">
  <meta name="twitter:description" content="{DESCRIPTION}">
  <meta name="twitter:image" content="{OG_IMAGE_URL}">'''
    
    if '<link rel="canonical"' in content:
        old_meta_pattern = r'<meta charset="UTF-8">.*?<meta name="twitter:image" content="[^"]*">'
        content = re.sub(old_meta_pattern, meta_tags, content, flags=re.DOTALL)
    else:
        old_meta_pattern = r'<meta charset="UTF-8">.*?<meta name="theme-color" content="#F7EAE8" media="\(prefers-color-scheme: light\)">'
        content = re.sub(old_meta_pattern, meta_tags, content, flags=re.DOTALL)
    
    jsonld_script = f'''<script type="application/ld+json">
{jsonld}
  </script>'''
    
    if '<script type="application/ld+json">' in content:
        jsonld_pattern = r'<script type="application/ld\+json">.*?</script>'
        content = re.sub(jsonld_pattern, jsonld_script, content, flags=re.DOTALL)
    else:
        content = content.replace('<link rel="icon"', jsonld_script + '\n  <link rel="icon"')
    
    catalog_json = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))
    pattern = r"const EMBEDDED_CATALOG = .*?;"
    replacement = f"const EMBEDDED_CATALOG = {catalog_json};"
    content = re.sub(pattern, replacement, content)
    
    faq_css = '''
    /* FAQ Section */
    .faq-section {
      padding: 24px 16px;
      margin: 0 16px 24px;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 16px;
    }

    .faq-title {
      font-family: "Noto Serif TC", serif;
      font-size: 1.25rem;
      font-weight: 700;
      color: var(--primary);
      margin-bottom: 16px;
      text-align: center;
    }

    .faq-item {
      margin-bottom: 12px;
      border: 1px solid var(--border);
      border-radius: 10px;
      overflow: hidden;
    }

    .faq-item:last-child {
      margin-bottom: 0;
    }

    .faq-question {
      padding: 14px 16px;
      background: var(--bg);
      cursor: pointer;
      font-weight: 500;
      color: var(--card-text);
      list-style: none;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    .faq-question::-webkit-details-marker {
      display: none;
    }

    .faq-question::after {
      content: "+";
      font-size: 1.2rem;
      color: var(--text-muted);
      transition: transform 0.2s;
    }

    .faq-item[open] .faq-question::after {
      content: "-";
    }

    .faq-answer {
      padding: 14px 16px;
      font-size: 0.9rem;
      color: var(--text-muted);
      line-height: 1.7;
    }

    /* Static catalog - hidden when JS loads, visible for crawlers */
    .static-catalog {
      padding: 24px 16px;
      margin: 0 16px;
    }

    .static-catalog h2 {
      font-family: "Noto Serif TC", serif;
      font-size: 1.25rem;
      color: var(--primary);
      margin-bottom: 12px;
    }

    .static-catalog h3 {
      font-size: 1.1rem;
      color: var(--card-text);
      margin: 20px 0 10px;
    }

    .static-catalog p {
      color: var(--text-muted);
      margin-bottom: 10px;
    }

    .static-catalog ul, .static-catalog ol {
      padding-left: 24px;
      color: var(--text-muted);
    }

    .static-catalog li {
      margin-bottom: 6px;
    }

    .static-catalog a {
      color: var(--primary);
    }

    .js-loaded .static-catalog {
      display: none;
    }
'''
    
    if '/* FAQ Section */' not in content:
        content = content.replace('/* Loading State */', faq_css + '\n\n    /* Loading State */')
    
    if 'id="faq"' not in content:
        tip_section_pattern = r'(<section class="tip-section">)'
        content = re.sub(tip_section_pattern, faq_html + '\n\n    \\1', content)
    else:
        faq_pattern = r'<section id="faq" class="faq-section">.*?</section>'
        content = re.sub(faq_pattern, faq_html.strip(), content, flags=re.DOTALL)
    
    if 'id="static-catalog"' not in content:
        footer_pattern = r'(</main>\s*<footer)'
        static_catalog_html = '\n\n' + static_catalog + '\n  '
        content = re.sub(footer_pattern, static_catalog_html + '\\1', content)
    else:
        static_pattern = r'<section id="static-catalog" class="static-catalog">.*?</section>'
        content = re.sub(static_pattern, static_catalog.strip(), content, flags=re.DOTALL)
    
    if "document.body.classList.add('js-loaded')" not in content:
        content = content.replace('loadCatalog();', "loadCatalog();\n    document.body.classList.add('js-loaded');")
    
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(content)


def verify_no_forbidden_words(repo_root: Path) -> list:
    """驗證所有公開檔案不含禁用詞"""
    forbidden = ["AI", "仿聲", "生成"]
    issues = []
    
    files_to_check = [
        "index.html",
        "llms.txt",
        "llms-full.txt",
        "sitemap.xml",
        "robots.txt"
    ]
    
    for filename in files_to_check:
        filepath = repo_root / filename
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
            for word in forbidden:
                if word in content:
                    issues.append(f"{filename} 包含禁用詞：{word}")
    
    return issues


def verify_no_emoji(repo_root: Path) -> list:
    """驗證所有公開檔案不含 emoji（僅檢查真正的表情符號）"""
    import re
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"
        "\U0001F300-\U0001F5FF"
        "\U0001F680-\U0001F6FF"
        "\U0001F1E0-\U0001F1FF"
        "\U0001F900-\U0001F9FF"
        "\U0001FA00-\U0001FA6F"
        "\U0001FA70-\U0001FAFF"
        "]+",
        flags=re.UNICODE
    )
    
    issues = []
    files_to_check = [
        "index.html",
        "llms.txt",
        "llms-full.txt"
    ]
    
    for filename in files_to_check:
        filepath = repo_root / filename
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
            if emoji_pattern.search(content):
                issues.append(f"{filename} 包含 emoji")
    
    return issues


def verify_google_verification(repo_root: Path) -> list:
    """驗證 google-site-verification meta tag 存在且正確"""
    issues = []
    html_path = repo_root / "index.html"
    
    if not html_path.exists():
        issues.append("index.html 不存在")
        return issues
    
    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    expected_tag = f'<meta name="google-site-verification" content="{GOOGLE_SITE_VERIFICATION}" />'
    
    if expected_tag not in content:
        verification_pattern = r'<meta\s+name="google-site-verification"[^>]*/?>'
        match = re.search(verification_pattern, content)
        if match:
            issues.append(
                f"google-site-verification tag 存在但內容不正確\n"
                f"    目前：{match.group()}\n"
                f"    預期：{expected_tag}"
            )
        else:
            issues.append(f"缺少 google-site-verification meta tag")
    
    return issues


def main():
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent
    
    print("載入 catalog...")
    catalog = load_catalog(repo_root)
    
    print("生成 JSON-LD 結構化資料...")
    jsonld = generate_jsonld(catalog)
    
    print("生成靜態 HTML 目錄...")
    static_catalog = generate_static_catalog_html(catalog)
    
    print("生成 FAQ HTML...")
    faq_html = generate_faq_html()
    
    print("更新 index.html...")
    update_index_html(repo_root, catalog, jsonld, static_catalog, faq_html)
    
    print("生成 llms.txt...")
    llms_content = generate_llms_txt(catalog)
    with open(repo_root / "llms.txt", "w", encoding="utf-8") as f:
        f.write(llms_content)
    
    print("生成 llms-full.txt...")
    llms_full_content = generate_llms_full_txt(catalog)
    with open(repo_root / "llms-full.txt", "w", encoding="utf-8") as f:
        f.write(llms_full_content)
    
    print("生成 sitemap.xml...")
    sitemap_content = generate_sitemap(catalog)
    with open(repo_root / "sitemap.xml", "w", encoding="utf-8") as f:
        f.write(sitemap_content)
    
    print("生成 robots.txt...")
    robots_content = generate_robots_txt()
    with open(repo_root / "robots.txt", "w", encoding="utf-8") as f:
        f.write(robots_content)
    
    print("生成 _headers...")
    headers_content = generate_headers()
    with open(repo_root / "_headers", "w", encoding="utf-8") as f:
        f.write(headers_content)
    
    print("\n驗證中...")
    
    forbidden_issues = verify_no_forbidden_words(repo_root)
    if forbidden_issues:
        print("警告：發現禁用詞問題：")
        for issue in forbidden_issues:
            print(f"  - {issue}")
    else:
        print("禁用詞檢查通過")
    
    emoji_issues = verify_no_emoji(repo_root)
    if emoji_issues:
        print("警告：發現 emoji 問題：")
        for issue in emoji_issues:
            print(f"  - {issue}")
    else:
        print("Emoji 檢查通過")
    
    gsc_issues = verify_google_verification(repo_root)
    if gsc_issues:
        print("警告：Google Search Console 驗證問題：")
        for issue in gsc_issues:
            print(f"  - {issue}")
    else:
        print("Google Search Console 驗證 tag 檢查通過")
    
    seasons = catalog.get("seasons", [])
    total_episodes = sum(s.get("episode_count", 0) for s in seasons)
    
    print(f"\n完成！")
    print(f"  共 {len(seasons)} 季")
    print(f"  共 {total_episodes} 集")
    print(f"  已生成：index.html, llms.txt, llms-full.txt, sitemap.xml, robots.txt, _headers")
    
    return 0


if __name__ == "__main__":
    exit(main())
