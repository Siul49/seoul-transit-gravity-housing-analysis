from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".codex_pip"))

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs" / "presentation"
SLIDE_IMAGE_DIR = OUT_DIR / "final_slide_images"
CHART_DIR = ROOT / "outputs" / "share_package" / "chart_images_readable"
ASSET_DIR = OUT_DIR / "assets"
OUT_PATH = OUT_DIR / "수도권_상급지_이동_EDA_최종이미지_갤러리.pptx"

BG = RGBColor(248, 245, 236)
INK = RGBColor(35, 40, 46)
MUTED = RGBColor(108, 112, 118)
BLUE = RGBColor(32, 92, 153)
ORANGE = RGBColor(207, 103, 46)
TEAL = RGBColor(58, 132, 123)


def add_textbox(slide, x, y, w, h, text, size=18, color=INK, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(x, y, w, h)
    frame = box.text_frame
    frame.clear()
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    run = paragraph.add_run()
    run.text = text
    run.font.name = "Malgun Gothic"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def add_rule(slide, y, color=BLUE):
    shape = slide.shapes.add_shape(1, Inches(0.65), y, Inches(11.05), Pt(1.2))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.color.rgb = color


def fit_image(slide, image_path: Path, x, y, max_w, max_h):
    picture = slide.shapes.add_picture(str(image_path), x, y, width=max_w)
    if picture.height > max_h:
        ratio = max_h / picture.height
        picture.width = int(picture.width * ratio)
        picture.height = int(max_h)
    picture.left = int(x + (max_w - picture.width) / 2)
    picture.top = int(y + (max_h - picture.height) / 2)


def set_background(slide):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG


def add_gallery_slide(prs, title: str, subtitle: str, image_path: Path, accent=BLUE):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_textbox(slide, Inches(0.65), Inches(0.35), Inches(10.8), Inches(0.35), subtitle, 10, MUTED)
    add_textbox(slide, Inches(0.65), Inches(0.67), Inches(10.8), Inches(0.55), title, 20, INK, True)
    add_rule(slide, Inches(1.28), accent)
    fit_image(slide, image_path, Inches(0.75), Inches(1.55), Inches(11.0), Inches(5.1))
    return slide


def main():
    prs = Presentation()
    prs.slide_width = Inches(12.8)
    prs.slide_height = Inches(7.2)

    # Cover
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_textbox(slide, Inches(0.7), Inches(0.75), Inches(2.8), Inches(0.3), "SHARE PACKAGE", 11, BLUE, True)
    add_textbox(
        slide,
        Inches(0.7),
        Inches(1.35),
        Inches(9.8),
        Inches(1.25),
        "수도권 상급지 이동 루트 EDA\n이미지 갤러리",
        32,
        INK,
        True,
    )
    add_textbox(
        slide,
        Inches(0.75),
        Inches(3.0),
        Inches(8.8),
        Inches(0.7),
        "발표 슬라이드 이미지, EDA 도표, 디자인 레퍼런스를 한 파일에 모은 공유용 자료입니다.",
        16,
        MUTED,
    )
    for i, color in enumerate([BLUE, ORANGE, TEAL]):
        shape = slide.shapes.add_shape(1, Inches(0.75), Inches(4.65 + i * 0.35), Inches(7.9 - i * 1.1), Pt(3))
        shape.fill.solid()
        shape.fill.fore_color.rgb = color
        shape.line.color.rgb = color

    design_reference = ASSET_DIR / "ppt_design_reference_urban_data_atlas.png"
    if design_reference.exists():
        add_gallery_slide(prs, "디자인 시스템 레퍼런스", "01 / VISUAL SYSTEM", design_reference, BLUE)

    slide_images = sorted(SLIDE_IMAGE_DIR.glob("*.PNG"), key=lambda p: int("".join(filter(str.isdigit, p.stem)) or 0))
    for idx, path in enumerate(slide_images, start=1):
        add_gallery_slide(prs, f"발표 슬라이드 이미지 {idx:02d}", "02 / SLIDE EXPORTS", path, ORANGE)

    chart_images = sorted(CHART_DIR.glob("*_readable.png"))
    for idx, path in enumerate(chart_images, start=1):
        title = path.stem.replace("_", " ")
        add_gallery_slide(prs, f"EDA 도표 {idx:02d}: {title}", "03 / EDA CHARTS", path, TEAL)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prs.save(OUT_PATH)
    print(OUT_PATH)


if __name__ == "__main__":
    main()
