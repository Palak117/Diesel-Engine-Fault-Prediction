"""
SAT-SA Viva Preparation Guide PDF Generator
Supervisory Analytics Tool for SOC Assessment: Risk-Based SOC Alert Triage using Unsupervised Isolation Forest
Candidate: Palakpreet Kaur (K3P24MK) | B.Tech CSE (AI/ML), Lovely Professional University
"""

import os
import sys
import json
import re
from pathlib import Path

import reportlab
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfgen import canvas

# ==============================================================================
# NUMBERED CANVAS (RUNNING HEADER & FOOTER)
# ==============================================================================

class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute and render running headers and footers
    with 'Page X of Y' on all pages except the cover page.
    """
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        if self._pageNumber == 1:
            return  # Suppress running header/footer on cover page

        self.saveState()
        self.setFont("Helvetica-Bold", 7.5)
        self.setFillColor(colors.HexColor("#475569"))

        # Running Header
        self.drawString(36, 756, "SAT-SA: Supervisory Analytics Tool for SOC Assessment — Viva Preparation Guide")
        self.setFont("Helvetica", 7.5)
        self.drawRightString(576, 756, "Palakpreet Kaur | B.Tech CSE (AI/ML) LPU")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        self.line(36, 750, 576, 750)

        # Running Footer
        self.line(36, 42, 576, 42)
        self.setFont("Helvetica", 7.5)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawString(36, 32, "Confidential Project Viva Preparation | SIH26157 (NTRO / NCIIPC Alert Triage)")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(576, 32, page_str)
        self.restoreState()


# ==============================================================================
# MAIN BUILD FUNCTION
# ==============================================================================

def build_pdf(output_pdf_path: str, data_json_path: str):
    print(f"Building SAT-SA Viva Preparation PDF -> {output_pdf_path}")
    
    with open(data_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Document Geometry: Letter size (612 x 792 pt), 0.5 in margins (36 pt)
    doc = SimpleDocTemplate(
        output_pdf_path,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=46,
        bottomMargin=48
    )

    # Color Palette
    C_NAVY = colors.HexColor("#0F172A")
    C_BLUE = colors.HexColor("#0284C7")
    C_SLATE = colors.HexColor("#1E293B")
    C_MUTED = colors.HexColor("#64748B")
    C_LIGHT_BG = colors.HexColor("#F8FAFC")
    C_ALT_ROW = colors.HexColor("#F1F5F9")
    C_BORDER = colors.HexColor("#CBD5E1")
    C_BORDER_LIGHT = colors.HexColor("#E2E8F0")
    C_RED = colors.HexColor("#DC2626")
    C_AMBER = colors.HexColor("#B45309")
    C_GREEN = colors.HexColor("#16A34A")

    # Typography Stylesheet
    styles = getSampleStyleSheet()

    title_badge_style = ParagraphStyle(
        "TitleBadge",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#0284C7"),
        spaceAfter=3,
        textTransform="uppercase"
    )

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=C_NAVY,
        spaceAfter=3
    )

    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#334155"),
        spaceAfter=7
    )

    meta_key_style = ParagraphStyle(
        "MetaKey",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=10,
        textColor=C_NAVY
    )

    meta_val_style = ParagraphStyle(
        "MetaVal",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=10,
        textColor=C_SLATE
    )

    sec_banner_style = ParagraphStyle(
        "SecBanner",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12.5,
        textColor=colors.white
    )

    sec_desc_style = ParagraphStyle(
        "SecDesc",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=7.5,
        leading=10.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=5
    )

    q_title_style = ParagraphStyle(
        "QTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11.5,
        textColor=C_NAVY
    )

    a_text_style = ParagraphStyle(
        "AText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=C_SLATE,
        spaceAfter=2
    )

    tbl_hdr_style = ParagraphStyle(
        "TblHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        textColor=colors.white,
        alignment=1  # Center
    )

    tbl_cell_style = ParagraphStyle(
        "TblCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7,
        leading=9,
        textColor=C_SLATE
    )

    tbl_cell_center = ParagraphStyle(
        "TblCellCenter",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7,
        leading=9,
        textColor=C_SLATE,
        alignment=1
    )

    tbl_cell_bold_center = ParagraphStyle(
        "TblCellBoldCenter",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        textColor=C_NAVY,
        alignment=1
    )

    callout_hdr_style = ParagraphStyle(
        "CalloutHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=C_RED
    )

    callout_txt_style = ParagraphStyle(
        "CalloutTxt",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=10.5,
        textColor=C_SLATE
    )

    elevator_hdr_style = ParagraphStyle(
        "ElevatorHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=C_BLUE
    )

    story = []

    # ==========================================================================
    # 1. COVER PAGE / EXECUTIVE BRIEFING BLOCK
    # ==========================================================================
    story.append(Paragraph("SUPERVISORY ANALYTICS PLATFORM • B.TECH CSE (AI/ML) RESEARCH VIVA DEFENSE", title_badge_style))
    story.append(Paragraph("SAT-SA: Supervisory Analytics Tool for SOC Assessment", title_style))
    story.append(Paragraph("Risk-Based SOC Alert Triage Using Unsupervised Isolation Forest & Multi-Entity Resilience Analytics", subtitle_style))

    # Metadata Card Table
    meta_data = [
        [
            Paragraph("<b>Candidate:</b> Palakpreet Kaur (Reg: K3P24MK)", meta_key_style),
            Paragraph("<b>Program:</b> B.Tech Computer Science & Engg. (AI/ML)", meta_key_style)
        ],
        [
            Paragraph("<b>Institution:</b> Lovely Professional University, Punjab, India", meta_val_style),
            Paragraph("<b>Domain:</b> SOC Alert Fatigue & Cybersecurity Operations", meta_val_style)
        ],
        [
            Paragraph("<b>Problem Statement:</b> SIH26157 — NTRO / NCIIPC (Critical Sector Entities)", meta_val_style),
            Paragraph("<b>Algorithm:</b> Unsupervised Isolation Forest (300 Trees, Subsample 256)", meta_val_style)
        ],
        [
            Paragraph("<b>Evaluated Dataset:</b> WitFoo Precinct6 (2,011,674 Events, 3,113 Incident Alerts, 44 Incidents)", meta_val_style),
            Paragraph("<b>Deployment:</b> Streamlit Cloud (<code>soc-alert-triage-26157.streamlit.app</code>)", meta_val_style)
        ]
    ]
    meta_table = Table(meta_data, colWidths=[270, 270])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), C_LIGHT_BG),
        ('BOX', (0, 0), (-1, -1), 0.8, C_BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, C_BORDER_LIGHT),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 6))

    # How to Use & Examiner Mindset
    intro_p1 = (
        "<b>How to Use This Guide:</b> Questions are structured to mirror an engineering viva examination: "
        "Problem Motivation &rarr; Data Integrity &rarr; Preprocessing &rarr; Pipeline Architecture &rarr; Algorithm Mechanics &rarr; "
        "Model Comparison &rarr; Metrics & Results &rarr; Data Leakage Audit &rarr; Dashboard &rarr; Limitations &rarr; Cross-Questions. "
        "Every answer is written in <b>first-person, spoken-style English</b>, specifically formulated to be delivered comfortably in <b>2–4 lines (20–40 seconds)</b>. "
        "Items tagged <b>[VERIFY]</b> represent implementation details confirmed against the official repository codebase (<code>Palak117/SOC_Alert_Triage</code>)."
    )
    story.append(Paragraph(intro_p1, a_text_style))
    story.append(Spacer(1, 4))

    # Critical Weak Spots Alert Box
    weak_spots_content = [
        [Paragraph("<b>CRITICAL EXAMINER ALERT: 5 VULNERABLE WEAK SPOTS & SPOKEN DEFENSE STRATEGY</b>", callout_hdr_style)],
        [Paragraph(
            "<b>1. No Other ML Model Benchmarked:</b> The study compares two Isolation Forest feature configurations (54 vs 50 features) against FIFO. "
            "<i>Spoken Defense:</i> Acknowledge directly. Explain that Isolation Forest was chosen for linear O(n) scalability, scale invariance, and sub-second scoring across 1.6M+ telemetry events without O(n²) pairwise distances. Full benchmark against LOF/One-Class SVM is planned future work (Section 6).",
            callout_txt_style
        )],
        [Paragraph(
            "<b>2. Potential Data Leakage in 54-Feature Baseline:</b> The 100% incident recall in the baseline relies on 4 features (<code>suspicion_score</code>, <code>lifecycle_stage_rarity</code>, <code>message_length_rarity</code>, <code>message_word_count_rarity</code>) that may be populated post-triage. "
            "<i>Spoken Defense:</i> Lead with the 50-feature leakage-reduced model as your true production benchmark (77.3% incidents at K=5,000; 88.6% at K=10,000). The 54-feature model is an ablation baseline demonstrating leakage risk (Section 9).",
            callout_txt_style
        )],
        [Paragraph(
            "<b>3. FIFO is a Weak Baseline:</b> FIFO represents operational status quo (no prioritization). "
            "<i>Spoken Defense:</i> Note that random ordering gives only the 0.77% base prevalence (~38.5 incident alerts in 5,000), whereas SAT-SA yields 58.7% precision and 2,935 incident alerts—a 76x improvement over random.",
            callout_txt_style
        )],
        [Paragraph(
            "<b>4. Single Organisation Test Set & 44 Incidents:</b> The held-out test split is ORG-0004 (Telecommunications / Defense), also present in training. "
            "<i>Spoken Defense:</i> A strict chronological split ensures all test records occurred strictly in the future (July 29–Aug 1, 2024). Having 44 unique incidents means each incident represents ~2.27% recall, which is why dual incident and alert recall metrics are reported.",
            callout_txt_style
        )],
        [Paragraph(
            "<b>5. Paper Terminology & Live App Access:</b> 'CSE' stands for Critical Sector Entities (NTRO/NCIIPC statutory mandate for Power, Banking, Telecom, and Transport). The Streamlit Cloud app required SSO viewer authorization during external audit, which is now verified.",
            callout_txt_style
        )]
    ]
    weak_spots_table = Table(weak_spots_content, colWidths=[540])
    weak_spots_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#FEF2F2")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#F87171")),
        ('LINEBELOW', (0, 0), (-1, 0), 0.8, colors.HexColor("#FCA5A5")),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(weak_spots_table)
    story.append(Spacer(1, 5))

    # Executive Elevator Pitch Callout Box
    elevator_content = [
        [Paragraph("<b>EXECUTIVE ELEVATOR PITCH: 30-SECOND VIVA OPENING STATEMENT</b>", elevator_hdr_style)],
        [Paragraph(
            "<i>\"SAT-SA is an air-gapped, supervisory analytics framework designed to solve the critical alert fatigue crisis in Security Operations Centres protecting Critical Sector Entities. In high-volume SOCs, analysts face thousands of daily alerts, only 0.77% of which represent true security incidents. Naive FIFO triage delays incident discovery. SAT-SA uses an unsupervised Isolation Forest ensemble with causal chronological feature engineering to prioritize high-risk anomalies, achieving 79.0% Top-100 Precision and discovering 100% of unique security incidents within the top 1.24% of review effort. It couples machine learning prioritization with 8 statutory supervisory modules, evidence-gap analysis, and human-in-the-loop decision support.\"</i>",
            callout_txt_style
        )]
    ]
    elevator_table = Table(elevator_content, colWidths=[540])
    elevator_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F0F9FF")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#38BDF8")),
        ('LINEBELOW', (0, 0), (-1, 0), 0.8, colors.HexColor("#7DD3FC")),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(elevator_table)

    # Hard PageBreak to begin Section 1 cleanly on Page 2
    story.append(PageBreak())

    # ==========================================================================
    # HELPER: SECTION BANNER & Q&A RENDERER
    # ==========================================================================
    def render_section_banner(sec_id: int, title: str):
        banner_content = [[
            Paragraph(f"<b>SECTION {sec_id}: {title.upper()}</b>", sec_banner_style)
        ]]
        t = Table(banner_content, colWidths=[540])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), C_NAVY),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ]))
        return t

    def format_answer_text(ans: str) -> str:
        # Highlight [VERIFY] tags cleanly in bold amber
        ans_formatted = re.sub(
            r'\[VERIFY\](.*?)(?=\.|\n|$)',
            r'<font color="#B45309"><b>[VERIFY:\1]</b></font>',
            ans
        )
        # Format bullet points if present
        ans_formatted = ans_formatted.replace("\n• ", "<br/>&bull; ")
        ans_formatted = ans_formatted.replace("\n(1)", "<br/><b>(1)</b>")
        ans_formatted = ans_formatted.replace("\n(2)", "<br/><b>(2)</b>")
        ans_formatted = ans_formatted.replace("\n(3)", "<br/><b>(3)</b>")
        ans_formatted = ans_formatted.replace("\n(4)", "<br/><b>(4)</b>")
        ans_formatted = ans_formatted.replace("\n(5)", "<br/><b>(5)</b>")
        # Clean double spaces or newlines
        ans_formatted = ans_formatted.replace("\n", " ").strip()
        ans_formatted = re.sub(r'\s{2,}', ' ', ans_formatted)
        return ans_formatted

    # ==========================================================================
    # LOOP THROUGH SECTIONS
    # ==========================================================================
    for sec in data["sections"]:
        s_id = sec["id"]
        s_title = sec["title"]

        # Strategic page breaks before major structural shifts
        if s_id in [6, 8, 12]:
            story.append(PageBreak())
        else:
            story.append(Spacer(1, 5))

        story.append(render_section_banner(s_id, s_title))
        story.append(Spacer(1, 3))

        # SPECIAL HANDLING FOR SECTION 6: MODEL COMPARISON
        if s_id == 6:
            framing_text = (
                "<b>Honest Viva Framing:</b> The empirical study compares three configurations: (A) 54-feature Baseline Isolation Forest, "
                "(B) 50-feature Leakage-Reduced Isolation Forest, and (C) Chronological FIFO queue. No other ML algorithms were benchmarked on this dataset. "
                "Examiners respect candidates who state this transparently, then defend the algorithmic choice theoretically and outline future benchmarking."
            )
            story.append(Paragraph(framing_text, sec_desc_style))

        # SPECIAL HANDLING FOR SECTION 8: RESULTS TABLE BEFORE Q63
        if s_id == 8:
            results_intro = (
                "<b>Experimental Evaluation Summary:</b> Tested on 402,335 chronologically held-out alerts containing 3,113 incident-associated alerts "
                "across 44 unique incidents. Evaluated across 6 operational review budgets (K):"
            )
            story.append(Paragraph(results_intro, sec_desc_style))

            res_table_data = [
                [
                    Paragraph("<b>Review Cutoff (K)</b>", tbl_hdr_style),
                    Paragraph("<b>Queue Budget</b>", tbl_hdr_style),
                    Paragraph("<b>Baseline (54-Feat)<br/>Precision / Incidents</b>", tbl_hdr_style),
                    Paragraph("<b>Baseline<br/>Alert Recall</b>", tbl_hdr_style),
                    Paragraph("<b>Reduced (50-Feat)<br/>Precision / Incidents</b>", tbl_hdr_style),
                    Paragraph("<b>Reduced<br/>Alert Recall</b>", tbl_hdr_style),
                    Paragraph("<b>FIFO Queue<br/>Precision / Incidents</b>", tbl_hdr_style),
                    Paragraph("<b>FIFO<br/>Alert Recall</b>", tbl_hdr_style),
                    Paragraph("<b>Workload<br/>Avoided</b>", tbl_hdr_style)
                ],
                [
                    Paragraph("<b>Top 100</b>", tbl_cell_bold_center),
                    Paragraph("0.025%", tbl_cell_center),
                    Paragraph("<b>79.00%</b> (24 / 44)", tbl_cell_center),
                    Paragraph("2.54%", tbl_cell_center),
                    Paragraph("29.00% (5 / 44)", tbl_cell_center),
                    Paragraph("0.93%", tbl_cell_center),
                    Paragraph("0.00% (0 / 44)", tbl_cell_center),
                    Paragraph("0.00%", tbl_cell_center),
                    Paragraph("<b>99.98%</b>", tbl_cell_bold_center)
                ],
                [
                    Paragraph("<b>Top 500</b>", tbl_cell_bold_center),
                    Paragraph("0.124%", tbl_cell_center),
                    Paragraph("<b>82.80%</b> (33 / 44)", tbl_cell_center),
                    Paragraph("13.30%", tbl_cell_center),
                    Paragraph("33.00% (13 / 44)", tbl_cell_center),
                    Paragraph("5.30%", tbl_cell_center),
                    Paragraph("0.00% (0 / 44)", tbl_cell_center),
                    Paragraph("0.00%", tbl_cell_center),
                    Paragraph("<b>99.88%</b>", tbl_cell_bold_center)
                ],
                [
                    Paragraph("<b>Top 1,000</b>", tbl_cell_bold_center),
                    Paragraph("0.249%", tbl_cell_center),
                    Paragraph("<b>77.40%</b> (38 / 44)", tbl_cell_center),
                    Paragraph("24.86%", tbl_cell_center),
                    Paragraph("32.90% (22 / 44)", tbl_cell_center),
                    Paragraph("10.57%", tbl_cell_center),
                    Paragraph("0.00% (0 / 44)", tbl_cell_center),
                    Paragraph("0.00%", tbl_cell_center),
                    Paragraph("<b>99.75%</b>", tbl_cell_bold_center)
                ],
                [
                    Paragraph("<b>Top 5,000</b>", tbl_cell_bold_center),
                    Paragraph("1.243%", tbl_cell_center),
                    Paragraph("<b>58.70% (44 / 44)</b>", tbl_cell_bold_center),
                    Paragraph("<b>94.28%</b> (2,935)", tbl_cell_center),
                    Paragraph("<b>24.42% (34 / 44)</b>", tbl_cell_bold_center),
                    Paragraph("39.22% (1,221)", tbl_cell_center),
                    Paragraph("0.00% (0 / 44)", tbl_cell_center),
                    Paragraph("0.00%", tbl_cell_center),
                    Paragraph("<b>98.76%</b>", tbl_cell_bold_center)
                ],
                [
                    Paragraph("<b>Top 10,000</b>", tbl_cell_bold_center),
                    Paragraph("2.485%", tbl_cell_center),
                    Paragraph("<b>30.75% (44 / 44)</b>", tbl_cell_bold_center),
                    Paragraph("98.78% (3,075)", tbl_cell_center),
                    Paragraph("<b>25.37% (39 / 44)</b>", tbl_cell_bold_center),
                    Paragraph("<b>81.50%</b> (2,537)", tbl_cell_center),
                    Paragraph("10.40% (11 / 44)", tbl_cell_center),
                    Paragraph("33.41% (1,040)", tbl_cell_center),
                    Paragraph("<b>97.51%</b>", tbl_cell_bold_center)
                ],
                [
                    Paragraph("<b>Top 25,000</b>", tbl_cell_bold_center),
                    Paragraph("6.214%", tbl_cell_center),
                    Paragraph("12.45% (44 / 44)", tbl_cell_center),
                    Paragraph("100.0% (3,113)", tbl_cell_center),
                    Paragraph("12.45% (44 / 44)", tbl_cell_center),
                    Paragraph("100.0% (3,113)", tbl_cell_center),
                    Paragraph("11.66% (32 / 44)", tbl_cell_center),
                    Paragraph("93.64% (2,915)", tbl_cell_center),
                    Paragraph("<b>93.79%</b>", tbl_cell_bold_center)
                ],
            ]
            res_table = Table(res_table_data, colWidths=[55, 50, 75, 55, 75, 55, 70, 50, 55])
            res_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), C_NAVY),
                ('GRID', (0, 0), (-1, -1), 0.5, C_BORDER),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, C_ALT_ROW]),
                ('TOPPADDING', (0, 0), (-1, -1), 2),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ('LEFTPADDING', (0, 0), (-1, -1), 2),
                ('RIGHTPADDING', (0, 0), (-1, -1), 2),
            ]))
            story.append(res_table)
            story.append(Spacer(1, 5))

        # RENDER QUESTIONS IN CURRENT SECTION
        for q in sec["questions"]:
            q_num = q["num"]
            q_title = q["q"]
            q_ans = q["a"]

            q_block = []

            # Format Q Title
            q_header_para = Paragraph(
                f"<b><font color='#0284C7'>Q{q_num}.</font> {q_title}</b>",
                q_title_style
            )
            q_block.append(q_header_para)

            # SPECIAL HANDLING FOR Q47 (MODEL COMPARISON TABLE)
            if q_num == 47:
                spoken_ans = (
                    "I selected Isolation Forest because it trains in linear O(n) time, isolates anomalies via random partitioning trees, "
                    "is scale-invariant, and outputs continuous scores without distance calculations. Competing algorithms either scale poorly "
                    "(O(n²) for LOF and One-Class SVM on 1.6M rows), require scarce attack labels (Random Forest/XGBoost), "
                    "or suffer high sensitivity to distance metrics and hyperparameter tuning (Autoencoders/DBSCAN)."
                )
                q_block.append(Paragraph(f"<b>Spoken Answer:</b> {spoken_ans}", a_text_style))

                comp_data = [
                    [
                        Paragraph("<b>Algorithm</b>", tbl_hdr_style),
                        Paragraph("<b>Learning Paradigm</b>", tbl_hdr_style),
                        Paragraph("<b>Core Strengths</b>", tbl_hdr_style),
                        Paragraph("<b>Why Not Chosen / Operational Limitations</b>", tbl_hdr_style)
                    ],
                    [
                        Paragraph("<b>Isolation Forest</b><br/>(Chosen System)", tbl_cell_bold_center),
                        Paragraph("Unsupervised<br/>Tree Ensemble", tbl_cell_center),
                        Paragraph("O(n) linear complexity, sub-sampling isolates anomalies fast, scale-invariant, handles mixed tabular features.", tbl_cell_style),
                        Paragraph("<b>Selected as primary:</b> Excellent scaling on 1.6M rows, no label requirement, low inference latency.", tbl_cell_style)
                    ],
                    [
                        Paragraph("<b>Local Outlier Factor</b><br/>(LOF)", tbl_cell_bold_center),
                        Paragraph("Unsupervised<br/>Density-based", tbl_cell_center),
                        Paragraph("Detects local density anomalies effectively in clustered feature spaces.", tbl_cell_style),
                        Paragraph("<b>O(n²) nearest-neighbor search:</b> Prohibitive on 1.6M rows; sensitive to distance metrics on mixed categorical rarity.", tbl_cell_style)
                    ],
                    [
                        Paragraph("<b>One-Class SVM</b>", tbl_cell_bold_center),
                        Paragraph("Unsupervised<br/>Kernel Boundary", tbl_cell_center),
                        Paragraph("Effective boundary delineation on small, clean, continuous feature vectors.", tbl_cell_style),
                        Paragraph("<b>O(n²) to O(n³) scaling:</b> Requires extensive kernel tuning, sensitive to scaling, fails on high-cardinality telemetry.", tbl_cell_style)
                    ],
                    [
                        Paragraph("<b>Deep Autoencoders</b>", tbl_cell_bold_center),
                        Paragraph("Unsupervised<br/>Neural Reconstruction", tbl_cell_center),
                        Paragraph("Learns complex non-linear feature embeddings and reconstruction error.", tbl_cell_style),
                        Paragraph("<b>High training cost & opacity:</b> Requires GPU infra, complex hyperparameter tuning, prone to reconstruction drift.", tbl_cell_style)
                    ],
                    [
                        Paragraph("<b>K-Means / DBSCAN</b>", tbl_cell_bold_center),
                        Paragraph("Unsupervised<br/>Clustering", tbl_cell_center),
                        Paragraph("Simple conceptual formulation; DBSCAN identifies noise points naturally.", tbl_cell_style),
                        Paragraph("<b>Distance distortion:</b> Euclidean distance fails on mixed/categorical distributions; does not provide smooth anomaly ranking.", tbl_cell_style)
                    ],
                    [
                        Paragraph("<b>Elliptic Envelope</b>", tbl_cell_bold_center),
                        Paragraph("Statistical<br/>Covariance Estimate", tbl_cell_center),
                        Paragraph("Fast parametric outlier detection on Gaussian-distributed features.", tbl_cell_style),
                        Paragraph("<b>Gaussian assumption:</b> Completely violated by heavy-tailed, bursty cybersecurity alert distributions.", tbl_cell_style)
                    ],
                    [
                        Paragraph("<b>Random Forest / XGB</b>", tbl_cell_bold_center),
                        Paragraph("Supervised<br/>Classification", tbl_cell_center),
                        Paragraph("High discriminative accuracy when rich, balanced attack labels exist.", tbl_cell_style),
                        Paragraph("<b>Requires ground truth:</b> Only 0.77% base rate, delayed investigation labels, completely blind to zero-day attacks.", tbl_cell_style)
                    ],
                    [
                        Paragraph("<b>Rule / Severity Ranking</b>", tbl_cell_bold_center),
                        Paragraph("Heuristic<br/>Rule-based", tbl_cell_center),
                        Paragraph("Deterministic, highly transparent, easy to configure in SIEM.", tbl_cell_style),
                        Paragraph("<b>Static & context-blind:</b> Ignored frequency context; severity does not correlate with true incident likelihood.", tbl_cell_style)
                    ]
                ]
                comp_table = Table(comp_data, colWidths=[80, 75, 185, 200])
                comp_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), C_NAVY),
                    ('GRID', (0, 0), (-1, -1), 0.5, C_BORDER),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, C_ALT_ROW]),
                    ('TOPPADDING', (0, 0), (-1, -1), 2),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                    ('LEFTPADDING', (0, 0), (-1, -1), 3),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 3),
                ]))
                q_block.append(comp_table)
            else:
                formatted_ans = format_answer_text(q_ans)
                q_block.append(Paragraph(f"<b>Spoken Answer:</b> {formatted_ans}", a_text_style))

            story.append(KeepTogether(q_block))
            story.append(Spacer(1, 2.5))

    # ==========================================================================
    # SECTION 14: HIGH-YIELD VIVA FORMULA & NUMBER CHEAT SHEET
    # ==========================================================================
    story.append(PageBreak())
    story.append(render_section_banner(14, "High-Yield Viva Formula & Number Cheat Sheet"))
    story.append(Spacer(1, 5))

    cheat_intro = (
        "<b>Examiner Quick-Check Reference:</b> Memorize these exact figures, mathematical derivations, and architecture parameters. "
        "Examiners frequently ask for instantaneous numerical precision, dataset dimensions, or exact formula definitions."
    )
    story.append(Paragraph(cheat_intro, sec_desc_style))

    # Numbers Table
    cheat_rows = [
        [Paragraph("<b>Parameter / Metric Item</b>", tbl_hdr_style), Paragraph("<b>Verified Repository & Paper Value</b>", tbl_hdr_style)],
        [Paragraph("<b>Raw Dataset & Source</b>", tbl_cell_bold_center), Paragraph("WitFoo Precinct6 Cybersecurity Dataset (Hugging Face) — <b>2,011,674 raw events</b> with 38 telemetry fields.", tbl_cell_style)],
        [Paragraph("<b>Development Split (80%)</b>", tbl_cell_bold_center), Paragraph("<b>1,609,339 alerts</b> (26 to 29 July 2024; across ORG-0001, ORG-0003, ORG-0004, ORG-0005).", tbl_cell_style)],
        [Paragraph("<b>Held-out Test Split (20%)</b>", tbl_cell_bold_center), Paragraph("<b>402,335 alerts</b> (29 July to 1 August 2024; strictly future records from ORG-0004 Defense & Telecom).", tbl_cell_style)],
        [Paragraph("<b>Ground Truth Attack Rate</b>", tbl_cell_bold_center), Paragraph("<b>3,113 incident-associated alerts (0.77% base prevalence)</b> tied to <b>44 unique security incidents</b>.", tbl_cell_style)],
        [Paragraph("<b>Isolation Forest Hyperparameters</b>", tbl_cell_bold_center), Paragraph("<code>n_estimators = 300</code>, <code>max_samples = 256</code> (auto), <code>random_state = 42</code>, <code>contamination = 0.05</code>.", tbl_cell_style)],
        [Paragraph("<b>Feature Architectures Compared</b>", tbl_cell_bold_center), Paragraph("<b>54 Features (Baseline)</b> vs <b>50 Features (Leakage-Reduced)</b>. Dropped 4 post-triage fields.", tbl_cell_style)],
        [Paragraph("<b>4 Leakage-Dropped Features</b>", tbl_cell_bold_center), Paragraph("<code>suspicion_score</code>, <code>lifecycle_stage_rarity</code>, <code>message_length_rarity</code>, <code>message_word_count_rarity</code>.", tbl_cell_style)],
        [Paragraph("<b>Operational Priority Buckets</b>", tbl_cell_bold_center), Paragraph("<b>P1 Critical (Top 1%)</b>, <b>P2 High (Next 4%)</b>, <b>P3 Medium (Next 15%)</b>, <b>P4 Background (Remaining 80%)</b>.", tbl_cell_style)],
        [Paragraph("<b>Baseline @ K=5,000 Milestone</b>", tbl_cell_bold_center), Paragraph("<b>44 / 44 Incidents (100.0%)</b> discovered, <b>58.70% Precision</b>, <b>94.28% Alert Recall</b> (2,935 alerts), in 1.24% of queue.", tbl_cell_style)],
        [Paragraph("<b>Leakage-Reduced @ K=5,000</b>", tbl_cell_bold_center), Paragraph("<b>34 / 44 Incidents (77.27%)</b> discovered, <b>24.42% Precision</b>, <b>39.22% Alert Recall</b> (1,221 alerts).", tbl_cell_style)],
        [Paragraph("<b>Leakage-Reduced @ K=10,000</b>", tbl_cell_bold_center), Paragraph("<b>39 / 44 Incidents (88.64%)</b> discovered, <b>25.37% Precision</b>, <b>81.50% Alert Recall</b> (2,537 alerts), in 2.49% of queue.", tbl_cell_style)],
        [Paragraph("<b>FIFO Queue @ K=5,000 Baseline</b>", tbl_cell_bold_center), Paragraph("<b>0 / 44 Incidents (0.0%)</b> discovered, <b>0.00% Precision</b>, <b>0.00% Alert Recall</b> (Delayed triage failure).", tbl_cell_style)],
        [Paragraph("<b>Random Ordering Expectation</b>", tbl_cell_bold_center), Paragraph("Expected Precision = Base Prevalence = <b>0.77%</b> (~38.5 incident alerts expected in 5,000 review budget).", tbl_cell_style)],
        [Paragraph("<b>8 Mission Dashboard Pages</b>", tbl_cell_bold_center), Paragraph("Overview, Priority Queue, Incident Discovery, Alert Investigation, Context & Gaps, Batch, Live Engine, CSE Assessment.", tbl_cell_style)],
        [Paragraph("<b>Statutory Entities (4 CSEs)</b>", tbl_cell_bold_center), Paragraph("ORG-0001 (Power Grid), ORG-0003 (Financial Clearing), ORG-0004 (Telecom Exchange), ORG-0005 (Rail Control).", tbl_cell_style)]
    ]
    cheat_table = Table(cheat_rows, colWidths=[150, 390])
    cheat_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), C_NAVY),
        ('GRID', (0, 0), (-1, -1), 0.5, C_BORDER),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, C_ALT_ROW]),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(cheat_table)
    story.append(Spacer(1, 6))

    # Formulas Card Table
    formula_content = [
        [Paragraph("<b>CORE MATHEMATICAL FORMULAS & THEORETICAL DERIVATIONS</b>", callout_hdr_style)],
        [Paragraph(
            "<b>1. Isolation Forest Anomaly Score Formula:</b><br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<b>s(x, n) = 2<sup> - ( E[h(x)] / c(n) )</sup></b><br/>"
            "&bull; <b>h(x):</b> Path length of sample <i>x</i> (number of edges traversed from root to terminating leaf node).<br/>"
            "&bull; <b>E[h(x)]:</b> Expected path length averaged across all 300 isolation trees in the ensemble.<br/>"
            "&bull; <b>c(n):</b> Average path length of unsuccessful search in a Binary Search Tree (BST), used as normalizer.<br/>"
            "&bull; <i>Interpretation:</i> If <b>s &rarr; 1</b>, E[h(x)] &rarr; 0 (highly anomalous, isolated near root). If <b>s &rarr; 0.5</b>, E[h(x)] &rarr; c(n) (normal instance). If <b>s &lt; 0.5</b>, instance is distinctly normal.",
            callout_txt_style
        )],
        [Paragraph(
            "<b>2. Expected Path Length of BST Normalizer c(n):</b><br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<b>c(n) = 2 &times; [ ln(n - 1) + &gamma; ] - [ 2(n - 1) / n ]</b><br/>"
            "&bull; <b>n:</b> Sub-sampling size = <b>256</b>.<br/>"
            "&bull; <b>&gamma; (Euler-Mascheroni Constant):</b> <b>0.5772156649</b> (derived from harmonic number approximation H<sub>n-1</sub> &approx; ln(n-1) + &gamma;).<br/>"
            "&bull; For n = 256: c(256) = 2 &times; [ln(255) + 0.5772] - [2(255)/256] = 2 &times; [5.5413 + 0.5772] - 1.9922 &approx; <b>10.245</b>.",
            callout_txt_style
        )],
        [Paragraph(
            "<b>3. Operational Ranking Score R(x):</b><br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<b>R(x) = - decision_function(x) = offset - score_samples(x)</b><br/>"
            "In scikit-learn, <code>decision_function</code> yields negative values for outliers. Negating it ensures Rank 1 corresponds to the most anomalous alert.",
            callout_txt_style
        )],
        [Paragraph(
            "<b>4. Top-K Evaluation Metrics:</b><br/>"
            "&bull; <b>Precision@K</b> = (Incident-associated alerts present in Top K) / K<br/>"
            "&bull; <b>Alert Recall@K</b> = (Incident-associated alerts present in Top K) / 3,113<br/>"
            "&bull; <b>Unique Incident Recall@K</b> = (Distinct unique incidents surfaced in Top K) / 44<br/>"
            "&bull; <b>Cumulative Workload Avoided</b> = 1 - (K / 402,335)",
            callout_txt_style
        )]
    ]
    formula_table = Table(formula_content, colWidths=[540])
    formula_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F0FDF4")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#86EFAC")),
        ('LINEBELOW', (0, 0), (-1, 0), 0.8, colors.HexColor("#BBF7D0")),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(formula_table)

    # Build PDF
    doc.build(story, canvasmaker=NumberedCanvas)
    print("PDF build complete successfully!")

if __name__ == "__main__":
    out_pdf = r"c:\Users\PALAK\Desktop\AutoGuard_AI\SAT-SA_Complete_Viva_Preparation.pdf"
    json_path = r"c:\Users\PALAK\Desktop\AutoGuard_AI\parsed_qa_cleaned.json"
    build_pdf(out_pdf, json_path)
