#!/usr/bin/env python3
"""
generate_og_images.py - 為《漂亮寶藏故事屋》生成 OG 分享預覽圖與每週睡前故事表

生成內容：
- 6 張 OG 圖 (1200x630) 存於 /assets/og/
  - home.png (首頁與預設)
  - s1.png (S1 卡地亞)
  - s2.png (S2 愛馬仕)
  - s3.png (S3 路易威登)
  - s4.png (S4 香奈兒)
  - s5.png (S5 蒂芙尼)
- 1 張每週睡前故事表 (1080x1350) 存於 /assets/bedtime-weekly-menu.png

執行方式：
    python3 tools/generate_og_images.py
"""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import json


SITE_URL = "treasure-stories-tw.pages.dev"

SEASON_CONFIGS = {
    1: {
        "brand_zh": "卡地亞",
        "brand_en": "Cartier",
        "accent": "#8E3B46",
        "bg": "#FFF9F5",
        "border": "#E8B4B8",
        "episodes": ["會飛的手錶", "三個手牽手的小圓圈", "會魔法的神奇時鐘"],
    },
    2: {
        "brand_zh": "愛馬仕",
        "brand_en": "Hermès",
        "accent": "#9A5C2D",
        "bg": "#FEF6EB",
        "border": "#DF9C5C",
        "episodes": ["小馬的家", "會唱歌的包包", "生日派對的漂亮方巾"],
    },
    3: {
        "brand_zh": "路易威登",
        "brand_en": "Louis Vuitton",
        "accent": "#2C3E58",
        "bg": "#F5F7FA",
        "border": "#3B7A7A",
        "episodes": ["走路去巴黎的小男孩", "可以疊起來的箱子", "打不開的神秘鎖"],
    },
    4: {
        "brand_zh": "香奈兒",
        "brand_en": "Chanel",
        "accent": "#2B2826",
        "bg": "#FAF8F5",
        "border": "#2B2826",
        "episodes": ["戴帽子的小女孩", "舒服的條紋衣", "小小黑洋裝"],
    },
    5: {
        "brand_zh": "蒂芙尼",
        "brand_en": "Tiffany & Co.",
        "accent": "#1D5F5B",
        "bg": "#FFFDF9",
        "border": "#81D8D0",
        "episodes": ["知更鳥蛋的小藍盒"],
    },
}

WEEKLY_PICKS = [
    {"day": "週一", "code": "S1EP01", "title": "會飛的手錶"},
    {"day": "週二", "code": "S2EP01", "title": "小馬的家"},
    {"day": "週三", "code": "S3EP01", "title": "走路去巴黎的小男孩"},
    {"day": "週四", "code": "S4EP01", "title": "戴帽子的小女孩"},
    {"day": "週五", "code": "S1EP02", "title": "三個手牽手的小圓圈"},
    {"day": "週六", "code": "S2EP02", "title": "會唱歌的包包"},
    {"day": "週日", "code": "S3EP02", "title": "可以疊起來的箱子"},
]


