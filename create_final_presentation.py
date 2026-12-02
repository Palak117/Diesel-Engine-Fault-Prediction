import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

# ---------------------------------------------------------
# CONSTANTS & PALETTE (Clean Light Theme per SOC Style)
# ---------------------------------------------------------
SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)

BG_LIGHT = RGBColor(248, 250, 252)     # #F8FAFC Very Light Grey Canvas
BG_WHITE = RGBColor(255, 255, 255)     # #FFFFFF Pure White
CARD_BG = RGBColor(255, 255, 255)      # #FFFFFF Card Fill
CARD_BG_SOFT = RGBColor(241, 245, 249) # #F1F5F9 Soft Slate Fill
CARD_BORDER = RGBColor(226, 232, 240)  # #E2E8F0 Clean Light Border
CARD_BORDER_BLUE = RGBColor(186, 230, 253) # #BAE6FD Soft Light Blue Border

PRIMARY_BLUE = RGBColor(14, 165, 233)  # #0EA5E9 Light Blue / Sky
DARK_BLUE = RGBColor(2, 132, 199)      # #0284C7 Rich Blue Accent
SOFT_CYAN = RGBColor(6, 182, 212)      # #06B6D4 Soft Cyan Accent
GREEN_ACCENT = RGBColor(16, 185, 129)  # #10B981 Soft Emerald Green
AMBER_ACCENT = RGBColor(245, 158, 11)  # #F59E0B Warm Amber
RED_ALERT = RGBColor(220, 38, 38)      # #DC2626 Clean Red

TEXT_MAIN = RGBColor(15, 23, 42)       # #0F172A Dark Slate Text
TEXT_BODY = RGBColor(30, 41, 59)       # #1E293B Dark Grey
TEXT_MUTED = RGBColor(100, 116, 139)   # #64748B Slate Muted Text

IMAGE_DIR = r"C:\Users\PALAK\.gemini\antigravity\brain\de7c49ae-676a-429e-a86b-60b4ae711e3a"

IMG_MODULE_1 = os.path.join(IMAGE_DIR, "live_acceptance_module_1_workbench.png")
IMG_MODULE_2 = os.path.join(IMAGE_DIR, "live_acceptance_module_2_forecasting.png")
IMG_MODULE_3 = os.path.join(IMAGE_DIR, "live_acceptance_module_3_digital_twin.png")
IMG_MODULE_4 = os.path.join(IMAGE_DIR, "live_acceptance_module_4_history.png")
IMG_MODULE_5 = os.path.join(IMAGE_DIR, "live_acceptance_module_5_analytics.png")
IMG_CHART = r"c:\Users\PALAK\Desktop\AutoGuard_AI\forecasting_r2_chart.png"

# ---------------------------------------------------------
# CORE BUILDER HELPERS
# ---------------------------------------------------------
def create_deck():
    prs = Presentation()
    prs.slide_width = SLIDE_WIDTH
    prs.slide_height = SLIDE_HEIGHT
    return prs

def set_slide_background(slide):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), SLIDE_WIDTH, SLIDE_HEIGHT)
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG_LIGHT
    bg.line.fill.background()
    return bg

def add_header(slide, title, category="AUTOGUARD AI  •  POWERTRAIN DIAGNOSTICS & FORECASTING"):
    # Subtle top category badge
    cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.733), Inches(0.32))
    tf_c = cat_box.text_frame
    tf_c.word_wrap = True
    tf_c.margin_left = tf_c.margin_right = tf_c.margin_top = tf_c.margin_bottom = 0
    p_c = tf_c.paragraphs[0]
    p_c.text = category.upper()
    p_c.font.size = Pt(11.5)
    p_c.font.bold = True
    p_c.font.color.rgb = DARK_BLUE
    p_c.font.name = "Segoe UI"

    # Main slide title (30–34 pt bold)
    title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.72), Inches(11.733), Inches(0.65))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True
    tf_t.margin_left = tf_t.margin_right = tf_t.margin_top = tf_t.margin_bottom = 0
    p_t = tf_t.paragraphs[0]
    p_t.text = title
    p_t.font.size = Pt(32)
    p_t.font.bold = True
    p_t.font.color.rgb = TEXT_MAIN
    p_t.font.name = "Segoe UI"

    # Thin horizontal accent divider under title
    div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.45), Inches(11.733), Inches(0.02))
    div.fill.solid()
    div.fill.fore_color.rgb = CARD_BORDER
    div.line.fill.background()

def add_card(slide, left, top, width, height, bg_color=CARD_BG, border_color=CARD_BORDER):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    if border_color:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(1.5)
    else:
        shape.line.fill.background()
    return shape

def add_left_bullets(slide, points, left=Inches(0.8), top=Inches(1.85), width=Inches(5.4), font_size=Pt(24), spacing=Pt(16)):
    """Creates short, punchy, highly readable bullet points on the left."""
    tb = slide.shapes.add_textbox(left, top, width, Inches(5.1))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    for i, pt_text in enumerate(points):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "•  " + pt_text
        p.font.size = font_size
        p.font.color.rgb = TEXT_BODY
        p.font.name = "Segoe UI"
        if i > 0:
            p.space_before = spacing

# ---------------------------------------------------------
# SLIDES IMPLEMENTATION (EXACTLY 12 SLIDES PER USER SPEC)
# ---------------------------------------------------------

