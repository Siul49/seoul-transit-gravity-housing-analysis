from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".codex_pip"))

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs" / "presentation"
FINAL_SLIDES = OUT_DIR / "final_slide_images"
READABLE_CHARTS = ROOT / "outputs" / "share_package" / "chart_images_readable"
ASSET_DIR = OUT_DIR / "assets"
OUT_PATH = OUT_DIR / "수도권_상급지_이동_EDA_요약이미지_갤러리.pptx"
SLIDE_CONTACT = OUT_DIR / "final_slide_contact_sheet.png"

BG = RGBColor(248, 245, 236)
INK = RGBColor(35, 40, 46)
MUTED = RGBColor(108, 112, 118)
BLUE = RGBColor(32, 92, 153)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(f"C:/Windows/Fonts/{'malgunbd.ttf' if bold else 'malgun.ttf'}", size)


def make_slide_contact_sheet() -> Path:
    files = sorted(FINAL_SLIDES.glob("*.PNG"), key=lambda p: int("".join(filter(str.isdigit, p.stem)) or 0))
    thumb_w, thumb_h = 520, 292
    label_h = 42
    cols = 2
    rows = 5
    sheet = Image.new("RGB", (cols * thumb_w, rows * (thumb_h + label_h)), "white")
    draw = ImageDraw.Draw(sheet)
    f = font(24, True)
    for i, path in enumerate(files):
        img = Image.open(path).convert("RGB")
        img.thumbnail((thumb_w - 20, thumb_h - 12))
        x = (i % cols) * thumb_w + 10
        y = (i // cols) * (thumb_h + label_h) + 8
        sheet.paste(img, (x + (thumb_w - 20 - img.width) // 2, y))
        draw.text((x + 8, y + thumb_h + 2), f"Slide {i + 1:02d}", font=f, fill=(35, 40, 46))
    sheet.save(SLIDE_CONTACT, quality=92)
    return SLIDE_CONTACT


def add_text(slide, x, y, w, h, text, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = "Malgun Gothic"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def add_image_fit(slide, path: Path, x, y, w, h):
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))
    if pic.height > Inches(h):
        ratio = Inches(h) / pic.height
        pic.width = int(pic.width * ratio)
        pic.height = int(Inches(h))
    pic.left = int(Inches(x) + (Inches(w) - pic.width) / 2)
    pic.top = int(Inches(y) + (Inches(h) - pic.height) / 2)
    return pic


def add_visual_slide(prs, title: str, subtitle: str, path: Path):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG
    add_text(slide, 0.65, 0.35, 11.4, 0.4, title, 25, True, INK)
    add_text(slide, 0.67, 0.82, 11.2, 0.3, subtitle, 12, False, MUTED)
    add_image_fit(slide, path, 0.75, 1.25, 11.35, 5.65)


def main():
    prs = Presentation()
    prs.slide_width = Inches(12.8)
    prs.slide_height = Inches(7.2)
    slide_contact = make_slide_contact_sheet()

    add_visual_slide(
        prs,
        "최종 발표 슬라이드 전체 미리보기",
        "가독성 개선 도표가 반영된 10장 최종 발표자료",
        slide_contact,
    )
    add_visual_slide(
        prs,
        "발표용 개선 도표 전체 미리보기",
        "값 라벨, 후보명, 회복 미회복 표기를 정리한 최종 도표 세트",
        READABLE_CHARTS / "00_readable_charts_contact_sheet.png",
    )
    design_ref = ASSET_DIR / "ppt_design_reference_urban_data_atlas.png"
    if design_ref.exists():
        add_visual_slide(
            prs,
            "디자인 시스템 레퍼런스",
            "Urban Data Atlas 스타일: 지도선, 색상 계층, 데이터 카드 중심 구성",
            design_ref,
        )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prs.save(OUT_PATH)
    print(OUT_PATH)


if __name__ == "__main__":
    main()