def hex_to_rgb(hex_color: str) -> tuple:
    """Convert hex color to RGB tuple"""
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Get a font with CJK support"""
    font_paths = [
        "/tmp/fonts/NotoSerifTC/NotoSerifTC-Bold.ttf" if bold else "/tmp/fonts/NotoSerifTC/NotoSerifTC-Regular.ttf",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    ]
    
    for path in font_paths:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    
    return ImageFont.load_default()


def draw_rounded_rect(draw: ImageDraw, coords: tuple, radius: int, fill: str = None, outline: str = None, width: int = 1):
    """Draw a rounded rectangle"""
    x1, y1, x2, y2 = coords
    fill_rgb = hex_to_rgb(fill) if fill else None
    outline_rgb = hex_to_rgb(outline) if outline else None
    
    draw.rounded_rectangle(coords, radius=radius, fill=fill_rgb, outline=outline_rgb, width=width)


def draw_decorative_frame(draw: ImageDraw, width: int, height: int, color: str, margin: int = 30):
    """Draw decorative frame border"""
    color_rgb = hex_to_rgb(color)
    
    draw.rounded_rectangle(
        [margin, margin, width - margin, height - margin],
        radius=20,
        fill=None,
        outline=color_rgb,
        width=3
    )
    
    inner_margin = margin + 8
    draw.rounded_rectangle(
        [inner_margin, inner_margin, width - inner_margin, height - inner_margin],
        radius=16,
        fill=None,
        outline=color_rgb,
        width=1
    )


def draw_star(draw: ImageDraw, center: tuple, size: int, color: str):
    """Draw a simple 4-point star/sparkle"""
    x, y = center
    color_rgb = hex_to_rgb(color)
    
    points = [
        (x, y - size),
        (x + size // 4, y - size // 4),
        (x + size, y),
        (x + size // 4, y + size // 4),
        (x, y + size),
        (x - size // 4, y + size // 4),
        (x - size, y),
        (x - size // 4, y - size // 4),
    ]
    draw.polygon(points, fill=color_rgb)


def draw_centered_text(draw: ImageDraw, text: str, y: int, font: ImageFont, color: str, width: int):
    """Draw text centered horizontally"""
    color_rgb = hex_to_rgb(color)
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    x = (width - text_width) // 2
    draw.text((x, y), text, font=font, fill=color_rgb)


def generate_home_og(output_path: Path):
    """Generate homepage OG image"""
    width, height = 1200, 630
    bg_color = hex_to_rgb("#F7EAE8")
    
    img = Image.new("RGB", (width, height), bg_color)
    draw = ImageDraw.Draw(img)
    
    draw_decorative_frame(draw, width, height, "#C08A7A")
    
    draw_star(draw, (100, 100), 15, "#D4A55A")
    draw_star(draw, (1100, 100), 15, "#D4A55A")
    draw_star(draw, (100, 530), 12, "#D4A55A")
    draw_star(draw, (1100, 530), 12, "#D4A55A")
    
    title_font = get_font(72, bold=True)
    draw_centered_text(draw, "漂亮寶藏故事屋", 180, title_font, "#8E3B46", width)
    
    tagline_font = get_font(36)
    draw_centered_text(draw, "美，藏在每一個故事裡", 280, tagline_font, "#C08A7A", width)
    
    desc_font = get_font(28)
    draw_centered_text(draw, "給 3 到 6 歲孩子的睡前小故事", 360, desc_font, "#7A5B50", width)
    draw_centered_text(draw, "一集三分鐘左右", 400, desc_font, "#7A5B50", width)
    
    brands_font = get_font(22)
    brands_text = "卡地亞 / 愛馬仕 / 路易威登 / 香奈兒 / 蒂芙尼"
    draw_centered_text(draw, brands_text, 480, brands_font, "#7A5B50", width)
    
    url_font = get_font(20)
    draw_centered_text(draw, SITE_URL, 560, url_font, "#8E3B46", width)
    
    img.save(output_path, "PNG", optimize=True)
    print(f"  Generated {output_path}")


def generate_season_og(season_num: int, config: dict, output_path: Path):
    """Generate season OG image"""
    width, height = 1200, 630
    bg_color = hex_to_rgb(config["bg"])
    
    img = Image.new("RGB", (width, height), bg_color)
    draw = ImageDraw.Draw(img)
    
    draw_decorative_frame(draw, width, height, config["border"])
    
    draw_star(draw, (100, 100), 12, config["accent"])
    draw_star(draw, (1100, 100), 12, config["accent"])
    
    season_font = get_font(32)
    draw_centered_text(draw, f"S{season_num}", 100, season_font, config["accent"], width)
    
    brand_font = get_font(64, bold=True)
    draw_centered_text(draw, config["brand_zh"], 160, brand_font, config["accent"], width)
    
    en_font = get_font(28)
    draw_centered_text(draw, config["brand_en"], 240, en_font, "#7A5B50", width)
    
    title_font = get_font(42, bold=True)
    draw_centered_text(draw, "漂亮寶藏故事屋", 320, title_font, "#4A2E22", width)
    
    ep_font = get_font(22)
    episodes_text = " / ".join(config["episodes"][:3])
    draw_centered_text(draw, episodes_text, 420, ep_font, "#7A5B50", width)
    
    desc_font = get_font(20)
    draw_centered_text(draw, "給 3 到 6 歲孩子的睡前小故事", 480, desc_font, "#7A5B50", width)
    
    url_font = get_font(18)
    draw_centered_text(draw, SITE_URL, 560, url_font, config["accent"], width)
    
    img.save(output_path, "PNG", optimize=True)
    print(f"  Generated {output_path}")


def generate_bedtime_menu(catalog_path: Path, output_path: Path):
    """Generate weekly bedtime story menu PNG"""
    width, height = 1080, 1350
    bg_color = hex_to_rgb("#F7EAE8")
    
    img = Image.new("RGB", (width, height), bg_color)
    draw = ImageDraw.Draw(img)
    
    draw_decorative_frame(draw, width, height, "#C08A7A", margin=40)
    
    draw_star(draw, (100, 100), 15, "#D4A55A")
    draw_star(draw, (980, 100), 15, "#D4A55A")
    draw_star(draw, (540, 1280), 12, "#D4A55A")
    
    header_font = get_font(48, bold=True)
    draw_centered_text(draw, "每週睡前故事表", 100, header_font, "#8E3B46", width)
    
    sub_font = get_font(28)
    draw_centered_text(draw, "漂亮寶藏故事屋", 170, sub_font, "#C08A7A", width)
    
    day_font = get_font(32, bold=True)
    title_font = get_font(28)
    code_font = get_font(20)
    
    start_y = 260
    row_height = 130
    card_margin = 80
    
    for i, pick in enumerate(WEEKLY_PICKS):
        y = start_y + i * row_height
        
        draw.rounded_rectangle(
            [card_margin, y, width - card_margin, y + row_height - 15],
            radius=16,
            fill=hex_to_rgb("#FFFBF8"),
            outline=hex_to_rgb("#E2C8C0"),
            width=2
        )
        
        draw.text((card_margin + 25, y + 25), pick["day"], font=day_font, fill=hex_to_rgb("#8E3B46"))
        
        draw.text((card_margin + 25, y + 65), pick["title"], font=title_font, fill=hex_to_rgb("#4A2E22"))
        
        code_bbox = draw.textbbox((0, 0), pick["code"], font=code_font)
        code_width = code_bbox[2] - code_bbox[0]
        draw.text((width - card_margin - 25 - code_width, y + 35), pick["code"], font=code_font, fill=hex_to_rgb("#7A5B50"))
    
    info_font = get_font(22)
    draw_centered_text(draw, "每集約 3 分鐘，適合 3 到 6 歲孩子", 1180, info_font, "#7A5B50", width)
    
    url_font = get_font(20)
    draw_centered_text(draw, SITE_URL, 1230, url_font, "#8E3B46", width)
    
    img.save(output_path, "PNG", optimize=True)
    print(f"  Generated {output_path}")


def verify_cjk_rendering(font: ImageFont) -> bool:
    """Test if font can render CJK characters"""
    test_chars = "漂亮寶藏故事屋"
    try:
        img = Image.new("RGB", (200, 50), (255, 255, 255))
        draw = ImageDraw.Draw(img)
        draw.text((10, 10), test_chars, font=font, fill=(0, 0, 0))
        
        pixels = list(img.getdata())
        non_white = sum(1 for p in pixels if p != (255, 255, 255))
        return non_white > 100
    except Exception:
        return False


def main():
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent
    og_dir = repo_root / "assets" / "og"
    og_dir.mkdir(parents=True, exist_ok=True)
    
    test_font = get_font(48, bold=True)
    if not verify_cjk_rendering(test_font):
        print("Warning: CJK font rendering may not work properly!")
        print("Available font:", test_font.path if hasattr(test_font, 'path') else "default")
    else:
        print("CJK font rendering verified OK")
    
    print("\nGenerating OG images...")
    
    generate_home_og(og_dir / "home.png")
    
    for season_num, config in SEASON_CONFIGS.items():
        generate_season_og(season_num, config, og_dir / f"s{season_num}.png")
    
    catalog_path = repo_root / "data" / "catalog_all_seasons.json"
    generate_bedtime_menu(catalog_path, repo_root / "assets" / "bedtime-weekly-menu.png")
    
    print("\nAll images generated successfully!")
    print(f"\nGenerated files:")
    for f in sorted(og_dir.glob("*.png")):
        print(f"  - assets/og/{f.name}")
    
    menu_path = repo_root / "assets" / "bedtime-weekly-menu.png"
    if menu_path.exists():
        print(f"  - assets/bedtime-weekly-menu.png")
    
    return 0


if __name__ == "__main__":
    exit(main())