def build_slide_1(prs):
    """SLIDE 1 – TITLE PAGE"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)

    # Accent decorative pill tag
    tag_card = add_card(slide, Inches(0.8), Inches(1.1), Inches(4.3), Inches(0.45), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER_BLUE)
    tb_tag = slide.shapes.add_textbox(Inches(0.95), Inches(1.18), Inches(4.1), Inches(0.35))
    tf_tag = tb_tag.text_frame
    tf_tag.margin_left = tf_tag.margin_right = tf_tag.margin_top = tf_tag.margin_bottom = 0
    p_tag = tf_tag.paragraphs[0]
    p_tag.text = "RESEARCH PROJECT PRESENTATION"
    p_tag.font.size = Pt(12)
    p_tag.font.bold = True
    p_tag.font.color.rgb = DARK_BLUE
    p_tag.font.name = "Segoe UI"

    # Main Project Title (Large 48 pt bold)
    tb_title = slide.shapes.add_textbox(Inches(0.8), Inches(1.75), Inches(11.733), Inches(1.1))
    tf_title = tb_title.text_frame
    tf_title.word_wrap = True
    tf_title.margin_left = tf_title.margin_right = tf_title.margin_top = tf_title.margin_bottom = 0
    p_title = tf_title.paragraphs[0]
    p_title.text = "AutoGuard AI"
    p_title.font.size = Pt(48)
    p_title.font.bold = True
    p_title.font.color.rgb = TEXT_MAIN
    p_title.font.name = "Segoe UI"

    # Research Topic Subtitle (22 pt)
    tb_sub = slide.shapes.add_textbox(Inches(0.8), Inches(2.9), Inches(11.733), Inches(0.75))
    tf_sub = tb_sub.text_frame
    tf_sub.word_wrap = True
    tf_sub.margin_left = tf_sub.margin_right = tf_sub.margin_top = tf_sub.margin_bottom = 0
    p_sub = tf_sub.paragraphs[0]
    p_sub.text = "Machine Learning-Based Diesel Engine Fault Prediction and Sensor Forecasting"
    p_sub.font.size = Pt(22)
    p_sub.font.color.rgb = DARK_BLUE
    p_sub.font.name = "Segoe UI"

    # Accent Divider
    div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(3.85), Inches(11.733), Inches(0.03))
    div.fill.solid()
    div.fill.fore_color.rgb = PRIMARY_BLUE
    div.line.fill.background()

    # 3 Clean White Metadata Cards
    card_w = Inches(3.64)
    card_h = Inches(1.9)
    card_top = Inches(4.5)
    xs = [Inches(0.8), Inches(4.84), Inches(8.88)]

    # Card 1: Presented By
    add_card(slide, xs[0], card_top, card_w, card_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
    tb1 = slide.shapes.add_textbox(xs[0] + Inches(0.25), card_top + Inches(0.25), card_w - Inches(0.5), card_h - Inches(0.5))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    tf1.margin_left = tf1.margin_right = tf1.margin_top = tf1.margin_bottom = 0
    p1_lbl = tf1.paragraphs[0]
    p1_lbl.text = "PRESENTED BY"
    p1_lbl.font.size = Pt(12)
    p1_lbl.font.bold = True
    p1_lbl.font.color.rgb = DARK_BLUE
    p1_lbl.font.name = "Segoe UI"
    p1_val = tf1.add_paragraph()
    p1_val.text = "Palakpreet Kaur"
    p1_val.font.size = Pt(22)
    p1_val.font.bold = True
    p1_val.font.color.rgb = TEXT_MAIN
    p1_val.font.name = "Segoe UI"
    p1_val.space_before = Pt(8)
    p1_sub = tf1.add_paragraph()
    p1_sub.text = "Project Researcher"
    p1_sub.font.size = Pt(13)
    p1_sub.font.color.rgb = TEXT_MUTED
    p1_sub.font.name = "Segoe UI"
    p1_sub.space_before = Pt(4)

    # Card 2: Academic Details
    add_card(slide, xs[1], card_top, card_w, card_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
    tb2 = slide.shapes.add_textbox(xs[1] + Inches(0.25), card_top + Inches(0.25), card_w - Inches(0.5), card_h - Inches(0.5))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_right = tf2.margin_top = tf2.margin_bottom = 0
    p2_lbl = tf2.paragraphs[0]
    p2_lbl.text = "ACADEMIC DETAILS"
    p2_lbl.font.size = Pt(12)
    p2_lbl.font.bold = True
    p2_lbl.font.color.rgb = DARK_BLUE
    p2_lbl.font.name = "Segoe UI"
    p2_val = tf2.add_paragraph()
    p2_val.text = "Section: K3P24MK"
    p2_val.font.size = Pt(22)
    p2_val.font.bold = True
    p2_val.font.color.rgb = TEXT_MAIN
    p2_val.font.name = "Segoe UI"
    p2_val.space_before = Pt(8)
    p2_sub = tf2.add_paragraph()
    p2_sub.text = "Degree Research Presentation"
    p2_sub.font.size = Pt(13)
    p2_sub.font.color.rgb = TEXT_MUTED
    p2_sub.font.name = "Segoe UI"
    p2_sub.space_before = Pt(4)

    # Card 3: Submitted To
    add_card(slide, xs[2], card_top, card_w, card_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
    tb3 = slide.shapes.add_textbox(xs[2] + Inches(0.25), card_top + Inches(0.25), card_w - Inches(0.5), card_h - Inches(0.5))
    tf3 = tb3.text_frame
    tf3.word_wrap = True
    tf3.margin_left = tf3.margin_right = tf3.margin_top = tf3.margin_bottom = 0
    p3_lbl = tf3.paragraphs[0]
    p3_lbl.text = "SUBMITTED TO"
    p3_lbl.font.size = Pt(12)
    p3_lbl.font.bold = True
    p3_lbl.font.color.rgb = GREEN_ACCENT
    p3_lbl.font.name = "Segoe UI"
    p3_val = tf3.add_paragraph()
    p3_val.text = "Dr. Vidhi Sood"
    p3_val.font.size = Pt(22)
    p3_val.font.bold = True
    p3_val.font.color.rgb = TEXT_MAIN
    p3_val.font.name = "Segoe UI"
    p3_val.space_before = Pt(8)
    p3_sub = tf3.add_paragraph()
    p3_sub.text = "Project Supervisor & Mentor"
    p3_sub.font.size = Pt(13)
    p3_sub.font.color.rgb = TEXT_MUTED
    p3_sub.font.name = "Segoe UI"
    p3_sub.space_before = Pt(4)


def build_slide_2(prs):
    """SLIDE 2 – INTRODUCTION (Explains what the project is)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Introduction", category="PROJECT OVERVIEW")

    # LEFT SIDE: 5 short points (5-9 words each, 23 pt)
    left_points = [
        "An ML-based diesel engine monitoring system.",
        "Analyses real-time engine sensor readings.",
        "Predicts healthy and faulty engine conditions.",
        "Forecasts future multi-step sensor behaviour.",
        "Displays results through an interactive dashboard."
    ]
    add_left_bullets(slide, left_points, left=Inches(0.8), top=Inches(1.95), width=Inches(5.4), font_size=Pt(23), spacing=Pt(18))

    # RIGHT SIDE: Clean system overview diagram
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    tb_rh = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(0.25), right_w - Inches(0.6), Inches(0.35))
    tf_rh = tb_rh.text_frame
    tf_rh.margin_left = tf_rh.margin_right = tf_rh.margin_top = tf_rh.margin_bottom = 0
    p_rh = tf_rh.paragraphs[0]
    p_rh.text = "AUTOGUARD AI SYSTEM ARCHITECTURE"
    p_rh.font.size = Pt(13.5)
    p_rh.font.bold = True
    p_rh.font.color.rgb = DARK_BLUE
    p_rh.font.name = "Segoe UI"

    stages = [
        ("1. Engine Sensor Ingestion", "Ingests 17 continuous physical channels at 1 Hz.", DARK_BLUE),
        ("2. ML Diagnostic Engine", "Dual MLP models detect faults and pinpoint root causes.", PRIMARY_BLUE),
        ("3. Ridge Forecasting Model", "Predicts future sensor readings across 4 time horizons.", GREEN_ACCENT),
        ("4. Interactive Dashboard & Twin", "Presents 3D WebGL engine and telemetry analytics.", AMBER_ACCENT)
    ]

    box_y = right_y + Inches(0.72)
    for st_title, st_desc, col in stages:
        box = add_card(slide, right_x + Inches(0.3), box_y, right_w - Inches(0.6), Inches(0.92), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(right_x + Inches(0.45), box_y + Inches(0.12), right_w - Inches(0.9), Inches(0.7))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p0 = tf.paragraphs[0]
        p0.text = st_title
        p0.font.size = Pt(14)
        p0.font.bold = True
        p0.font.color.rgb = col
        p0.font.name = "Segoe UI"
        p1 = tf.add_paragraph()
        p1.text = st_desc
        p1.font.size = Pt(11)
        p1.font.color.rgb = TEXT_BODY
        p1.font.name = "Segoe UI"
        p1.space_before = Pt(3)
        box_y += Inches(1.02)


def build_slide_3(prs):
    """SLIDE 3 – PROBLEM STATEMENT (Explains why this project is needed)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Problem Statement", category="INDUSTRIAL CHALLENGES")

    # LEFT SIDE: 5 short points (5-9 words each, 23 pt)
    left_points = [
        "Unexpected engine faults affect operating performance.",
        "Manual inspection can take significant time.",
        "Multiple sensors generate complex cross-coupled readings.",
        "Early fault identification remains highly challenging.",
        "Maintenance decisions need reliable diagnostic information."
    ]
    add_left_bullets(slide, left_points, left=Inches(0.8), top=Inches(1.95), width=Inches(5.4), font_size=Pt(23), spacing=Pt(18))

    # RIGHT SIDE: Problem vs Solution Comparison Diagram
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    tb_rh = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(0.25), right_w - Inches(0.6), Inches(0.35))
    tf_rh = tb_rh.text_frame
    tf_rh.margin_left = tf_rh.margin_right = tf_rh.margin_top = tf_rh.margin_bottom = 0
    p_rh = tf_rh.paragraphs[0]
    p_rh.text = "TRADITIONAL VS. INTELLIGENT DIAGNOSTICS"
    p_rh.font.size = Pt(13.5)
    p_rh.font.bold = True
    p_rh.font.color.rgb = DARK_BLUE
    p_rh.font.name = "Segoe UI"

    # Box 1: Traditional
    b1 = add_card(slide, right_x + Inches(0.3), right_y + Inches(0.72), right_w - Inches(0.6), Inches(1.95), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
    tb1 = slide.shapes.add_textbox(right_x + Inches(0.45), right_y + Inches(0.82), right_w - Inches(0.9), Inches(1.75))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    tf1.margin_left = tf1.margin_right = tf1.margin_top = tf1.margin_bottom = 0
    p0 = tf1.paragraphs[0]
    p0.text = "Traditional Maintenance (Reactive)"
    p0.font.size = Pt(14)
    p0.font.bold = True
    p0.font.color.rgb = RED_ALERT
    p0.font.name = "Segoe UI"
    pts_trad = [
        "• Fixed single-sensor threshold alarms trigger late.",
        "• High false alarm rate due to transient cycle noise.",
        "• Unplanned equipment downtime and high repair costs."
    ]
    for pt in pts_trad:
        p = tf1.add_paragraph()
        p.text = pt
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_BODY
        p.font.name = "Segoe UI"
        p.space_before = Pt(3)

    # Box 2: AutoGuard AI
    b2 = add_card(slide, right_x + Inches(0.3), right_y + Inches(2.82), right_w - Inches(0.6), Inches(2.0), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER_BLUE)
    tb2 = slide.shapes.add_textbox(right_x + Inches(0.45), right_y + Inches(2.92), right_w - Inches(0.9), Inches(1.8))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_right = tf2.margin_top = tf2.margin_bottom = 0
    p2 = tf2.paragraphs[0]
    p2.text = "AutoGuard AI Approach (Proactive)"
    p2.font.size = Pt(14)
    p2.font.bold = True
    p2.font.color.rgb = GREEN_ACCENT
    p2.font.name = "Segoe UI"
    pts_ag = [
        "• Machine learning models detect multi-sensor fault patterns.",
        "• Multi-horizon forecasting warns of impending failures.",
        "• 3D digital twin isolates affected engine subassemblies."
    ]
    for pt in pts_ag:
        p = tf2.add_paragraph()
        p.text = pt
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_BODY
        p.font.name = "Segoe UI"
        p.space_before = Pt(3)


def build_slide_4(prs):
    """SLIDE 4 – DATASET AND DATA SOURCE"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Dataset and Data Source", category="EMPIRICAL BENCHMARK")

    # LEFT SIDE: 5 short points (5-9 words each, 23 pt)
    left_points = [
        "Automotive Diesel Engine Dataset with Faults.",
        "Published benchmark sourced from Zenodo repository.",
        "Contains 1,572,243 recorded continuous samples.",
        "Monitors 17 continuous telemetry sensor channels.",
        "Simulated across 15 standard driving cycles."
    ]
    add_left_bullets(slide, left_points, left=Inches(0.8), top=Inches(1.95), width=Inches(5.4), font_size=Pt(23), spacing=Pt(18))

    # RIGHT SIDE: Clean card showing the 10 Actual Condition Classes
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    tb_rh = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(0.25), right_w - Inches(0.6), Inches(0.35))
    tf_rh = tb_rh.text_frame
    tf_rh.margin_left = tf_rh.margin_right = tf_rh.margin_top = tf_rh.margin_bottom = 0
    p_rh = tf_rh.paragraphs[0]
    p_rh.text = "THE 10 ACTUAL ENGINE CONDITION CLASSES"
    p_rh.font.size = Pt(13.5)
    p_rh.font.bold = True
    p_rh.font.color.rgb = DARK_BLUE
    p_rh.font.name = "Segoe UI"

    class_groups = [
        ("Normal Baseline (1 Class)", ["• Healthy (Nominal baseline engine operation)"], GREEN_ACCENT),
        ("EGR Valve Clogging (3 Classes)", ["• EGVClog_10, EGVClog_20, EGVClog_30 (10%, 20%, 30%)"], DARK_BLUE),
        ("MAF Sensor Low Drift (3 Classes)", ["• MAFLowDrift_70, MAFLowDrift_80, MAFLowDrift_90"], AMBER_ACCENT),
        ("MAP Sensor Low Drift (3 Classes)", ["• MAPLowDrift_70, MAPLowDrift_80, MAPLowDrift_90"], RED_ALERT)
    ]

    grp_y = right_y + Inches(0.72)
    for grp_title, items, col in class_groups:
        box = add_card(slide, right_x + Inches(0.3), grp_y, right_w - Inches(0.6), Inches(0.88), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(right_x + Inches(0.45), grp_y + Inches(0.1), right_w - Inches(0.9), Inches(0.7))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p0 = tf.paragraphs[0]
        p0.text = grp_title
        p0.font.size = Pt(13)
        p0.font.bold = True
        p0.font.color.rgb = col
        p0.font.name = "Segoe UI"
        for item in items:
            p1 = tf.add_paragraph()
            p1.text = item
            p1.font.size = Pt(11)
            p1.font.color.rgb = TEXT_BODY
            p1.font.name = "Segoe UI"
            p1.space_before = Pt(2)
        grp_y += Inches(0.96)

    # Reference footer
    tb_ref = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(4.68), right_w - Inches(0.6), Inches(0.32))
    tf_ref = tb_ref.text_frame
    tf_ref.margin_left = tf_ref.margin_right = tf_ref.margin_top = tf_ref.margin_bottom = 0
    p_ref = tf_ref.paragraphs[0]
    p_ref.text = "Zenodo DOI: 10.5281/zenodo.18467559 • Simulation-Based MVEM"
    p_ref.font.size = Pt(10)
    p_ref.font.color.rgb = TEXT_MUTED
    p_ref.font.name = "Segoe UI"


