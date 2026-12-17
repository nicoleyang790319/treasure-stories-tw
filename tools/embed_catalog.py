#!/usr/bin/env python3
"""
embed_catalog.py - 將 catalog JSON 嵌入 index.html 中

用途：讓網頁在本機以 file:// 開啟時也能正常運作
（fetch 無法讀取本機 JSON 檔案，需要內嵌資料作為備用）

執行方式：
    python3 tools/embed_catalog.py

會讀取 data/catalog_all_seasons.json，將內容嵌入 index.html 的 EMBEDDED_CATALOG 變數
"""

import json
import re
from pathlib import Path


def main():
    # 路徑設定
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent
    catalog_path = repo_root / "data" / "catalog_all_seasons.json"
    html_path = repo_root / "index.html"

    # 讀取 catalog
    if not catalog_path.exists():
        print(f"錯誤：找不到 {catalog_path}")
        return 1

    with open(catalog_path, "r", encoding="utf-8") as f:
        catalog = json.load(f)

    # 壓縮 JSON（移除不必要的空白）
    catalog_json = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))

    # 讀取 HTML
    if not html_path.exists():
        print(f"錯誤：找不到 {html_path}")
        return 1

    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()

    # 替換 EMBEDDED_CATALOG
    pattern = r"const EMBEDDED_CATALOG = .*?;"
    replacement = f"const EMBEDDED_CATALOG = {catalog_json};"

    new_html, count = re.subn(pattern, replacement, html_content, count=1)

    if count == 0:
        print("錯誤：在 index.html 中找不到 EMBEDDED_CATALOG 變數")
        return 1

    # 寫回 HTML
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(new_html)

    print(f"已將 catalog 嵌入 index.html")
    print(f"  catalog 大小：{len(catalog_json):,} 字元")
    print(f"  共 {len(catalog.get('seasons', []))} 季")
    print(f"  共 {sum(len(s.get('episodes', [])) for s in catalog.get('seasons', []))} 集")

    return 0


if __name__ == "__main__":
    exit(main())
