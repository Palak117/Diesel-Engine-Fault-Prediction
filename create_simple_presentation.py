import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

# ---------------------------------------------------------
# CONSTANTS & PALETTE (Clean Light Theme per SAT-SA Style)
# ---------------------------------------------------------
SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)

BG_LIGHT = RGBColor(248, 250, 252)     # #F8FAFC Very Light Grey / Off-white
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

TEXT_MAIN = RGBColor(15, 23, 42)       # #0F172A Dark Slate Text
TEXT_BODY = RGBColor(30, 41, 59)       # #1E293B Dark Grey
TEXT_MUTED = RGBColor(100, 116, 139)   # #64748B Slate Muted Text

IMAGE_DIR = r"C:\Users\PALAK\.gemini\antigravity\brain\de7c49ae-676a-429e-a86b-60b4ae711e3a"

IMG_MODULE_1 = os.path.join(IMAGE_DIR, "live_acceptance_module_1_workbench.png")
IMG_MODULE_2 = os.path.join(IMAGE_DIR, "live_acceptance_module_2_forecasting.png")
IMG_MODULE_3 = os.path.join(IMAGE_DIR, "live_acceptance_module_3_digital_twin.png")
IMG_MODULE_4 = os.path.join(IMAGE_DIR, "live_acceptance_module_4_history.png")
IMG_MODULE_5 = os.path.join(IMAGE_DIR, "live_acceptance_module_5_analytics.png")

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
    cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.733), Inches(0.35))
    tf_c = cat_box.text_frame
    tf_c.word_wrap = True
    tf_c.margin_left = tf_c.margin_right = tf_c.margin_top = tf_c.margin_bottom = 0
    p_c = tf_c.paragraphs[0]
    p_c.text = category.upper()
    p_c.font.size = Pt(12)
    p_c.font.bold = True
    p_c.font.color.rgb = DARK_BLUE
    p_c.font.name = "Segoe UI"

    # Main slide title (30–34 pt bold)
    title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.75), Inches(11.733), Inches(0.65))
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
    div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.48), Inches(11.733), Inches(0.02))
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
    """Creates 3-4 large, readable, concise bullet points (5-9 words each)."""
    tb = slide.shapes.add_textbox(left, top, width, Inches(5.0))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    for i, pt_text in enumerate(points):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "•  " + pt_text
        p.font.size = font_size
        p.font.bold = False
        p.font.color.rgb = TEXT_BODY
        p.font.name = "Segoe UI"
        if i > 0:
            p.space_before = spacing

# ---------------------------------------------------------
# SLIDES IMPLEMENTATION (EXACTLY 12 SLIDES)
# ---------------------------------------------------------

