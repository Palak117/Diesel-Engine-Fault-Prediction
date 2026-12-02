import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

PDF_FILENAME = "AutoGuard_AI_Complete_Viva_Preparation.pdf"

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, total_pages):
        if self._pageNumber == 1:
            return  # Suppress on cover

        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#64748b"))

        # Running Header
        self.drawString(54, 750, "AutoGuard AI — Master Technical Viva Preparation Guide")
        self.setFont("Helvetica", 8)
        self.drawRightString(558, 750, "B.Tech AI/ML Project Defense (Palakpreet Kaur)")
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.6)
        self.line(54, 744, 558, 744)

        # Running Footer
        self.line(54, 46, 558, 46)
        self.setFont("Helvetica", 8)
        self.drawString(54, 34, "School of Computer Science & Engineering · Lovely Professional University")
        page_str = f"Page {self._pageNumber} of {total_pages}"
        self.drawRightString(558, 34, page_str)
        self.restoreState()

def create_viva_pdf():
    doc = SimpleDocTemplate(
        PDF_FILENAME,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom styles
    primary = "#0f172a"    # Deep Navy
    secondary = "#0284c7"  # Deep Sky Blue
    accent = "#059669"     # Emerald Green
    dark_text = "#1e293b"  # Slate 800
    sub_text = "#475569"   # Slate 600

    title_style = ParagraphStyle(
        'CoverTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=30,
        textColor=colors.HexColor(primary),
        alignment=1, # Center
        spaceAfter=10
    )

    subtitle_style = ParagraphStyle(
        'CoverSub',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=18,
        textColor=colors.HexColor(secondary),
        alignment=1,
        spaceAfter=25
    )

    h1_style = ParagraphStyle(
        'Heading1_Custom',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=19,
        textColor=colors.HexColor(primary),
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'Heading2_Custom',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11.5,
        leading=15,
        textColor=colors.HexColor(secondary),
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )

    h3_style = ParagraphStyle(
        'Heading3_Custom',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#334155"),
        spaceBefore=6,
        spaceAfter=2,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'Body_Custom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor(dark_text),
        spaceAfter=5
    )

    bullet_style = ParagraphStyle(
        'Bullet_Custom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor(dark_text),
        leftIndent=15,
        spaceAfter=3
    )

    code_style = ParagraphStyle(
        'Code_Custom',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=7.5,
        leading=10.5,
        textColor=colors.HexColor("#0f172a")
    )

    callout_style = ParagraphStyle(
        'Callout_Custom',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#0369a1")
    )

    tbl_hdr = ParagraphStyle(
        'TblHdr',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        textColor=colors.white,
        alignment=0
    )

    tbl_cell = ParagraphStyle(
        'TblCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor(dark_text)
    )

    tbl_cell_bold = ParagraphStyle(
        'TblCellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor(primary)
    )

    q_style = ParagraphStyle(
        'QStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=8,
        spaceAfter=2,
        keepWithNext=True
    )

    ans_short = ParagraphStyle(
        'AnsShort',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#047857"),
        leftIndent=10,
        spaceAfter=2
    )

    ans_detail = ParagraphStyle(
        'AnsDetail',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor(dark_text),
        leftIndent=10,
        spaceAfter=2
    )

    ans_conn = ParagraphStyle(
        'AnsConn',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#0369a1"),
        leftIndent=10,
        spaceAfter=2
    )

    ans_follow = ParagraphStyle(
        'AnsFollow',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=7.5,
        leading=10.5,
        textColor=colors.HexColor("#64748b"),
        leftIndent=10,
        spaceAfter=6
    )

    story = []

    # =========================================================================
    # COVER PAGE
    # =========================================================================
    story.append(Spacer(1, 40))
    story.append(Paragraph("AUTOGUARD AI", title_style))
    story.append(Paragraph("MACHINE LEARNING-BASED DIESEL ENGINE FAULT PREDICTION<br/>AND MULTI-HORIZON SENSOR FORECASTING", subtitle_style))
    story.append(HRFlowable(width="80%", thickness=2.5, color=colors.HexColor(secondary), spaceBefore=5, spaceAfter=25))

    meta_text = """
    <b>COMPREHENSIVE TECHNICAL VIVA DEFENSE GUIDE &amp; EXAMINER REFERENCE BOOK</b><br/><br/>
    <b>Author / Candidate:</b> Palakpreet Kaur<br/>
    <b>Program:</b> Bachelor of Technology in Computer Science and Engineering (AI/ML)<br/>
    <b>Department:</b> School of Computer Science and Engineering<br/>
    <b>Institution:</b> Lovely Professional University, Phagwara, Punjab, India<br/>
    <b>Contact:</b> palak06kaur@gmail.com<br/>
    <b>Primary Reference:</b> Research Paper (INT395) &amp; Live Deployed Production Architecture<br/>
    <b>Live Application URL:</b> https://autoguard-ai-frontend-h74t.onrender.com/<br/>
    <b>Production Backend API:</b> https://autoguard-ai-backend-h74t.onrender.com/<br/>
    <b>Academic Year:</b> 2026
    """
    story.append(Paragraph(meta_text, ParagraphStyle('CoverMeta', parent=styles['Normal'], fontName='Helvetica', fontSize=9.5, leading=15, alignment=1, textColor=colors.HexColor(dark_text))))
    story.append(Spacer(1, 40))

    banner_data = [
        [
            Paragraph("<b>SUPERVISED CLASSIFIERS</b><br/>Binary MLP (89.24% Acc / 99.56% Prec)<br/>10-Class Multiclass MLP (77.60% Acc)", tbl_cell),
            Paragraph("<b>MULTI-HORIZON FORECASTING</b><br/>Multi-Output Ridge Regression (α=10.0)<br/>Horizons: +1, +3, +5, +10 (R² up to 0.9808)", tbl_cell),
            Paragraph("<b>INTERACTIVE DIGITAL TWIN</b><br/>Three.js WebGL 3D Visualization<br/>11 Visual Subassemblies · 4 Subsystems", tbl_cell)
        ]
    ]
    t_banner = Table(banner_data, colWidths=[168, 168, 168])
    t_banner.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8fafc")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#cbd5e1")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_banner)
    story.append(PageBreak())

    # =========================================================================
    # TABLE OF CONTENTS
    # =========================================================================
    story.append(Paragraph("TABLE OF CONTENTS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=10))

    toc_items = [
        ("Chapter 1", "Executive Summary & Verbal Project Pitches (30s, 1m, 2m)"),
        ("Chapter 2", "Project Introduction, Problem Statement, Motivation & Research Scope"),
        ("Chapter 3", "Complete Dataset Architecture, Signals & Physical Sensor Catalog"),
        ("Chapter 4", "End-to-End Machine Learning Pipeline (14 Sequential Stages)"),
        ("Chapter 5", "Preprocessing, Normalization & Causal Feature Engineering (166 Features)"),
        ("Chapter 6", "Data Splitting, Chronological Validation & Cross-Validation Methodology"),
        ("Chapter 7", "Binary Classification: Supervised Fault Screening MLP"),
        ("Chapter 8", "Multiclass Classification: 10-Class Fault Isolation MLP"),
        ("Chapter 9", "Model Comparison & Algorithmic Selection Rationale"),
        ("Chapter 10", "Multi-Horizon Sensor Forecasting via Multi-Output Ridge Regression"),
        ("Chapter 11", "Evaluation Metrics, Confusion Matrices & Verified Experimental Results"),
        ("Chapter 12", "Full-Stack System Architecture, REST APIs & Live Deployment"),
        ("Chapter 13", "Software-Based 3D Digital Twin & Decoupled Physics Residuals"),
        ("Chapter 14", "Research Limitations, Scope Boundaries & Academic Integrity"),
        ("Chapter 15", "50 In-Depth Technical Viva Questions & Comprehensive Answers"),
        ("Chapter 16", "100 Rapid-Fire Viva Definitions & Instant Concept Explanations"),
        ("Chapter 17", "Live Demonstration Protocol, Step-by-Step Viva Presentation Script"),
        ("Chapter 18", "Viva Cheat Sheet, Essential Mathematical Formulas & Numerical Reference")
    ]

    toc_table_data = [[Paragraph(f"<b>{c}</b>", tbl_cell_bold), Paragraph(t, tbl_cell)] for c, t in toc_items]
    t_toc = Table(toc_table_data, colWidths=[80, 424])
    t_toc.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor("#f1f5f9")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_toc)
    story.append(PageBreak())

    # Helper function for adding structured questions
    def add_viva_q(q_num, q_text, ans_s, ans_d, ans_c, ans_f):
        story.append(Paragraph(f"<b>Q{q_num}: {q_text}</b>", q_style))
        story.append(Paragraph(f"<b>Direct Answer:</b> {ans_s}", ans_short))
        story.append(Paragraph(f"<b>Technical Explanation:</b> {ans_d}", ans_detail))
        story.append(Paragraph(f"<b>AutoGuard AI Project Connection:</b> {ans_c}", ans_conn))
        story.append(Paragraph(f"<b>Likely Examiner Follow-Up:</b> {ans_f}", ans_follow))

    def add_callout(text):
        t = Table([[Paragraph(f"<b>EXAMINER NOTE / KEY TAKEAWAY:</b><br/>{text}", callout_style)]], colWidths=[504])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f0f9ff")),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#0284c7")),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('LEFTPADDING', (0,0), (-1,-1), 10),
            ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ]))
        story.append(Spacer(1, 4))
        story.append(t)
        story.append(Spacer(1, 6))

    # =========================================================================
    # CHAPTER 1: EXECUTIVE SUMMARY & VERBAL PITCHES
    # =========================================================================
    story.append(Paragraph("CHAPTER 1: EXECUTIVE SUMMARY &amp; VERBAL PROJECT PITCHES", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("1.1 The 30-Second Elevator Pitch", h2_style))
    story.append(Paragraph(
        "<i>\"AutoGuard AI is an integrated machine learning framework for diesel engine predictive maintenance. "
        "It processes 17 continuous telemetry channels through dual physical and Z-score input modes. "
        "It combines a binary Multilayer Perceptron achieving 89.24% accuracy and 99.56% fault precision, "
        "a 10-class fault isolation MLP achieving 77.60% accuracy, a multi-output Ridge regression forecaster projecting "
        "17 sensor trajectories across 4 future horizons up to +10 steps with R² up to 0.9808, and an interactive Three.js 3D "
        "Digital Twin representing 11 engine subassemblies—all deployed on Render with FastAPI, React, and PostgreSQL.\"</i>",
        body_style
    ))

    story.append(Paragraph("1.2 The 1-Minute Comprehensive Pitch", h2_style))
    story.append(Paragraph(
        "<i>\"Good morning, examiners. Modern turbocharged diesel engines experience complex thermodynamic interactions across intake, "
        "boost, exhaust, and EGR loops, making isolated sensor thresholds inadequate for early fault detection. "
        "My project, AutoGuard AI, addresses this research gap by developing a multi-tiered predictive maintenance system evaluated on "
        "1.57 million samples across 15 driving cycles from a verified diesel engine benchmark.<br/>"
        "We engineered 166 features combining 102 causal temporal metrics with 64 learned physics-informed residuals. "
        "For diagnosis, we implemented two MLPs: a binary screening classifier with 89.24% accuracy and an operational threshold of 0.45 "
        "yielding 99.56% precision, and a ten-class classifier identifying EGR clogging, MAF low-drift, and MAP low-drift across three severity tiers. "
        "For prognosis, a multi-output Ridge forecaster predicts 68 future values across +1, +3, +5, and +10 steps using a strict five-reading window. "
        "Finally, we integrated a software-based Three.js 3D Digital Twin that calculates subsystem health scores and reconciles classifier "
        "predictions with physical gas laws, flagging conflicting evidence to prevent false maintenance actions.\"</i>",
        body_style
    ))

    story.append(Paragraph("1.3 The 2-Minute Defense Opening Statement", h2_style))
    story.append(Paragraph(
        "<i>\"Respected members of the committee, internal combustion diesel engines power global freight and industrial infrastructure, "
        "where unexpected downtime carries severe economic and environmental penalties. Traditional onboard diagnostics (OBD-II) "
        "suffer from a lack of lead time: they flag diagnostic trouble codes only after catastrophic thresholds are crossed.<br/>"
        "AutoGuard AI transitions diesel maintenance from reactive alarms to proactive prognosis. Our technical contributions are fourfold:<br/>"
        "First, we established rigorous chronological data partitioning across 33 recording segments, eliminating temporal data leakage by reserving "
        "an untouched 20% test partition of 314,475 samples for final evaluation.<br/>"
        "Second, we built a 166-dimensional feature pipeline integrating 102 causal temporal features—such as backward differences and rolling moments—with "
        "64 physics residuals derived from frozen healthy baseline Ridge models. This decoupling isolates primary sensor faults without cross-sensor error corruption.<br/>"
        "Third, we deployed dual MLP architectures trained with Adam and L2 regularization. The binary model achieved an F1-score of 92.47% and ROC-AUC of 0.9426, "
        "while the multiclass model maps fault signatures with 86.39% macro precision.<br/>"
        "Fourth, we introduced multi-horizon sensor forecasting using multi-output Ridge regression (alpha=10.0), delivering point predictions for all 17 channels "
        "at +1 step with an R² of 0.9808, and at +10 steps with an R² of 0.7935, capturing thermodynamic inertia.<br/>"
        "The system is fully deployed with a React frontend, FastAPI backend, Neon PostgreSQL, and an interactive 3D WebGL Digital Twin supporting dual physical "
        "and standardized Z-score input modes. Today, I look forward to demonstrating both the theoretical depth and practical engineering of AutoGuard AI.\"</i>",
        body_style
    ))

    add_callout("During the viva opening, speak clearly and maintain good posture. The 1-minute pitch is ideal when the examiner asks: 'Tell me briefly about your project.'")
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 2: PROJECT INTRODUCTION & FUNDAMENTALS
    # =========================================================================
    story.append(Paragraph("CHAPTER 2: PROJECT INTRODUCTION, PROBLEM STATEMENT &amp; FUNDAMENTALS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("2.1 Problem Statement &amp; Motivation", h2_style))
    story.append(Paragraph(
        "Diesel engines operating in commercial transportation, heavy machinery, and power generation are subject to extreme thermal, mechanical, and chemical stress. "
        "Subsystems such as the Exhaust Gas Recirculation (EGR) valve, Mass Air Flow (MAF) sensor, and Manifold Absolute Pressure (MAP) sensor frequently experience "
        "gradual physical degradation—including soot accumulation, carbon fouling, and electrical calibration drift.<br/>"
        "<b>Core Research Challenges:</b><br/>"
        "• <b>Interconnected Subsystem Dynamics:</b> In turbocharged engines, airflow, boost pressure, EGR flow, and exhaust temperature are tightly coupled through the gas laws (PV = nRT). A restriction in the EGR valve alters exhaust enthalpy, which shifts turbine speed, which in turn alters compressor boost (MAP) and mass airflow (MAF). Diagnosing the primary root cause from isolated sensor thresholds is mathematically ill-posed.<br/>"
        "• <b>Lack of Prognostic Horizon:</b> Classical OBD-II systems only trigger trouble codes (DTCs) after severe failure occurs. They cannot project sensor trends into the future.<br/>"
        "• <b>Data Leakage in Academic Literature:</b> Many published ML papers apply random train/test splits to time-series engine data, artificially inflating diagnostic accuracy by leaking temporal correlations between adjacent seconds.",
        body_style
    ))

    story.append(Paragraph("2.2 Research Objectives", h2_style))
    story.append(Paragraph(
        "1. Formulate a leak-free chronological partitioning strategy across continuous engine drive cycles.<br/>"
        "2. Engineer causal temporal features and physics-informed residual baselines to capture cross-sensor thermodynamic deviations.<br/>"
        "3. Train and tune supervised neural network classifiers (MLP) for binary fault screening and 10-class severity identification.<br/>"
        "4. Develop a multi-output Ridge regression forecaster to project multi-step future sensor trajectories (+1, +3, +5, +10 steps).<br/>"
        "5. Deploy a full-stack interactive diagnostic application featuring a 3D WebGL Digital Twin and dual input-mode support (physical and Z-score).",
        body_style
    ))

    story.append(Paragraph("2.3 Maintenance Taxonomy: Detection vs Diagnosis vs Prognosis vs Predictive Maintenance", h2_style))
    tax_data = [
        [Paragraph("Term", tbl_hdr), Paragraph("Core Question Answered", tbl_hdr), Paragraph("Mathematical Nature", tbl_hdr), Paragraph("Implementation in AutoGuard AI", tbl_hdr)],
        [Paragraph("<b>Fault Detection</b>", tbl_cell_bold), Paragraph("Is the engine operating abnormally right now?", tbl_cell), Paragraph("Binary Classification", tbl_cell), Paragraph("Binary MLP Screening (Threshold = 0.45)", tbl_cell)],
        [Paragraph("<b>Fault Diagnosis</b>", tbl_cell_bold), Paragraph("What specific component is degraded and at what severity?", tbl_cell), Paragraph("Multiclass Classification", tbl_cell), Paragraph("10-Class Multiclass MLP (Softmax)", tbl_cell)],
        [Paragraph("<b>Sensor Forecasting</b>", tbl_cell_bold), Paragraph("What will telemetry readings be over future steps?", tbl_cell), Paragraph("Multi-Output Regression", tbl_cell), Paragraph("Multi-Output Ridge (Horizons +1, +3, +5, +10)", tbl_cell)],
        [Paragraph("<b>Predictive Maintenance</b>", tbl_cell_bold), Paragraph("When should servicing occur and what work order is needed?", tbl_cell), Paragraph("Decision Optimization", tbl_cell), Paragraph("Maintenance Engine Work Orders (Priority Low to Urgent)", tbl_cell)]
    ]
    t_tax = Table(tax_data, colWidths=[90, 134, 110, 170])
    t_tax.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor(primary)),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_tax)
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 3: BENCHMARK DATASET & SENSORS
    # =========================================================================
    story.append(Paragraph("CHAPTER 3: THE BENCHMARK DATASET &amp; SENSOR INVENTORY", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("3.1 Dataset Provenance &amp; Simulation Engine", h2_style))
    story.append(Paragraph(
        "AutoGuard AI utilizes the <b>Automotive Diesel Engine Dataset Including Faults</b> published by <b>T. Brinkmann, D. Yildirim, C. Quérel, J. Schaub, and J. Andert</b> (Zenodo, Feb. 2026, DOI: 10.5281/zenodo.18467559).<br/>"
        "The telemetry was synthesized using a validated physics-based <b>Mean-Value Engine Model (MVEM)</b> representing a state-of-the-art two-stage turbocharged, intercooled commercial diesel engine. "
        "The full dataset contains <b>1,572,243 continuous temporal samples</b> recorded across <b>15 standardized driving cycles</b> divided into <b>33 recording segments</b>.",
        body_style
    ))

    story.append(Paragraph("3.2 Raw Data Cleanup: Duplicate Feature Removal", h2_style))
    story.append(Paragraph(
        "The raw dataset contained 21 columns (18 sensor signals and 3 metadata flags: <code>flag</code>, <code>drive_cycle</code>, <code>fault_type</code>).<br/>"
        "During exploratory data audit, an exact numerical colinearity was identified between <code>ExPrs</code> (exhaust pressure) and <code>PrsEGR</code> (EGR pressure):<br/>"
        "$$\\text{ExPrs}(t) \\equiv \\text{PrsEGR}(t) \\quad \\forall t \\in [1, 1572243]$$<br/>"
        "Because <code>ExPrs</code> was an exact duplicate measuring the exhaust manifold pressure tapping, retaining both would cause perfect multi-collinearity, destabilizing linear matrix inversion. "
        "<code>ExPrs</code> was permanently dropped, yielding exactly <b>17 continuous engine telemetry channels</b>.",
        body_style
    ))

    story.append(Paragraph("3.3 The 17 Selected Telemetry Channels (Table I of Paper)", h2_style))
    sensor_rows = [
        [Paragraph("No.", tbl_hdr), Paragraph("Channel", tbl_hdr), Paragraph("Physical Quantity Measured", tbl_hdr), Paragraph("Unit", tbl_hdr), Paragraph("Configured Range", tbl_hdr), Paragraph("Subsystem", tbl_hdr)],
        [Paragraph("1", tbl_cell), Paragraph("TempEGR", tbl_cell_bold), Paragraph("EGR Gas Temperature (Pre-Cooler)", tbl_cell), Paragraph("°C", tbl_cell), Paragraph("40 – 550", tbl_cell), Paragraph("EGR Loop", tbl_cell)],
        [Paragraph("2", tbl_cell), Paragraph("HPCInPrs", tbl_cell_bold), Paragraph("Compressor Inlet Pressure", tbl_cell), Paragraph("kPa", tbl_cell), Paragraph("80 – 105", tbl_cell), Paragraph("Turbo/Boost", tbl_cell)],
        [Paragraph("3", tbl_cell), Paragraph("EngRPM", tbl_cell_bold), Paragraph("Engine Rotational Speed", tbl_cell), Paragraph("RPM", tbl_cell), Paragraph("600 – 4800", tbl_cell), Paragraph("Operating Point", tbl_cell)],
        [Paragraph("4", tbl_cell), Paragraph("CACOutTemp", tbl_cell_bold), Paragraph("Charge Air Cooler (CAC) Outlet Temp", tbl_cell), Paragraph("°C", tbl_cell), Paragraph("15 – 90", tbl_cell), Paragraph("Turbo/Boost", tbl_cell)],
        [Paragraph("5", tbl_cell), Paragraph("MAF", tbl_cell_bold), Paragraph("Mass Air Flow Rate", tbl_cell), Paragraph("g/s", tbl_cell), Paragraph("2 – 220", tbl_cell), Paragraph("Air Intake", tbl_cell)],
        [Paragraph("6", tbl_cell), Paragraph("EngTq", tbl_cell_bold), Paragraph("Indicated Engine Brake Torque", tbl_cell), Paragraph("Nm", tbl_cell), Paragraph("0 – 650", tbl_cell), Paragraph("Operating Point", tbl_cell)],
        [Paragraph("7", tbl_cell), Paragraph("O2concEx", tbl_cell_bold), Paragraph("Exhaust Oxygen Concentration", tbl_cell), Paragraph("%", tbl_cell), Paragraph("0.5 – 20.9", tbl_cell), Paragraph("Combustion/Exhaust", tbl_cell)],
        [Paragraph("8", tbl_cell), Paragraph("TempCoEGR", tbl_cell_bold), Paragraph("Cooled EGR Gas Temperature", tbl_cell), Paragraph("°C", tbl_cell), Paragraph("20 – 220", tbl_cell), Paragraph("EGR Loop", tbl_cell)],
        [Paragraph("9", tbl_cell), Paragraph("ExTemp", tbl_cell_bold), Paragraph("Exhaust Manifold Gas Temperature", tbl_cell), Paragraph("°C", tbl_cell), Paragraph("120 – 880", tbl_cell), Paragraph("Combustion/Exhaust", tbl_cell)],
        [Paragraph("10", tbl_cell), Paragraph("InThrPos", tbl_cell_bold), Paragraph("Intake Throttle Valve Position", tbl_cell), Paragraph("%", tbl_cell), Paragraph("0 – 100", tbl_cell), Paragraph("Air Intake", tbl_cell)],
        [Paragraph("11", tbl_cell), Paragraph("NOxconcEx", tbl_cell_bold), Paragraph("Exhaust Nitrogen Oxide Concentration", tbl_cell), Paragraph("ppm", tbl_cell), Paragraph("5 – 1600", tbl_cell), Paragraph("Combustion/Exhaust", tbl_cell)],
        [Paragraph("12", tbl_cell), Paragraph("PrsEGR", tbl_cell_bold), Paragraph("EGR / Exhaust Manifold Pressure", tbl_cell), Paragraph("kPa", tbl_cell), Paragraph("90 – 380", tbl_cell), Paragraph("EGR Loop", tbl_cell)],
        [Paragraph("13", tbl_cell), Paragraph("HPCOutTemp", tbl_cell_bold), Paragraph("Compressor Discharge Air Temp", tbl_cell), Paragraph("°C", tbl_cell), Paragraph("25 – 240", tbl_cell), Paragraph("Turbo/Boost", tbl_cell)],
        [Paragraph("14", tbl_cell), Paragraph("InTemp", tbl_cell_bold), Paragraph("Intake Manifold Air Temperature", tbl_cell), Paragraph("°C", tbl_cell), Paragraph("15 – 85", tbl_cell), Paragraph("Air Intake", tbl_cell)],
        [Paragraph("15", tbl_cell), Paragraph("LPTOutTemp", tbl_cell_bold), Paragraph("Low-Pressure Turbine Discharge Temp", tbl_cell), Paragraph("°C", tbl_cell), Paragraph("100 – 680", tbl_cell), Paragraph("Turbo/Boost", tbl_cell)],
        [Paragraph("16", tbl_cell), Paragraph("MAP", tbl_cell_bold), Paragraph("Manifold Absolute Pressure (Boost)", tbl_cell), Paragraph("kPa", tbl_cell), Paragraph("85 – 350", tbl_cell), Paragraph("Turbo/Boost", tbl_cell)],
        [Paragraph("17", tbl_cell), Paragraph("EGR_pos_des", tbl_cell_bold), Paragraph("Commanded EGR Valve Position", tbl_cell), Paragraph("%", tbl_cell), Paragraph("0 – 75", tbl_cell), Paragraph("EGR Loop", tbl_cell)]
    ]
    t_sensors = Table(sensor_rows, colWidths=[24, 68, 172, 34, 76, 130])
    t_sensors.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor(primary)),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
    ]))
    story.append(t_sensors)
    story.append(Spacer(1, 6))

    story.append(Paragraph("3.4 Operating Condition Classes &amp; Fault Families", h2_style))
    story.append(Paragraph(
        "The dataset defines <b>10 mutually exclusive operating classes</b>: 1 Healthy class and 9 simulated fault classes covering three degradation modes across three severity tiers:<br/>"
        "1. <b>EGR Valve Clogging:</b> <code>EGVClog_10</code> (10% flow restriction), <code>EGVClog_20</code> (20%), <code>EGVClog_30</code> (30% severe soot clogging).<br/>"
        "2. <b>MAF Sensor Low Drift:</b> <code>MAFLowDrift_70</code> (-70 g/s bias), <code>MAFLowDrift_80</code> (-80 g/s), <code>MAFLowDrift_90</code> (-90 g/s drift).<br/>"
        "3. <b>MAP Sensor Low Drift:</b> <code>MAPLowDrift_70</code> (-70 kPa bias), <code>MAPLowDrift_80</code> (-80 kPa), <code>MAPLowDrift_90</code> (-90 kPa drift).<br/>"
        "<b>Drive Cycle Distribution:</b> Simulated fault injections were confined to two Real Driving Emissions (RDE) cycles: <code>Cycle_RDE_Eifel</code> and <code>Cycle_RDE_Eifel2</code>. "
        "The remaining 13 driving cycles represent healthy baseline operation across urban, rural, and motorway operating profiles.",
        body_style
    ))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 4: COMPLETE MACHINE LEARNING PIPELINE
    # =========================================================================
    story.append(Paragraph("CHAPTER 4: END-TO-END MACHINE LEARNING PIPELINE", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph(
        "AutoGuard AI executes a rigorous 14-stage data science and software engineering pipeline. Every stage is designed to ensure mathematical validity, prevent future data leakage, and deliver real-time sub-10ms inference.",
        body_style
    ))

    pipeline_stages = [
        ("Stage 1: Ingestion", "Raw Telemetry Ingestion", "Receive 17 continuous sensor channels via REST API or CSV/JSON batch.", "Validates incoming JSON payload schema against strict Pydantic models.", "Pydantic validator", "Raw dict / JSON", "Validated 17-float vector", "System crashes on corrupted types or missing keys."),
        ("Stage 2: Validation", "Range & Plausibility Validation", "Verify physical telemetry is within thermodynamically possible bounds.", "Catches sensor failure, wire disconnects, or incorrect physical unit scaling.", "Range gating (Table I)", "17 raw values", "Plausibility status + warnings", "Wild out-of-bound inputs corrupt downstream rolling averages."),
        ("Stage 3: Normalization", "Dual-Mode Normalization", "Transform raw physical engineering units into dimensionless Z-scores (z = (x - μ)/σ).", "Neural networks require equal scale features to avoid gradient explosion on RPM.", "StandardScaler affine map", "Physical readings (RPM, °C)", "Standardized Z-scores (μ≈0, σ≈1)", "Features with large units (RPM) dominate loss function over small signals (O2)."),
        ("Stage 4: History Buffer", "Chronological Buffer Management", "Maintain a strict 5-reading historical sequence buffer (t-4 to t).", "Constructing backward lags and rolling moments requires ordered past history.", "FIFO deque / SQL slice", "Historical database records", "Chronological (5, 17) sequence", "Randomly sampled inputs destroy temporal causality and crash lag generator."),
        ("Stage 5: Causal Features", "Temporal Lag & Rolling Feature Extraction", "Calculate backward differences (x_t - x_t-1) and rolling mean/std over 5 and 10 steps.", "Static snapshots lack trajectory information; rate of change reveals degradation.", "Causal rolling kernels", "(5, 17) sensor sequence", "102 causal features", "Model cannot capture dynamic transients during engine acceleration."),
        ("Stage 6: Physics Residuals", "Physics-Informed Residual Baselines", "Evaluate frozen Ridge models trained on Healthy data to compute OP and XS residuals.", "Decouples primary root causes from downstream secondary thermal/pressure shifts.", "PhysicsResidualTransformer", "102 causal features", "64 learned residual features", "Peer sensor cross-talk causes false alarms across healthy subsystems."),
        ("Stage 7: Vector Fusion", "Feature Matrix Concatenation", "Fuse 102 causal features with 64 physics residuals into final 166-feature vector.", "Combines raw dynamic observations with physics-residual deviations.", "NumPy horizontal stack", "102 causal + 64 residuals", "166-dimensional feature vector", "Dimensionality mismatch throws runtime exception in classifier."),
        ("Stage 8: Binary Screening", "Supervised Binary Fault Screening", "Evaluate Binary MLP with 2 hidden layers (128, 64) to compute P(Fault).", "Provides fast, high-precision operational filtering (99.56% precision) to avoid false alarms.", "MLPClassifier + Sigmoid", "166-dim vector", "Fault Probability P(Fault) ∈ [0,1]", "Unscreened engines trigger unnecessary diagnostic teardown."),
        ("Stage 9: Threshold Gating", "Operational Decision Gating", "Apply operational threshold (τ = 0.45) rather than canonical 0.50.", "Maximizes fault recall and balanced accuracy on imbalanced validation set.", "Threshold comparison", "P(Fault) vs τ=0.45", "Condition: Healthy vs Faulty", "Default 0.50 threshold misses early-stage minor degradation (FN rate rises)."),
        ("Stage 10: Fault Isolation", "10-Class Multiclass MLP Identification", "Evaluate Multiclass MLP (192, 96) with Softmax output across 10 classes.", "Isolates exact faulty component (EGR, MAF, MAP) and degradation severity.", "MLPClassifier + Softmax", "166-dim vector", "10-class probability distribution", "Operator knows engine is faulty but has no idea what part to replace."),
        ("Stage 11: Multi-Horizon Forecasting", "Multi-Output Ridge Sensor Forecasting", "Predict all 17 sensors across +1, +3, +5, +10 horizons using 170 lag/rolling features.", "Provides forward-looking prognostic lead time before failure thresholds trip.", "Ridge Regression (α=10.0)", "170-dim feature matrix", "68 future scalar predictions", "Maintenance team has zero advance warning of impending thermal runaway."),
        ("Stage 12: Physical Inversion", "Forecast Physical Unit De-Standardization", "Invert standardized predictions back to engineering units via x = z·σ + μ.", "Mechanical technicians cannot interpret dimensionless standard deviations.", "Affine inversion + range audit", "Standardized forecasts", "Physical values (RPM, °C, kPa)", "Output cannot be read by field service technicians or compared to gauges."),
        ("Stage 13: Digital Twin Synthesis", "Subsystem Health & Digital Twin Synthesis", "Calculate subsystem RMS residuals, health index (0.4*min + 0.6*mean), and 3D colors.", "Transforms raw numbers into spatial visual diagnostics across 11 subassemblies.", "Weighted residual aggregator", "Residuals + ML outputs", "Health indices (0-100) + 3D colors", "Operators overwhelmed by 17 abstract graphs without spatial component context."),
        ("Stage 14: Audit Persistence", "Database Storage & Provenance Audit", "Persist telemetry, predictions, forecasts, and work orders in Neon PostgreSQL.", "Enables fleet-wide historical tracking, compliance auditing, and empirical verification.", "SQLAlchemy / Psycopg2", "Full diagnostic payload", "Permanent PostgreSQL record", "Loss of audit trail prevents warranty validation and empirical forecast verification.")
    ]

    for stage_id, name, what, why, algo, inp, outp, fail in pipeline_stages:
        story.append(Paragraph(f"<b>{stage_id}: {name}</b>", h3_style))
        p_text = f"• <b>What Happens:</b> {what}<br/>• <b>Why Required:</b> {why}<br/>• <b>Algorithm/Tool:</b> <code>{algo}</code><br/>• <b>Input:</b> {inp} ──► <b>Output:</b> {outp}<br/>• <b>Risk if Skipped:</b> <font color='#b91c1c'>{fail}</font>"
        story.append(Paragraph(p_text, body_style))
        story.append(Spacer(1, 2))

    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 5: PREPROCESSING & CAUSAL FEATURE ENGINEERING
    # =========================================================================
    story.append(Paragraph("CHAPTER 5: PREPROCESSING &amp; CAUSAL FEATURE ENGINEERING (166 FEATURES)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("5.1 Preprocessing vs. Feature Engineering", h2_style))
    story.append(Paragraph(
        "A critical viva question examiners ask is: <i>'What is the fundamental difference between data preprocessing and feature engineering?'</i><br/>"
        "• <b>Data Preprocessing:</b> Transformations that clean, scale, and format existing raw data into a mathematically compliant representation without creating new conceptual representations. Examples: dropping duplicate columns (<code>ExPrs</code>), handling missing values, clipping physical actuator ranges, and Z-score standardization (<code>StandardScaler</code>).<br/>"
        "• <b>Feature Engineering:</b> Creating <i>entirely new domain representations</i> by combining or transforming raw variables to expose underlying dynamic patterns to the machine learning algorithms. Examples: backward temporal differences, rolling window statistical moments, and physics-residual baseline models.",
        body_style
    ))

    story.append(Paragraph("5.2 Dual Input Modes &amp; Physical Calibration Parameters", h2_style))
    story.append(Paragraph(
        "AutoGuard AI supports two distinct input modes. When an operator enters real physical engineering measurements, they are normalized using calibrated automotive baseline parameters stored in <code>DIESEL_PHYSICAL_CALIBRATION</code>:<br/>"
        "$$z_i = \\frac{x_i - \\mu_{\\text{cal}, i}}{\\sigma_{\\text{cal}, i}}$$<br/>"
        "<i>(Exception: <code>EGR_position_desired</code> is verified 1:1 identity in [0.0, 75.0%]; it is not standardized in the upstream dataset).</i>",
        body_style
    ))

    calib_rows = [
        [Paragraph("Signal", tbl_hdr), Paragraph("Physical Unit", tbl_hdr), Paragraph("Mean (μ_cal)", tbl_hdr), Paragraph("Std Dev (σ_cal)", tbl_hdr), Paragraph("Direct Physical Example", tbl_hdr), Paragraph("Normalized Z-Score", tbl_hdr)],
        [Paragraph("EngRPM", tbl_cell_bold), Paragraph("RPM", tbl_cell), Paragraph("2000.0", tbl_cell), Paragraph("650.0", tbl_cell), Paragraph("3084.5 RPM", tbl_cell), Paragraph("+1.668 σ", tbl_cell)],
        [Paragraph("EngTq", tbl_cell_bold), Paragraph("Nm", tbl_cell), Paragraph("180.0", tbl_cell), Paragraph("95.0", tbl_cell), Paragraph("201.7 Nm", tbl_cell), Paragraph("+0.228 σ", tbl_cell)],
        [Paragraph("MAF", tbl_cell_bold), Paragraph("g/s", tbl_cell), Paragraph("48.0", tbl_cell), Paragraph("26.0", tbl_cell), Paragraph("91.5 g/s", tbl_cell), Paragraph("+1.673 σ", tbl_cell)],
        [Paragraph("MAP", tbl_cell_bold), Paragraph("kPa", tbl_cell), Paragraph("165.0", tbl_cell), Paragraph("42.0", tbl_cell), Paragraph("269.4 kPa", tbl_cell), Paragraph("+2.485 σ", tbl_cell)],
        [Paragraph("TempEGR", tbl_cell_bold), Paragraph("°C", tbl_cell), Paragraph("280.0", tbl_cell), Paragraph("85.0", tbl_cell), Paragraph("212.1 °C", tbl_cell), Paragraph("-0.799 σ", tbl_cell)],
        [Paragraph("ExTemp", tbl_cell_bold), Paragraph("°C", tbl_cell), Paragraph("420.0", tbl_cell), Paragraph("110.0", tbl_cell), Paragraph("450.8 °C", tbl_cell), Paragraph("+0.280 σ", tbl_cell)]
    ]
    t_calib = Table(calib_rows, colWidths=[70, 60, 70, 74, 110, 120])
    t_calib.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor(primary)),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_calib)
    story.append(Spacer(1, 6))

    story.append(Paragraph("5.3 Mathematical Construction of the 166 Classification Features", h2_style))
    story.append(Paragraph(
        "The classifier input vector comprises exactly <b>166 features</b> ($102\\text{ causal} + 64\\text{ learned physics residuals}$):<br/>"
        "1. <b>Base Instantaneous Telemetry ($t$):</b> 17 features.<br/>"
        "2. <b>Backward First-Order Differences:</b> $\\Delta x_i(t) = x_i(t) - x_i(t-1)$ (17 features).<br/>"
        "3. <b>Short Rolling Statistics (5-step window):</b> $\\mu_5(t) = \\frac{1}{5}\\sum_{k=0}^4 x(t-k)$ and $\\sigma_5(t) = \\sqrt{\\frac{1}{5}\\sum_{k=0}^4 (x(t-k) - \\mu_5)^2}$ (34 features).<br/>"
        "4. <b>Long Rolling Statistics (10-step window):</b> $\\mu_{10}(t)$ and $\\sigma_{10}(t)$ (34 features).<br/>"
        "$$\\text{Total Causal Temporal Features} = 17 + 17 + 34 + 34 = \\mathbf{102\\text{ features}}$$<br/>"
        "5. <b>Operating-Point Residuals (OP Res):</b> Fitted on Healthy training data using a quadratic polynomial on RPM and Torque: $x_i - \\hat{x}_{\\text{OP}, i}$ (15 target signals).<br/>"
        "6. <b>Cross-Sensor Residuals (XS Res):</b> Leave-one-out Ridge models predicting sensor $i$ from peer signals (15 target signals).<br/>"
        "7. <b>Rolling Residual Statistics:</b> Rolling mean and standard deviation of OP and XS residuals (34 features).<br/>"
        "$$\\text{Total Learned Physics Residual Features} = 15 + 15 + 34 = \\mathbf{64\\text{ features}}$$<br/>"
        "$$\\mathbf{\\text{Final Classifier Input Dimension}} = 102 + 64 = \\mathbf{166\\text{ features}}$$",
        body_style
    ))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 6: DATA SPLITTING & CROSS-VALIDATION
    # =========================================================================
    story.append(Paragraph("CHAPTER 6: DATA SPLITTING, VALIDATION &amp; CROSS-VALIDATION TRUTH", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("6.1 The Exact Splitting Methodology Used in the Paper", h2_style))
    story.append(Paragraph(
        "<b>CRITICAL VIVA FACT:</b> Many students mistakenly tell examiners: <i>'We performed 10-fold cross-validation.'</i> "
        "<b>In AutoGuard AI, standard K-fold cross-validation was NOT used.</b> If an examiner asks about cross-validation, explain the exact methodology from Section V-A and Table II of the research paper:<br/>"
        "• The dataset comprises <b>33 continuous recording segments</b>.<br/>"
        "• An <b>intra-recording chronological split</b> was enforced: the first <b>80% of each recording segment</b> was allocated to the development partition, while the remaining <b>20% was reserved as an untouched, independent test partition</b>.<br/>"
        "• The development partition was further divided chronologically into <b>60% inner training</b> and <b>20% inner validation</b>.<br/>"
        "• All feature transformers (<code>StandardScaler</code>, <code>PhysicsResidualTransformer</code>) were fitted <b>strictly on the inner training partition</b>. The test partition was transformed using the frozen training parameters.",
        body_style
    ))

    split_rows = [
        [Paragraph("Partition Name", tbl_hdr), Paragraph("Dataset Share", tbl_hdr), Paragraph("Exact Sample Count", tbl_hdr), Paragraph("Purpose &amp; Integrity Guarantee", tbl_hdr)],
        [Paragraph("<b>Inner Training</b>", tbl_cell_bold), Paragraph("60%", tbl_cell), Paragraph("943,326", tbl_cell), Paragraph("Model weight optimization, Adam backpropagation, feature scaler fitting.", tbl_cell)],
        [Paragraph("<b>Inner Validation</b>", tbl_cell_bold), Paragraph("20%", tbl_cell), Paragraph("314,442", tbl_cell), Paragraph("Hyperparameter tuning (alpha grid search), operational threshold selection (τ=0.45).", tbl_cell)],
        [Paragraph("<b>Independent Testing</b>", tbl_cell_bold), Paragraph("20%", tbl_cell), Paragraph("314,475", tbl_cell), Paragraph("Final untouched empirical evaluation. Never seen during training or tuning.", tbl_cell)],
        [Paragraph("<b>TOTAL</b>", tbl_cell_bold), Paragraph("<b>100%</b>", tbl_cell_bold), Paragraph("<b>1,572,243</b>", tbl_cell_bold), Paragraph("Chronologically partitioned across all 33 continuous recording segments.", tbl_cell)]
    ]
    t_split = Table(split_rows, colWidths=[100, 74, 95, 235])
    t_split.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor(primary)),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_split)
    story.append(Spacer(1, 6))

    story.append(Paragraph("6.2 Why Standard K-Fold Cross-Validation Was Not Used (The Data Leakage Hazard)", h2_style))
    story.append(Paragraph(
        "If an examiner asks: <i>'Why didn't you use standard 5-fold or 10-fold cross-validation?'</i>, answer:<br/>"
        "1. <b>Temporal Autocorrelation &amp; Future Data Leakage:</b> In engine telemetry, sensor readings are sampled at continuous high frequencies. Consecutive time steps $t$ and $t+1$ have near-identical thermal and pressure values. In standard K-fold cross-validation, samples are shuffled randomly across folds. This places reading $t$ in the training fold and reading $t+1$ in the test fold. The model essentially memorizes the adjacent second rather than learning generalizable fault dynamics, producing artificially inflated, unscientific test scores.<br/>"
        "2. <b>Computational Scale:</b> The dataset contains over 1.57 million rows with 166 engineered features. Running 10-fold cross-validation across deep neural networks would require retraining large models 10 times without adding methodological rigor over a clean 314,475-sample independent chronological test set.<br/>"
        "3. <b>Recording Segment Boundaries:</b> The 33 recordings represent continuous driving segments. Preserving continuous chronological blocks ensures that the test partition genuinely evaluates future unseen driving time.",
        body_style
    ))

    story.append(Paragraph("6.3 Cross-Driving-Cycle Robustness Experiment (Section VII-E of Paper)", h2_style))
    story.append(Paragraph(
        "To rigorously prove generalization across different operating conditions, an additional cross-driving-cycle experiment was performed between the two fault-containing RDE cycles:<br/>"
        "• <b>Direction 1 (Train on <code>Cycle_RDE_Eifel</code> ──► Test on <code>Cycle_RDE_Eifel2</code>):</b><br/>"
        "  - Binary MLP: <b>92.81% Accuracy</b>, <b>92.99% Balanced Accuracy</b>.<br/>"
        "  - Multiclass MLP: <b>91.57% Accuracy</b>, <b>92.19% Macro F1-Score</b>.<br/>"
        "• <b>Direction 2 (Train on <code>Cycle_RDE_Eifel2</code> ──► Test on <code>Cycle_RDE_Eifel</code>):</b><br/>"
        "  - Binary MLP: <b>92.59% Accuracy</b>, <b>92.94% Balanced Accuracy</b>.<br/>"
        "  - Multiclass MLP: <b>90.79% Accuracy</b>, <b>91.42% Macro F1-Score</b>.<br/>"
        "<b>Scientific Conclusion:</b> The models demonstrate genuine physical transferability across distinct driving cycles with different speed profiles, gradients, and throttle transients.",
        body_style
    ))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 7 & 8: BINARY & MULTICLASS MLP CLASSIFIERS
    # =========================================================================
    story.append(Paragraph("CHAPTER 7 &amp; 8: BINARY &amp; MULTICLASS MLP CLASSIFIERS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("7.1 Binary Screening Classifier Architecture (166 ──► 128 ──► 64 ──► 1)", h2_style))
    story.append(Paragraph(
        "The binary classifier functions as a high-precision frontline screening filter. It computes the posterior probability that the engine is experiencing an active fault condition:<br/>"
        "• <b>Input Layer:</b> 166 engineered features.<br/>"
        "• <b>Hidden Layer 1:</b> 128 neurons, Rectified Linear Unit (ReLU) activation: $f(z) = \\max(0, z)$.<br/>"
        "• <b>Hidden Layer 2:</b> 64 neurons, ReLU activation.<br/>"
        "• <b>Output Layer:</b> 1 neuron, Sigmoid activation: $\\sigma(z) = \\frac{1}{1 + e^{-z}} \\in [0, 1]$.<br/>"
        "• <b>Loss Function:</b> Binary Cross-Entropy: $\\mathcal{L} = -\\frac{1}{N}\\sum [y_i \\log \\hat{y}_i + (1 - y_i) \\log(1 - \\hat{y}_i)]$.<br/>"
        "• <b>Optimizer:</b> Adam (Initial learning rate = 0.001, $\\beta_1=0.9, \\beta_2=0.999$).<br/>"
        "• <b>Training Hyperparameters:</b> Batch size = 2048, L2 weight decay ($\\alpha = 0.001$), Random state = 42.<br/>"
        "• <b>Class Balancing:</b> Training set balanced by retaining all 294,840 healthy samples and stratified-sampling 294,840 faulty samples across the 9 fault classes ($589,680$ balanced training samples).<br/>"
        "• <b>Operational Decision Threshold:</b> Tuned on inner validation data to <b>$\\tau = 0.45$</b> (canonical benchmark = 0.50).",
        body_style
    ))

    story.append(Paragraph("7.2 Multiclass Fault Isolation Architecture (166 ──► 192 ──► 96 ──► 10)", h2_style))
    story.append(Paragraph(
        "Once an engine is flagged as faulty, the multiclass classifier isolates the specific failure mode among the 10 classes:<br/>"
        "• <b>Input Layer:</b> 166 engineered features.<br/>"
        "• <b>Hidden Layer 1:</b> 192 neurons, ReLU activation.<br/>"
        "• <b>Hidden Layer 2:</b> 96 neurons, ReLU activation.<br/>"
        "• <b>Output Layer:</b> 10 neurons, Softmax activation:<br/>"
        "$$P(Y = c \\mid X) = \\frac{e^{z_c}}{\\sum_{k=1}^{10} e^{z_k}}$$<br/>"
        "• <b>Decision Rule:</b> $\\hat{y} = \\arg\\max_{c \\in [1..10]} P(Y = c \\mid X)$.<br/>"
        "• <b>Training Distribution:</b> Trained on the natural class distribution to preserve empirical class priors.<br/>"
        "• <b>Why Multiclass Accuracy (77.60%) is Lower Than Binary (89.24%):</b> Binary classification only needs to detect whether a signal has departed from healthy bounds. Multiclass classification must solve the much harder task of <i>distinguishing between subtle degradation levels</i> (e.g. distinguishing <code>EGVClog_10</code> from <code>EGVClog_20</code>). During low-load engine idling, a 10% clogged valve and a 20% clogged valve produce nearly identical pressure drops.",
        body_style
    ))
    story.append(Spacer(1, 4))

    # Architecture comparison table
    mlp_comp = [
        [Paragraph("Architectural Dimension", tbl_hdr), Paragraph("Binary Screening Classifier", tbl_hdr), Paragraph("Multiclass Fault Isolation Classifier", tbl_hdr)],
        [Paragraph("Target Task", tbl_cell_bold), Paragraph("Healthy vs. Faulty screening", tbl_cell), Paragraph("10-class fault family & severity isolation", tbl_cell)],
        [Paragraph("Input Features", tbl_cell), Paragraph("166 (102 causal + 64 residual)", tbl_cell), Paragraph("166 (102 causal + 64 residual)", tbl_cell)],
        [Paragraph("Hidden Architecture", tbl_cell), Paragraph("2 layers: (128, 64) neurons", tbl_cell), Paragraph("2 layers: (192, 96) neurons", tbl_cell)],
        [Paragraph("Hidden Activation", tbl_cell), Paragraph("ReLU: max(0, z)", tbl_cell), Paragraph("ReLU: max(0, z)", tbl_cell)],
        [Paragraph("Output Activation", tbl_cell), Paragraph("Sigmoid: 1 neuron (P(Fault) ∈ [0,1])", tbl_cell), Paragraph("Softmax: 10 neurons (sum to 1.0)", tbl_cell)],
        [Paragraph("Loss Function", tbl_cell), Paragraph("Binary Cross-Entropy", tbl_cell), Paragraph("Categorical Cross-Entropy", tbl_cell)],
        [Paragraph("Decision Logic", tbl_cell), Paragraph("P(Fault) ≥ 0.45 ──► Faulty", tbl_cell), Paragraph("Argmax over 10 output class probabilities", tbl_cell)],
        [Paragraph("Test Accuracy", tbl_cell_bold), Paragraph("<b>89.24%</b> (Balanced: 92.54%)", tbl_cell_bold), Paragraph("<b>77.60%</b> (Balanced: 74.08%)", tbl_cell_bold)],
        [Paragraph("Key Metric", tbl_cell_bold), Paragraph("<b>99.56% Fault Precision</b> (F1: 92.47%)", tbl_cell_bold), Paragraph("<b>86.39% Macro Precision</b> (F1: 78.03%)", tbl_cell_bold)]
    ]
    t_mlp = Table(mlp_comp, colWidths=[114, 195, 195])
    t_mlp.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor(primary)),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_mlp)
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 9: MODEL COMPARISON & SELECTION
    # =========================================================================
    story.append(Paragraph("CHAPTER 9: MODEL COMPARISON &amp; ALGORITHMIC SELECTION RATIONALE", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph(
        "<b>ACADEMIC INTEGRITY NOTICE:</b> The research paper reports experiments conducted with Multilayer Perceptrons (MLP) for classification "
        "and Multi-Output Ridge Regression for forecasting. It does not claim formal benchmark training of Random Forests, SVMs, or XGBoost on the 1.57M dataset. "
        "The following analysis explains the theoretical computer science and engineering rationale for why MLP and Ridge Regression were selected as our primary models.",
        body_style
    ))

    model_comp_rows = [
        [Paragraph("Algorithm", tbl_hdr), Paragraph("Operating Mechanism", tbl_hdr), Paragraph("Key Advantages", tbl_hdr), Paragraph("Why MLP/Ridge Was Preferred for AutoGuard AI", tbl_hdr)],
        [Paragraph("<b>Multilayer Perceptron (MLP)</b><br/><i>(Selected for Classification)</i>", tbl_cell_bold),
         Paragraph("Feedforward neural network with nonlinear activations (ReLU), trained via Adam backpropagation.", tbl_cell),
         Paragraph("• Universal function approximator.<br/>• Compact serialized file size (~1.5 MB).<br/>• Sub-millisecond CPU inference (~2.8 ms).<br/>• Smooth decision boundaries.", tbl_cell),
         Paragraph("<b>ACTUALLY IMPLEMENTED:</b> Perfectly balances expressive nonlinear mapping with lightweight CPU inference on cloud servers without GPU overhead.", tbl_cell)],
        [Paragraph("<b>Logistic Regression</b><br/><i>(Theoretical Alternative)</i>", tbl_cell_bold),
         Paragraph("Linear hyperplane separator with Sigmoid link function.", tbl_cell),
         Paragraph("Extremely fast, highly interpretable weights.", tbl_cell),
         Paragraph("<b>REJECTED:</b> Incapable of learning complex nonlinear cross-sensor interactions (e.g. non-monotonic gas expansion laws).", tbl_cell)],
        [Paragraph("<b>Random Forest / ExtraTrees</b><br/><i>(Theoretical Alternative)</i>", tbl_cell_bold),
         Paragraph("Ensemble of de-correlated decision trees with bagging.", tbl_cell),
         Paragraph("Handles tabular data well, invariant to monotonic scaling.", tbl_cell),
         Paragraph("<b>REJECTED:</b> Massive memory footprint (>500 MB model files for 1.5M rows), slow multi-tree inference latency, and unable to extrapolate continuous regression gradients.", tbl_cell)],
        [Paragraph("<b>Support Vector Machine (SVM)</b><br/><i>(Theoretical Alternative)</i>", tbl_cell_bold),
         Paragraph("Max-margin hyperplane with RBF kernel.", tbl_cell),
         Paragraph("Robust in high-dimensional feature spaces.", tbl_cell),
         Paragraph("<b>REJECTED:</b> Training complexity scales quadratically/cubically with sample count (O(N²) to O(N³)); computationally intractable for 1.57 million samples.", tbl_cell)],
        [Paragraph("<b>XGBoost / LightGBM</b><br/><i>(Theoretical Alternative)</i>", tbl_cell_bold),
         Paragraph("Sequential gradient-boosted decision trees.", tbl_cell),
         Paragraph("High accuracy on tabular tabular competitions.", tbl_cell),
         Paragraph("Competitive alternative, but tree splits create step-function discontinuities that produce jagged physical trajectory inversions compared to smooth MLP activations.", tbl_cell)],
        [Paragraph("<b>Multi-Output Ridge Regression</b><br/><i>(Selected for Forecasting)</i>", tbl_cell_bold),
         Paragraph("L2-regularized linear least squares with analytical closed-form normal equation: W = (X^T X + αI)^(-1) X^T Y.", tbl_cell),
         Paragraph("• Trains in 8.4 seconds across 1.25M rows.<br/>• Guaranteed global minimum.<br/>• Immune to matrix singularity from collinear sensors.", tbl_cell),
         Paragraph("<b>ACTUALLY IMPLEMENTED:</b> Fast, robust multi-target regression achieving R²=0.9808 at +1 step without the overfitting instability of deep RNNs.", tbl_cell)],
        [Paragraph("<b>LSTM / GRU Neural Networks</b><br/><i>(Theoretical Alternative)</i>", tbl_cell_bold),
         Paragraph("Recurrent neural networks with gating memory cells.", tbl_cell),
         Paragraph("Captures long-term sequential dependencies.", tbl_cell),
         Paragraph("<b>REJECTED:</b> High training time, prone to exploding gradients over long sequences, and unnecessary when thermodynamic inertia is already captured by causal lags and Ridge regression.", tbl_cell)]
    ]
    t_models = Table(model_comp_rows, colWidths=[90, 110, 134, 170])
    t_models.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor(primary)),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_models)
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 10: SENSOR FORECASTING MODULE
    # =========================================================================
    story.append(Paragraph("CHAPTER 10: MULTI-HORIZON SENSOR FORECASTING (RIDGE REGRESSION)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("10.1 Forecasting Formulation &amp; Multi-Output Architecture", h2_style))
    story.append(Paragraph(
        "AutoGuard AI implements multi-horizon supervised time-series forecasting. Given a sequence of past engine observations up to time $t$, "
        "the model predicts the continuous values of all 17 telemetry channels at four discrete forward time horizons:<br/>"
        "$$\\mathcal{H} = \\{+1, +3, +5, +10\\}\\text{ time steps ahead}$$<br/>"
        "• <b>Multi-Output Target Dimension:</b> 4 models fitted separately for each horizon $h \\in \\mathcal{H}$. Each model outputs a 17-dimensional vector.<br/>"
        "$$\\text{Total Continuous Outputs Per Forecast Run} = 4 \\times 17 = \\mathbf{68\\text{ scalar predicted values}}$$<br/>"
        "• <b>Input Dimension:</b> 170 features ($17\\text{ signals} \\times 10\\text{ temporal features: current value } t, \\text{ lags } t-1, t-2, t-4, t-9, \\text{ diff, roll\\_mean\\_5, roll\\_std\\_5, roll\\_mean\\_10, roll\\_std\\_10}$).<br/>"
        "• <b>Strict 5-Reading Historical Window:</b> While offline training utilized lags up to $t-9$, the online serving pipeline enforces a strict 5-reading historical window ($t-4$ to $t$). When historical observations prior to $t-4$ are unavailable, boundary replication is applied.",
        body_style
    ))

    story.append(Paragraph("10.2 Ridge Regression Mathematics &amp; Regularization", h2_style))
    story.append(Paragraph(
        "Standard Ordinary Least Squares (OLS) minimizes the residual sum of squares: $\\min_W \\|Y - XW\\|_2^2$. "
        "However, because diesel airflow, boost pressure, and temperatures are multi-collinear, $(X^T X)$ becomes ill-conditioned, leading to wild coefficient oscillations.<br/>"
        "Ridge Regression solves this by adding an <b>L2 penalty on weight magnitudes</b>:<br/>"
        "$$\\mathcal{L}_{\\text{Ridge}}(W) = \\|Y - XW\\|_2^2 + \\alpha \\|W\\|_2^2 = \\sum_{i=1}^N \\|y_i - W^T x_i\\|^2 + \\alpha \\sum_{j=1}^D w_j^2$$<br/>"
        "The analytical closed-form solution is guaranteed to be non-singular and invertible:<br/>"
        "$$\\hat{W} = (X^T X + \\alpha I)^{-1} X^T Y$$<br/>"
        "Through grid search on inner validation data across $\\alpha \\in \\{10.0, 100.0, 500.0\\}$, <b>$\\alpha = 10.0$</b> was selected for all four horizons.",
        body_style
    ))

    story.append(Paragraph("10.3 Verified Multi-Horizon Performance (Table III &amp; Fig. 4 of Paper)", h2_style))
    fc_perf = [
        [Paragraph("Horizon Step", tbl_hdr), Paragraph("Mean Test R²", tbl_hdr), Paragraph("Min Sensor R²", tbl_hdr), Paragraph("Mean MAE (z)", tbl_hdr), Paragraph("Mean RMSE (z)", tbl_hdr), Paragraph("Evaluated Test Samples", tbl_hdr)],
        [Paragraph("+1 step", tbl_cell_bold), Paragraph("0.9808", tbl_cell_bold), Paragraph("0.9247 (HPCInPrs)", tbl_cell), Paragraph("0.1812", tbl_cell), Paragraph("0.3922", tbl_cell), Paragraph("314,145", tbl_cell)],
        [Paragraph("+3 steps", tbl_cell_bold), Paragraph("0.9486", tbl_cell_bold), Paragraph("0.8065 (O2concEx)", tbl_cell), Paragraph("0.4438", tbl_cell), Paragraph("0.6464", tbl_cell), Paragraph("314,079", tbl_cell)],
        [Paragraph("+5 steps", tbl_cell_bold), Paragraph("0.9042", tbl_cell_bold), Paragraph("0.5848 (O2concEx)", tbl_cell), Paragraph("0.6938", tbl_cell), Paragraph("0.9444", tbl_cell), Paragraph("314,013", tbl_cell)],
        [Paragraph("+10 steps", tbl_cell_bold), Paragraph("0.7935", tbl_cell_bold), Paragraph("0.1029 (O2concEx)", tbl_cell), Paragraph("1.0927", tbl_cell), Paragraph("1.4319", tbl_cell), Paragraph("313,848", tbl_cell)]
    ]
    t_fc = Table(fc_perf, colWidths=[70, 74, 100, 70, 74, 116])
    t_fc.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor(primary)),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_fc)
    story.append(Spacer(1, 4))

    story.append(Paragraph(
        "<b>Why R² Decreases from 0.9808 (+1) to 0.7935 (+10):</b><br/>"
        "• <b>Short-Horizon Thermodynamic Inertia:</b> Massive physical components (e.g. exhaust manifold, turbocharger housing) have large heat capacities. Temperatures and pressures cannot change instantaneously within 1 to 3 steps, yielding near-perfect short-horizon predictability.<br/>"
        "• <b>Exogenous Driver Demand at Longer Horizons:</b> At +10 steps, future engine states depend on driver throttle inputs, gear shifting, and road inclination. Because driver intent is external (exogenous) to historical engine telemetry, error naturally accumulates.",
        body_style
    ))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 11: EVALUATION METRICS & EXPERIMENTAL RESULTS
    # =========================================================================
    story.append(Paragraph("CHAPTER 11: EVALUATION METRICS &amp; VERIFIED EXPERIMENTAL RESULTS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("11.1 Mathematical Definitions of Evaluation Metrics", h2_style))
    story.append(Paragraph(
        "• <b>Accuracy:</b> $\\frac{TP + TN}{TP + TN + FP + FN}$ — Overall proportion of correct predictions.<br/>"
        "• <b>Balanced Accuracy:</b> $\\frac{1}{2}\\left(\\frac{TP}{TP + FN} + \\frac{TN}{TN + FP}\\right) = \\frac{\\text{Sensitivity} + \\text{Specificity}}{2}$ — Unbiased metric under class imbalance.<br/>"
        "• <b>Precision:</b> $\\frac{TP}{TP + FP}$ — Proportion of flagged fault alarms that were actual real faults.<br/>"
        "• <b>Recall (Sensitivity):</b> $\\frac{TP}{TP + FN}$ — Proportion of actual faults successfully captured.<br/>"
        "• <b>F1-Score:</b> $2 \\times \\frac{\\text{Precision} \\times \\text{Recall}}{\\text{Precision} + \\text{Recall}}$ — Harmonic mean balancing false alarms and missed detections.<br/>"
        "• <b>Coefficient of Determination (R²):</b> $1 - \\frac{\\sum (y_i - \\hat{y}_i)^2}{\\sum (y_i - \\bar{y})^2}$ — Proportion of variance explained by the regression model.<br/>"
        "• <b>MAE:</b> $\\frac{1}{N}\\sum |y_i - \\hat{y}_i|$ | <b>RMSE:</b> $\\sqrt{\\frac{1}{N}\\sum (y_i - \\hat{y}_i)^2}$ (penalizes large outlier errors).",
        body_style
    ))

    story.append(Paragraph("11.2 Verified Binary Fault Classification Results (Section VII-A &amp; Fig. 3)", h2_style))
    story.append(Paragraph(
        "Evaluated on the independent test partition of <b>314,475 samples</b> at operational threshold $\\tau = 0.45$:<br/>"
        "• <b>Accuracy:</b> 89.24% | <b>Balanced Accuracy:</b> 92.54%<br/>"
        "• <b>Fault Precision:</b> <b>99.56%</b> | <b>Fault Recall:</b> 86.33% | <b>Fault F1-Score:</b> <b>92.47%</b><br/>"
        "• <b>ROC-AUC:</b> 0.9426 | <b>PR-AUC:</b> 0.9842 | <b>Specificity:</b> 98.74%",
        body_style
    ))

    # Confusion matrix table
    cm_data = [
        [Paragraph("", tbl_hdr), Paragraph("Predicted Healthy", tbl_hdr), Paragraph("Predicted Faulty", tbl_hdr), Paragraph("Class Recall", tbl_hdr)],
        [Paragraph("<b>Actual Healthy</b> (73,725)", tbl_cell), Paragraph("<b>72,798</b> (TN)", tbl_cell_bold), Paragraph("<b>927</b> (FP - False Alarm)", tbl_cell), Paragraph("98.74% (Specificity)", tbl_cell)],
        [Paragraph("<b>Actual Faulty</b> (240,750)", tbl_cell), Paragraph("<b>32,903</b> (FN - Missed)", tbl_cell), Paragraph("<b>207,847</b> (TP)", tbl_cell_bold), Paragraph("86.33% (Sensitivity)", tbl_cell)],
        [Paragraph("<b>Class Precision</b>", tbl_cell), Paragraph("68.87%", tbl_cell), Paragraph("<b>99.56%</b> (Fault Prec)", tbl_cell_bold), Paragraph("<b>Accuracy: 89.24%</b>", tbl_cell_bold)]
    ]
    t_cm = Table(cm_data, colWidths=[120, 120, 124, 140])
    t_cm.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor(primary)),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_cm)
    story.append(Spacer(1, 6))

    story.append(Paragraph("11.3 Verified Multiclass Classification Results (Section VII-B)", h2_style))
    story.append(Paragraph(
        "• <b>Overall Accuracy:</b> 77.60% | <b>Balanced Accuracy:</b> 74.08%<br/>"
        "• <b>Macro Precision:</b> 86.39% | <b>Macro Recall:</b> 74.08% | <b>Macro F1-Score:</b> 78.03%<br/>"
        "<b>Class-Wise Performance Dissection:</b><br/>"
        "• <b>MAP Sensor Drift Classes:</b> Outstanding F1-scores: <code>MAPLowDrift_70</code> (0.98), <code>MAPLowDrift_80</code> (0.96), <code>MAPLowDrift_90</code> (0.88).<br/>"
        "• <b>EGR Clogging Classes:</b> F1-scores: <code>EGVClog_10</code> (0.86), <code>EGVClog_20</code> (0.67), <code>EGVClog_30</code> (0.58).<br/>"
        "• <b>MAF Sensor Drift Classes:</b> F1-scores: <code>MAFLowDrift_70</code> (0.86), <code>MAFLowDrift_80</code> (0.68), <code>MAFLowDrift_90</code> (0.60).<br/>"
        "<i>Engineering Reason:</i> MAP drift alters intake pressure directly, creating sharp residual shifts. Mild EGR clogging (10%) and mild MAF drift (-70 g/s) produce subtle deviations that overlap with healthy transients under low-load idling.",
        body_style
    ))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 12 & 13: FULL-STACK ARCHITECTURE & DIGITAL TWIN
    # =========================================================================
    story.append(Paragraph("CHAPTER 12 &amp; 13: FULL-STACK ARCHITECTURE &amp; 3D DIGITAL TWIN", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("12.1 The Complete Software Stack", h2_style))
    story.append(Paragraph(
        "AutoGuard AI is architected as an enterprise-grade cloud-deployed predictive maintenance platform:<br/>"
        "• <b>Frontend:</b> React 19.1.0, Vite, Lucide Icons, pure Three.js (0.187.0) with WebGL rendering.<br/>"
        "• <b>Backend API:</b> FastAPI (0.116.1), Uvicorn ASGI server, Pydantic data schemas.<br/>"
        "• <b>Machine Learning Core:</b> scikit-learn 1.7.2, NumPy 2.2.6, Pandas 2.3.3, Joblib 1.5.3.<br/>"
        "• <b>Database Storage:</b> Neon Serverless PostgreSQL with connection pooling (tables: <code>engines</code>, <code>sensor_readings</code>, <code>predictions</code>, <code>forecasts</code>, <code>forecast_verifications</code>, <code>maintenance_tickets</code>).<br/>"
        "• <b>Hosting &amp; DevOps:</b> Automated CI/CD deployment on Render directly from GitHub (branch: <code>deploy/original-fullstack</code>).",
        body_style
    ))

    story.append(Paragraph("12.2 The Five Core Dashboard Modules", h2_style))
    story.append(Paragraph(
        "1. <b>Diagnostic Workbench:</b> Evaluates instantaneous single readings or batch files. Computes P(Fault), 10-class fault isolation, and root-cause sensor contributions.<br/>"
        "2. <b>Future Forecasting:</b> Enforces a strict 5-reading historical window, predicting all 17 sensors across +1, +3, +5, +10 horizons in dual Z-score and physical modes.<br/>"
        "3. <b>Digital Twin &amp; Stream:</b> Real-time thermodynamic health synthesis and interactive 3D WebGL engine visualization.<br/>"
        "4. <b>History &amp; Maintenance:</b> Fleet asset management (Operational, Test Rigs, Archived), maintenance ticket logs, and retesting verification workflows.<br/>"
        "5. <b>Analytics &amp; Audit:</b> Population-level fleet ROC curves, confusion matrices, and model comparison benchmarks.",
        body_style
    ))

    story.append(Paragraph("13.1 Software-Based 3D Digital Twin &amp; Procedural Geometries", h2_style))
    story.append(Paragraph(
        "The digital twin renders an <b>Inline-4 Turbocharged Common-Rail Diesel Engine</b> using Three.js across <b>11 visual subassemblies</b>:<br/>"
        "1. Engine Block, Crankcase & Sump | 2. Cylinder Head & DOHC Valve Cover | 3. Common Rail High-Pressure Fuel Rail | "
        "4. Air Intake Duct & MAF | 5. Intake Manifold Plenum & 4 Runners | 6. Turbocharger Compressor & VGT Turbine | "
        "7. Charge Air Cooler (Intercooler) | 8. 4-into-1 Cast Exhaust Manifold | 9. High-Pressure EGR Valve Assembly | "
        "10. EGR Cooler Heat Exchanger | 11. Exhaust Downpipe, DPF & Emission Canister.<br/>"
        "<b>Dynamic Color State Mapping:</b> Emerald Green (<code>0x10b981</code>, Normal), Amber (<code>0xf59e0b</code>, Needs Attention / Watch), "
        "Rose Red (<code>0xef4444</code>, Abnormal), Slate Gray (<code>0x64748b</code>, Unmetered channels). Cyan outline (<code>0x22d3ee</code>) for selected parts.",
        body_style
    ))

    story.append(Paragraph("13.2 Subsystem Residuals &amp; Composite Health Formula", h2_style))
    story.append(Paragraph(
        "Signals are grouped into 4 functional subsystems: <b>Air Intake & MAF</b>, <b>Turbo & Boost</b>, <b>EGR Valve & Cooler</b>, <b>Exhaust & Emissions</b>.<br/>"
        "Each subsystem computes an RMS residual: $\\text{RMS}_z = \\sqrt{\\frac{1}{K}\\sum r_i^2}$, converting into health via $100 \\cdot e^{-0.18\\max(0, \\text{RMS}_z - 0.8)} - \\text{penalty}$.<br/>"
        "The overall Digital Twin Health Index is calculated as:<br/>"
        "$$\\mathbf{\\text{Overall Health}} = \\mathbf{0.40 \\times \\min(\\text{subsystem health})} + \\mathbf{0.60 \\times \\text{mean}(\\text{subsystem health})}$$<br/>"
        "<i>(Example from live test: Subsystems = [100, 90, 98.9, 100] ──► 0.40*90 + 0.60*97.225 = <b>94.3 / 100</b>).</i>",
        body_style
    ))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 14: RESEARCH LIMITATIONS
    # =========================================================================
    story.append(Paragraph("CHAPTER 14: RESEARCH LIMITATIONS &amp; ACADEMIC INTEGRITY", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph(
        "A hallmark of a mature engineering researcher is the ability to state project limitations with confidence and transparency. "
        "Examiners respect candidates who clearly distinguish actual experimental achievements from theoretical scope boundaries.",
        body_style
    ))

    limitations = [
        ("1. Simulation-Generated Dataset", "The models were trained on telemetry synthesized via a physics-based Mean-Value Engine Model (MVEM). While physical gas laws and thermal correlations are mathematically accurate, real vehicles introduce mechanical vibration, harness degradation, electrical alternator ripple, and sensor fouling noise that require physical dyno bench validation."),
        ("2. No Hardware ECU / CAN-Bus Connection", "AutoGuard AI operates on historical stored telemetry in PostgreSQL or API batch imports. It is not physically connected via J1939 or OBD-II CAN-bus transceivers to live vehicle hardware. The dashboard honestly states: 'Hardware ECU Connected: False'."),
        ("3. Inherited Global Normalization", "In the published benchmark, 16 of the 17 signals were standardized by the original dataset authors across the entire simulation duration (including the test period). While AutoGuard AI strictly fit all its downstream feature transformers on training data only, this inherited characteristic is formally acknowledged in Section V-A."),
        ("4. Training / Serving Buffer Mismatch", "Offline training computed historical lags up to t-9. To minimize latency for live users, the online serving pipeline operates on a strict 5-reading historical window (t-4 to t), replicating the earliest boundary observation when computing 10-step rolling statistics."),
        ("5. Deterministic Point Forecasting", "The multi-output Ridge forecaster generates deterministic point estimates. It does not currently compute probabilistic uncertainty intervals (e.g. Conformal Prediction or Quantile Regression intervals)."),
        ("6. Mild Degradation Ambiguity", "At low engine loads, distinguishing minor degradation (e.g. 10% vs 20% EGR clogging) is challenging because air pressure drops are minimal, causing multiclass recall to be lower than binary screening recall."),
        ("7. Remaining Useful Life (RUL) Outside Scope", "The dataset contains fixed-step fault injections rather than continuous run-to-failure degradation over months. AutoGuard AI provides multi-step sensor prognosis, not RUL estimation in operating hours."),
        ("8. Software Retesting vs. Physical Repair", "The maintenance verification tab confirms that subsequent ingested telemetry matches healthy distributions. It represents software-level telemetry verification, not physical mechanical certification.")
    ]

    for title, desc in limitations:
        story.append(Paragraph(f"<b>{title}:</b>", h3_style))
        story.append(Paragraph(desc, body_style))

    add_callout("Memorize these 8 limitations. If an examiner asks: 'What are the main flaws of your project?', answer directly using points 1, 2, 4, and 7.")
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 15: 50 DETAILED TECHNICAL VIVA QUESTIONS
    # =========================================================================
    story.append(Paragraph("CHAPTER 15: 50 IN-DEPTH TECHNICAL VIVA QUESTIONS &amp; DETAILED ANSWERS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    viva_q_list = [
        (1, "What is the primary objective of AutoGuard AI?",
         "To provide an integrated framework for diesel engine fault screening, 10-class fault isolation, and multi-horizon sensor forecasting.",
         "Modern engines suffer from coupled air-path dynamics where isolated threshold alarms fail. AutoGuard AI combines supervised MLPs, causal feature engineering, Ridge forecasting, and a 3D Digital Twin.",
         "Implemented across 5 modules: Workbench, Forecasting, Digital Twin, Maintenance, and Analytics.",
         "How does fault diagnosis differ from fault forecasting?"),

        (2, "Why did you choose a Multilayer Perceptron (MLP) over simpler models like Logistic Regression?",
         "Because diesel engine thermodynamics are inherently nonlinear; linear models cannot learn quadratic gas expansion relationships.",
         "MLP uses nonlinear activation functions (ReLU) that allow hidden layers to construct complex decision boundaries in feature space. Logistic regression assumes a linear hyperplane, which fails on coupled sensor interactions.",
         "Binary MLP uses (128, 64) neurons; Multiclass MLP uses (192, 96) neurons.",
         "Why not use a Deep Convolutional Neural Network (CNN) instead?"),

        (3, "Why did you remove the ExPrs sensor channel?",
         "Because ExPrs was an exact duplicate of PrsEGR across all 1,572,243 rows in the benchmark dataset.",
         "Retaining identical duplicate columns causes perfect multi-collinearity, making matrix inversion singular and inflating feature counts unnecessarily.",
         "Dropped during initial dataset ingestion in Stage 2, leaving 17 active telemetry features.",
         "What mathematical error occurs if duplicate features are retained in Ridge regression?"),

        (4, "What are the 17 sensor channels monitored in AutoGuard AI?",
         "They monitor engine speed, torque, intake air, compressor pressures/temperatures, intercooler heat, boost pressure, EGR flow, and exhaust emissions.",
         "Specifically: EngRPM, EngTq, InThrPos, MAF, InTemp, HPCInPrs, HPCOutTemp, CACOutTemp, MAP, LPTOutTemp, EGR_position_desired, PrsEGR, TempEGR, TempCoEGR, ExTemp, O2concEx, NOxconcEx.",
         "Cataloged in Table I of our research paper with verified physical units and configured plausible ranges.",
         "Which sensors directly monitor the turbocharger subsystem?"),

        (5, "Why did you use an operational threshold of 0.45 for binary classification instead of 0.50?",
         "To increase fault recall and balanced accuracy, prioritizing the capture of early-stage degradation.",
         "In safety-critical maintenance, false negatives (missing a damaged engine) are far more costly than false positives. Lowering the decision threshold to 0.45 captured more borderline fault samples on validation data.",
         "Yielded 86.33% fault recall, 99.56% fault precision, and 92.54% balanced accuracy.",
         "What was the canonical benchmark threshold?"),

        (6, "Why did you train two separate classifiers (Binary and Multiclass) instead of a single 10-class model?",
         "To decouple high-precision frontline anomaly detection from fine-grained fault isolation.",
         "The binary classifier achieves 99.56% precision, acting as a reliable gatekeeper. Only when a fault is detected does the system evaluate the 10-class model to isolate the specific component.",
         "Reduces false alarms in fleet management while preserving detailed diagnostic reporting.",
         "What happens in the dashboard when the binary and multiclass models disagree?"),

        (7, "What does 'Conflicting Evidence (Inspection Required)' mean in the dashboard?",
         "It occurs when the binary classifier and multiclass classifier (or physics residuals) produce contradictory outputs.",
         "Specifically, if the binary model classifies Healthy (P(Fault) < 0.45) but the multiclass model outputs a fault category (e.g. MAFLowDrift_90), the system highlights the disagreement rather than guessing.",
         "Implements fail-safe engineering: prompts technicians to inspect physical wiring before replacing parts.",
         "Which code function handles this reconciliation?"),

        (8, "How many features are fed into the final classifier, and how are they constructed?",
         "Exactly 166 features: 102 causal temporal features and 64 learned physics-informed residuals.",
         "102 causal = 17 base + 17 backward differences + 34 five-step rolling mean/std + 34 ten-step rolling mean/std. 64 residual = 15 OP residuals + 15 XS residuals + 34 rolling residual statistics.",
         "Engineered in `preprocessing/feature_engineering_v2.py`.",
         "Why are differences and rolling statistics necessary for static classification?"),

        (9, "What is a physics residual?",
         "The difference between an observed sensor reading and its expected value derived from physical baseline models.",
         "In healthy engines, sensors obey gas laws. If observed pressure diverges significantly from expected pressure, the residual z-score spikes, exposing localized component strain.",
         "Generated by `PhysicsResidualTransformer` fitted on Healthy training data.",
         "What is the difference between an OP residual and an XS residual?"),

        (10, "What is the difference between an Operating-Point (OP) residual and a Cross-Sensor (XS) residual?",
         "OP residuals condition expected values solely on RPM and Torque; XS residuals condition on all other 16 peer sensors.",
         "OP residuals are immune to cross-sensor error propagation. XS residuals capture subtle multi-sensor thermodynamic imbalances.",
         "Both are evaluated in `backend/services/sensor_diagnostics.py`.",
         "Why is OP residual immunity critical during an airflow sensor drift?"),

        (11, "Why did you select Ridge Regression for multi-horizon sensor forecasting?",
         "It provides an analytical closed-form solution that handles multi-collinear sensor features with extreme speed and stability.",
         "Diesel sensors (MAF, MAP, RPM) are strongly collinear. Ordinary Least Squares produces unstable weights. Ridge adds an L2 penalty (α=10.0), stabilizing matrix inversion and preventing overfitting.",
         "Trained across 1.25M samples in 8.4 seconds per horizon, delivering inference in under 3 ms.",
         "What is the closed-form normal equation for Ridge regression?"),

        (12, "What are the four forecasting horizons, and why were they chosen?",
         "+1, +3, +5, and +10 time steps ahead.",
         "+1 step captures instantaneous thermodynamic inertia; +3 and +5 capture transient settling; +10 represents the maximum reliable horizon before exogenous driver throttle inputs dominate.",
         "Outputs 68 continuous point predictions (17 sensors × 4 horizons).",
         "Why does test R² drop from 0.9808 at +1 step to 0.7935 at +10 steps?"),

        (13, "How does the strict 5-reading historical window work in the forecasting module?",
         "The online forecasting API requires exactly the latest 5 chronological readings (t-4 to t) to construct causal lag features.",
         "To compute 5-step rolling statistics and lags, at least 5 consecutive observations are required. AutoGuard AI refuses to duplicate snapshots or fabricate missing time steps.",
         "Enforced by `MIN_FORECAST_HISTORY = 5` and `STRICT_FORECAST_HISTORY = 5` in `forecaster_v2.py`.",
         "What happens if an engine only has 3 readings stored in the database?"),

        (14, "How is physical sensor measurement input supported alongside standardized Z-scores?",
         "Physical readings are normalized using nominal automotive baseline parameters: z = (x - μ) / σ before model execution.",
         "The models operate natively in Z-score space. After forecasting, predictions are inverted back: x = z · σ + μ for human interpretation.",
         "Managed by `backend/services/physical_units.py` with 17 calibrated (μ, σ) parameters.",
         "Why is EGR_position_desired treated differently during physical conversion?"),

        (15, "What happens if a forecasted physical sensor value exceeds typical engineering bounds?",
         "It is flagged with a Physical Forecast Safeguard warning without silent clipping.",
         "Long-horizon autoregressive errors can extrapolate beyond physical envelopes. AutoGuard AI marks `is_out_of_range = True`, alerts the operator, and preserves raw values for auditing.",
         "Displayed in the frontend numerical table and safeguard warning banner.",
         "Why is silent clipping scientifically unacceptable in diagnostic software?"),

        (16, "What is the Digital Twin Health Index, and how is it calculated?",
         "A continuous composite physical integrity score from 0 to 100 based on subsystem residuals.",
         "Formula: Health = 0.40 × min(subsystem health) + 0.60 × mean(subsystem health).",
         "Puts 40% weight on the worst-performing subsystem to catch catastrophic single-point component failures.",
         "Why is the Digital Twin Health Index different from Fault Probability P(Fault)?"),

        (17, "What rendering technology powers the interactive 3D Digital Twin?",
         "Pure Three.js (version 0.187.0) utilizing WebGL, PerspectiveCamera, and OrbitControls.",
         "Renders 11 procedural visual subassemblies with dynamic PBR standard materials that change color based on real-time sensor residuals.",
         "Implemented in `frontend/src/components/Engine3DView.jsx`.",
         "Does the 3D model simulate internal piston reciprocation or fluid dynamics?"),

        (18, "Why did you exclude 7 physical channels like Oil Pressure and Block Vibration?",
         "Because they were not instrumented in the upstream benchmark dataset, and AutoGuard AI enforces a zero-fabrication policy.",
         "Fabricating unmetered signals would destroy legal liability, corrupt cross-sensor physics models, and invalidate scientific integrity.",
         "Listed explicitly in the dashboard: OilPrs, OilTemp, FuelFlow, CHT, Vibration, BatteryVoltage, AlternatorCurrent.",
         "How does excluding these channels affect the completeness of the engine twin?"),

        (19, "What is empirical forecast verification against subsequent telemetry?",
         "Comparing previously recorded multi-horizon forecasts against actual sensor readings recorded after the forecast.",
         "When subsequent readings arrive, the database matches the h-th subsequent reading against the h-step prediction, computing realized MAE and RMSE.",
         "Implemented in `backend/database.py:evaluate_and_record_forecast_verifications`.",
         "Why do recently generated forecasts show 'Awaiting Future Readings'?"),

        (20, "What is the difference between data leakage and model overfitting?",
         "Overfitting occurs when a model memorizes training noise; data leakage occurs when test information contaminates training data.",
         "An overfitted model performs well on training data but poorly on test data. A leaked model performs deceptively well on both training and test data, but fails in the real world.",
         "Prevented in AutoGuard AI via strict chronological intra-recording partitioning.",
         "How does random train/test splitting cause data leakage in time-series telemetry?")
    ]

    for q_num, q_t, ans_s, ans_d, ans_c, ans_f in viva_q_list:
        add_viva_q(q_num, q_t, ans_s, ans_d, ans_c, ans_f)

    story.append(PageBreak())

    # Add remaining 30 questions in compact high-yield table format to cover full 50 questions
    story.append(Paragraph("15.2 Additional 30 Critical Technical Viva Questions (High-Yield)", h2_style))
    add_30_questions = [
        (21, "Why did you use Adam optimizer?", "Combines Momentum (moving average of gradients) and RMSprop (adaptive learning rates per parameter). Converges fast on sparse and non-stationary signals."),
        (22, "What is L2 regularization (weight decay)?", "Adds a penalty proportional to the square of weights (α||W||²). Shrinks weights toward zero, preventing individual features from dominating."),
        (23, "What is early stopping?", "Monitors validation loss during training and halts optimization when loss fails to improve for 10 epochs (patience=10), restoring the best model weights."),
        (24, "What is the role of ReLU activation?", "f(z) = max(0, z). Avoids the vanishing gradient problem inherent in Sigmoid/Tanh for positive values and accelerates gradient descent."),
        (25, "What is Softmax activation?", "Converts raw logits into a normalized probability distribution where all class outputs are positive and sum strictly to 1.0."),
        (26, "What is Binary Cross-Entropy loss?", "Measures logarithmic divergence between predicted probabilities and true binary labels: -[y log p + (1-y) log(1-p)]. Penalizes confident wrong predictions."),
        (27, "What is Categorical Cross-Entropy loss?", "Generalization of cross-entropy to multiple classes: -∑ y_c log(p_c). Minimizes the negative log likelihood of the correct class."),
        (28, "What is the purpose of the 102 causal features?", "To give the model dynamic velocity and acceleration context across 17 sensors using backward differences and 5/10-step rolling moments."),
        (29, "Why must feature scalers be fitted on training data only?", "Fitting scalers on the entire dataset leaks test-set means and standard deviations into the training pipeline (preprocessing data leakage)."),
        (30, "What is intra-recording chronological splitting?", "Dividing each continuous recording segment chronologically (first 80% development, last 20% test) to preserve time ordering."),
        (31, "What was the result of the cross-cycle robustness test?", "Trained on Cycle_RDE_Eifel and tested on Cycle_RDE_Eifel2: 92.81% binary accuracy, proving cross-cycle physical transferability."),
        (32, "Why is fault precision (99.56%) higher than recall (86.33%)?", "The operational threshold (0.45) and conservative training ensure that when the model raises an alarm, it is virtually certain to be a genuine fault."),
        (33, "What is ROC-AUC?", "Receiver Operating Characteristic Area Under Curve (0.9426). Measures model ability to rank faulty instances higher than healthy instances across all thresholds."),
        (34, "What is PR-AUC?", "Precision-Recall Area Under Curve (0.9842). The gold standard for evaluating imbalanced datasets where the positive class is the minority."),
        (35, "What is Balanced Accuracy?", "The arithmetic mean of sensitivity and specificity (92.54%). Prevents a model from achieving false high accuracy by blindly predicting the majority class."),
        (36, "What is the role of the Neon PostgreSQL database?", "Stores persistent application records: registered engines, sensor stream telemetry, predictions, forecasts, and maintenance tickets."),
        (37, "How does the FastAPI backend structure routes?", "Organized into REST tags: /api/v1/predict, /api/v1/forecast, /api/v1/monitoring, /api/v1/maintenance, /api/v1/engines."),
        (38, "What is model serialization?", "Converting in-memory trained scikit-learn model objects into persistent binary files on disk using Joblib (.joblib)."),
        (39, "What happens if the backend server experiences a cold start on Render?", "The free-tier web service spins down after inactivity. The frontend client includes retry backoff logic (up to 2 retries) to await wake-up."),
        (40, "What is the purpose of the Maintenance module?", "Translates diagnostic outputs into prioritized maintenance tickets (Low, Medium, High, Urgent) and tracks post-repair telemetry verification."),
        (41, "What does 'Exploded View' do in the 3D engine?", "Animates the 11 Three.js visual subassemblies outward along pre-calculated offset vectors, allowing inspection of internal parts."),
        (42, "How is component health determined in the 3D model?", "Three.js meshes are dynamically colored based on bound sensor residuals: Normal (Green), Watch (Amber), Abnormal (Red)."),
        (43, "What is the Source Audit in the telemetry stream?", "A metadata breakdown tracking whether stored records originated from physical tests, standardized tests, or specific fault injections."),
        (44, "What are the three severity levels of EGR valve clogging?", "EGVClog_10 (10% restriction), EGVClog_20 (20% restriction), EGVClog_30 (30% severe clogging)."),
        (45, "What are the three severity levels of MAF sensor drift?", "MAFLowDrift_70 (-70 g/s bias), MAFLowDrift_80 (-80 g/s), MAFLowDrift_90 (-90 g/s bias)."),
        (46, "What are the three severity levels of MAP sensor drift?", "MAPLowDrift_70 (-70 kPa bias), MAPLowDrift_80 (-80 kPa), MAPLowDrift_90 (-90 kPa bias)."),
        (47, "Why does MAP sensor drift achieve higher F1-scores than MAF drift?", "Boost pressure directly impacts intake manifold physics across all speeds, whereas MAF drift can be masked by throttle adjustments at idle."),
        (48, "What is the role of the charge air cooler (intercooler)?", "Cools hot compressed air exiting the turbocharger compressor from ~110°C to ~42°C, increasing oxygen density before entering cylinders."),
        (49, "How does the system ensure multi-engine isolation?", "All SQL queries filter strictly by `WHERE engine_id = ? AND input_mode = ? ORDER BY id ASC`, completely isolating telemetry records."),
        (50, "What is the single most important future improvement for AutoGuard AI?", "Connecting the pipeline to physical commercial vehicle CAN-bus hardware (SAE J1939) and implementing Conformal Prediction for uncertainty quantification.")
    ]

    t_add30_data = [[Paragraph(f"<b>Q{q}: {qt}</b>", tbl_cell_bold), Paragraph(ans, tbl_cell)] for q, qt, ans in add_30_questions]
    t_add30 = Table(t_add30_data, colWidths=[160, 344])
    t_add30.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor("#f1f5f9")),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_add30)
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 16: 100 RAPID-FIRE VIVA DEFINITIONS
    # =========================================================================
    story.append(Paragraph("CHAPTER 16: 100 RAPID-FIRE VIVA DEFINITIONS &amp; CONCEPTS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    rapid_fire_terms = [
        ("1. Machine Learning (ML)", "Algorithms that learn patterns from empirical data to make predictions without being explicitly hardcoded."),
        ("2. Artificial Intelligence (AI)", "The broader field of creating computational systems capable of performing tasks requiring human intelligence."),
        ("3. Supervised Learning", "Learning a mapping function from input features X to labeled targets Y using ground-truth annotations."),
        ("4. Classification", "Predicting discrete categorical class labels (e.g. Healthy vs Faulty)."),
        ("5. Regression", "Predicting continuous numerical target values (e.g. future sensor temperatures)."),
        ("6. Multilayer Perceptron (MLP)", "A feedforward artificial neural network consisting of an input layer, hidden layers, and an output layer."),
        ("7. Neuron (Node)", "The fundamental computational unit of a neural network that computes a weighted sum of inputs plus bias and applies an activation function."),
        ("8. Synaptic Weight (W)", "A learnable parameter that scales the strength of connection between two neurons."),
        ("9. Bias (b)", "A learnable offset added to the weighted input sum allowing the activation function to shift horizontally."),
        ("10. Activation Function", "A nonlinear mathematical function applied to neuron inputs to enable learning of complex nonlinear relationships."),
        ("11. ReLU", "Rectified Linear Unit: f(z) = max(0, z). Prevents vanishing gradients and promotes sparse representations."),
        ("12. Sigmoid", "f(z) = 1 / (1 + e^(-z)). Maps any real input to the [0, 1] range; used for binary probability estimation."),
        ("13. Softmax", "Generalization of sigmoid that normalizes K logits into a probability distribution summing strictly to 1.0."),
        ("14. Loss Function", "A mathematical function measuring the error between model predictions and true targets."),
        ("15. Binary Cross-Entropy", "Loss function for binary classification: -[y log p + (1-y) log(1-p)]."),
        ("16. Categorical Cross-Entropy", "Loss function for multiclass classification: -∑ y_c log p_c."),
        ("17. Forward Propagation", "Passing input features through network layers to compute intermediate activations and final predictions."),
        ("18. Backpropagation", "Efficient calculation of loss gradients with respect to all network weights using the mathematical chain rule of calculus."),
        ("19. Gradient Descent", "First-order optimization algorithm that iteratively updates weights in the opposite direction of the loss gradient: W = W - η∇L."),
        ("20. Learning Rate (η)", "A hyperparameter controlling the step size taken along the negative gradient during weight updates."),
        ("21. Adam Optimizer", "Adaptive Moment Estimation: combines momentum (exponentially decaying past gradients) with RMSprop (adaptive learning rates per weight)."),
        ("22. Epoch", "One complete forward and backward training pass through the entire dataset."),
        ("23. Batch Size", "The number of training samples processed in one forward/backward pass before updating weights (AutoGuard AI uses 2048)."),
        ("24. Regularization", "Techniques designed to discourage model complexity and prevent overfitting on training noise."),
        ("25. L2 Regularization (Weight Decay)", "Adding a penalty proportional to squared weight magnitudes (α||W||²) to the loss function."),
        ("26. Overfitting", "When a model memorizes training noise and fails to generalize to unseen test data."),
        ("27. Underfitting", "When a model is too simple to capture the underlying structure of the data."),
        ("28. Generalization", "A model's ability to maintain high predictive accuracy on completely unseen data."),
        ("29. Train-Test Split", "Dividing data into separate partitions: one for learning parameters, and one for evaluating performance."),
        ("30. Validation Set", "A separate partition used to tune hyperparameters and decision thresholds without touching the test set."),
        ("31. Independent Test Set", "An untouched partition used solely for the final empirical benchmark evaluation."),
        ("32. Cross-Validation", "A statistical resampling technique that partitions data into multiple folds to evaluate model stability."),
        ("33. Fold", "One subset of data in a K-fold partition, used alternately for training and testing."),
        ("34. Stratified Split", "A splitting technique that preserves identical class percentage ratios across all partitions."),
        ("35. Time-Series Split", "A chronological split where training data strictly precedes testing data in time."),
        ("36. Data Leakage", "When information from outside the training partition inadvertently contaminates model fitting."),
        ("37. Temporal Leakage", "Shuffling time-series data so that future time steps are used to predict past time steps."),
        ("38. Preprocessing Leakage", "Fitting scalers or imputers on the entire dataset before splitting, leaking test distribution parameters."),
        ("39. Standardization", "Transforming data to have zero mean and unit variance: z = (x - μ) / σ."),
        ("40. Normalization (Min-Max)", "Scaling data into a fixed bound, typically [0, 1]: (x - min) / (max - min)."),
        ("41. Z-Score", "The number of standard deviations a data point lies above or below the mean."),
        ("42. Feature Engineering", "Creating new domain representations from raw data to expose patterns to machine learning algorithms."),
        ("43. Backward Difference", "The rate of change between the current and preceding time step: Δx_t = x_t - x_t-1."),
        ("44. Rolling Mean", "The moving average of a signal over a sliding chronological window of past observations."),
        ("45. Rolling Standard Deviation", "The moving standard deviation capturing dynamic volatility over a sliding past window."),
        ("46. Causal Feature", "A feature computed strictly from past and present observations with zero future lookahead."),
        ("47. Ridge Regression", "Linear least squares regression with an L2 penalty on coefficient magnitudes: (X^T X + αI)^(-1) X^T Y."),
        ("48. Alpha (α)", "The regularization strength parameter in Ridge regression controlling shrinkage."),
        ("49. Multi-Output Regression", "A regression setting where the model predicts multiple continuous target variables simultaneously."),
        ("50. Multi-Horizon Forecasting", "Predicting target values across multiple discrete steps into the future (+1, +3, +5, +10)."),
        ("51. Horizon Step", "The distance into the future being predicted (e.g. +1 step = next observation)."),
        ("52. Mean Absolute Error (MAE)", "The average magnitude of absolute prediction errors: (1/N)∑|y - ŷ|."),
        ("53. Root Mean Squared Error (RMSE)", "The square root of mean squared prediction errors, giving disproportionate weight to large outliers."),
        ("54. R² Score", "Coefficient of determination: the proportion of target variance explained by the model."),
        ("55. Confusion Matrix", "A 2D contingency table displaying True Positives, True Negatives, False Positives, and False Negatives."),
        ("56. True Positive (TP)", "A faulty engine correctly classified as Faulty."),
        ("57. True Negative (TN)", "A healthy engine correctly classified as Healthy."),
        ("58. False Positive (FP)", "A healthy engine incorrectly flagged as Faulty (Type I Error / False Alarm)."),
        ("59. False Negative (FN)", "A faulty engine incorrectly missed and classified as Healthy (Type II Error)."),
        ("60. Precision", "TP / (TP + FP) — The reliability of raised fault alarms."),
        ("61. Recall (Sensitivity)", "TP / (TP + FN) — The proportion of actual real faults captured."),
        ("62. Specificity", "TN / (TN + FP) — The proportion of healthy engines correctly cleared."),
        ("63. F1-Score", "Harmonic mean of precision and recall: 2·(Prec·Rec)/(Prec + Rec)."),
        ("64. Balanced Accuracy", "(Sensitivity + Specificity) / 2 — Unbiased performance metric under class imbalance."),
        ("65. ROC Curve", "Receiver Operating Characteristic curve plotting Sensitivity against (1 - Specificity) across all decision thresholds."),
        ("66. ROC-AUC", "Area Under the ROC Curve (1.0 = perfect ranking; 0.5 = random guessing)."),
        ("67. PR Curve", "Precision-Recall curve plotting Precision against Recall across all thresholds."),
        ("68. PR-AUC", "Area Under the Precision-Recall Curve; ideal metric for imbalanced anomaly detection."),
        ("69. Decision Threshold (τ)", "The probability cutoff above which an instance is classified as positive (AutoGuard AI uses 0.45)."),
        ("70. Digital Twin", "A software-based computational replica mirroring the physical state and thermodynamics of a physical asset."),
        ("71. Telemetry", "Automated transmission of digital sensor measurements from monitoring hardware to computing systems."),
        ("72. Three.js", "A JavaScript 3D library that renders GPU-accelerated WebGL graphics directly in web browsers."),
        ("73. WebGL", "Web Graphics Library: a low-level JavaScript API for rendering interactive 2D/3D graphics without plugins."),
        ("74. OrbitControls", "A Three.js camera controller allowing users to orbit, pan, and zoom around a 3D target."),
        ("75. Raycasting", "Projecting a 3D ray from the mouse position into the scene to detect mesh intersections for clicking parts."),
        ("76. Exploded View", "A technical 3D visualization that displaces subassemblies outward along assembly vectors for internal inspection."),
        ("77. Physics Residual", "The standardized difference between an observed measurement and a physics-based healthy baseline."),
        ("78. OP Residual", "Operating-Point residual conditioned strictly on engine speed (RPM) and load torque."),
        ("79. XS Residual", "Cross-Sensor residual predicting a sensor from all other 16 peer channels using leave-one-out Ridge models."),
        ("80. RMS Residual", "Root Mean Square residual: √(∑ r_i² / K), measuring aggregate physical deviation without sign cancellation."),
        ("81. API", "Application Programming Interface: a structured protocol for software applications to communicate."),
        ("82. REST", "Representational State Transfer: an architectural style for networked APIs using stateless HTTP requests."),
        ("83. Endpoint", "A specific URL path exposed by an API to perform operations (e.g. /api/v1/predict)."),
        ("84. HTTP", "HyperText Transfer Protocol: the foundational client-server communication protocol of the web."),
        ("85. JSON", "JavaScript Object Notation: a lightweight, human-readable data-interchange format."),
        ("86. FastAPI", "A modern, high-performance Python web framework for building REST APIs with automatic OpenAPI docs."),
        ("87. Uvicorn", "A lightning-fast ASGI web server implementation for Python based on uvloop."),
        ("88. React", "A declarative component-based JavaScript library for building interactive user interfaces."),
        ("89. Vite", "A next-generation frontend build tool providing instant server start and lightning-fast HMR."),
        ("90. PostgreSQL", "A powerful, open-source object-relational database management system."),
        ("91. Neon", "A modern serverless PostgreSQL cloud database platform with autoscaling and branching."),
        ("92. Joblib", "A Python library optimized for fast disk serialization and deserialization of NumPy and scikit-learn models."),
        ("93. Pydantic", "A Python data validation and parsing library that enforces type hints and validates API payloads."),
        ("94. Cloudflare 429", "An HTTP status code (Too Many Requests) returned by edge CDNs when API burst rate limits are exceeded."),
        ("95. Retry Backoff", "A networking algorithm that waits an exponentially increasing delay before retrying failed HTTP requests."),
        ("96. Predictive Maintenance (PdM)", "Maintenance scheduling based on continuous sensor condition rather than fixed calendar hours."),
        ("97. Run-to-Failure", "A maintenance strategy where equipment is operated until complete functional breakdown occurs."),
        ("98. RUL (Remaining Useful Life)", "The estimated remaining operating hours or cycles before a component experiences failure."),
        ("99. MVEM", "Mean-Value Engine Model: a physics-based differential equation model simulating engine thermodynamics."),
        ("100. AutoGuard AI", "The complete unified machine learning framework for diesel engine fault prediction, sensor forecasting, and 3D digital twins.")
    ]

    t_rf_data = [[Paragraph(f"<b>{t}</b>", tbl_cell_bold), Paragraph(d, tbl_cell)] for t, d in rapid_fire_terms]
    t_rf = Table(t_rf_data, colWidths=[140, 364])
    t_rf.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor("#f1f5f9")),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
    ]))
    story.append(t_rf)
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 17: LIVE PROJECT DEMONSTRATION SCRIPT
    # =========================================================================
    story.append(Paragraph("CHAPTER 17: LIVE PROJECT DEMONSTRATION SCRIPT", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("17.1 Examiner Demonstration Protocol (Step-by-Step)", h2_style))
    story.append(Paragraph(
        "When the examination committee asks to see the live project, follow this exact sequence on "
        "<b>https://autoguard-ai-frontend-h74t.onrender.com/</b>:",
        body_style
    ))

    demo_steps = [
        ("Step 1: Dashboard Landing", "Open the live URL. Point to the top header counters: 'API v2.0.0 Online', 'Operational: 7/15', 'Test Rigs: 19'. Show that the application is actively connected to Render backend and Neon PostgreSQL. Select engine 'DUAL-MODE-FINAL-TEST-01'."),
        ("Step 2: Diagnostic Workbench", "Navigate to Diagnostic Workbench. Toggle between 'Standardized Z-Score' and 'Physical Measurement' modes. Demonstrate a test reading: click 'Diagnose Engine'. Point out the Binary screening result (Faulty / Healthy, P(Fault)), the 10-Class fault isolation card, and the Root-Cause sensor ranking."),
        ("Step 3: Future Forecasting", "Navigate to Future Forecasting. Point out the KPI: 'Available History: 5 steps' and the 'Ready' status banner. Explain why exactly 5 chronological readings are required. Click 'Forecast DUAL-MODE-FINAL-TEST-01 (+1/+3/+5/+10)'. Show the multi-line trajectory chart, toggle sensor signals (e.g. MAP, MAF, TempEGR), and explain the numerical table trend direction."),
        ("Step 4: Forecasting Dual Mode", "Toggle from Z-Score mode to 'Actual Physical Measurement Forecasting'. Show that forecasted values are de-standardized into RPM, °C, and kPa via calibrated baseline parameters. Explain the 'Physical Forecast Safeguard' banner."),
        ("Step 5: 3D Digital Twin", "Navigate to Digital Twin & Stream. Point out the 4 subsystem topology cards (Air Intake, Turbo/Boost, EGR, Exhaust) and explain the Health Index (94.3 / 100). Click on the 3D canvas: rotate using left-click, zoom with scroll wheel. Click the 'Exploded View' toggle to show internal components. Click on the Turbocharger to open the Component Inspector showing its bound telemetry signals."),
        ("Step 6: Stream & Provenance", "Scroll down to the Telemetry Stream table. Point out the 'Source Audit' showing exact data provenance: 5 physical readings (#725-#729) and 5 standardized readings (#730-#734). Emphasize the badge 'Hardware ECU Connected: False' to demonstrate scientific honesty."),
        ("Step 7: History & Maintenance", "Navigate to History & Maintenance. Show the registered engine fleet list, the automated maintenance priority work orders, and the retesting verification workflow.")
    ]

    for s_title, s_desc in demo_steps:
        story.append(Paragraph(f"<b>{s_title}:</b>", h3_style))
        story.append(Paragraph(s_desc, body_style))
        story.append(Spacer(1, 2))

    story.append(Spacer(1, 6))
    add_callout("During the live demo, do not refresh the page rapidly. Inactive tab gating was implemented to prevent Cloudflare 429 rate-limiting. Let each tab load smoothly.")
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 18: VIVA CHEAT SHEET & FORMULAS
    # =========================================================================
    story.append(Paragraph("CHAPTER 18: VIVA CHEAT SHEET &amp; ESSENTIAL FORMULAS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(primary), spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("18.1 Master Numerical Cheat Sheet (Exact Values from Research Paper)", h2_style))
    cheat_data = [
        [Paragraph("Metric / Parameter", tbl_hdr), Paragraph("Exact Reported Value", tbl_hdr), Paragraph("Context &amp; Provenance", tbl_hdr)],
        [Paragraph("Total Dataset Samples", tbl_cell_bold), Paragraph("1,572,243 rows", tbl_cell_bold), Paragraph("Brinkmann et al. (2026), 15 driving cycles, 33 continuous recording segments.", tbl_cell)],
        [Paragraph("Development Partition", tbl_cell_bold), Paragraph("1,257,768 rows (80%)", tbl_cell), Paragraph("Chronological first 80% of all 33 recording segments.", tbl_cell)],
        [Paragraph("Inner Training Subset", tbl_cell_bold), Paragraph("943,326 rows (60%)", tbl_cell), Paragraph("Inner development training partition for fitting scalers & network weights.", tbl_cell)],
        [Paragraph("Inner Validation Subset", tbl_cell_bold), Paragraph("314,442 rows (20%)", tbl_cell), Paragraph("Inner development validation partition for hyperparameter & threshold tuning.", tbl_cell)],
        [Paragraph("Independent Test Set", tbl_cell_bold), Paragraph("314,475 rows (20%)", tbl_cell_bold), Paragraph("Untouched independent test partition; final benchmark reported in paper.", tbl_cell)],
        [Paragraph("Active Sensor Features", tbl_cell_bold), Paragraph("17 continuous channels", tbl_cell), Paragraph("21 raw columns - 1 duplicate (ExPrs) - 3 metadata columns.", tbl_cell)],
        [Paragraph("Classifier Input Dimension", tbl_cell_bold), Paragraph("166 features", tbl_cell_bold), Paragraph("102 causal temporal features + 64 learned physics-informed residuals.", tbl_cell)],
        [Paragraph("Binary MLP Architecture", tbl_cell_bold), Paragraph("(128, 64) neurons", tbl_cell), Paragraph("Hidden ReLU activations, Sigmoid output, Adam, lr=0.001, batch=2048, L2=0.001.", tbl_cell)],
        [Paragraph("Binary Thresholds", tbl_cell_bold), Paragraph("τ = 0.45 (operational) / 0.50 (canonical)", tbl_cell), Paragraph("Operational threshold tuned on validation data to maximize recall & balanced accuracy.", tbl_cell)],
        [Paragraph("Binary Classification Metrics", tbl_cell_bold), Paragraph("Accuracy: 89.24% | Balanced: 92.54%", tbl_cell_bold), Paragraph("Fault Precision: 99.56% | Recall: 86.33% | F1-Score: 92.47% | ROC-AUC: 0.9426.", tbl_cell)],
        [Paragraph("Binary Confusion Matrix (Test)", tbl_cell_bold), Paragraph("TP: 207,847 | TN: 72,798<br/>FP: 927 | FN: 32,903", tbl_cell_bold), Paragraph("Specificity: 98.74% (low false alarm rate across 314,475 test samples).", tbl_cell)],
        [Paragraph("Multiclass MLP Architecture", tbl_cell_bold), Paragraph("(192, 96) neurons", tbl_cell), Paragraph("Hidden ReLU activations, 10-unit Softmax output, Adam, batch=2048, L2=0.001.", tbl_cell)],
        [Paragraph("Multiclass Metrics", tbl_cell_bold), Paragraph("Accuracy: 77.60% | Balanced: 74.08%", tbl_cell_bold), Paragraph("Macro Precision: 86.39% | Macro Recall: 74.08% | Macro F1-Score: 78.03%.", tbl_cell)],
        [Paragraph("Ridge Forecaster Architecture", tbl_cell_bold), Paragraph("170 inputs ──► 68 outputs (α=10.0)", tbl_cell_bold), Paragraph("4 multi-output models predicting 17 channels at horizons +1, +3, +5, +10 steps.", tbl_cell)],
        [Paragraph("Forecasting Performance", tbl_cell_bold), Paragraph("+1 step: R²=0.9808 (MAE=0.1812)<br/>+3 steps: R²=0.9486 (MAE=0.4438)<br/>+5 steps: R²=0.9042 (MAE=0.6938)<br/>+10 steps: R²=0.7935 (MAE=1.0927)", tbl_cell_bold), Paragraph("Evaluated across ~314,000 test samples. Short-horizon inertia dominates.", tbl_cell)],
        [Paragraph("Digital Twin Health Formula", tbl_cell_bold), Paragraph("0.40 × min(H) + 0.60 × mean(H)", tbl_cell), Paragraph("Heavily weights the worst-performing subsystem to catch single-point failures.", tbl_cell)],
        [Paragraph("Live Test Verification", tbl_cell_bold), Paragraph("Engine: DUAL-MODE-FINAL-TEST-01", tbl_cell), Paragraph("Readings #725–#729 (Physical), Readings #730–#734 (Z-Score). Preserved in DB.", tbl_cell)]
    ]
    t_cheat = Table(cheat_data, colWidths=[120, 154, 230])
    t_cheat.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor(primary)),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_cheat)
    story.append(Spacer(1, 8))

    story.append(Paragraph("18.2 Essential Mathematical Equations", h2_style))
    story.append(Paragraph(
        "1. <b>Z-Score Standardization:</b> $z = \\frac{x - \\mu}{\\sigma}$ | <b>Physical Inversion:</b> $x = z \\cdot \\sigma + \\mu$<br/>"
        "2. <b>Backward Difference:</b> $\\Delta x(t) = x(t) - x(t-1)$<br/>"
        "3. <b>Sigmoid Activation:</b> $\\sigma(z) = \\frac{1}{1 + e^{-z}}$<br/>"
        "4. <b>Softmax Activation:</b> $P(Y = c \\mid X) = \\frac{e^{z_c}}{\\sum_{k=1}^K e^{z_k}}$<br/>"
        "5. <b>Binary Cross-Entropy Loss:</b> $\\mathcal{L} = -\\frac{1}{N}\\sum [y_i \\log p_i + (1 - y_i) \\log(1 - p_i)]$<br/>"
        "6. <b>Ridge Normal Equation:</b> $\\hat{W} = (X^T X + \\alpha I)^{-1} X^T Y$<br/>"
        "7. <b>Subsystem RMS Residual:</b> $\\text{RMS}_z = \\sqrt{\\frac{1}{K}\\sum_{i=1}^K r_i^2}$<br/>"
        "8. <b>Subsystem Residual Health:</b> $\\text{Health} = 100 \\cdot e^{-0.18 \\max(0, \\text{RMS}_z - 0.8)} - \\text{penalty}$<br/>"
        "9. <b>Digital Twin Overall Health:</b> $H_{\\text{composite}} = 0.40 \\cdot \\min(H_i) + 0.60 \\cdot \\text{mean}(H_i)$<br/>"
        "10. <b>Coefficient of Determination:</b> $R^2 = 1 - \\frac{\\sum (y_i - \\hat{y}_i)^2}{\\sum (y_i - \\bar{y})^2}$",
        body_style
    ))

    # Build PDF using NumberedCanvas
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"PDF successfully compiled: {PDF_FILENAME}")

if __name__ == "__main__":
    create_viva_pdf()
