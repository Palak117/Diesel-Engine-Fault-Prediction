import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

# ---------------------------------------------------------
# CONSTANTS & PALETTE (Dark Modern Automotive AI Theme)
# ---------------------------------------------------------
SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)

BG_DARK = RGBColor(11, 19, 43)        # #0B132B Deep Industrial Navy
CARD_BG = RGBColor(23, 33, 54)        # #172136 Card Fill
CARD_BG_ALT = RGBColor(30, 41, 59)    # #1E293B Card Fill Alt
CARD_BORDER = RGBColor(51, 65, 85)    # #334155 Subtle Slate Border

CYAN = RGBColor(56, 189, 248)         # #38BDF8 Electric Cyan Accent
TEAL = RGBColor(0, 173, 181)          # #00ADB5 Core Brand Teal
BLUE = RGBColor(59, 130, 246)         # #3B82F6 Royal Blue
GREEN = RGBColor(16, 185, 129)        # #10B981 Emerald Success
AMBER = RGBColor(245, 158, 11)        # #F59E0B Amber Warning
RED = RGBColor(239, 68, 68)           # #EF4444 Coral Red Alert

WHITE = RGBColor(255, 255, 255)       # Header White
TEXT_LIGHT = RGBColor(226, 232, 240)  # Slate 200 Body Text
TEXT_MUTED = RGBColor(148, 163, 184)  # Slate 400 Muted Text

IMAGE_DIR = r"C:\Users\PALAK\.gemini\antigravity\brain\de7c49ae-676a-429e-a86b-60b4ae711e3a"

IMG_MODULE_1 = os.path.join(IMAGE_DIR, "live_acceptance_module_1_workbench.png")
IMG_MODULE_2 = os.path.join(IMAGE_DIR, "live_acceptance_module_2_forecasting.png")
IMG_MODULE_3 = os.path.join(IMAGE_DIR, "live_acceptance_module_3_digital_twin.png")
IMG_MODULE_4 = os.path.join(IMAGE_DIR, "live_acceptance_module_4_history.png")
IMG_MODULE_5 = os.path.join(IMAGE_DIR, "live_acceptance_module_5_analytics.png")

# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------
def create_deck():
    prs = Presentation()
    prs.slide_width = SLIDE_WIDTH
    prs.slide_height = SLIDE_HEIGHT
    return prs

def set_slide_background(slide):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), SLIDE_WIDTH, SLIDE_HEIGHT)
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG_DARK
    bg.line.fill.background()
    return bg

def add_header(slide, title, category="AUTOGUARD AI — DIESEL ENGINE FAULT PREDICTION & FORECASTING", subtitle=None):
    # Top Category Badge / Tracker
    cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.733), Inches(0.3))
    tf_c = cat_box.text_frame
    tf_c.word_wrap = True
    tf_c.margin_left = tf_c.margin_right = tf_c.margin_top = tf_c.margin_bottom = 0
    p_c = tf_c.paragraphs[0]
    p_c.text = category.upper()
    p_c.font.size = Pt(10)
    p_c.font.bold = True
    p_c.font.color.rgb = CYAN
    p_c.font.name = "Segoe UI"

    # Slide Title
    title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.68), Inches(11.733), Inches(0.55))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True
    tf_t.margin_left = tf_t.margin_right = tf_t.margin_top = tf_t.margin_bottom = 0
    p_t = tf_t.paragraphs[0]
    p_t.text = title
    p_t.font.size = Pt(22)
    p_t.font.bold = True
    p_t.font.color.rgb = WHITE
    p_t.font.name = "Segoe UI"

    # Subtitle if present
    if subtitle:
        sub_box = slide.shapes.add_textbox(Inches(0.8), Inches(1.22), Inches(11.733), Inches(0.35))
        tf_s = sub_box.text_frame
        tf_s.word_wrap = True
        tf_s.margin_left = tf_s.margin_right = tf_s.margin_top = tf_s.margin_bottom = 0
        p_s = tf_s.paragraphs[0]
        p_s.text = subtitle
        p_s.font.size = Pt(12)
        p_s.font.color.rgb = TEXT_MUTED
        p_s.font.name = "Segoe UI"

def add_card(slide, left, top, width, height, bg_color=CARD_BG, border_color=CARD_BORDER):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    if border_color:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    return shape