def build_slide_1(prs):
    """Slide 1 – Title Slide (Clean Light Academic Theme)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)

    # Accent decorative pill tag
    tag_card = add_card(slide, Inches(0.8), Inches(1.1), Inches(4.2), Inches(0.45), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER_BLUE)
    tb_tag = slide.shapes.add_textbox(Inches(0.95), Inches(1.18), Inches(4.0), Inches(0.35))
    tf_tag = tb_tag.text_frame
    tf_tag.margin_left = tf_tag.margin_right = tf_tag.margin_top = tf_tag.margin_bottom = 0
    p_tag = tf_tag.paragraphs[0]
    p_tag.text = "RESEARCH PROJECT PRESENTATION"
    p_tag.font.size = Pt(12)
    p_tag.font.bold = True
    p_tag.font.color.rgb = DARK_BLUE
    p_tag.font.name = "Segoe UI"

    # Main Project Title (Large 46 pt bold)
    tb_title = slide.shapes.add_textbox(Inches(0.8), Inches(1.75), Inches(11.733), Inches(1.1))
    tf_title = tb_title.text_frame
    tf_title.word_wrap = True
    tf_title.margin_left = tf_title.margin_right = tf_title.margin_top = tf_title.margin_bottom = 0
    p_title = tf_title.paragraphs[0]
    p_title.text = "AutoGuard AI"
    p_title.font.size = Pt(46)
    p_title.font.bold = True
    p_title.font.color.rgb = TEXT_MAIN
    p_title.font.name = "Segoe UI"

    # Research Topic Subtitle (22 pt)
    tb_sub = slide.shapes.add_textbox(Inches(0.8), Inches(2.85), Inches(11.733), Inches(0.75))
    tf_sub = tb_sub.text_frame
    tf_sub.word_wrap = True
    tf_sub.margin_left = tf_sub.margin_right = tf_sub.margin_top = tf_sub.margin_bottom = 0
    p_sub = tf_sub.paragraphs[0]
    p_sub.text = "Machine Learning-Based Diesel Engine Fault Prediction and Sensor Forecasting"
    p_sub.font.size = Pt(22)
    p_sub.font.color.rgb = DARK_BLUE
    p_sub.font.name = "Segoe UI"

    # Thin horizontal accent divider
    div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(3.8), Inches(11.733), Inches(0.03))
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
    p1_sub.text = "Lead Project Author"
    p1_sub.font.size = Pt(13)
    p1_sub.font.color.rgb = TEXT_MUTED
    p1_sub.font.name = "Segoe UI"
    p1_sub.space_before = Pt(4)

    # Card 2: Section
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
    p2_sub.text = "University Research Work"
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
    """Slide 2 – Introduction and Problem"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Introduction & Problem Statement")

    # LEFT SIDE: 4 short points (5-9 words each, 24 pt)
    left_points = [
        "Unexpected engine failures disrupt logistics operations.",
        "Sudden breakdowns cause heavy maintenance costs.",
        "Multiple coupled sensors hide emerging faults.",
        "Early fault detection prevents critical damage."
    ]
    add_left_bullets(slide, left_points, left=Inches(0.8), top=Inches(2.0), width=Inches(5.4), font_size=Pt(24), spacing=Pt(22))

    # RIGHT SIDE: Clean visual diagram showing diesel powertrain challenge cascade
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    # Header inside right card
    tb_rh = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(0.25), right_w - Inches(0.6), Inches(0.4))
    tf_rh = tb_rh.text_frame
    tf_rh.margin_left = tf_rh.margin_right = tf_rh.margin_top = tf_rh.margin_bottom = 0
    p_rh = tf_rh.paragraphs[0]
    p_rh.text = "POWERTRAIN FAILURE PROGRESSION"
    p_rh.font.size = Pt(14)
    p_rh.font.bold = True
    p_rh.font.color.rgb = DARK_BLUE
    p_rh.font.name = "Segoe UI"

    # 4 Connected Stages
    stages = [
        ("1. High Operational Stress", "Extreme thermal cycles and mechanical load degrade parts.", AMBER_ACCENT),
        ("2. Subtle Sensor Drift", "Cross-coupled sensor signals mask early system faults.", DARK_BLUE),
        ("3. Subsystem Breakdown", "EGR valve clogging or sensor drift triggers engine fault.", AMBER_ACCENT),
        ("4. Costly Unplanned Downtime", "Catastrophic damage leads to high fleet repair costs.", RGBColor(220, 38, 38))
    ]

    box_y = right_y + Inches(0.75)
    box_h = Inches(0.9)
    for i, (st_title, st_desc, col) in enumerate(stages):
        box = add_card(slide, right_x + Inches(0.3), box_y + Inches(i * 1.02), right_w - Inches(0.6), box_h, bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(right_x + Inches(0.45), box_y + Inches(i * 1.02) + Inches(0.12), right_w - Inches(0.9), box_h - Inches(0.24))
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
        p1.space_before = Pt(2)


def build_slide_3(prs):
    """Slide 3 – Dataset"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Engine Telemetry Benchmark Dataset")

    # LEFT SIDE: 5 short points (5-9 words each, 23 pt)
    left_points = [
        "Benchmark dataset from Zenodo research repository.",
        "Contains 1,572,243 recorded continuous engine samples.",
        "Monitors 17 continuous physical sensor channels.",
        "Evaluated over 15 standard driving cycles.",
        "Covers ten distinct operational health classes."
    ]
    add_left_bullets(slide, left_points, left=Inches(0.8), top=Inches(1.95), width=Inches(5.4), font_size=Pt(23), spacing=Pt(16))

    # RIGHT SIDE: Clean card showing the 10 Actual Condition Classes
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    tb_rh = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(0.25), right_w - Inches(0.6), Inches(0.4))
    tf_rh = tb_rh.text_frame
    tf_rh.margin_left = tf_rh.margin_right = tf_rh.margin_top = tf_rh.margin_bottom = 0
    p_rh = tf_rh.paragraphs[0]
    p_rh.text = "THE 10 ACTUAL ENGINE CONDITION CLASSES"
    p_rh.font.size = Pt(14)
    p_rh.font.bold = True
    p_rh.font.color.rgb = DARK_BLUE
    p_rh.font.name = "Segoe UI"

    # Groups of classes
    class_groups = [
        ("Normal State (1 Class)", ["• Healthy (Baseline normal engine operation)"], GREEN_ACCENT),
        ("EGR Valve Clogging (3 Classes)", ["• EGVClog_10, EGVClog_20, EGVClog_30 (10%, 20%, 30%)"], DARK_BLUE),
        ("MAF Sensor Low Drift (3 Classes)", ["• MAFLowDrift_70, MAFLowDrift_80, MAFLowDrift_90"], AMBER_ACCENT),
        ("MAP Sensor Low Drift (3 Classes)", ["• MAPLowDrift_70, MAPLowDrift_80, MAPLowDrift_90"], RGBColor(220, 38, 38))
    ]

    grp_y = right_y + Inches(0.72)
    for grp_title, items, col in class_groups:
        box = add_card(slide, right_x + Inches(0.3), grp_y, right_w - Inches(0.6), Inches(0.9), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(right_x + Inches(0.45), grp_y + Inches(0.12), right_w - Inches(0.9), Inches(0.7))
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
        grp_y += Inches(0.98)

    # Reference footer
    tb_ref = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(4.7), right_w - Inches(0.6), Inches(0.3))
    tf_ref = tb_ref.text_frame
    tf_ref.margin_left = tf_ref.margin_right = tf_ref.margin_top = tf_ref.margin_bottom = 0
    p_ref = tf_ref.paragraphs[0]
    p_ref.text = "Zenodo DOI: 10.5281/zenodo.18467559 (Brinkmann et al.)"
    p_ref.font.size = Pt(10)
    p_ref.font.color.rgb = TEXT_MUTED
    p_ref.font.name = "Segoe UI"


def build_slide_4(prs):
    """Slide 4 – Project Objectives"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Project Objectives & Core Modules")

    # LEFT SIDE: 5 short points (5-9 words each, 23 pt)
    left_points = [
        "Detect faulty engine conditions with high precision.",
        "Identify specific root cause fault categories.",
        "Forecast future multi-horizon sensor values accurately.",
        "Visualize engine condition using 3D digital twin.",
        "Support software-level maintenance reassessment workflows."
    ]
    add_left_bullets(slide, left_points, left=Inches(0.8), top=Inches(1.95), width=Inches(5.4), font_size=Pt(23), spacing=Pt(16))

    # RIGHT SIDE: The 5 Dashboard Module Cards
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    tb_rh = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(0.2), right_w - Inches(0.6), Inches(0.35))
    tf_rh = tb_rh.text_frame
    tf_rh.margin_left = tf_rh.margin_right = tf_rh.margin_top = tf_rh.margin_bottom = 0
    p_rh = tf_rh.paragraphs[0]
    p_rh.text = "THE FIVE INTEGRATED DASHBOARD MODULES"
    p_rh.font.size = Pt(13)
    p_rh.font.bold = True
    p_rh.font.color.rgb = DARK_BLUE
    p_rh.font.name = "Segoe UI"

    modules = [
        ("Module 1: Diagnostic Workbench", "Real-time telemetry ingestion and dual-stage ML fault diagnosis.", DARK_BLUE),
        ("Module 2: Future Forecasting", "Multi-horizon sensor projection across +1, +3, +5, and +10 steps.", PRIMARY_BLUE),
        ("Module 3: Digital Twin & Stream", "Interactive Three.js 3D model with 11 color-coded subassemblies.", GREEN_ACCENT),
        ("Module 4: History & Maintenance", "Diagnostic record logs and post-repair telemetry reassessment.", AMBER_ACCENT),
        ("Module 5: Analytics & Audit", "System health activity reviews and model confidence audits.", RGBColor(147, 51, 234))
    ]

    mod_y = right_y + Inches(0.65)
    for m_title, m_desc, col in modules:
        box = add_card(slide, right_x + Inches(0.3), mod_y, right_w - Inches(0.6), Inches(0.82), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(right_x + Inches(0.45), mod_y + Inches(0.1), right_w - Inches(0.9), Inches(0.65))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p0 = tf.paragraphs[0]
        p0.text = m_title
        p0.font.size = Pt(13)
        p0.font.bold = True
        p0.font.color.rgb = col
        p0.font.name = "Segoe UI"
        p1 = tf.add_paragraph()
        p1.text = m_desc
        p1.font.size = Pt(10.5)
        p1.font.color.rgb = TEXT_BODY
        p1.font.name = "Segoe UI"
        p1.space_before = Pt(2)
        mod_y += Inches(0.88)


def build_slide_5(prs):
    """Slide 5 – Complete Project Workflow (Large visual flowchart)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Complete Project Workflow & Architecture")

    # One Large Readable Flowchart across the slide:
    # 2 Rows of 4 Boxes with Large Readable Text (20 pt) and clear arrows
    card_w = Inches(2.7)
    card_h = Inches(2.1)
    row1_y = Inches(1.95)
    row2_y = Inches(4.75)
    xs = [Inches(0.8), Inches(3.8), Inches(6.8), Inches(9.8)]

    flow_steps = [
        # Row 1
        ("STAGE 1", "Dataset Ingestion", "17 Continuous sensor channels ingested from benchmark cycles.", DARK_BLUE),
        ("STAGE 2", "Preprocessing", "Chronological splitting and robust causal standard scaling.", PRIMARY_BLUE),
        ("STAGE 3", "Feature Engineering", "166 Engineered features: diffs, rolling stats, and physics residuals.", GREEN_ACCENT),
        ("STAGE 4", "Binary Detection", "Binary MLP detects healthy baseline versus faulty engine state.", AMBER_ACCENT),
        # Row 2
        ("STAGE 5", "Multiclass Diagnosis", "Multiclass MLP identifies the exact root cause fault mode.", RGBColor(220, 38, 38)),
        ("STAGE 6", "Sensor Forecasting", "Multi-output Ridge regression projects +1, +3, +5, +10 steps.", DARK_BLUE),
        ("STAGE 7", "3D Digital Twin", "Three.js WebGL canvas maps status onto 11 subassemblies.", GREEN_ACCENT),
        ("STAGE 8", "History & Retest", "Diagnostic records stored in Neon PostgreSQL for retesting.", PRIMARY_BLUE)
    ]

    for i, (stage_tag, title, desc, col) in enumerate(flow_steps):
        row = i // 4
        col_idx = i % 4
        y_pos = row1_y if row == 0 else row2_y
        x_pos = xs[col_idx]

        # Card container
        add_card(slide, x_pos, y_pos, card_w, card_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

        # Stage badge
        badge = add_card(slide, x_pos + Inches(0.2), y_pos + Inches(0.2), Inches(1.1), Inches(0.32), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER_BLUE)
        tb_b = slide.shapes.add_textbox(x_pos + Inches(0.25), y_pos + Inches(0.24), Inches(1.0), Inches(0.28))
        tf_b = tb_b.text_frame
        tf_b.margin_left = tf_b.margin_right = tf_b.margin_top = tf_b.margin_bottom = 0
        p_b = tf_b.paragraphs[0]
        p_b.text = stage_tag
        p_b.font.size = Pt(10)
        p_b.font.bold = True
        p_b.font.color.rgb = col
        p_b.font.name = "Segoe UI"

        # Text
        tb = slide.shapes.add_textbox(x_pos + Inches(0.2), y_pos + Inches(0.65), card_w - Inches(0.4), card_h - Inches(0.75))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p1 = tf.paragraphs[0]
        p1.text = title
        p1.font.size = Pt(17)
        p1.font.bold = True
        p1.font.color.rgb = TEXT_MAIN
        p1.font.name = "Segoe UI"

        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.size = Pt(11)
        p2.font.color.rgb = TEXT_BODY
        p2.font.name = "Segoe UI"
        p2.space_before = Pt(6)


def build_slide_6(prs):
    """Slide 6 – Preprocessing and Feature Engineering"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Preprocessing & Feature Engineering Pipeline")

    # LEFT SIDE: 5 short points (5-9 words each, 23 pt)
    left_points = [
        "17 Original continuous engine sensor channels.",
        "Causal cleaning and physical range validation.",
        "Chronological 80:20 development and test split.",
        "Rolling statistics and first difference features.",
        "166 Total engineered classification features."
    ]
    add_left_bullets(slide, left_points, left=Inches(0.8), top=Inches(1.95), width=Inches(5.4), font_size=Pt(23), spacing=Pt(16))

    # RIGHT SIDE: Simple transformation diagram (17 Channels -> Pipeline -> 166 Features)
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    tb_rh = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(0.25), right_w - Inches(0.6), Inches(0.35))
    tf_rh = tb_rh.text_frame
    tf_rh.margin_left = tf_rh.margin_right = tf_rh.margin_top = tf_rh.margin_bottom = 0
    p_rh = tf_rh.paragraphs[0]
    p_rh.text = "CAUSAL FEATURE TRANSFORMATION"
    p_rh.font.size = Pt(14)
    p_rh.font.bold = True
    p_rh.font.color.rgb = DARK_BLUE
    p_rh.font.name = "Segoe UI"

    # Step 1 Box: 17 Raw Sensors
    b1 = add_card(slide, right_x + Inches(0.4), right_y + Inches(0.7), right_w - Inches(0.8), Inches(0.9), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
    tb1 = slide.shapes.add_textbox(right_x + Inches(0.55), right_y + Inches(0.8), right_w - Inches(1.1), Inches(0.7))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    tf1.margin_left = tf1.margin_right = tf1.margin_top = tf1.margin_bottom = 0
    p1 = tf1.paragraphs[0]
    p1.text = "17 Raw Continuous Sensor Channels"
    p1.font.size = Pt(15)
    p1.font.bold = True
    p1.font.color.rgb = DARK_BLUE
    p1.font.name = "Segoe UI"
    p1_sub = tf1.add_paragraph()
    p1_sub.text = "Engine RPM, pressures, manifold temperatures, fuel flow, and torque."
    p1_sub.font.size = Pt(11)
    p1_sub.font.color.rgb = TEXT_BODY
    p1_sub.font.name = "Segoe UI"
    p1_sub.space_before = Pt(2)

    # Down arrow text
    tb_arr1 = slide.shapes.add_textbox(right_x + Inches(2.7), right_y + Inches(1.65), Inches(0.6), Inches(0.35))
    tf_arr1 = tb_arr1.text_frame
    tf_arr1.margin_left = tf_arr1.margin_right = tf_arr1.margin_top = tf_arr1.margin_bottom = 0
    p_a1 = tf_arr1.paragraphs[0]
    p_a1.text = "▼"
    p_a1.font.size = Pt(16)
    p_a1.font.bold = True
    p_a1.font.color.rgb = PRIMARY_BLUE
    p_a1.alignment = PP_ALIGN.CENTER

    # Step 2 Box: Feature Pipeline Breakdown
    b2 = add_card(slide, right_x + Inches(0.4), right_y + Inches(2.05), right_w - Inches(0.8), Inches(1.4), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
    tb2 = slide.shapes.add_textbox(right_x + Inches(0.55), right_y + Inches(2.15), right_w - Inches(1.1), Inches(1.2))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_right = tf2.margin_top = tf2.margin_bottom = 0
    p2 = tf2.paragraphs[0]
    p2.text = "Causal Engineering Components"
    p2.font.size = Pt(14)
    p2.font.bold = True
    p2.font.color.rgb = GREEN_ACCENT
    p2.font.name = "Segoe UI"
    items2 = [
        "• 17 Base signals + 17 backward first differences (Δx)",
        "• 68 Rolling statistics (mean & std across w=5s, 10s)",
        "• 64 Physics residuals (operating-point & sensor coupling)"
    ]
    for it in items2:
        p = tf2.add_paragraph()
        p.text = it
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_BODY
        p.font.name = "Segoe UI"
        p.space_before = Pt(2)

    # Down arrow text
    tb_arr2 = slide.shapes.add_textbox(right_x + Inches(2.7), right_y + Inches(3.5), Inches(0.6), Inches(0.35))
    tf_arr2 = tb_arr2.text_frame
    tf_arr2.margin_left = tf_arr2.margin_right = tf_arr2.margin_top = tf_arr2.margin_bottom = 0
    p_a2 = tf_arr2.paragraphs[0]
    p_a2.text = "▼"
    p_a2.font.size = Pt(16)
    p_a2.font.bold = True
    p_a2.font.color.rgb = PRIMARY_BLUE
    p_a2.alignment = PP_ALIGN.CENTER

    # Step 3 Box: Final Outputs
    b3 = add_card(slide, right_x + Inches(0.4), right_y + Inches(3.9), right_w - Inches(0.8), Inches(0.95), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
    tb3 = slide.shapes.add_textbox(right_x + Inches(0.55), right_y + Inches(3.98), right_w - Inches(1.1), Inches(0.8))
    tf3 = tb3.text_frame
    tf3.word_wrap = True
    tf3.margin_left = tf3.margin_right = tf3.margin_top = tf3.margin_bottom = 0
    p3 = tf3.paragraphs[0]
    p3.text = "166 Engineered Classifier Features"
    p3.font.size = Pt(15)
    p3.font.bold = True
    p3.font.color.rgb = DARK_BLUE
    p3.font.name = "Segoe UI"
    p3_sub = tf3.add_paragraph()
    p3_sub.text = "+ 170 dynamic lag features predicting 68 future sensor outputs."
    p3_sub.font.size = Pt(11)
    p3_sub.font.color.rgb = TEXT_BODY
    p3_sub.font.name = "Segoe UI"
    p3_sub.space_before = Pt(2)


def build_slide_7(prs):
    """Slide 7 – Machine Learning Models"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Machine Learning Model Architectures")

    # LEFT SIDE: 4 short points (5-9 words each, 24 pt)
    left_points = [
        "Binary MLP detects healthy or faulty states.",
        "Multiclass MLP identifies ten condition classes.",
        "Ridge regression forecasts seventeen sensors simultaneously.",
        "Projects forward at +1, +3, +5, and +10 horizons."
    ]
    add_left_bullets(slide, left_points, left=Inches(0.8), top=Inches(2.0), width=Inches(5.4), font_size=Pt(24), spacing=Pt(22))

    # RIGHT SIDE: 3 Simple Model Cards
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    tb_rh = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(0.2), right_w - Inches(0.6), Inches(0.35))
    tf_rh = tb_rh.text_frame
    tf_rh.margin_left = tf_rh.margin_right = tf_rh.margin_top = tf_rh.margin_bottom = 0
    p_rh = tf_rh.paragraphs[0]
    p_rh.text = "CORE MACHINE LEARNING ALGORITHMS"
    p_rh.font.size = Pt(13)
    p_rh.font.bold = True
    p_rh.font.color.rgb = DARK_BLUE
    p_rh.font.name = "Segoe UI"

    models_info = [
        ("1. Binary Fault Detector (MLP)", [
            "Architecture: Input (166) → Dense(128) → Dense(64) → Sigmoid(1)",
            "Calibrated decision threshold: 0.45 operational (0.50 canonical)",
            "Role: Rapid binary gating for healthy vs faulty conditions"
        ], DARK_BLUE),
        ("2. Multiclass Root-Cause Classifier (MLP)", [
            "Architecture: Input (166) → Dense(192) → Dense(96) → Softmax(10)",
            "Categorical Cross-Entropy loss with validation early stopping",
            "Role: Identifies exact failure mode among 10 engine states"
        ], GREEN_ACCENT),
        ("3. Multi-Horizon Sensor Forecaster (Ridge)", [
            "Algorithm: Multi-output L2-Regularized Ridge Regression (α=10.0)",
            "Closed-form analytical solution for stable sub-50ms inference",
            "Role: Predicts 68 targets (17 sensors × 4 forward horizons)"
        ], AMBER_ACCENT)
    ]

    card_y = right_y + Inches(0.65)
    for m_title, m_items, col in models_info:
        box = add_card(slide, right_x + Inches(0.3), card_y, right_w - Inches(0.6), Inches(1.35), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(right_x + Inches(0.45), card_y + Inches(0.12), right_w - Inches(0.9), Inches(1.15))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p0 = tf.paragraphs[0]
        p0.text = m_title
        p0.font.size = Pt(13)
        p0.font.bold = True
        p0.font.color.rgb = col
        p0.font.name = "Segoe UI"
        for item in m_items:
            p = tf.add_paragraph()
            p.text = "• " + item
            p.font.size = Pt(10.5)
            p.font.color.rgb = TEXT_BODY
            p.font.name = "Segoe UI"
            p.space_before = Pt(2)
        card_y += Inches(1.45)


def build_slide_8(prs):
    """Slide 8 – Experimental Results"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Experimental Evaluation & Benchmark Results")

    # LEFT SIDE: 4 High-Impact Metric Cards
    left_x = Inches(0.8)
    left_y = Inches(1.85)
    left_w = Inches(5.4)
    left_h = Inches(5.1)

    add_card(slide, left_x, left_y, left_w, left_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    tb_lh = slide.shapes.add_textbox(left_x + Inches(0.3), left_y + Inches(0.25), left_w - Inches(0.6), Inches(0.35))
    tf_lh = tb_lh.text_frame
    tf_lh.margin_left = tf_lh.margin_right = tf_lh.margin_top = tf_lh.margin_bottom = 0
    p_lh = tf_lh.paragraphs[0]
    p_lh.text = "CLASSIFICATION BENCHMARK METRICS"
    p_lh.font.size = Pt(13)
    p_lh.font.bold = True
    p_lh.font.color.rgb = DARK_BLUE
    p_lh.font.name = "Segoe UI"

    metrics_list = [
        ("89.24%", "Binary Accuracy", "Balanced Accuracy: 92.54%", DARK_BLUE),
        ("92.47%", "Fault F1-Score", "Fault Precision: 99.56% | Recall: 86.33%", GREEN_ACCENT),
        ("77.60%", "Multiclass Accuracy", "Evaluated across 10 condition classes", AMBER_ACCENT),
        ("78.03%", "Multiclass Macro F1", "Macro Precision: 86.39%", RGBColor(147, 51, 234))
    ]

    m_y = left_y + Inches(0.7)
    for val, lbl, sub, col in metrics_list:
        card = add_card(slide, left_x + Inches(0.3), m_y, left_w - Inches(0.6), Inches(0.85), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(left_x + Inches(0.45), m_y + Inches(0.1), left_w - Inches(0.9), Inches(0.68))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p0 = tf.paragraphs[0]
        p0.text = f"{val}  —  {lbl}"
        p0.font.size = Pt(15)
        p0.font.bold = True
        p0.font.color.rgb = col
        p0.font.name = "Segoe UI"
        p1 = tf.add_paragraph()
        p1.text = sub
        p1.font.size = Pt(11)
        p1.font.color.rgb = TEXT_MUTED
        p1.font.name = "Segoe UI"
        p1.space_before = Pt(2)
        m_y += Inches(0.95)

    tb_note = slide.shapes.add_textbox(left_x + Inches(0.3), left_y + Inches(4.55), left_w - Inches(0.6), Inches(0.4))
    tf_note = tb_note.text_frame
    tf_note.margin_left = tf_note.margin_right = tf_note.margin_top = tf_note.margin_bottom = 0
    p_n = tf_note.paragraphs[0]
    p_n.text = "Note: Offline benchmark evaluation on independent test set (N = 314,475)."
    p_n.font.size = Pt(10)
    p_n.font.color.rgb = TEXT_MUTED
    p_n.font.name = "Segoe UI"

    # RIGHT SIDE: The Four Forecasting Horizons (R2 Values)
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    tb_rh = slide.shapes.add_textbox(right_x + Inches(0.3), right_y + Inches(0.25), right_w - Inches(0.6), Inches(0.35))
    tf_rh = tb_rh.text_frame
    tf_rh.margin_left = tf_rh.margin_right = tf_rh.margin_top = tf_rh.margin_bottom = 0
    p_rh = tf_rh.paragraphs[0]
    p_rh.text = "MULTI-HORIZON SENSOR FORECASTING (R²)"
    p_rh.font.size = Pt(13)
    p_rh.font.bold = True
    p_rh.font.color.rgb = DARK_BLUE
    p_rh.font.name = "Segoe UI"

    horizons = [
        ("+1 Step Ahead (1s)", "0.9808", "MAE: 0.1812  |  RMSE: 0.3922", "Near-perfect immediate prediction", GREEN_ACCENT),
        ("+3 Steps Ahead (3s)", "0.9486", "MAE: 0.4438  |  RMSE: 0.6464", "Strong short-term trajectory fidelity", PRIMARY_BLUE),
        ("+5 Steps Ahead (5s)", "0.9042", "MAE: 0.6938  |  RMSE: 0.9444", "Robust medium-term trend tracking", AMBER_ACCENT),
        ("+10 Steps Ahead (10s)", "0.7935", "MAE: 1.0927  |  RMSE: 1.4319", "Reliable long-term foresight", RGBColor(147, 51, 234))
    ]

    h_y = right_y + Inches(0.7)
    for h_name, r2_val, error_text, note, col in horizons:
        box = add_card(slide, right_x + Inches(0.3), h_y, right_w - Inches(0.6), Inches(0.95), bg_color=CARD_BG_SOFT, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(right_x + Inches(0.45), h_y + Inches(0.1), right_w - Inches(0.9), Inches(0.75))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p0 = tf.paragraphs[0]
        p0.text = f"{h_name}  ►  Test R² = {r2_val}"
        p0.font.size = Pt(14)
        p0.font.bold = True
        p0.font.color.rgb = col
        p0.font.name = "Segoe UI"
        p1 = tf.add_paragraph()
        p1.text = f"{error_text}  •  {note}"
        p1.font.size = Pt(10.5)
        p1.font.color.rgb = TEXT_BODY
        p1.font.name = "Segoe UI"
        p1.space_before = Pt(3)
        h_y += Inches(1.02)


def build_slide_9(prs):
    """Slide 9 – Diagnostic Workbench and Future Forecasting"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Modules 1 & 2: Workbench & Future Forecasting")

    # 2 Columns (Left: Module 1, Right: Module 2)
    col_w = Inches(5.66)
    col_h = Inches(5.1)
    col_y = Inches(1.85)
    xs = [Inches(0.8), Inches(6.86)]

    # Left Column: Module 1
    add_card(slide, xs[0], col_y, col_w, col_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
    tb1_h = slide.shapes.add_textbox(xs[0] + Inches(0.25), col_y + Inches(0.18), col_w - Inches(0.5), Inches(0.35))
    tf1_h = tb1_h.text_frame
    tf1_h.margin_left = tf1_h.margin_right = tf1_h.margin_top = tf1_h.margin_bottom = 0
    p1_h = tf1_h.paragraphs[0]
    p1_h.text = "DIAGNOSTIC WORKBENCH"
    p1_h.font.size = Pt(14)
    p1_h.font.bold = True
    p1_h.font.color.rgb = DARK_BLUE

    # Bullets (4 short points, 18-20 pt)
    tb1_p = slide.shapes.add_textbox(xs[0] + Inches(0.25), col_y + Inches(0.55), col_w - Inches(0.5), Inches(1.6))
    tf1_p = tb1_p.text_frame
    tf1_p.word_wrap = True
    tf1_p.margin_left = tf1_p.margin_right = tf1_p.margin_top = tf1_p.margin_bottom = 0
    pts1 = [
        "Enter or import sensor readings.",
        "Run engine diagnosis instantly.",
        "View healthy or faulty results.",
        "Inspect root cause probabilities."
    ]
    for i, pt in enumerate(pts1):
        p = tf1_p.paragraphs[0] if i == 0 else tf1_p.add_paragraph()
        p.text = "•  " + pt
        p.font.size = Pt(17)
        p.font.color.rgb = TEXT_BODY
        p.font.name = "Segoe UI"
        if i > 0:
            p.space_before = Pt(4)

    # Screenshot 1
    if os.path.exists(IMG_MODULE_1):
        img_w = Inches(5.16)
        img_h = Inches(2.6)
        slide.shapes.add_picture(IMG_MODULE_1, xs[0] + Inches(0.25), col_y + Inches(2.25), width=img_w, height=img_h)

    # Right Column: Module 2
    add_card(slide, xs[1], col_y, col_w, col_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
    tb2_h = slide.shapes.add_textbox(xs[1] + Inches(0.25), col_y + Inches(0.18), col_w - Inches(0.5), Inches(0.35))
    tf2_h = tb2_h.text_frame
    tf2_h.margin_left = tf2_h.margin_right = tf2_h.margin_top = tf2_h.margin_bottom = 0
    p2_h = tf2_h.paragraphs[0]
    p2_h.text = "FUTURE SENSOR FORECASTING"
    p2_h.font.size = Pt(14)
    p2_h.font.bold = True
    p2_h.font.color.rgb = DARK_BLUE

    # Bullets (4 short points, 18-20 pt)
    tb2_p = slide.shapes.add_textbox(xs[1] + Inches(0.25), col_y + Inches(0.55), col_w - Inches(0.5), Inches(1.6))
    tf2_p = tb2_p.text_frame
    tf2_p.word_wrap = True
    tf2_p.margin_left = tf2_p.margin_right = tf2_p.margin_top = tf2_p.margin_bottom = 0
    pts2 = [
        "Forecast future sensor values.",
        "Compare four prediction horizons.",
        "View multi-step sensor trends.",
        "Fast analytical Ridge inference."
    ]
    for i, pt in enumerate(pts2):
        p = tf2_p.paragraphs[0] if i == 0 else tf2_p.add_paragraph()
        p.text = "•  " + pt
        p.font.size = Pt(17)
        p.font.color.rgb = TEXT_BODY
        p.font.name = "Segoe UI"
        if i > 0:
            p.space_before = Pt(4)

    # Screenshot 2
    if os.path.exists(IMG_MODULE_2):
        img_w = Inches(5.16)
        img_h = Inches(2.6)
        slide.shapes.add_picture(IMG_MODULE_2, xs[1] + Inches(0.25), col_y + Inches(2.25), width=img_w, height=img_h)


def build_slide_10(prs):
    """Slide 10 – Digital Twin & Stream"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Module 3: Digital Twin & Telemetry Stream")

    # LEFT SIDE: 4 short points (5-9 words each, 24 pt)
    left_points = [
        "Interactive 3D diesel engine digital twin.",
        "Eleven distinct visual engine subassemblies.",
        "Visual health-status component colours.",
        "Comprehensive component exploration in WebGL."
    ]
    add_left_bullets(slide, left_points, left=Inches(0.8), top=Inches(2.0), width=Inches(5.4), font_size=Pt(24), spacing=Pt(22))

    # RIGHT SIDE: Large, clear screenshot of the 3D Digital Twin
    right_x = Inches(6.6)
    right_y = Inches(1.85)
    right_w = Inches(5.9)
    right_h = Inches(5.1)

    add_card(slide, right_x, right_y, right_w, right_h, bg_color=BG_WHITE, border_color=CARD_BORDER)

    if os.path.exists(IMG_MODULE_3):
        img_w = Inches(5.4)
        img_h = Inches(3.9)
        slide.shapes.add_picture(IMG_MODULE_3, right_x + Inches(0.25), right_y + Inches(0.3), width=img_w, height=img_h)

    # Caption label below screenshot (18 pt)
    tb_cap = slide.shapes.add_textbox(right_x + Inches(0.25), right_y + Inches(4.35), right_w - Inches(0.5), Inches(0.6))
    tf_cap = tb_cap.text_frame
    tf_cap.word_wrap = True
    tf_cap.margin_left = tf_cap.margin_right = tf_cap.margin_top = tf_cap.margin_bottom = 0
    p_cap = tf_cap.paragraphs[0]
    p_cap.text = "Interactive Three.js 3D Model with 11 Color-Coded Subassemblies"
    p_cap.font.size = Pt(15)
    p_cap.font.bold = True
    p_cap.font.color.rgb = DARK_BLUE
    p_cap.font.name = "Segoe UI"


def build_slide_11(prs):
    """Slide 11 – History & Maintenance and Analytics & Audit"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Modules 4 & 5: Operations, Analytics & Tech Stack")

    # Top Half: 2 Columns for Module 4 and Module 5
    col_w = Inches(5.66)
    col_h = Inches(3.6)
    col_y = Inches(1.85)
    xs = [Inches(0.8), Inches(6.86)]

    # Module 4: History & Maintenance
    add_card(slide, xs[0], col_y, col_w, col_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
    tb4_h = slide.shapes.add_textbox(xs[0] + Inches(0.25), col_y + Inches(0.18), col_w - Inches(0.5), Inches(0.35))
    tf4_h = tb4_h.text_frame
    tf4_h.margin_left = tf4_h.margin_right = tf4_h.margin_top = tf4_h.margin_bottom = 0
    p4_h = tf4_h.paragraphs[0]
    p4_h.text = "HISTORY & MAINTENANCE"
    p4_h.font.size = Pt(13)
    p4_h.font.bold = True
    p4_h.font.color.rgb = DARK_BLUE

    # Bullets
    tb4_p = slide.shapes.add_textbox(xs[0] + Inches(0.25), col_y + Inches(0.55), col_w - Inches(0.5), Inches(1.1))
    tf4_p = tb4_p.text_frame
    tf4_p.word_wrap = True
    tf4_p.margin_left = tf4_p.margin_right = tf4_p.margin_top = tf4_p.margin_bottom = 0
    m4_pts = [
        "View previous diagnostic records.",
        "Store maintenance information.",
        "Reassess updated sensor readings."
    ]
    for i, pt in enumerate(m4_pts):
        p = tf4_p.paragraphs[0] if i == 0 else tf4_p.add_paragraph()
        p.text = "•  " + pt
        p.font.size = Pt(15)
        p.font.color.rgb = TEXT_BODY
        p.font.name = "Segoe UI"
        if i > 0:
            p.space_before = Pt(3)

    if os.path.exists(IMG_MODULE_4):
        slide.shapes.add_picture(IMG_MODULE_4, xs[0] + Inches(0.25), col_y + Inches(1.75), width=Inches(5.16), height=Inches(1.65))

    # Module 5: Analytics & Audit
    add_card(slide, xs[1], col_y, col_w, col_h, bg_color=BG_WHITE, border_color=CARD_BORDER)
    tb5_h = slide.shapes.add_textbox(xs[1] + Inches(0.25), col_y + Inches(0.18), col_w - Inches(0.5), Inches(0.35))
    tf5_h = tb5_h.text_frame
    tf5_h.margin_left = tf5_h.margin_right = tf5_h.margin_top = tf5_h.margin_bottom = 0
    p5_h = tf5_h.paragraphs[0]
    p5_h.text = "ANALYTICS & AUDIT"
    p5_h.font.size = Pt(13)
    p5_h.font.bold = True
    p5_h.font.color.rgb = DARK_BLUE

    # Bullets
    tb5_p = slide.shapes.add_textbox(xs[1] + Inches(0.25), col_y + Inches(0.55), col_w - Inches(0.5), Inches(1.1))
    tf5_p = tb5_p.text_frame
    tf5_p.word_wrap = True
    tf5_p.margin_left = tf5_p.margin_right = tf5_p.margin_top = tf5_p.margin_bottom = 0
    m5_pts = [
        "Review overall diagnostic activity.",
        "View available fleet-level analytics.",
        "Inspect stored audit information."
    ]
    for i, pt in enumerate(m5_pts):
        p = tf5_p.paragraphs[0] if i == 0 else tf5_p.add_paragraph()
        p.text = "•  " + pt
        p.font.size = Pt(15)
        p.font.color.rgb = TEXT_BODY
        p.font.name = "Segoe UI"
        if i > 0:
            p.space_before = Pt(3)

    if os.path.exists(IMG_MODULE_5):
        slide.shapes.add_picture(IMG_MODULE_5, xs[1] + Inches(0.25), col_y + Inches(1.75), width=Inches(5.16), height=Inches(1.65))

    # Bottom Banner: Software Stack
    stack_y = Inches(5.65)
    stack_h = Inches(1.3)
    stack_w = Inches(11.733)
    add_card(slide, Inches(0.8), stack_y, stack_w, stack_h, bg_color=CARD_BG_SOFT, border_color=CARD_BORDER_BLUE)

    tb_st = slide.shapes.add_textbox(Inches(1.1), stack_y + Inches(0.18), stack_w - Inches(0.6), Inches(0.9))
    tf_st = tb_st.text_frame
    tf_st.word_wrap = True
    tf_st.margin_left = tf_st.margin_right = tf_st.margin_top = tf_st.margin_bottom = 0
    p_st0 = tf_st.paragraphs[0]
    p_st0.text = "SOFTWARE STACK ARCHITECTURE"
    p_st0.font.size = Pt(12)
    p_st0.font.bold = True
    p_st0.font.color.rgb = DARK_BLUE
    p_st0.font.name = "Segoe UI"

    p_st1 = tf_st.add_paragraph()
    p_st1.text = "React 19.1.0  •  FastAPI 0.116.1  •  Three.js 0.187.0  •  Neon PostgreSQL  •  scikit-learn"
    p_st1.font.size = Pt(18)
    p_st1.font.bold = True
    p_st1.font.color.rgb = TEXT_MAIN
    p_st1.font.name = "Segoe UI"
    p_st1.space_before = Pt(4)


def build_slide_12(prs):
    """Slide 12 – Thank You (Must contain ONLY: THANK YOU!, AutoGuard AI, Presented by, Submitted to)"""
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
    div.space_before = Pt(10)

    p_by = tf.add_paragraph()
    p_by.text = "Presented by: Palakpreet Kaur"
    p_by.font.size = Pt(22)
    p_by.font.bold = True
    p_by.font.color.rgb = DARK_BLUE
    p_by.font.name = "Segoe UI"
    p_by.alignment = PP_ALIGN.CENTER
    p_by.space_before = Pt(12)

    p_to = tf.add_paragraph()
    p_to.text = "Submitted to: Dr. Vidhi Sood"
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
    print("Generating AutoGuard AI Simple Presentation (SAT-SA Light Style)...")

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

    output_pptx = r"c:\Users\PALAK\Desktop\AutoGuard_AI\AutoGuard_AI_Simple_Presentation.pptx"
    prs.save(output_pptx)
    print(f"Presentation saved successfully to: {output_pptx}")
    print(f"Total slides generated: {len(prs.slides)}")

if __name__ == "__main__":
    main()