def build_slide_5(prs):
    """SLIDE 5 – PROJECT OBJECTIVES (Strictly Project Objectives)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Project Objectives", category="RESEARCH & SYSTEM GOALS")

    # LEFT SIDE: 5 short points (5-9 words each, 23 pt)
    left_points = [
        "Detect healthy and faulty engine conditions.",
        "Identify specific engine fault categories.",
        "Forecast future multi-step sensor readings.",
        "Visualize engine health condition in 3D.",
        "Support telemetry-based maintenance reassessment."
    ]
    add_left_bullets(slide, left_points, left=Inches(0.8), top=Inches(1.95), width=Inches(5.4), font_size=Pt(23), spacing=Pt(18))

    # RIGHT SIDE: Clean 5 Objective Goal Cards
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    tb_rh = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(0.2), right_w - Inches(0.6), Inches(0.35))
    tf_rh = tb_rh.text_frame
    tf_rh.margin_left = tf_rh.margin_right = tf_rh.margin_top = tf_rh.margin_bottom = 0
    p_rh = tf_rh.paragraphs[0]
    p_rh.text = "CORE PROJECT GOALS & DELIVERABLES"
    p_rh.font.size = Pt(13.5)
    p_rh.font.bold = True
    p_rh.font.color.rgb = DARK_BLUE
    p_rh.font.name = "Segoe UI"

    goals = [
        ("Goal 1: Binary Fault Detection", "Real-time binary gating to flag anomalous telemetry.", DARK_BLUE),
        ("Goal 2: Root-Cause Classification", "Pinpoints exact failure mode across 10 engine classes.", PRIMARY_BLUE),
        ("Goal 3: Multi-Horizon Forecasting", "Projects 17 sensors across +1, +3, +5, +10 horizons.", GREEN_ACCENT),
        ("Goal 4: 3D Digital Twin Representation", "WebGL Three.js model with 11 component health states.", AMBER_ACCENT),
        ("Goal 5: Maintenance Telemetry Retest", "Enables software reassessment of repaired sensor data.", RGBColor(147, 51, 234))
    ]

    card_y = right_y + Inches(0.65)
    for g_title, g_desc, col in goals:
        box = add_card(slide, right_x + Inches(0.3), card_y, right_w - Inches(0.6), Inches(0.82), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(right_x + Inches(0.45), card_y + Inches(0.1), right_w - Inches(0.9), Inches(0.65))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p0 = tf.paragraphs[0]
        p0.text = g_title
        p0.font.size = Pt(13)
        p0.font.bold = True
        p0.font.color.rgb = col
        p0.font.name = "Segoe UI"
        p1 = tf.add_paragraph()
        p1.text = g_desc
        p1.font.size = Pt(10.5)
        p1.font.color.rgb = TEXT_BODY
        p1.font.name = "Segoe UI"
        p1.space_before = Pt(2)
        card_y += Inches(0.88)


def build_slide_6(prs):
    """SLIDE 6 – FIVE DASHBOARD MODULES (Dedicated Module Slide)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Main Application Modules", category="SYSTEM INTERFACE ARCHITECTURE")

    # 5 Clean Cards spanning the slide (3 on left column, 2 on right column or 5 horizontal cards)
    # Let's do 5 clean wide cards with large readable text
    card_w = Inches(11.733)
    card_h = Inches(0.9)
    y_start = Inches(1.8)
    spacing = Inches(1.02)

    modules_data = [
        ("1. Diagnostic Workbench", "Runs engine fault diagnosis.", "Ingests live sensor streams, performs binary fault gating, and calculates multiclass root cause probabilities.", DARK_BLUE),
        ("2. Future Forecasting", "Predicts upcoming sensor values.", "Projects sensor trends across +1, +3, +5, and +10 time horizons to warn of impending failures.", PRIMARY_BLUE),
        ("3. Digital Twin & Stream", "Displays the engine in 3D.", "Renders an interactive Three.js 3D engine model highlighting 11 visual subassemblies with dynamic status colours.", GREEN_ACCENT),
        ("4. History & Maintenance", "Reviews records and reassesses telemetry.", "Stores persistent diagnostic session logs and enables software-level post-maintenance verification.", AMBER_ACCENT),
        ("5. Analytics & Audit", "Displays available analytics and audit information.", "Provides system activity monitoring, error distributions, sensor correlations, and model confidence tracking.", RGBColor(147, 51, 234))
    ]

    for i, (m_name, m_short, m_detail, col) in enumerate(modules_data):
        y_pos = y_start + Inches(i * 1.02)
        box = add_card(slide, Inches(0.8), y_pos, card_w, card_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

        tb = slide.shapes.add_textbox(Inches(1.1), y_pos + Inches(0.12), card_w - Inches(0.6), card_h - Inches(0.24))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

        p0 = tf.paragraphs[0]
        p0.text = f"{m_name}  —  {m_short}"
        p0.font.size = Pt(15)
        p0.font.bold = True
        p0.font.color.rgb = col
        p0.font.name = "Segoe UI"

        p1 = tf.add_paragraph()
        p1.text = m_detail
        p1.font.size = Pt(11)
        p1.font.color.rgb = TEXT_BODY
        p1.font.name = "Segoe UI"
        p1.space_before = Pt(3)


def build_slide_7(prs):
    """SLIDE 7 – COMPLETE PROJECT WORKFLOW (One large, simple flowchart)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Complete Project Workflow", category="END-TO-END PIPELINE")

    # One Large Readable Flowchart across the slide:
    # 2 Rows of 5 Boxes (10 stages total matching exact requested flow)
    # Flow: Dataset -> Preprocessing -> Feature Engineering -> Binary Classification -> Multiclass Classification
    #       -> Sensor Forecasting -> FastAPI Backend -> React Dashboard & Digital Twin -> Database & Maintenance Records
    card_w = Inches(2.18)
    card_h = Inches(2.1)
    row1_y = Inches(1.95)
    row2_y = Inches(4.75)
    xs = [Inches(0.8), Inches(3.2), Inches(5.6), Inches(8.0), Inches(10.4)]

    flow_steps = [
        # Row 1 (Stages 1 to 5)
        ("1. Dataset", "Automotive diesel engine benchmark with 1.57M samples.", DARK_BLUE),
        ("2. Preprocessing", "Causal cleaning & 80:20 chronological partition.", PRIMARY_BLUE),
        ("3. Feature Eng.", "166 Causal features: diffs, stats, and residuals.", GREEN_ACCENT),
        ("4. Binary MLP", "Gating model detects Healthy vs Faulty state.", AMBER_ACCENT),
        ("5. Multiclass MLP", "Identifies specific 10-class failure mode.", RED_ALERT),
        # Row 2 (Stages 6 to 10)
        ("6. Forecasting", "Ridge regression predicts +1, +3, +5, +10 steps.", DARK_BLUE),
        ("7. FastAPI Backend", "RESTful API provides sub-100ms model inference.", PRIMARY_BLUE),
        ("8. React Dashboard", "Interactive visual console for field technicians.", GREEN_ACCENT),
        ("9. 3D Digital Twin", "Three.js WebGL model with 11 subassemblies.", AMBER_ACCENT),
        ("10. Maintenance DB", "Neon PostgreSQL stores records for retesting.", RGBColor(147, 51, 234))
    ]

    for i, (title, desc, col) in enumerate(flow_steps):
        row = i // 5
        col_idx = i % 5
        y_pos = row1_y if row == 0 else row2_y
        x_pos = xs[col_idx]

        # Card container
        add_card(slide, x_pos, y_pos, card_w, card_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

        # Stage number badge
        badge = add_card(slide, x_pos + Inches(0.15), y_pos + Inches(0.18), Inches(0.9), Inches(0.3), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER_BLUE)
        tb_b = slide.shapes.add_textbox(x_pos + Inches(0.18), y_pos + Inches(0.22), Inches(0.85), Inches(0.25))
        tf_b = tb_b.text_frame
        tf_b.margin_left = tf_b.margin_right = tf_b.margin_top = tf_b.margin_bottom = 0
        p_b = tf_b.paragraphs[0]
        p_b.text = f"STAGE {i+1}"
        p_b.font.size = Pt(9.5)
        p_b.font.bold = True
        p_b.font.color.rgb = col
        p_b.font.name = "Segoe UI"

        # Text
        tb = slide.shapes.add_textbox(x_pos + Inches(0.15), y_pos + Inches(0.6), card_w - Inches(0.3), card_h - Inches(0.7))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p1 = tf.paragraphs[0]
        p1.text = title
        p1.font.size = Pt(14)
        p1.font.bold = True
        p1.font.color.rgb = TEXT_MAIN
        p1.font.name = "Segoe UI"

        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.size = Pt(10.5)
        p2.font.color.rgb = TEXT_BODY
        p2.font.name = "Segoe UI"
        p2.space_before = Pt(5)


def build_slide_8(prs):
    """SLIDE 8 – DATA PREPROCESSING AND FEATURE ENGINEERING"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Data Preprocessing & Feature Engineering", category="FEATURE TRANSFORMATION")

    # LEFT SIDE: 5 short points (5-9 words each, 23 pt)
    left_points = [
        "17 Original continuous sensor channels.",
        "Data validation and causal cleaning.",
        "Chronological 80:20 development and test split.",
        "Rolling statistics and first difference features.",
        "Learned physics-based residual features."
    ]
    add_left_bullets(slide, left_points, left=Inches(0.8), top=Inches(1.95), width=Inches(5.4), font_size=Pt(23), spacing=Pt(16))

    # Highlight Callout Box on Left Bottom
    hl_card = add_card(slide, Inches(0.8), Inches(5.45), Inches(5.4), Inches(1.3), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER_BLUE)
    tb_hl = slide.shapes.add_textbox(Inches(1.0), Inches(5.58), Inches(5.0), Inches(1.05))
    tf_hl = tb_hl.text_frame
    tf_hl.word_wrap = True
    tf_hl.margin_left = tf_hl.margin_right = tf_hl.margin_top = tf_hl.margin_bottom = 0
    p_hl0 = tf_hl.paragraphs[0]
    p_hl0.text = "CORE FEATURE TRANSFORMATION"
    p_hl0.font.size = Pt(11)
    p_hl0.font.bold = True
    p_hl0.font.color.rgb = DARK_BLUE
    p_hl0.font.name = "Segoe UI"
    p_hl1 = tf_hl.add_paragraph()
    p_hl1.text = "17 Channels → 166 Classification Features"
    p_hl1.font.size = Pt(18)
    p_hl1.font.bold = True
    p_hl1.font.color.rgb = GREEN_ACCENT
    p_hl1.font.name = "Segoe UI"
    p_hl1.space_before = Pt(3)

    # RIGHT SIDE: Large Transformation Diagram
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    tb_rh = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(0.25), right_w - Inches(0.6), Inches(0.35))
    tf_rh = tb_rh.text_frame
    tf_rh.margin_left = tf_rh.margin_right = tf_rh.margin_top = tf_rh.margin_bottom = 0
    p_rh = tf_rh.paragraphs[0]
    p_rh.text = "CAUSAL FEATURE BREAKDOWN"
    p_rh.font.size = Pt(13.5)
    p_rh.font.bold = True
    p_rh.font.color.rgb = DARK_BLUE
    p_rh.font.name = "Segoe UI"

    # Step 1
    b1 = add_card(slide, right_x + Inches(0.3), right_y + Inches(0.7), right_w - Inches(0.6), Inches(0.9), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
    tb1 = slide.shapes.add_textbox(right_x + Inches(0.45), right_y + Inches(0.8), right_w - Inches(0.9), Inches(0.7))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    tf1.margin_left = tf1.margin_right = tf1.margin_top = tf1.margin_bottom = 0
    p1 = tf1.paragraphs[0]
    p1.text = "17 Raw Continuous Sensor Channels"
    p1.font.size = Pt(14)
    p1.font.bold = True
    p1.font.color.rgb = DARK_BLUE
    p1_sub = tf1.add_paragraph()
    p1_sub.text = "Engine RPM, pressures, temperatures, fuel flow, and torque."
    p1_sub.font.size = Pt(11)
    p1_sub.font.color.rgb = TEXT_BODY
    p1_sub.space_before = Pt(2)

    # Down arrow
    tb_arr1 = slide.shapes.add_textbox(right_x + Inches(2.7), right_y + Inches(1.65), Inches(0.6), Inches(0.35))
    tf_arr1 = tb_arr1.text_frame
    tf_arr1.margin_left = tf_arr1.margin_right = tf_arr1.margin_top = tf_arr1.margin_bottom = 0
    p_a1 = tf_arr1.paragraphs[0]
    p_a1.text = "▼"
    p_a1.font.size = Pt(15)
    p_a1.font.bold = True
    p_a1.font.color.rgb = PRIMARY_BLUE
    p_a1.alignment = PP_ALIGN.CENTER

    # Step 2
    b2 = add_card(slide, right_x + Inches(0.3), right_y + Inches(2.05), right_w - Inches(0.6), Inches(1.4), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
    tb2 = slide.shapes.add_textbox(right_x + Inches(0.45), right_y + Inches(2.15), right_w - Inches(0.9), Inches(1.2))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_right = tf2.margin_top = tf2.margin_bottom = 0
    p2 = tf2.paragraphs[0]
    p2.text = "Causal Engineering Pipeline"
    p2.font.size = Pt(14)
    p2.font.bold = True
    p2.font.color.rgb = GREEN_ACCENT
    items = [
        "• 17 Base signals + 17 backward first differences (Δx)",
        "• 68 Rolling window statistics (mean & std across w=5, 10)",
        "• 64 Physics residuals (operating-point & cross-sensor)"
    ]
    for it in items:
        p = tf2.add_paragraph()
        p.text = it
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_BODY
        p.space_before = Pt(2)

    # Down arrow
    tb_arr2 = slide.shapes.add_textbox(right_x + Inches(2.7), right_y + Inches(3.5), Inches(0.6), Inches(0.35))
    tf_arr2 = tb_arr2.text_frame
    tf_arr2.margin_left = tf_arr2.margin_right = tf_arr2.margin_top = tf_arr2.margin_bottom = 0
    p_a2 = tf_arr2.paragraphs[0]
    p_a2.text = "▼"
    p_a2.font.size = Pt(15)
    p_a2.font.bold = True
    p_a2.font.color.rgb = PRIMARY_BLUE
    p_a2.alignment = PP_ALIGN.CENTER

    # Step 3
    b3 = add_card(slide, right_x + Inches(0.3), right_y + Inches(3.9), right_w - Inches(0.6), Inches(0.95), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
    tb3 = slide.shapes.add_textbox(right_x + Inches(0.45), right_y + Inches(3.98), right_w - Inches(0.9), Inches(0.8))
    tf3 = tb3.text_frame
    tf3.word_wrap = True
    tf3.margin_left = tf3.margin_right = tf3.margin_top = tf3.margin_bottom = 0
    p3 = tf3.paragraphs[0]
    p3.text = "166 Engineered Classifier Features"
    p3.font.size = Pt(14)
    p3.font.bold = True
    p3.font.color.rgb = DARK_BLUE
    p3_sub = tf3.add_paragraph()
    p3_sub.text = "+ 170 dynamic lag features projecting 68 multi-horizon targets."
    p3_sub.font.size = Pt(11)
    p3_sub.font.color.rgb = TEXT_BODY
    p3_sub.space_before = Pt(2)


def build_slide_9(prs):
    """SLIDE 9 – MACHINE LEARNING MODELS (Three implemented models)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Machine Learning Models", category="ALGORITHM ARCHITECTURE")

    # 3 Clean Model Cards spanning the slide
    card_w = Inches(3.64)
    card_h = Inches(5.1)
    card_y = Inches(1.85)
    xs = [Inches(0.8), Inches(4.84), Inches(8.88)]

    # Model 1: Binary MLP
    add_card(slide, xs[0], card_y, card_w, card_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
    tb1 = slide.shapes.add_textbox(xs[0] + Inches(0.25), card_y + Inches(0.25), card_w - Inches(0.5), card_h - Inches(0.5))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    tf1.margin_left = tf1.margin_right = tf1.margin_top = tf1.margin_bottom = 0

    p1_t = tf1.paragraphs[0]
    p1_t.text = "BINARY MLP"
    p1_t.font.size = Pt(16)
    p1_t.font.bold = True
    p1_t.font.color.rgb = DARK_BLUE

    p1_sub = tf1.add_paragraph()
    p1_sub.text = "Predicts Healthy or Faulty."
    p1_sub.font.size = Pt(13)
    p1_sub.font.bold = True
    p1_sub.font.color.rgb = GREEN_ACCENT
    p1_sub.space_before = Pt(4)

    m1_points = [
        "Architecture: Input (166) → Dense(128) → Dense(64) → Sigmoid(1)",
        "Calibrated decision threshold: 0.45 operational",
        "Role: Rapid binary gating to detect fault presence",
        "Trained using Binary Cross-Entropy with Adam"
    ]
    for pt in m1_points:
        p = tf1.add_paragraph()
        p.text = "• " + pt
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_BODY
        p.space_before = Pt(8)

    # Model 2: Multiclass MLP
    add_card(slide, xs[1], card_y, card_w, card_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
    tb2 = slide.shapes.add_textbox(xs[1] + Inches(0.25), card_y + Inches(0.25), card_w - Inches(0.5), card_h - Inches(0.5))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_right = tf2.margin_top = tf2.margin_bottom = 0

    p2_t = tf2.paragraphs[0]
    p2_t.text = "MULTICLASS MLP"
    p2_t.font.size = Pt(16)
    p2_t.font.bold = True
    p2_t.font.color.rgb = DARK_BLUE

    p2_sub = tf2.add_paragraph()
    p2_sub.text = "Identifies 10 engine conditions."
    p2_sub.font.size = Pt(13)
    p2_sub.font.bold = True
    p2_sub.font.color.rgb = PRIMARY_BLUE
    p2_sub.space_before = Pt(4)

    m2_points = [
        "Architecture: Input (166) → Dense(192) → Dense(96) → Softmax(10)",
        "Outputs probability distribution across 10 classes",
        "Pinpoints specific root cause failure mode",
        "Categorical Cross-Entropy with validation early stopping"
    ]
    for pt in m2_points:
        p = tf2.add_paragraph()
        p.text = "• " + pt
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_BODY
        p.space_before = Pt(8)

    # Model 3: Ridge Regression
    add_card(slide, xs[2], card_y, card_w, card_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
    tb3 = slide.shapes.add_textbox(xs[2] + Inches(0.25), card_y + Inches(0.25), card_w - Inches(0.5), card_h - Inches(0.5))
    tf3 = tb3.text_frame
    tf3.word_wrap = True
    tf3.margin_left = tf3.margin_right = tf3.margin_top = tf3.margin_bottom = 0

    p3_t = tf3.paragraphs[0]
    p3_t.text = "RIDGE REGRESSION"
    p3_t.font.size = Pt(16)
    p3_t.font.bold = True
    p3_t.font.color.rgb = DARK_BLUE

    p3_sub = tf3.add_paragraph()
    p3_sub.text = "Forecasts 17 sensor channels."
    p3_sub.font.size = Pt(13)
    p3_sub.font.bold = True
    p3_sub.font.color.rgb = AMBER_ACCENT
    p3_sub.space_before = Pt(4)

    m3_points = [
        "Predicts +1, +3, +5, and +10 forward steps",
        "Simultaneously models 68 continuous targets",
        "L2 Regularized regression with parameter alpha = 10.0",
        "Closed-form analytical solution ensures fast inference"
    ]
    for pt in m3_points:
        p = tf3.add_paragraph()
        p.text = "• " + pt
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_BODY
        p.space_before = Pt(8)


def build_slide_10(prs):
    """SLIDE 10 – EXPERIMENTAL RESULTS (Clear metrics & large line chart)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Experimental Results", category="BENCHMARK EVALUATION")

    # LEFT SIDE: Large Metric Cards
    left_x = Inches(0.8)
    left_y = Inches(1.85)
    left_w = Inches(5.4)
    left_h = Inches(5.1)

    add_card(slide, left_x, left_y, left_w, left_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    tb_lh = slide.shapes.add_textbox(left_x + Inches(0.3), left_y + Inches(0.25), left_w - Inches(0.6), Inches(0.35))
    tf_lh = tb_lh.text_frame
    tf_lh.margin_left = tf_lh.margin_right = tf_lh.margin_top = tf_lh.margin_bottom = 0
    p_lh = tf_lh.paragraphs[0]
    p_lh.text = "CLASSIFICATION PERFORMANCE"
    p_lh.font.size = Pt(13.5)
    p_lh.font.bold = True
    p_lh.font.color.rgb = DARK_BLUE
    p_lh.font.name = "Segoe UI"

    metrics_boxes = [
        ("Binary Classification", [
            ("Accuracy", "89.24%"),
            ("Balanced Accuracy", "92.54%"),
            ("Fault F1-Score", "92.47%")
        ], DARK_BLUE),
        ("Multiclass Classification", [
            ("Accuracy", "77.60%"),
            ("Macro F1-Score", "78.03%")
        ], GREEN_ACCENT)
    ]

    b_y = left_y + Inches(0.7)
    for title, rows, col in metrics_boxes:
        h = Inches(1.55) if len(rows) == 3 else Inches(1.25)
        box = add_card(slide, left_x + Inches(0.3), b_y, left_w - Inches(0.6), h, bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(left_x + Inches(0.45), b_y + Inches(0.12), left_w - Inches(0.9), h - Inches(0.24))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p0 = tf.paragraphs[0]
        p0.text = title
        p0.font.size = Pt(13)
        p0.font.bold = True
        p0.font.color.rgb = col
        p0.font.name = "Segoe UI"

        for label, val in rows:
            p = tf.add_paragraph()
            p.text = f"•  {label}:  {val}"
            p.font.size = Pt(12)
            p.font.bold = True
            p.font.color.rgb = TEXT_MAIN
            p.font.name = "Segoe UI"
            p.space_before = Pt(3)

        b_y += h + Inches(0.2)

    # Footnote
    tb_fn = slide.shapes.add_textbox(left_x + Inches(0.3), left_y + Inches(4.55), left_w - Inches(0.6), Inches(0.4))
    tf_fn = tb_fn.text_frame
    tf_fn.margin_left = tf_fn.margin_right = tf_fn.margin_top = tf_fn.margin_bottom = 0
    p_fn = tf_fn.paragraphs[0]
    p_fn.text = "Results from an independent chronological test partition (N = 314,475)."
    p_fn.font.size = Pt(10)
    p_fn.font.color.rgb = TEXT_MUTED
    p_fn.font.name = "Segoe UI"

    # RIGHT SIDE: Large, Clear Forecasting Line Chart
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    if os.path.exists(IMG_CHART):
        slide.shapes.add_picture(IMG_CHART, right_x + Inches(0.2), right_y + Inches(0.25), width=Inches(5.5), height=Inches(4.5))


def build_slide_11(prs):
    """SLIDE 11 – APPLICATION WORKING AND TECHNOLOGY (High-res screenshots + Tech Stack)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Application Working & Technology", category="PRODUCTION IMPLEMENTATION")

    # Top Area: Two Large Genuine Screenshots Side by Side
    # Priority: Diagnostic Workbench & 3D Digital Twin
    img_w = Inches(5.66)
    img_h = Inches(3.4)
    top_y = Inches(1.8)
    xs = [Inches(0.8), Inches(6.86)]

    # Screenshot 1 Card: Diagnostic Workbench
    add_card(slide, xs[0], top_y, img_w, img_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
    tb1_t = slide.shapes.add_textbox(xs[0] + Inches(0.2), top_y + Inches(0.12), img_w - Inches(0.4), Inches(0.32))
    tf1_t = tb1_t.text_frame
    tf1_t.margin_left = tf1_t.margin_right = tf1_t.margin_top = tf1_t.margin_bottom = 0
    p1 = tf1_t.paragraphs[0]
    p1.text = "Diagnostic Workbench  —  Real-Time Fault Diagnosis"
    p1.font.size = Pt(12)
    p1.font.bold = True
    p1.font.color.rgb = DARK_BLUE

    if os.path.exists(IMG_MODULE_1):
        slide.shapes.add_picture(IMG_MODULE_1, xs[0] + Inches(0.15), top_y + Inches(0.45), width=img_w - Inches(0.3), height=img_h - Inches(0.55))

    # Screenshot 2 Card: 3D Digital Twin & Stream
    add_card(slide, xs[1], top_y, img_w, img_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
    tb2_t = slide.shapes.add_textbox(xs[1] + Inches(0.2), top_y + Inches(0.12), img_w - Inches(0.4), Inches(0.32))
    tf2_t = tb2_t.text_frame
    tf2_t.margin_left = tf2_t.margin_right = tf2_t.margin_top = tf2_t.margin_bottom = 0
    p2 = tf2_t.paragraphs[0]
    p2.text = "Digital Twin & Stream  —  Interactive 3D WebGL Model"
    p2.font.size = Pt(12)
    p2.font.bold = True
    p2.font.color.rgb = GREEN_ACCENT

    if os.path.exists(IMG_MODULE_3):
        slide.shapes.add_picture(IMG_MODULE_3, xs[1] + Inches(0.15), top_y + Inches(0.45), width=img_w - Inches(0.3), height=img_h - Inches(0.55))

    # Bottom Area: Technology Stack in 4 Clean Cards
    bot_y = Inches(5.45)
    card_st_w = Inches(2.72)
    card_st_h = Inches(1.5)
    xs_st = [Inches(0.8), Inches(3.8), Inches(6.8), Inches(9.8)]

    tech_stack = [
        ("Frontend", "React 19.1.0", "Interactive dashboard UI with responsive telemetry controls.", DARK_BLUE),
        ("Backend", "FastAPI 0.116.1", "High-speed REST API serving ML classification and regression.", PRIMARY_BLUE),
        ("3D Digital Twin", "Three.js 0.187.0", "WebGL engine model with 11 color-coded subassemblies.", GREEN_ACCENT),
        ("Database", "Neon PostgreSQL", "Serverless database storing diagnostic logs and retest records.", AMBER_ACCENT)
    ]

    for i, (layer, name, desc, col) in enumerate(tech_stack):
        add_card(slide, xs_st[i], bot_y, card_st_w, card_st_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(xs_st[i] + Inches(0.2), bot_y + Inches(0.15), card_st_w - Inches(0.4), card_st_h - Inches(0.3))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

        p0 = tf.paragraphs[0]
        p0.text = layer.upper()
        p0.font.size = Pt(10)
        p0.font.bold = True
        p0.font.color.rgb = col

        p1 = tf.add_paragraph()
        p1.text = name
        p1.font.size = Pt(15)
        p1.font.bold = True
        p1.font.color.rgb = TEXT_MAIN
        p1.space_before = Pt(3)

        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.size = Pt(9.5)
        p2.font.color.rgb = TEXT_MUTED
        p2.space_before = Pt(3)


def build_slide_12(prs):
    """SLIDE 12 – THANK YOU (Displays ONLY: THANK YOU!, AutoGuard AI, Presented By, Submitted To)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)

    # Clean centered card container
    card_w = Inches(8.5)
    card_h = Inches(4.8)
    card_x = Inches(2.416)
    card_y = Inches(1.35)

    add_card(slide, card_x, card_y, card_w, card_h, bg_color=BG_WHITE, border_color=CARD_BORDER_BLUE)

    tb = slide.shapes.add_textbox(card_x + Inches(0.5), card_y + Inches(0.6), card_w - Inches(1.0), card_h - Inches(1.2))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p_ty = tf.paragraphs[0]
    p_ty.text = "THANK YOU!"
    p_ty.font.size = Pt(54)
    p_ty.font.bold = True
    p_ty.font.color.rgb = PRIMARY_BLUE
    p_ty.font.name = "Segoe UI"
    p_ty.alignment = PP_ALIGN.CENTER

    p_proj = tf.add_paragraph()
    p_proj.text = "AutoGuard AI"
    p_proj.font.size = Pt(32)
    p_proj.font.bold = True
    p_proj.font.color.rgb = TEXT_MAIN
    p_proj.font.name = "Segoe UI"
    p_proj.alignment = PP_ALIGN.CENTER
    p_proj.space_before = Pt(16)

    # Divider line
    div = tf.add_paragraph()
    div.text = "━━━━━━━━━━━━━━━━━━━━━━"
    div.font.size = Pt(12)
    div.font.color.rgb = CARD_BORDER
    div.alignment = PP_ALIGN.CENTER
    div.space_before = Pt(12)

    p_by = tf.add_paragraph()
    p_by.text = "Presented By: Palakpreet Kaur"
    p_by.font.size = Pt(22)
    p_by.font.bold = True
    p_by.font.color.rgb = DARK_BLUE
    p_by.font.name = "Segoe UI"
    p_by.alignment = PP_ALIGN.CENTER
    p_by.space_before = Pt(14)

    p_to = tf.add_paragraph()
    p_to.text = "Submitted To: Dr. Vidhi Sood"
    p_to.font.size = Pt(22)
    p_to.font.bold = True
    p_to.font.color.rgb = TEXT_BODY
    p_to.font.name = "Segoe UI"
    p_to.alignment = PP_ALIGN.CENTER
    p_to.space_before = Pt(8)


# ---------------------------------------------------------
# MAIN EXECUTION
# ---------------------------------------------------------
def main():
    prs = create_deck()
    print("Generating AutoGuard AI Final Presentation (Exact 12-Slide Structure)...")

    build_slide_1(prs)
    build_slide_2(prs)
    build_slide_3(prs)
    build_slide_4(prs)
    build_slide_5(prs)
    build_slide_6(prs)
    build_slide_7(prs)
    build_slide_8(prs)
    build_slide_9(prs)
    build_slide_10(prs)
    build_slide_11(prs)
    build_slide_12(prs)

    output_pptx = r"c:\Users\PALAK\Desktop\AutoGuard_AI\AutoGuard_AI_Final_Presentation.pptx"
    prs.save(output_pptx)
    print(f"Presentation saved successfully to: {output_pptx}")
    print(f"Total slides generated: {len(prs.slides)}")

if __name__ == "__main__":
    main()