def add_stat_card(slide, left, top, width, height, value, label, subtext="", accent_color=CYAN):
    card = add_card(slide, left, top, width, height, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb = slide.shapes.add_textbox(left + Inches(0.15), top + Inches(0.12), width - Inches(0.3), height - Inches(0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    
    p0 = tf.paragraphs[0]
    p0.text = value
    p0.font.size = Pt(24)
    p0.font.bold = True
    p0.font.color.rgb = accent_color
    p0.font.name = "Segoe UI"
    
    p1 = tf.add_paragraph()
    p1.text = label
    p1.font.size = Pt(11)
    p1.font.bold = True
    p1.font.color.rgb = WHITE
    p1.font.name = "Segoe UI"
    p1.space_before = Pt(3)

    if subtext:
        p2 = tf.add_paragraph()
        p2.text = subtext
        p2.font.size = Pt(9.5)
        p2.font.color.rgb = TEXT_MUTED
        p2.font.name = "Segoe UI"
        p2.space_before = Pt(2)
    return card

# ---------------------------------------------------------
# SLIDE BUILDERS (SLIDES 1 TO 12)
# ---------------------------------------------------------

def build_slide_1(prs):
    """Slide 1: Title Slide (Professional Automotive Theme)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)

    # Accent decorative gradient bar on top
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.1), Inches(2.2), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = CYAN
    bar.line.fill.background()

    # Domain Tag
    tag_box = slide.shapes.add_textbox(Inches(0.8), Inches(1.3), Inches(11.733), Inches(0.4))
    tf_tag = tag_box.text_frame
    tf_tag.margin_left = tf_tag.margin_right = tf_tag.margin_top = tf_tag.margin_bottom = 0
    p_tag = tf_tag.paragraphs[0]
    p_tag.text = "RESEARCH PROJECT PRESENTATION  |  INTELLIGENT POWERTRAIN DIAGNOSTICS"
    p_tag.font.size = Pt(12)
    p_tag.font.bold = True
    p_tag.font.color.rgb = CYAN
    p_tag.font.name = "Segoe UI"

    # Main Project Title
    title_box = slide.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.733), Inches(1.2))
    tf_title = title_box.text_frame
    tf_title.word_wrap = True
    tf_title.margin_left = tf_title.margin_right = tf_title.margin_top = tf_title.margin_bottom = 0
    p_title = tf_title.paragraphs[0]
    p_title.text = "AutoGuard AI"
    p_title.font.size = Pt(44)
    p_title.font.bold = True
    p_title.font.color.rgb = WHITE
    p_title.font.name = "Segoe UI"

    # Research Paper Subtitle
    sub_box = slide.shapes.add_textbox(Inches(0.8), Inches(2.9), Inches(11.733), Inches(0.8))
    tf_sub = sub_box.text_frame
    tf_sub.word_wrap = True
    tf_sub.margin_left = tf_sub.margin_right = tf_sub.margin_top = tf_sub.margin_bottom = 0
    p_sub = tf_sub.paragraphs[0]
    p_sub.text = "Machine Learning-Based Diesel Engine Fault Prediction and Sensor Forecasting"
    p_sub.font.size = Pt(20)
    p_sub.font.color.rgb = TEXT_LIGHT
    p_sub.font.name = "Segoe UI"

    # Live Website Pill Card
    web_card = add_card(slide, Inches(0.8), Inches(3.85), Inches(8.5), Inches(0.55), bg_color=CARD_BG_ALT, border_color=CYAN)
    wb_box = slide.shapes.add_textbox(Inches(1.0), Inches(3.95), Inches(8.1), Inches(0.35))
    tf_wb = wb_box.text_frame
    tf_wb.margin_left = tf_wb.margin_right = tf_wb.margin_top = tf_wb.margin_bottom = 0
    p_wb = tf_wb.paragraphs[0]
    p_wb.text = "Live Deployment: https://autoguard-ai-frontend-h74s.onrender.com/"
    p_wb.font.size = Pt(12)
    p_wb.font.bold = True
    p_wb.font.color.rgb = CYAN
    p_wb.font.name = "Segoe UI"

    # Presenter Details Cards (3 horizontal cards)
    card_w = Inches(3.64)
    card_h = Inches(1.8)
    card_top = Inches(4.8)

    # Card 1: Presented By
    add_card(slide, Inches(0.8), card_top, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb1 = slide.shapes.add_textbox(Inches(1.0), card_top + Inches(0.2), card_w - Inches(0.4), card_h - Inches(0.4))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    tf1.margin_left = tf1.margin_right = tf1.margin_top = tf1.margin_bottom = 0
    p1_lbl = tf1.paragraphs[0]
    p1_lbl.text = "PRESENTED BY"
    p1_lbl.font.size = Pt(10)
    p1_lbl.font.bold = True
    p1_lbl.font.color.rgb = CYAN
    p1_lbl.font.name = "Segoe UI"
    p1_val = tf1.add_paragraph()
    p1_val.text = "Palakpreet Kaur"
    p1_val.font.size = Pt(18)
    p1_val.font.bold = True
    p1_val.font.color.rgb = WHITE
    p1_val.font.name = "Segoe UI"
    p1_val.space_before = Pt(6)
    p1_sub = tf1.add_paragraph()
    p1_sub.text = "Lead Researcher & Developer"
    p1_sub.font.size = Pt(11)
    p1_sub.font.color.rgb = TEXT_MUTED
    p1_sub.font.name = "Segoe UI"
    p1_sub.space_before = Pt(4)

    # Card 2: Section & Course
    add_card(slide, Inches(4.84), card_top, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb2 = slide.shapes.add_textbox(Inches(5.04), card_top + Inches(0.2), card_w - Inches(0.4), card_h - Inches(0.4))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_right = tf2.margin_top = tf2.margin_bottom = 0
    p2_lbl = tf2.paragraphs[0]
    p2_lbl.text = "SECTION & REGISTRATION"
    p2_lbl.font.size = Pt(10)
    p2_lbl.font.bold = True
    p2_lbl.font.color.rgb = BLUE
    p2_lbl.font.name = "Segoe UI"
    p2_val = tf2.add_paragraph()
    p2_val.text = "Section: K3P24MK"
    p2_val.font.size = Pt(18)
    p2_val.font.bold = True
    p2_val.font.color.rgb = WHITE
    p2_val.font.name = "Segoe UI"
    p2_val.space_before = Pt(6)
    p2_sub = tf2.add_paragraph()
    p2_sub.text = "Department of Computer Science"
    p2_sub.font.size = Pt(11)
    p2_sub.font.color.rgb = TEXT_MUTED
    p2_sub.font.name = "Segoe UI"
    p2_sub.space_before = Pt(4)

    # Card 3: Submitted To
    add_card(slide, Inches(8.88), card_top, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb3 = slide.shapes.add_textbox(Inches(9.08), card_top + Inches(0.2), card_w - Inches(0.4), card_h - Inches(0.4))
    tf3 = tb3.text_frame
    tf3.word_wrap = True
    tf3.margin_left = tf3.margin_right = tf3.margin_top = tf3.margin_bottom = 0
    p3_lbl = tf3.paragraphs[0]
    p3_lbl.text = "SUBMITTED TO"
    p3_lbl.font.size = Pt(10)
    p3_lbl.font.bold = True
    p3_lbl.font.color.rgb = GREEN
    p3_lbl.font.name = "Segoe UI"
    p3_val = tf3.add_paragraph()
    p3_val.text = "Dr. Vidhi Sood"
    p3_val.font.size = Pt(18)
    p3_val.font.bold = True
    p3_val.font.color.rgb = WHITE
    p3_val.font.name = "Segoe UI"
    p3_val.space_before = Pt(6)
    p3_sub = tf3.add_paragraph()
    p3_sub.text = "Project Supervisor & Mentor"
    p3_sub.font.size = Pt(11)
    p3_sub.font.color.rgb = TEXT_MUTED
    p3_sub.font.name = "Segoe UI"
    p3_sub.space_before = Pt(4)


def build_slide_2(prs):
    """Slide 2: Problem Statement & Industrial Challenges"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Problem Statement & Industrial Challenges",
               subtitle="Why Traditional Diagnostics Fail in Heavy-Duty Diesel Powertrains")

    # 4 Challenge Cards Grid (2x2)
    card_w = Inches(5.66)
    card_h = Inches(2.35)
    xs = [Inches(0.8), Inches(6.86)]
    ys = [Inches(1.85), Inches(4.55)]

    challenges = [
        {
            "num": "01",
            "title": "Severe Operating Stress & Accelerated Wear",
            "accent": RED,
            "points": [
                "Heavy-duty diesel engines endure high thermal and vibrational stress.",
                "Critical subsystems suffer continuous wear during demanding transit cycles.",
                "Turbochargers, intercoolers, and fuel rails face rapid degradation.",
                "Unmonitored degradation quickly escalates into total mechanical failure."
            ]
        },
        {
            "num": "02",
            "title": "Immense Equipment Downtime Costs",
            "accent": AMBER,
            "points": [
                "Unplanned diesel powertrain outages cost thousands of dollars per hour.",
                "Supply chain delivery delays create severe compound financial penalties.",
                "Reactive repair strategies require expensive catastrophic part replacements.",
                "Proactive warning saves substantial fleet maintenance expenditure."
            ]
        },
        {
            "num": "03",
            "title": "Cross-Coupled Sensor Dynamics",
            "accent": BLUE,
            "points": [
                "Modern diesel powertrains contain 17+ interconnected sensor channels.",
                "EGR, turbo boost, and exhaust channels exhibit strong non-linear coupling.",
                "Standard threshold alarms produce high rates of false-positive alerts.",
                "Operators struggle to isolate root causes without advanced ML modeling."
            ]
        },
        {
            "num": "04",
            "title": "Need for Multi-Horizon Predictive Foresight",
            "accent": CYAN,
            "points": [
                "Detecting faults after occurrence leaves zero room for preventive mitigation.",
                "Fleet operators require forward-looking forecasts at +1, +3, +5, and +10 steps.",
                "Future trend predictions enable automated condition-based scheduling.",
                "Combines real-time detection with predictive sensor trajectory forecasting."
            ]
        }
    ]

    for i, ch in enumerate(challenges):
        col = i % 2
        row = i // 2
        card = add_card(slide, xs[col], ys[row], card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
        
        # Number badge
        tb_num = slide.shapes.add_textbox(xs[col] + Inches(0.25), ys[row] + Inches(0.2), Inches(0.8), Inches(0.35))
        tf_num = tb_num.text_frame
        tf_num.margin_left = tf_num.margin_right = tf_num.margin_top = tf_num.margin_bottom = 0
        p_n = tf_num.paragraphs[0]
        p_n.text = ch["num"]
        p_n.font.size = Pt(14)
        p_n.font.bold = True
        p_n.font.color.rgb = ch["accent"]
        p_n.font.name = "Segoe UI"

        # Title
        tb_t = slide.shapes.add_textbox(xs[col] + Inches(0.9), ys[row] + Inches(0.18), card_w - Inches(1.1), Inches(0.4))
        tf_t = tb_t.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = tf_t.margin_right = tf_t.margin_top = tf_t.margin_bottom = 0
        p_t = tf_t.paragraphs[0]
        p_t.text = ch["title"]
        p_t.font.size = Pt(14)
        p_t.font.bold = True
        p_t.font.color.rgb = WHITE
        p_t.font.name = "Segoe UI"

        # Points
        tb_p = slide.shapes.add_textbox(xs[col] + Inches(0.25), ys[row] + Inches(0.68), card_w - Inches(0.5), card_h - Inches(0.8))
        tf_p = tb_p.text_frame
        tf_p.word_wrap = True
        tf_p.margin_left = tf_p.margin_right = tf_p.margin_top = tf_p.margin_bottom = 0
        for j, pt_text in enumerate(ch["points"]):
            p = tf_p.paragraphs[0] if j == 0 else tf_p.add_paragraph()
            p.text = "•  " + pt_text
            p.font.size = Pt(11)
            p.font.color.rgb = TEXT_LIGHT
            p.font.name = "Segoe UI"
            p.space_before = Pt(3)


def build_slide_3(prs):
    """Slide 3: Dataset & Source Benchmark"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Benchmark Dataset & Empirical Characteristics",
               subtitle="High-Fidelity Physics-Based Engine Simulation with Realistic Fault Modes")

    # 4 Stat Callout Cards
    stat_w = Inches(2.72)
    stat_h = Inches(1.2)
    stat_y = Inches(1.8)
    xs = [Inches(0.8), Inches(3.8), Inches(6.8), Inches(9.8)]

    stats = [
        ("1,572,243", "Total Observations", "High-frequency recorded steps", CYAN),
        ("17 Channels", "Continuous Sensors", "Key engine telemetry signals", BLUE),
        ("15 Driving Cycles", "Standard Profiles", "FTP-75, WLTP, RTS95 cycles", GREEN),
        ("10 Health Classes", "Target Conditions", "1 Normal + 9 realistic faults", AMBER)
    ]

    for i, (val, lbl, sub, acc) in enumerate(stats):
        add_stat_card(slide, xs[i], stat_y, stat_w, stat_h, val, lbl, sub, accent_color=acc)

    # Bottom Two Content Cards (Left: Benchmark & Split, Right: 10 Fault Modes)
    card_w = Inches(5.66)
    card_h = Inches(3.8)
    card_y = Inches(3.25)

    # Left Card: Source & Experimental Design
    add_card(slide, Inches(0.8), card_y, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb_l = slide.shapes.add_textbox(Inches(1.1), card_y + Inches(0.25), card_w - Inches(0.6), card_h - Inches(0.5))
    tf_l = tb_l.text_frame
    tf_l.word_wrap = True
    tf_l.margin_left = tf_l.margin_right = tf_l.margin_top = tf_l.margin_bottom = 0

    p_lh = tf_l.paragraphs[0]
    p_lh.text = "DATASET BENCHMARK & SOURCE"
    p_lh.font.size = Pt(14)
    p_lh.font.bold = True
    p_lh.font.color.rgb = CYAN
    p_lh.font.name = "Segoe UI"

    left_points = [
        "Source: Brinkmann et al., Zenodo (DOI: 10.5281/zenodo.18467559).",
        "Physics Simulation: Mean-Value Engine Model (MVEM) in MATLAB/Simulink.",
        "Transient Cycles: Worldwide Harmonized Light Vehicles Test Procedure (WLTP), Federal Test Procedure (FTP-75), RTS95.",
        "Total Scope: 33 continuous recording runs across 15 standard driving profiles.",
        "Chronological Split: 70% Train (1.10M), 10% Val (157k), 20% Test (314k).",
        "Zero Leakage: Splitting preserves temporal integrity and causal sequencing."
    ]
    for pt in left_points:
        p = tf_l.add_paragraph()
        p.text = "•  " + pt
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_LIGHT
        p.font.name = "Segoe UI"
        p.space_before = Pt(6)

    # Right Card: The 10 Target Classes
    add_card(slide, Inches(6.86), card_y, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb_r = slide.shapes.add_textbox(Inches(7.16), card_y + Inches(0.25), card_w - Inches(0.6), card_h - Inches(0.5))
    tf_r = tb_r.text_frame
    tf_r.word_wrap = True
    tf_r.margin_left = tf_r.margin_right = tf_r.margin_top = tf_r.margin_bottom = 0

    p_rh = tf_r.paragraphs[0]
    p_rh.text = "10 COMPREHENSIVE ENGINE HEALTH MODES"
    p_rh.font.size = Pt(14)
    p_rh.font.bold = True
    p_rh.font.color.rgb = GREEN
    p_rh.font.name = "Segoe UI"

    classes_list = [
        "Class 0: Normal Baseline Operation (Fault-Free Engine State)",
        "Class 1: Air Filter Clogging (Restricted Intake Air Flow)",
        "Class 2: Charge Air Intercooler Leakage (Boost Pressure Drop)",
        "Class 3: Charge Air Intercooler Fouling (Reduced Cooling Efficiency)",
        "Class 4: Exhaust Gas Recirculation (EGR) Valve Degradation",
        "Class 5: Turbine Blade Fouling (Reduced Turbocharger Work Extraction)",
        "Class 6: Compressor Wear & Efficiency Degradation",
        "Class 7: Common Rail Fuel Pressure Leakage",
        "Class 8: Boost Pressure Regulation Anomaly",
        "Class 9: Exhaust Temperature Anomaly (Abnormal Thermal Gradient)"
    ]
    for cl in classes_list:
        p = tf_r.add_paragraph()
        p.text = "•  " + cl
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_LIGHT
        p.font.name = "Segoe UI"
        p.space_before = Pt(4)


def build_slide_4(prs):
    """Slide 4: Project Objectives & The 5 Core Modules"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Project Objectives & The Five Core Modules",
               subtitle="A Unified End-to-End System Architecture for Diesel Diagnostics")

    # Top Row: 3 Modules
    row1_w = Inches(3.64)
    row1_h = Inches(2.4)
    row1_y = Inches(1.85)
    xs1 = [Inches(0.8), Inches(4.84), Inches(8.88)]

    # Bottom Row: 2 Modules
    row2_w = Inches(5.66)
    row2_h = Inches(2.35)
    row2_y = Inches(4.55)
    xs2 = [Inches(0.8), Inches(6.86)]

    modules_top = [
        {
            "tag": "MODULE 01",
            "title": "Diagnostic Workbench",
            "accent": CYAN,
            "points": [
                "Real-time sensor telemetry ingestion and validation.",
                "Instant binary fault detection (Healthy vs Faulty).",
                "10-class root cause fault identification.",
                "Physical operating limit checking & severity scoring."
            ]
        },
        {
            "tag": "MODULE 02",
            "title": "Future Forecasting",
            "accent": BLUE,
            "points": [
                "Multi-horizon regression across +1, +3, +5, +10 steps.",
                "Predicts future sensor trajectories before failures occur.",
                "Closed-form multi-output Ridge regularized model.",
                "Visual trend lines with safety boundary projections."
            ]
        },
        {
            "tag": "MODULE 03",
            "title": "3D Digital Twin",
            "accent": GREEN,
            "points": [
                "Interactive WebGL spatial engine model in Three.js.",
                "11 distinct functional visual subassemblies.",
                "Dynamic real-time color-coded component health states.",
                "360-degree orbit, zoom, pan, and part isolation."
            ]
        }
    ]

    modules_bottom = [
        {
            "tag": "MODULE 04",
            "title": "History & Maintenance Retesting",
            "accent": AMBER,
            "points": [
                "Comprehensive persistent audit logging for all diagnostic sessions.",
                "Closed-loop maintenance retesting: verify physical repairs digitally.",
                "Counterfactual telemetry reassessment confirms fault resolution.",
                "Timestamped inspection records stored in PostgreSQL database."
            ]
        },
        {
            "tag": "MODULE 05",
            "title": "Analytics & Fleet-Wide Audit",
            "accent": RED,
            "points": [
                "Fleet-level condition monitoring and anomaly frequency distributions.",
                "Sensor-to-sensor correlation matrices and trend tracking.",
                "Model confidence distributions and drift audit metrics.",
                "High-level operational summaries for maintenance directors."
            ]
        }
    ]

    for i, mod in enumerate(modules_top):
        add_card(slide, xs1[i], row1_y, row1_w, row1_h, bg_color=CARD_BG, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(xs1[i] + Inches(0.2), row1_y + Inches(0.18), row1_w - Inches(0.4), row1_h - Inches(0.36))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

        p_tag = tf.paragraphs[0]
        p_tag.text = mod["tag"]
        p_tag.font.size = Pt(10)
        p_tag.font.bold = True
        p_tag.font.color.rgb = mod["accent"]
        p_tag.font.name = "Segoe UI"

        p_t = tf.add_paragraph()
        p_t.text = mod["title"]
        p_t.font.size = Pt(14)
        p_t.font.bold = True
        p_t.font.color.rgb = WHITE
        p_t.font.name = "Segoe UI"
        p_t.space_before = Pt(2)

        for pt in mod["points"]:
            p = tf.add_paragraph()
            p.text = "• " + pt
            p.font.size = Pt(10)
            p.font.color.rgb = TEXT_LIGHT
            p.font.name = "Segoe UI"
            p.space_before = Pt(3)

    for i, mod in enumerate(modules_bottom):
        add_card(slide, xs2[i], row2_y, row2_w, row2_h, bg_color=CARD_BG, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(xs2[i] + Inches(0.25), row2_y + Inches(0.2), row2_w - Inches(0.5), row2_h - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

        p_tag = tf.paragraphs[0]
        p_tag.text = mod["tag"]
        p_tag.font.size = Pt(10)
        p_tag.font.bold = True
        p_tag.font.color.rgb = mod["accent"]
        p_tag.font.name = "Segoe UI"

        p_t = tf.add_paragraph()
        p_t.text = mod["title"]
        p_t.font.size = Pt(14)
        p_t.font.bold = True
        p_t.font.color.rgb = WHITE
        p_t.font.name = "Segoe UI"
        p_t.space_before = Pt(2)

        for pt in mod["points"]:
            p = tf.add_paragraph()
            p.text = "• " + pt
            p.font.size = Pt(10.5)
            p.font.color.rgb = TEXT_LIGHT
            p.font.name = "Segoe UI"
            p.space_before = Pt(3)


def build_slide_5(prs):
    """Slide 5: Complete Project Workflow (Large visual flowchart)"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "End-to-End System Workflow & Data Pipeline",
               subtitle="Modular Architecture from Raw Telemetry Ingestion to Cloud Auditing")

    # Workflow Flowchart with 8 Connected Steps arranged in a clear 2x4 zig-zag/grid
    card_w = Inches(2.72)
    card_h = Inches(2.25)
    row1_y = Inches(1.85)
    row2_y = Inches(4.65)
    xs = [Inches(0.8), Inches(3.8), Inches(6.8), Inches(9.8)]

    steps = [
        # Row 1 (Left to Right: Ingestion -> Preprocessing -> Features -> Dual ML)
        {
            "step": "STAGE 01",
            "title": "Sensor Telemetry Ingestion",
            "accent": CYAN,
            "desc": "17 continuous engine sensor streams ingested at 1 Hz from engine ECU or simulation.",
            "meta": "Inputs: RPM, P_man, T_exh, Fuel flow"
        },
        {
            "step": "STAGE 02",
            "title": "Causal Preprocessing",
            "accent": BLUE,
            "desc": "Strict chronological scaling and boundary checking. Eliminates future data leakage.",
            "meta": "StandardScaler fit strictly on Train split"
        },
        {
            "step": "STAGE 03",
            "title": "Physics Feature Engineering",
            "accent": GREEN,
            "desc": "Generates 166 causal features: backward diffs, rolling stats, and physics operating residuals.",
            "meta": "17 raw + 17 diffs + 68 roll + 64 residuals"
        },
        {
            "step": "STAGE 04",
            "title": "Dual ML Classification",
            "accent": RED,
            "desc": "Binary MLP flags fault presence; Multiclass MLP identifies the specific 10-class root cause.",
            "meta": "Binary (128,64) + Multiclass (192,96)"
        },
        # Row 2 (Right to Left or Left to Right: Forecasting -> 3D Twin -> Retesting -> Audit)
        {
            "step": "STAGE 05",
            "title": "Multi-Horizon Forecasting",
            "accent": AMBER,
            "desc": "Closed-form multi-output Ridge regression predicts future sensor trajectories at +1, +3, +5, +10 steps.",
            "meta": "L2 regularization, alpha=10.0"
        },
        {
            "step": "STAGE 06",
            "title": "3D Digital Twin Mapping",
            "accent": GREEN,
            "desc": "Translates predicted fault state into dynamic color codes on 11 Three.js 3D engine subassemblies.",
            "meta": "Real-time WebGL component isolation"
        },
        {
            "step": "STAGE 07",
            "title": "Maintenance Retesting",
            "accent": CYAN,
            "desc": "Technicians retest corrected telemetry in software to verify fault remediation before field release.",
            "meta": "Closed-loop verification workflow"
        },
        {
            "step": "STAGE 08",
            "title": "History & Cloud Audit",
            "accent": BLUE,
            "desc": "Timestamped diagnostic logs and confidence scores securely stored in Neon PostgreSQL database.",
            "meta": "Persistent logging & fleet analytics"
        }
    ]

    for i, st in enumerate(steps):
        row = i // 4
        col = i % 4
        y_pos = row1_y if row == 0 else row2_y
        x_pos = xs[col]

        # Card container
        add_card(slide, x_pos, y_pos, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
        
        # Text
        tb = slide.shapes.add_textbox(x_pos + Inches(0.18), y_pos + Inches(0.15), card_w - Inches(0.36), card_h - Inches(0.3))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

        p0 = tf.paragraphs[0]
        p0.text = st["step"]
        p0.font.size = Pt(10)
        p0.font.bold = True
        p0.font.color.rgb = st["accent"]
        p0.font.name = "Segoe UI"

        p1 = tf.add_paragraph()
        p1.text = st["title"]
        p1.font.size = Pt(13)
        p1.font.bold = True
        p1.font.color.rgb = WHITE
        p1.font.name = "Segoe UI"
        p1.space_before = Pt(3)

        p2 = tf.add_paragraph()
        p2.text = st["desc"]
        p2.font.size = Pt(10)
        p2.font.color.rgb = TEXT_LIGHT
        p2.font.name = "Segoe UI"
        p2.space_before = Pt(4)

        p3 = tf.add_paragraph()
        p3.text = "► " + st["meta"]
        p3.font.size = Pt(9.5)
        p3.font.bold = True
        p3.font.color.rgb = st["accent"]
        p3.font.name = "Segoe UI"
        p3.space_before = Pt(5)


def build_slide_6(prs):
    """Slide 6: Data Preprocessing & Feature Engineering"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Data Preprocessing & Causal Feature Engineering",
               subtitle="Physics-Informed Feature Space Design Eliminating Future Data Leakage")

    # 3 Column Cards:
    # Col 1: Chronological Splitting & Scaling (Left)
    # Col 2: 166 Classifier Features Breakdown (Middle)
    # Col 3: 170 Forecasting Input Features (Right)
    card_w = Inches(3.64)
    card_h = Inches(5.1)
    card_y = Inches(1.85)
    xs = [Inches(0.8), Inches(4.84), Inches(8.88)]

    # Col 1: Chronological Splitting & Preprocessing
    add_card(slide, xs[0], card_y, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb1 = slide.shapes.add_textbox(xs[0] + Inches(0.2), card_y + Inches(0.2), card_w - Inches(0.4), card_h - Inches(0.4))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    tf1.margin_left = tf1.margin_right = tf1.margin_top = tf1.margin_bottom = 0

    p1_t = tf1.paragraphs[0]
    p1_t.text = "TEMPORAL SPLITTING & SCALING"
    p1_t.font.size = Pt(13)
    p1_t.font.bold = True
    p1_t.font.color.rgb = CYAN
    p1_t.font.name = "Segoe UI"

    col1_points = [
        "Chronological Split (70 / 10 / 20):",
        "  • Training: 1,100,570 samples (70%)",
        "  • Validation: 157,198 samples (10%)",
        "  • Independent Test: 314,475 (20%)",
        "Leakage Prevention:",
        "  • StandardScaler fit strictly on training set.",
        "  • Scaling parameters applied without re-estimation to validation and test sets.",
        "  • Prevents lookahead bias in transient cycles.",
        "Causal Filtering:",
        "  • All filters use backward windows only.",
        "  • Future observations are never accessed.",
        "Redundancy Elimination:",
        "  • Removed duplicate ExPrs channel, retaining 17 distinct continuous sensors."
    ]
    for pt in col1_points:
        p = tf1.add_paragraph()
        p.text = pt
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_LIGHT if not pt.endswith(":") else WHITE
        p.font.bold = pt.endswith(":")
        p.font.name = "Segoe UI"
        p.space_before = Pt(3)

    # Col 2: 166 Classifier Features Breakdown
    add_card(slide, xs[1], card_y, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb2 = slide.shapes.add_textbox(xs[1] + Inches(0.2), card_y + Inches(0.2), card_w - Inches(0.4), card_h - Inches(0.4))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_right = tf2.margin_top = tf2.margin_bottom = 0

    p2_t = tf2.paragraphs[0]
    p2_t.text = "166 CLASSIFIER FEATURES"
    p2_t.font.size = Pt(13)
    p2_t.font.bold = True
    p2_t.font.color.rgb = GREEN
    p2_t.font.name = "Segoe UI"

    col2_points = [
        "17 Raw Telemetry Signals:",
        "  • Base engine RPM, fuel mass, pressures, manifold temperatures, and torque.",
        "17 First Backward Differences:",
        "  • Captures dynamic rates of change:",
        "    Delta x(t) = x(t) - x(t-1).",
        "68 Rolling Window Statistics:",
        "  • Mean and standard deviation over backward windows w = 5s and w = 10s.",
        "64 Physics-Informed Residuals:",
        "  • 32 Operating-Point Residuals:",
        "    Deviation from baseline RPM/torque maps.",
        "  • 32 Cross-Sensor Residuals:",
        "    Deviations from theoretical coupling (e.g. boost pressure vs airflow)."
    ]
    for pt in col2_points:
        p = tf2.add_paragraph()
        p.text = pt
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_LIGHT if not pt.endswith(":") else WHITE
        p.font.bold = pt.endswith(":")
        p.font.name = "Segoe UI"
        p.space_before = Pt(3)

    # Col 3: 170 Forecasting Input Features & Target Space
    add_card(slide, xs[2], card_y, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb3 = slide.shapes.add_textbox(xs[2] + Inches(0.2), card_y + Inches(0.2), card_w - Inches(0.4), card_h - Inches(0.4))
    tf3 = tb3.text_frame
    tf3.word_wrap = True
    tf3.margin_left = tf3.margin_right = tf3.margin_top = tf3.margin_bottom = 0

    p3_t = tf3.paragraphs[0]
    p3_t.text = "170 FORECASTING FEATURES"
    p3_t.font.size = Pt(13)
    p3_t.font.bold = True
    p3_t.font.color.rgb = BLUE
    p3_t.font.name = "Segoe UI"

    col3_points = [
        "Dynamic Lag Structure:",
        "  • 17 Current sensor values at time t.",
        "  • 68 Lagged features across 4 historical steps: (t-1, t-2, t-4, t-9).",
        "  • 17 First differences Delta x(t).",
        "  • 68 Rolling mean and std features.",
        "Total Input Dimension: 170 Features",
        "Target Forecasting Space:",
        "  • Simultaneously predicts all 17 sensors across 4 forward horizons:",
        "  • Horizon +1 step ahead (immediate)",
        "  • Horizon +3 steps ahead (short-term)",
        "  • Horizon +5 steps ahead (medium-term)",
        "  • Horizon +10 steps ahead (long-term)",
        "Total Target Space: 68 Outputs"
    ]
    for pt in col3_points:
        p = tf3.add_paragraph()
        p.text = pt
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_LIGHT if not pt.endswith(":") else WHITE
        p.font.bold = pt.endswith(":")
        p.font.name = "Segoe UI"
        p.space_before = Pt(3)


def build_slide_7(prs):
    """Slide 7: Machine Learning Models & Forecasting Architecture"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Machine Learning Architecture & Algorithms",
               subtitle="Dual Multi-Layer Perceptrons and Multi-Output Closed-Form Ridge Regression")

    card_w = Inches(3.64)
    card_h = Inches(5.1)
    card_y = Inches(1.85)
    xs = [Inches(0.8), Inches(4.84), Inches(8.88)]

    # Model 1: Binary MLP
    add_card(slide, xs[0], card_y, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb1 = slide.shapes.add_textbox(xs[0] + Inches(0.2), card_y + Inches(0.2), card_w - Inches(0.4), card_h - Inches(0.4))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    tf1.margin_left = tf1.margin_right = tf1.margin_top = tf1.margin_bottom = 0

    p1 = tf1.paragraphs[0]
    p1.text = "BINARY FAULT MLP"
    p1.font.size = Pt(13)
    p1.font.bold = True
    p1.font.color.rgb = CYAN
    p1.font.name = "Segoe UI"

    m1_points = [
        "Network Architecture:",
        "  • Input Layer: 166 Engineered Features",
        "  • Hidden Layer 1: 128 Neurons (ReLU)",
        "  • Hidden Layer 2: 64 Neurons (ReLU)",
        "  • Output Layer: 1 Unit (Sigmoid)",
        "Training Configuration:",
        "  • Optimizer: Adam (Initial LR = 0.001)",
        "  • Batch Size: 256 samples",
        "  • Loss: Binary Cross-Entropy",
        "  • L2 Regularization (weight decay = 1e-4)",
        "Calibrated Decision Threshold:",
        "  • Operational threshold = 0.45",
        "  • Canonical threshold = 0.50",
        "  • Tuned for maximum recall and safety."
    ]
    for pt in m1_points:
        p = tf1.add_paragraph()
        p.text = pt
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_LIGHT if not pt.endswith(":") else WHITE
        p.font.bold = pt.endswith(":")
        p.font.name = "Segoe UI"
        p.space_before = Pt(3)

    # Model 2: Multiclass MLP
    add_card(slide, xs[1], card_y, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb2 = slide.shapes.add_textbox(xs[1] + Inches(0.2), card_y + Inches(0.2), card_w - Inches(0.4), card_h - Inches(0.4))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_right = tf2.margin_top = tf2.margin_bottom = 0

    p2 = tf2.paragraphs[0]
    p2.text = "MULTICLASS ROOT-CAUSE MLP"
    p2.font.size = Pt(13)
    p2.font.bold = True
    p2.font.color.rgb = RED
    p2.font.name = "Segoe UI"

    m2_points = [
        "Network Architecture:",
        "  • Input Layer: 166 Engineered Features",
        "  • Hidden Layer 1: 192 Neurons (ReLU)",
        "  • Hidden Layer 2: 96 Neurons (ReLU)",
        "  • Output Layer: 10 Units (Softmax)",
        "Classification Strategy:",
        "  • Predicts probability distribution across 10 engine operating states.",
        "  • Outputs top-ranked root cause failure mode.",
        "Training Parameters:",
        "  • Optimizer: Adam with learning rate schedule",
        "  • Loss: Categorical Cross-Entropy",
        "  • Early stopping with validation patience = 10",
        "  • Softmax confidence scoring for audit."
    ]
    for pt in m2_points:
        p = tf2.add_paragraph()
        p.text = pt
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_LIGHT if not pt.endswith(":") else WHITE
        p.font.bold = pt.endswith(":")
        p.font.name = "Segoe UI"
        p.space_before = Pt(3)

    # Model 3: Multi-Output Ridge Forecaster
    add_card(slide, xs[2], card_y, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb3 = slide.shapes.add_textbox(xs[2] + Inches(0.2), card_y + Inches(0.2), card_w - Inches(0.4), card_h - Inches(0.4))
    tf3 = tb3.text_frame
    tf3.word_wrap = True
    tf3.margin_left = tf3.margin_right = tf3.margin_top = tf3.margin_bottom = 0

    p3 = tf3.paragraphs[0]
    p3.text = "MULTI-HORIZON RIDGE REGRESSOR"
    p3.font.size = Pt(13)
    p3.font.bold = True
    p3.font.color.rgb = AMBER
    p3.font.name = "Segoe UI"

    m3_points = [
        "Algorithm & Objective:",
        "  • Multi-Output Ridge Regression.",
        "  • L2 Regularization parameter: alpha = 10.0.",
        "  • Closed-form analytical solution.",
        "Computational Advantage:",
        "  • Stable inference with sub-millisecond latency.",
        "  • Highly robust against multi-collinearity.",
        "Multi-Step Output Vector:",
        "  • 68 simultaneous continuous outputs:",
        "    17 channels x 4 horizons (+1, +3, +5, +10).",
        "  • Enables full forward trajectory reconstruction.",
        "Zero Iterative Drift:",
        "  • Direct multi-horizon avoids compounding errors."
    ]
    for pt in m3_points:
        p = tf3.add_paragraph()
        p.text = pt
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_LIGHT if not pt.endswith(":") else WHITE
        p.font.bold = pt.endswith(":")
        p.font.name = "Segoe UI"
        p.space_before = Pt(3)


def build_slide_8(prs):
    """Slide 8: Experimental Evaluation & Verified Results"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Experimental Evaluation & Empirical Results",
               subtitle="Rigorous Performance Assessment on 314,475 Independent Test Samples")

    # Top Row: 4 Metric Cards
    stat_w = Inches(2.72)
    stat_h = Inches(1.2)
    stat_y = Inches(1.8)
    xs = [Inches(0.8), Inches(3.8), Inches(6.8), Inches(9.8)]

    metrics = [
        ("89.24%", "Binary Accuracy", "Balanced Acc: 92.54%", CYAN),
        ("99.56%", "Fault Precision", "Fault F1: 92.47%", GREEN),
        ("0.9842", "PR-AUC Score", "ROC-AUC: 0.9426", BLUE),
        ("77.60%", "Multiclass Accuracy", "Macro F1: 78.03%", AMBER)
    ]
    for i, (val, lbl, sub, acc) in enumerate(metrics):
        add_stat_card(slide, xs[i], stat_y, stat_w, stat_h, val, lbl, sub, accent_color=acc)

    # Bottom Row: Left = Binary Confusion Matrix & Discussion, Right = Multi-Horizon Table
    card_w = Inches(5.66)
    card_h = Inches(3.8)
    card_y = Inches(3.25)

    # Left: Confusion Matrix & Classification Breakdown
    add_card(slide, Inches(0.8), card_y, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb_c = slide.shapes.add_textbox(Inches(1.05), card_y + Inches(0.2), card_w - Inches(0.5), card_h - Inches(0.4))
    tf_c = tb_c.text_frame
    tf_c.word_wrap = True
    tf_c.margin_left = tf_c.margin_right = tf_c.margin_top = tf_c.margin_bottom = 0

    p_ch = tf_c.paragraphs[0]
    p_ch.text = "BINARY CONFUSION MATRIX & ANALYSIS"
    p_ch.font.size = Pt(13)
    p_ch.font.bold = True
    p_ch.font.color.rgb = CYAN
    p_ch.font.name = "Segoe UI"

    cm_points = [
        "Independent Test Set Size: N = 314,475 observations.",
        "True Positives (TP): 207,847 (Correctly identified faults).",
        "True Negatives (TN): 72,798 (Correctly identified healthy states).",
        "False Positives (FP): 927 (Extremely low false alarm rate: 0.44%!).",
        "False Negatives (FN): 32,903 (Conservative boundary classifications).",
        "Operational Value:",
        "  • 99.56% Fault Precision means false alarms are practically eliminated.",
        "  • Technicians only intervene when a genuine fault exists.",
        "Multiclass Performance:",
        "  • 77.60% Accuracy across 10 challenging simulated fault categories."
    ]
    for pt in cm_points:
        p = tf_c.add_paragraph()
        p.text = "• " + pt
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_LIGHT
        p.font.name = "Segoe UI"
        p.space_before = Pt(3)

    # Right: Multi-Horizon Forecasting Performance Table
    add_card(slide, Inches(6.86), card_y, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb_th = slide.shapes.add_textbox(Inches(7.11), card_y + Inches(0.2), card_w - Inches(0.5), Inches(0.4))
    tf_th = tb_th.text_frame
    tf_th.margin_left = tf_th.margin_right = tf_th.margin_top = tf_th.margin_bottom = 0
    p_th = tf_th.paragraphs[0]
    p_th.text = "MULTI-HORIZON SENSOR FORECASTING ACCURACY"
    p_th.font.size = Pt(13)
    p_th.font.bold = True
    p_th.font.color.rgb = GREEN
    p_th.font.name = "Segoe UI"

    # Add Table for Forecasting Results
    table_shape = slide.shapes.add_table(5, 4, Inches(7.11), card_y + Inches(0.7), card_w - Inches(0.5), Inches(2.2))
    table = table_shape.table
    table.columns[0].width = Inches(1.3)
    table.columns[1].width = Inches(1.3)
    table.columns[2].width = Inches(1.2)
    table.columns[3].width = Inches(1.3)

    headers = ["Horizon", "Mean Test R²", "MAE", "RMSE"]
    data = [
        ["+1 Step (1s)", "0.9808", "0.1812", "0.3922"],
        ["+3 Steps (3s)", "0.9486", "0.4438", "0.6464"],
        ["+5 Steps (5s)", "0.9042", "0.6938", "0.9444"],
        ["+10 Steps (10s)", "0.7935", "1.0927", "1.4319"]
    ]

    for col_idx, h_text in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.text = h_text
        cell.fill.solid()
        cell.fill.fore_color.rgb = CARD_BG_ALT
        p = cell.text_frame.paragraphs[0]
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = CYAN
        p.alignment = PP_ALIGN.CENTER

    for row_idx, row_data in enumerate(data):
        for col_idx, val_text in enumerate(row_data):
            cell = table.cell(row_idx + 1, col_idx)
            cell.text = val_text
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_BG
            p = cell.text_frame.paragraphs[0]
            p.font.size = Pt(10.5)
            p.font.color.rgb = WHITE if col_idx == 0 else TEXT_LIGHT
            p.font.bold = (col_idx == 0 or col_idx == 1)
            p.alignment = PP_ALIGN.CENTER

    # Note below table
    tb_note = slide.shapes.add_textbox(Inches(7.11), card_y + Inches(3.05), card_w - Inches(0.5), Inches(0.6))
    tf_note = tb_note.text_frame
    tf_note.word_wrap = True
    tf_note.margin_left = tf_note.margin_right = tf_note.margin_top = tf_note.margin_bottom = 0
    p_n = tf_note.paragraphs[0]
    p_n.text = "Key Insight: Forecasting achieves near-perfect R² of 0.9808 at +1 step and maintains strong physical predictive fidelity (0.7935) up to +10 steps ahead."
    p_n.font.size = Pt(9.5)
    p_n.font.color.rgb = TEXT_MUTED


def build_slide_9(prs):
    """Slide 9: Modules 1 & 2 - Diagnostic Workbench & Future Forecasting"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Modules 1 & 2: Diagnostic Workbench & Forecasting",
               subtitle="Live Production Interface for Real-Time Detection & Multi-Horizon Trajectories")

    # 2 Big Columns (Left: Module 1, Right: Module 2)
    col_w = Inches(5.66)
    col_h = Inches(5.1)
    col_y = Inches(1.85)
    xs = [Inches(0.8), Inches(6.86)]

    # Left: Module 1
    add_card(slide, xs[0], col_y, col_w, col_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb1_h = slide.shapes.add_textbox(xs[0] + Inches(0.2), col_y + Inches(0.15), col_w - Inches(0.4), Inches(0.4))
    tf1_h = tb1_h.text_frame
    tf1_h.margin_left = tf1_h.margin_right = tf1_h.margin_top = tf1_h.margin_bottom = 0
    p1_h = tf1_h.paragraphs[0]
    p1_h.text = "MODULE 1: DIAGNOSTIC WORKBENCH"
    p1_h.font.size = Pt(13)
    p1_h.font.bold = True
    p1_h.font.color.rgb = CYAN

    # Screenshot 1
    if os.path.exists(IMG_MODULE_1):
        img_w = Inches(5.26)
        img_h = Inches(2.3)
        slide.shapes.add_picture(IMG_MODULE_1, xs[0] + Inches(0.2), col_y + Inches(0.55), width=img_w, height=img_h)

    # Bullet points below image
    tb1_p = slide.shapes.add_textbox(xs[0] + Inches(0.2), col_y + Inches(2.95), col_w - Inches(0.4), Inches(2.0))
    tf1_p = tb1_p.text_frame
    tf1_p.word_wrap = True
    tf1_p.margin_left = tf1_p.margin_right = tf1_p.margin_top = tf1_p.margin_bottom = 0
    pts1 = [
        "Live Sensor Telemetry: Displays 17 synchronized engine channels.",
        "Instant Binary Gating: Visual status badge (Normal vs Faulty).",
        "Multiclass Root Cause: Probabilistic ranking of 10 failure categories.",
        "Physical Safety Checks: Real-time boundary tolerance indicators."
    ]
    for pt in pts1:
        p = tf1_p.add_paragraph() if tf1_p.paragraphs[0].text else tf1_p.paragraphs[0]
        p.text = "• " + pt
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_LIGHT
        p.font.name = "Segoe UI"
        p.space_before = Pt(3)

    # Right: Module 2
    add_card(slide, xs[1], col_y, col_w, col_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb2_h = slide.shapes.add_textbox(xs[1] + Inches(0.2), col_y + Inches(0.15), col_w - Inches(0.4), Inches(0.4))
    tf2_h = tb2_h.text_frame
    tf2_h.margin_left = tf2_h.margin_right = tf2_h.margin_top = tf2_h.margin_bottom = 0
    p2_h = tf2_h.paragraphs[0]
    p2_h.text = "MODULE 2: FUTURE SENSOR FORECASTING"
    p2_h.font.size = Pt(13)
    p2_h.font.bold = True
    p2_h.font.color.rgb = BLUE

    # Screenshot 2
    if os.path.exists(IMG_MODULE_2):
        img_w = Inches(5.26)
        img_h = Inches(2.3)
        slide.shapes.add_picture(IMG_MODULE_2, xs[1] + Inches(0.2), col_y + Inches(0.55), width=img_w, height=img_h)

    # Bullet points below image
    tb2_p = slide.shapes.add_textbox(xs[1] + Inches(0.2), col_y + Inches(2.95), col_w - Inches(0.4), Inches(2.0))
    tf2_p = tb2_p.text_frame
    tf2_p.word_wrap = True
    tf2_p.margin_left = tf2_p.margin_right = tf2_p.margin_top = tf2_p.margin_bottom = 0
    pts2 = [
        "Multi-Horizon Trajectory: Projections at +1, +3, +5, and +10 steps ahead.",
        "Continuous Degradation Curves: Anticipates temperature/pressure drift.",
        "Early Anomaly Warning: Flags impending faults before alarms trip.",
        "Ridge Model Latency: Fast analytical inference under 50 milliseconds."
    ]
    for pt in pts2:
        p = tf2_p.add_paragraph() if tf2_p.paragraphs[0].text else tf2_p.paragraphs[0]
        p.text = "• " + pt
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_LIGHT
        p.font.name = "Segoe UI"
        p.space_before = Pt(3)


def build_slide_10(prs):
    """Slide 10: Module 3 - Interactive 3D Digital Twin"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Module 3: Interactive 3D Digital Twin & Spatial Diagnostics",
               subtitle="Three.js & WebGL Engine Visualization with 11 Functional Subassemblies")

    # Left: Large Screenshot Container
    left_w = Inches(6.8)
    left_h = Inches(5.1)
    card_y = Inches(1.85)

    add_card(slide, Inches(0.8), card_y, left_w, left_h, bg_color=CARD_BG, border_color=CARD_BORDER)

    # Screenshot 3
    if os.path.exists(IMG_MODULE_3):
        img_w = Inches(6.4)
        img_h = Inches(3.6)
        slide.shapes.add_picture(IMG_MODULE_3, Inches(1.0), card_y + Inches(0.25), width=img_w, height=img_h)

    # Caption below screenshot
    tb_c = slide.shapes.add_textbox(Inches(1.0), card_y + Inches(4.0), left_w - Inches(0.4), Inches(0.9))
    tf_c = tb_c.text_frame
    tf_c.word_wrap = True
    tf_c.margin_left = tf_c.margin_right = tf_c.margin_top = tf_c.margin_bottom = 0
    p_c1 = tf_c.paragraphs[0]
    p_c1.text = "Interactive WebGL Canvas: Full 360° Orbit, Zoom, Pan & Component Isolation"
    p_c1.font.size = Pt(11)
    p_c1.font.bold = True
    p_c1.font.color.rgb = CYAN
    p_c2 = tf_c.add_paragraph()
    p_c2.text = "Real-time rendering transforms complex sensor vectors into intuitive 3D spatial representations for field engineers."
    p_c2.font.size = Pt(10)
    p_c2.font.color.rgb = TEXT_MUTED
    p_c2.space_before = Pt(2)

    # Right: Subassemblies & Health States (2 Cards)
    right_x = Inches(7.8)
    right_w = Inches(4.733)

    # Card 1: 11 Subassemblies
    add_card(slide, right_x, card_y, right_w, Inches(3.1), bg_color=CARD_BG, border_color=CARD_BORDER)
    tb_sub = slide.shapes.add_textbox(right_x + Inches(0.2), card_y + Inches(0.18), right_w - Inches(0.4), Inches(2.7))
    tf_sub = tb_sub.text_frame
    tf_sub.word_wrap = True
    tf_sub.margin_left = tf_sub.margin_right = tf_sub.margin_top = tf_sub.margin_bottom = 0

    p_sh = tf_sub.paragraphs[0]
    p_sh.text = "11 FUNCTIONAL VISUAL SUBASSEMBLIES"
    p_sh.font.size = Pt(12)
    p_sh.font.bold = True
    p_sh.font.color.rgb = GREEN

    subassemblies = [
        "1. Engine Block & Crankcase",
        "2. Cylinder Head & Valve Train",
        "3. Turbocharger Unit (Compressor & Turbine)",
        "4. Intake Manifold & Air Plenum",
        "5. Exhaust Manifold & Downpipe",
        "6. Common Rail Fuel Delivery System",
        "7. Charge Air Intercooler Assembly",
        "8. Exhaust Gas Recirculation (EGR) Valve",
        "9. Air Intake Filter Housing",
        "10. Oil Sump & Lubrication Pan",
        "11. Flywheel & Crankshaft Output Hub"
    ]
    for sub in subassemblies:
        p = tf_sub.add_paragraph()
        p.text = "• " + sub
        p.font.size = Pt(9.5)
        p.font.color.rgb = TEXT_LIGHT
        p.space_before = Pt(1.5)

    # Card 2: Dynamic Health States
    add_card(slide, right_x, card_y + Inches(3.25), right_w, Inches(1.85), bg_color=CARD_BG, border_color=CARD_BORDER)
    tb_hs = slide.shapes.add_textbox(right_x + Inches(0.2), card_y + Inches(3.4), right_w - Inches(0.4), Inches(1.5))
    tf_hs = tb_hs.text_frame
    tf_hs.word_wrap = True
    tf_hs.margin_left = tf_hs.margin_right = tf_hs.margin_top = tf_hs.margin_bottom = 0

    p_hh = tf_hs.paragraphs[0]
    p_hh.text = "DYNAMIC COMPONENT HEALTH STATES"
    p_hh.font.size = Pt(12)
    p_hh.font.bold = True
    p_hh.font.color.rgb = AMBER

    states = [
        "Normal (Cyan / Emerald): Subsystem operating within nominal parameters.",
        "Warning (Amber): Mild degradation or projected threshold breach.",
        "Critical (Coral Red): Confirmed fault isolated directly to specific component."
    ]
    for st in states:
        p = tf_hs.add_paragraph()
        p.text = "• " + st
        p.font.size = Pt(9.5)
        p.font.color.rgb = TEXT_LIGHT
        p.space_before = Pt(3)


def build_slide_11(prs):
    """Slide 11: Modules 4 & 5 - Operations & Full Production Tech Stack"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Modules 4 & 5: Operations & Production Tech Stack",
               subtitle="Closed-Loop Maintenance Retesting, Fleet Auditing, and Full-Stack Implementation")

    # Top Half: 2 Columns for Module 4 and Module 5
    col_w = Inches(5.66)
    col_h = Inches(3.1)
    col_y = Inches(1.85)
    xs = [Inches(0.8), Inches(6.86)]

    # Module 4 Card
    add_card(slide, xs[0], col_y, col_w, col_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb4_h = slide.shapes.add_textbox(xs[0] + Inches(0.2), col_y + Inches(0.12), col_w - Inches(0.4), Inches(0.35))
    tf4_h = tb4_h.text_frame
    tf4_h.margin_left = tf4_h.margin_right = tf4_h.margin_top = tf4_h.margin_bottom = 0
    p4_h = tf4_h.paragraphs[0]
    p4_h.text = "MODULE 4: HISTORY & MAINTENANCE RETESTING"
    p4_h.font.size = Pt(12)
    p4_h.font.bold = True
    p4_h.font.color.rgb = AMBER

    if os.path.exists(IMG_MODULE_4):
        slide.shapes.add_picture(IMG_MODULE_4, xs[0] + Inches(0.2), col_y + Inches(0.48), width=Inches(3.0), height=Inches(1.5))

    tb4_p = slide.shapes.add_textbox(xs[0] + Inches(3.3), col_y + Inches(0.48), Inches(2.2), Inches(2.4))
    tf4_p = tb4_p.text_frame
    tf4_p.word_wrap = True
    tf4_p.margin_left = tf4_p.margin_right = tf4_p.margin_top = tf4_p.margin_bottom = 0
    m4_pts = [
        "Persistent audit logging of every diagnosis.",
        "Maintenance Retest: Re-evaluates post-repair telemetry in software.",
        "Validates fault clearing before vehicle sign-off."
    ]
    for pt in m4_pts:
        p = tf4_p.add_paragraph() if tf4_p.paragraphs[0].text else tf4_p.paragraphs[0]
        p.text = "• " + pt
        p.font.size = Pt(9.5)
        p.font.color.rgb = TEXT_LIGHT
        p.space_before = Pt(3)

    # Module 5 Card
    add_card(slide, xs[1], col_y, col_w, col_h, bg_color=CARD_BG, border_color=CARD_BORDER)
    tb5_h = slide.shapes.add_textbox(xs[1] + Inches(0.2), col_y + Inches(0.12), col_w - Inches(0.4), Inches(0.35))
    tf5_h = tb5_h.text_frame
    tf5_h.margin_left = tf5_h.margin_right = tf5_h.margin_top = tf5_h.margin_bottom = 0
    p5_h = tf5_h.paragraphs[0]
    p5_h.text = "MODULE 5: ANALYTICS & FLEET-WIDE AUDIT"
    p5_h.font.size = Pt(12)
    p5_h.font.bold = True
    p5_h.font.color.rgb = RED

    if os.path.exists(IMG_MODULE_5):
        slide.shapes.add_picture(IMG_MODULE_5, xs[1] + Inches(0.2), col_y + Inches(0.48), width=Inches(3.0), height=Inches(1.5))

    tb5_p = slide.shapes.add_textbox(xs[1] + Inches(3.3), col_y + Inches(0.48), Inches(2.2), Inches(2.4))
    tf5_p = tb5_p.text_frame
    tf5_p.word_wrap = True
    tf5_p.margin_left = tf5_p.margin_right = tf5_p.margin_top = tf5_p.margin_bottom = 0
    m5_pts = [
        "Fleet-level anomaly frequency charts.",
        "Sensor-to-sensor correlation matrices.",
        "Model confidence tracking across operating hours."
    ]
    for pt in m5_pts:
        p = tf5_p.add_paragraph() if tf5_p.paragraphs[0].text else tf5_p.paragraphs[0]
        p.text = "• " + pt
        p.font.size = Pt(9.5)
        p.font.color.rgb = TEXT_LIGHT
        p.space_before = Pt(3)

    # Bottom Half: Full-Stack Architecture (4 Tech Cards)
    stack_y = Inches(5.1)
    stack_h = Inches(1.85)
    stack_w = Inches(2.72)
    xs_st = [Inches(0.8), Inches(3.8), Inches(6.8), Inches(9.8)]

    techs = [
        ("Frontend Application", "React 19.1.0", "Vite, TailwindCSS, Lucide Icons, responsive dashboard components.", CYAN),
        ("3D Digital Twin", "Three.js 0.187.0", "WebGL canvas, OrbitControls, dynamic component material shaders.", GREEN),
        ("Backend & ML API", "FastAPI 0.116.1", "Uvicorn, Pydantic, scikit-learn 1.7.2, NumPy, sub-100ms inference.", BLUE),
        ("Database & Cloud", "Neon PostgreSQL", "Serverless PostgreSQL, SQLAlchemy, Render cloud hosting.", AMBER)
    ]

    for i, (layer, tech, desc, acc) in enumerate(techs):
        add_card(slide, xs_st[i], stack_y, stack_w, stack_h, bg_color=CARD_BG, border_color=CARD_BORDER)
        tb_t = slide.shapes.add_textbox(xs_st[i] + Inches(0.15), stack_y + Inches(0.12), stack_w - Inches(0.3), stack_h - Inches(0.24))
        tf_t = tb_t.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = tf_t.margin_right = tf_t.margin_top = tf_t.margin_bottom = 0

        p_l = tf_t.paragraphs[0]
        p_l.text = layer.upper()
        p_l.font.size = Pt(9.5)
        p_l.font.bold = True
        p_l.font.color.rgb = acc

        p_tc = tf_t.add_paragraph()
        p_tc.text = tech
        p_tc.font.size = Pt(13)
        p_tc.font.bold = True
        p_tc.font.color.rgb = WHITE
        p_tc.space_before = Pt(2)

        p_d = tf_t.add_paragraph()
        p_d.text = desc
        p_d.font.size = Pt(9.5)
        p_d.font.color.rgb = TEXT_MUTED
        p_d.space_before = Pt(3)


def build_slide_12(prs):
    """Slide 12: Conclusion, Summary & Thank You Slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Conclusion, Key Achievements & Thank You",
               subtitle="AutoGuard AI — Setting a New Benchmark in Intelligent Powertrain Diagnostics")

    # 3 Summary Contribution Cards
    card_w = Inches(3.64)
    card_h = Inches(2.4)
    card_y = Inches(1.85)
    xs = [Inches(0.8), Inches(4.84), Inches(8.88)]

    contributions = [
        {
            "tag": "RIGOROUS ML FOUNDATION",
            "title": "Dual-Stage Classification",
            "accent": CYAN,
            "points": [
                "89.24% binary accuracy with 99.56% fault precision.",
                "Near-zero false alarms (0.44%) builds technician trust.",
                "77.60% multiclass root cause identification across 10 engine conditions."
            ]
        },
        {
            "tag": "PREDICTIVE FORESIGHT",
            "title": "Multi-Horizon Forecasting",
            "accent": GREEN,
            "points": [
                "Multi-output Ridge regression projects +1, +3, +5, and +10 steps.",
                "R² of 0.9808 at +1 step and 0.7935 at +10 steps.",
                "Enables proactive condition-based maintenance scheduling."
            ]
        },
        {
            "tag": "FULL-STACK INNOVATION",
            "title": "3D Twin & Maintenance Retesting",
            "accent": BLUE,
            "points": [
                "Interactive WebGL Three.js twin with 11 subassemblies.",
                "Closed-loop software retesting verifies physical repairs.",
                "Production-deployed on Render with Neon PostgreSQL."
            ]
        }
    ]

    for i, c in enumerate(contributions):
        add_card(slide, xs[i], card_y, card_w, card_h, bg_color=CARD_BG, border_color=CARD_BORDER)
        tb = slide.shapes.add_textbox(xs[i] + Inches(0.2), card_y + Inches(0.18), card_w - Inches(0.4), card_h - Inches(0.36))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

        p_tag = tf.paragraphs[0]
        p_tag.text = c["tag"]
        p_tag.font.size = Pt(10)
        p_tag.font.bold = True
        p_tag.font.color.rgb = c["accent"]

        p_t = tf.add_paragraph()
        p_t.text = c["title"]
        p_t.font.size = Pt(14)
        p_t.font.bold = True
        p_t.font.color.rgb = WHITE
        p_t.space_before = Pt(2)

        for pt in c["points"]:
            p = tf.add_paragraph()
            p.text = "• " + pt
            p.font.size = Pt(10)
            p.font.color.rgb = TEXT_LIGHT
            p.space_before = Pt(3)

    # Bottom Large Thank You & Contact Banner
    bot_y = Inches(4.55)
    bot_h = Inches(2.35)
    bot_w = Inches(11.733)

    add_card(slide, Inches(0.8), bot_y, bot_w, bot_h, bg_color=CARD_BG_ALT, border_color=CYAN)
    
    # Left side of banner: Thank You & Live Link
    tb_b_l = slide.shapes.add_textbox(Inches(1.2), bot_y + Inches(0.3), Inches(6.0), bot_h - Inches(0.6))
    tf_b_l = tb_b_l.text_frame
    tf_b_l.word_wrap = True
    tf_b_l.margin_left = tf_b_l.margin_right = tf_b_l.margin_top = tf_b_l.margin_bottom = 0

    p_ty = tf_b_l.paragraphs[0]
    p_ty.text = "Thank You! Questions & Discussion"
    p_ty.font.size = Pt(24)
    p_ty.font.bold = True
    p_ty.font.color.rgb = WHITE

    p_web = tf_b_l.add_paragraph()
    p_web.text = "Live Web Application:"
    p_web.font.size = Pt(11)
    p_web.font.color.rgb = TEXT_MUTED
    p_web.space_before = Pt(8)

    p_url = tf_b_l.add_paragraph()
    p_url.text = "https://autoguard-ai-frontend-h74s.onrender.com/"
    p_url.font.size = Pt(12)
    p_url.font.bold = True
    p_url.font.color.rgb = CYAN
    p_url.space_before = Pt(2)

    # Right side of banner: Presenter & Guide Info
    tb_b_r = slide.shapes.add_textbox(Inches(7.5), bot_y + Inches(0.3), Inches(4.8), bot_h - Inches(0.6))
    tf_b_r = tb_b_r.text_frame
    tf_b_r.word_wrap = True
    tf_b_r.margin_left = tf_b_r.margin_right = tf_b_r.margin_top = tf_b_r.margin_bottom = 0

    p_r1 = tf_b_r.paragraphs[0]
    p_r1.text = "PROJECT DETAILS & SUPERVISION"
    p_r1.font.size = Pt(10)
    p_r1.font.bold = True
    p_r1.font.color.rgb = GREEN

    p_r2 = tf_b_r.add_paragraph()
    p_r2.text = "Presented By: Palakpreet Kaur (Section: K3P24MK)"
    p_r2.font.size = Pt(12)
    p_r2.font.bold = True
    p_r2.font.color.rgb = WHITE
    p_r2.space_before = Pt(4)

    p_r3 = tf_b_r.add_paragraph()
    p_r3.text = "Submitted To: Dr. Vidhi Sood"
    p_r3.font.size = Pt(12)
    p_r3.font.bold = True
    p_r3.font.color.rgb = WHITE
    p_r3.space_before = Pt(4)

    p_r4 = tf_b_r.add_paragraph()
    p_r4.text = "Research: Machine Learning-Based Diesel Engine Fault Prediction"
    p_r4.font.size = Pt(10.5)
    p_r4.font.color.rgb = TEXT_LIGHT
    p_r4.space_before = Pt(4)


# ---------------------------------------------------------
# MAIN EXECUTION
# ---------------------------------------------------------
def main():
    prs = create_deck()
    print("Building 12 presentation slides...")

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

    output_pptx = r"c:\Users\PALAK\Desktop\AutoGuard_AI\AutoGuard_AI_Project_Presentation.pptx"
    prs.save(output_pptx)
    print(f"Presentation saved successfully to: {output_pptx}")
    print(f"Total slides: {len(prs.slides)}")

if __name__ == "__main__":
    main()
