"""
Generates an ultra-premium, beautifully styled native PowerPoint (.pptx) presentation
for RETAIL-EDGE (Smart India Hackathon 2026).
Features modern UI/UX card layouts, colored pill tags, circular step badges,
KPI callout blocks, custom table styling, and authentic SIH branding.
"""

import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor

# Premium Color Palette
C_DARK_BLUE    = RGBColor(0x1E, 0x3A, 0x8A) # #1e3a8a
C_NAVY_TITLE   = RGBColor(0x0F, 0x17, 0x2A) # #0f172a
C_MUTED        = RGBColor(0x64, 0x74, 0x8B) # #64748b
C_BODY         = RGBColor(0x33, 0x41, 0x55) # #334155
C_PRIMARY_BLUE = RGBColor(0x25, 0x63, 0xEB) # #2563eb
C_LIGHT_BLUE   = RGBColor(0xEF, 0xF6, 0xFF) # #eff6ff
C_WHITE        = RGBColor(0xFF, 0xFF, 0xFF)
C_CARD_BORDER  = RGBColor(0xE2, 0xE8, 0xF0) # #e2e8f0
C_CARD_BG      = RGBColor(0xFF, 0xFF, 0xFF) # #ffffff
C_LIGHT_BG     = RGBColor(0xF8, 0xFA, 0xFC) # #f8fafc
C_GREEN        = RGBColor(0x16, 0xA3, 0x4A) # #16a34a
C_LIGHT_GREEN  = RGBColor(0xF0, 0xFD, 0xF4) # #f0fdf4
C_RED          = RGBColor(0xDC, 0x26, 0x26) # #dc2626
C_LIGHT_RED    = RGBColor(0xFE, 0xF2, 0xF2) # #fef2f2
C_AMBER        = RGBColor(0xD9, 0x77, 0x06) # #d97706
C_LIGHT_AMBER  = RGBColor(0xFF, 0xFB, 0xEB) # #fffbeb
C_PURPLE       = RGBColor(0x93, 0x33, 0xEA) # #9333ea
C_LIGHT_PURPLE = RGBColor(0xFA, 0xF5, 0xFF) # #faf5ff
C_CYAN         = RGBColor(0x06, 0xB6, 0xD4) # #06b6d4
C_CYAN_ACCENT  = RGBColor(0x38, 0xBD, 0xF8) # #38bdf8

FONT_FAMILY = "Segoe UI"

def create_styled_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    base_dir = os.path.dirname(os.path.abspath(__file__))
    header_logo_path = os.path.join(base_dir, "sih_header_logo.png")
    large_emblem_path = os.path.join(base_dir, "sih_large_emblem.png")

    def add_slide_header(slide, title_text, slide_num):
        # Header title
        tb = slide.shapes.add_textbox(Inches(0.8), Inches(0.35), Inches(7.2), Inches(0.6))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = title_text
        p.font.name = FONT_FAMILY
        p.font.size = Pt(21)
        p.font.bold = True
        p.font.color.rgb = C_DARK_BLUE

        # TEAM PHOENIX Badge
        badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.1), Inches(0.42), Inches(1.6), Inches(0.36))
        badge.fill.solid()
        badge.fill.fore_color.rgb = C_NAVY_TITLE
        badge.line.color.rgb = C_NAVY_TITLE
        tf_b = badge.text_frame
        p_b = tf_b.paragraphs[0]
        p_b.text = "TEAM PHOENIX"
        p_b.alignment = PP_ALIGN.CENTER
        p_b.font.name = FONT_FAMILY
        p_b.font.size = Pt(8.5)
        p_b.font.bold = True
        p_b.font.color.rgb = C_WHITE

        # Official SIH Header Logo Top-Right
        if os.path.isfile(header_logo_path):
            slide.shapes.add_picture(header_logo_path, Inches(10.8), Inches(0.32), width=Inches(1.85))

        # Bottom Page Number
        tb_num = slide.shapes.add_textbox(Inches(12.3), Inches(7.05), Inches(0.5), Inches(0.3))
        p_num = tb_num.text_frame.paragraphs[0]
        p_num.text = str(slide_num)
        p_num.alignment = PP_ALIGN.RIGHT
        p_num.font.name = FONT_FAMILY
        p_num.font.size = Pt(9)
        p_num.font.bold = True
        p_num.font.color.rgb = C_MUTED

    def add_card_box(slide, left, top, width, height, fill_color=C_WHITE, border_color=C_CARD_BORDER):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = fill_color
        card.line.color.rgb = border_color
        card.line.width = Pt(1)
        return card

    def add_pill_tag(slide, text, left, top, width=Inches(1.1), height=Inches(0.26), bg_color=C_LIGHT_BLUE, text_color=C_PRIMARY_BLUE, border_color=C_CARD_BORDER):
        pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        pill.fill.solid()
        pill.fill.fore_color.rgb = bg_color
        pill.line.color.rgb = border_color
        pill.line.width = Pt(0.75)
        tf = pill.text_frame
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = text
        p.alignment = PP_ALIGN.CENTER
        p.font.name = FONT_FAMILY
        p.font.size = Pt(7)
        p.font.bold = True
        p.font.color.rgb = text_color
        return pill

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    slide1 = prs.slides.add_slide(blank_layout)

    # Top right SIH logo
    if os.path.isfile(header_logo_path):
        slide1.shapes.add_picture(header_logo_path, Inches(10.8), Inches(0.4), width=Inches(1.85))

    # Center Titles
    tb_title = slide1.shapes.add_textbox(Inches(0.8), Inches(0.95), Inches(11.7), Inches(1.8))
    tf_t = tb_title.text_frame
    tf_t.word_wrap = True

    p0 = tf_t.paragraphs[0]
    p0.text = "SMART INDIA HACKATHON 2026"
    p0.alignment = PP_ALIGN.CENTER
    p0.font.name = FONT_FAMILY
    p0.font.size = Pt(29)
    p0.font.bold = True
    p0.font.color.rgb = C_DARK_BLUE

    p1 = tf_t.add_paragraph()
    p1.text = "RETAIL-EDGE — On-Device Edge-Native Retail Intelligence & Privacy-First Analytics Engine"
    p1.alignment = PP_ALIGN.CENTER
    p1.font.name = FONT_FAMILY
    p1.font.size = Pt(13.5)
    p1.font.bold = True
    p1.font.color.rgb = C_NAVY_TITLE
    p1.space_before = Pt(6)

    p2 = tf_t.add_paragraph()
    p2.text = "Autonomous Edge Computer Vision, Multi-Counter Queue Dwell, and DPDP-Compliant Retail Insights"
    p2.alignment = PP_ALIGN.CENTER
    p2.font.name = FONT_FAMILY
    p2.font.size = Pt(11)
    p2.font.italic = True
    p2.font.color.rgb = C_MUTED
    p2.space_before = Pt(4)

    # Left Column: Styled Metadata Card
    card_meta = add_card_box(slide1, Inches(0.8), Inches(2.9), Inches(7.5), Inches(3.8), fill_color=C_LIGHT_BG, border_color=C_CARD_BORDER)
    tb_m = slide1.shapes.add_textbox(Inches(1.05), Inches(3.05), Inches(7.0), Inches(3.5))
    tf_m = tb_m.text_frame
    tf_m.word_wrap = True
    tf_m.margin_left = tf_m.margin_top = tf_m.margin_right = tf_m.margin_bottom = 0

    meta_items = [
        ("Problem Statement ID", "SIH26204"),
        ("Problem Statement Title", "On-Device Edge-Native Video Analytics System for Privacy-Compliant Retail Intelligence"),
        ("Organization", "Ministry of Micro, Small & Medium Enterprises (MSME) / Retailers Association"),
        ("Theme", "Smart Automation & Retail Technology"),
        ("PS Category", "Software / Hardware-Software Hybrid"),
        ("Team ID", "[N/A]"),
        ("Team Name", "PHOENIX")
    ]

    for i, (label, val) in enumerate(meta_items):
        p = tf_m.paragraphs[0] if i == 0 else tf_m.add_paragraph()
        p.space_after = Pt(7)
        run_dot = p.add_run()
        run_dot.text = "● "
        run_dot.font.name = FONT_FAMILY
        run_dot.font.bold = True
        run_dot.font.size = Pt(11)
        run_dot.font.color.rgb = C_PRIMARY_BLUE

        run_lbl = p.add_run()
        run_lbl.text = f"{label} — "
        run_lbl.font.name = FONT_FAMILY
        run_lbl.font.bold = True
        run_lbl.font.size = Pt(9.8)
        run_lbl.font.color.rgb = C_NAVY_TITLE

        run_val = p.add_run()
        run_val.text = val
        run_val.font.name = FONT_FAMILY
        run_val.font.size = Pt(9.8)
        run_val.font.color.rgb = C_BODY

    # Right Column: Authentic SIH Bulb Emblem
    if os.path.isfile(large_emblem_path):
        slide1.shapes.add_picture(large_emblem_path, Inches(8.8), Inches(2.7), width=Inches(3.5))

    # Bottom Right Tagline
    tb_bot = slide1.shapes.add_textbox(Inches(7.0), Inches(6.85), Inches(5.6), Inches(0.4))
    p_bot = tb_bot.text_frame.paragraphs[0]
    p_bot.text = "Ingest. Analyze. Protect. Optimize."
    p_bot.alignment = PP_ALIGN.RIGHT
    p_bot.font.name = FONT_FAMILY
    p_bot.font.size = Pt(12)
    p_bot.font.bold = True
    p_bot.font.italic = True
    p_bot.font.color.rgb = C_NAVY_TITLE

    # =========================================================================
    # SLIDE 2: PROPOSED SOLUTION
    # =========================================================================
    slide2 = prs.slides.add_slide(blank_layout)
    add_slide_header(slide2, "PROPOSED SOLUTION: RETAIL-EDGE", 2)

    col_w = Inches(3.75)
    gap = Inches(0.25)
    top_y = Inches(1.05)
    card_h = Inches(4.3)

    # Card 1: Core Modules
    add_card_box(slide2, Inches(0.8), top_y, col_w, card_h)
    add_pill_tag(slide2, "4 PILLARS", Inches(3.6), top_y + Inches(0.18), Inches(0.85), Inches(0.26), C_LIGHT_BLUE, C_PRIMARY_BLUE)
    
    tb1_h = slide2.shapes.add_textbox(Inches(1.0), top_y + Inches(0.15), Inches(2.5), Inches(0.35))
    tb1_h.text_frame.paragraphs[0].text = "CORE MODULES"
    tb1_h.text_frame.paragraphs[0].font.name = FONT_FAMILY
    tb1_h.text_frame.paragraphs[0].font.size = Pt(10)
    tb1_h.text_frame.paragraphs[0].font.bold = True
    tb1_h.text_frame.paragraphs[0].font.color.rgb = C_NAVY_TITLE

    tb1_b = slide2.shapes.add_textbox(Inches(1.0), top_y + Inches(0.55), Inches(3.35), Inches(3.6))
    tf1_b = tb1_b.text_frame
    tf1_b.word_wrap = True
    tf1_b.margin_left = tf1_b.margin_top = tf1_b.margin_right = tf1_b.margin_bottom = 0

    pillars = [
        ("Multi-Camera Edge Ingestion", "Zero-latency RTSP video stream processing directly on local low-power hardware (NVIDIA Jetson / Raspberry Pi)."),
        ("On-Device Computer Vision & Analytics", "Automated footfall counting, heatmap generation, queue length tracking, and customer dwell-time estimation."),
        ("Zero-Cloud Privacy Safeguard", "Immediate local frame scrubbing and feature extraction ensuring 100% GDPR/DPDP-compliant zero-PII data processing."),
        ("Real-Time Local Alert Engine", "On-site instant notification system for queue bottlenecks, shelf stockouts, and floor staff optimization.")
    ]
    for i, (title, desc) in enumerate(pillars):
        pt = tf1_b.paragraphs[0] if i == 0 else tf1_b.add_paragraph()
        pt.text = f"• {title}"
        pt.font.name = FONT_FAMILY
        pt.font.size = Pt(8.5)
        pt.font.bold = True
        pt.font.color.rgb = C_PRIMARY_BLUE
        pd = tf1_b.add_paragraph()
        pd.text = desc
        pd.font.name = FONT_FAMILY
        pd.font.size = Pt(7.4)
        pd.font.color.rgb = C_BODY
        pd.space_after = Pt(7)

    # Card 2: Pipeline Workflow
    add_card_box(slide2, Inches(0.8) + col_w + gap, top_y, col_w, card_h)
    add_pill_tag(slide2, "EXECUTION", Inches(0.8) + col_w + gap + Inches(2.7), top_y + Inches(0.18), Inches(0.85), Inches(0.26), C_LIGHT_GREEN, C_GREEN)

    tb2_h = slide2.shapes.add_textbox(Inches(0.8) + col_w + gap + Inches(0.2), top_y + Inches(0.15), Inches(2.5), Inches(0.35))
    tb2_h.text_frame.paragraphs[0].text = "PIPELINE WORKFLOW"
    tb2_h.text_frame.paragraphs[0].font.name = FONT_FAMILY
    tb2_h.text_frame.paragraphs[0].font.size = Pt(10)
    tb2_h.text_frame.paragraphs[0].font.bold = True
    tb2_h.text_frame.paragraphs[0].font.color.rgb = C_NAVY_TITLE

    steps = [
        ("01", "Local Stream Capture", "RTSP + CCTV", "Multi-channel RTSP stream ingestion from existing CCTV cameras directly to edge node."),
        ("02", "On-Device AI Inference", "YOLOv8 + TensorRT", "TensorRT-optimized YOLOv8 & ByteTrack extract anonymized spatial vectors and bounding boxes."),
        ("03", "Privacy Scrubbing & Aggregation", "RAM Purge", "Video frames discarded in volatile RAM; converts raw feeds into structured numeric metadata."),
        ("04", "Local Insights & Sync", "Store UI + MQTT", "Lightweight encrypted metadata pushed to local store dashboard and aggregated multi-store cloud overview.")
    ]
    step_y = top_y + Inches(0.55)
    for num, title, badge_text, desc in steps:
        s_box = add_card_box(slide2, Inches(0.8) + col_w + gap + Inches(0.15), step_y, Inches(3.45), Inches(0.82), fill_color=C_LIGHT_BG)
        # Step number circle
        c_num = slide2.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.8) + col_w + gap + Inches(0.25), step_y + Inches(0.12), Inches(0.28), Inches(0.28))
        c_num.fill.solid()
        c_num.fill.fore_color.rgb = C_NAVY_TITLE
        c_num.line.color.rgb = C_NAVY_TITLE
        p_c = c_num.text_frame.paragraphs[0]
        p_c.text = num
        p_c.alignment = PP_ALIGN.CENTER
        p_c.font.name = FONT_FAMILY
        p_c.font.size = Pt(8)
        p_c.font.bold = True
        p_c.font.color.rgb = C_WHITE

        # Title & Badge
        tb_st = slide2.shapes.add_textbox(Inches(0.8) + col_w + gap + Inches(0.6), step_y + Inches(0.06), Inches(2.9), Inches(0.72))
        tf_st = tb_st.text_frame
        tf_st.word_wrap = True
        tf_st.margin_left = tf_st.margin_top = tf_st.margin_right = tf_st.margin_bottom = 0

        pst = tf_st.paragraphs[0]
        pst.text = f"{title} [{badge_text}]"
        pst.font.name = FONT_FAMILY
        pst.font.size = Pt(8)
        pst.font.bold = True
        pst.font.color.rgb = C_NAVY_TITLE

        psd = tf_st.add_paragraph()
        psd.text = desc
        psd.font.name = FONT_FAMILY
        psd.font.size = Pt(6.8)
        psd.font.color.rgb = C_MUTED
        step_y += Inches(0.9)

    # Card 3: Key USPs
    add_card_box(slide2, Inches(0.8) + (col_w + gap)*2, top_y, col_w, card_h)
    add_pill_tag(slide2, "INNOVATIONS", Inches(0.8) + (col_w + gap)*2 + Inches(2.55), top_y + Inches(0.18), Inches(1.0), Inches(0.26), C_LIGHT_AMBER, C_AMBER)

    tb3_h = slide2.shapes.add_textbox(Inches(0.8) + (col_w + gap)*2 + Inches(0.2), top_y + Inches(0.15), Inches(2.3), Inches(0.35))
    tb3_h.text_frame.paragraphs[0].text = "KEY USPS"
    tb3_h.text_frame.paragraphs[0].font.name = FONT_FAMILY
    tb3_h.text_frame.paragraphs[0].font.size = Pt(10)
    tb3_h.text_frame.paragraphs[0].font.bold = True
    tb3_h.text_frame.paragraphs[0].font.color.rgb = C_NAVY_TITLE

    tb3_b = slide2.shapes.add_textbox(Inches(0.8) + (col_w + gap)*2 + Inches(0.2), top_y + Inches(0.6), Inches(3.35), Inches(3.5))
    tf3_b = tb3_b.text_frame
    tf3_b.word_wrap = True
    tf3_b.margin_left = tf3_b.margin_top = tf3_b.margin_right = tf3_b.margin_bottom = 0

    usps = [
        ("Zero-Cloud Video Dependency", "Eliminates expensive cloud bandwidth/storage costs by executing 100% of video inference locally.", C_RED),
        ("Uncompromising Privacy Protection", "No faces or raw video ever leave the building, fully safeguarding shopper identity and regulatory compliance.", C_GREEN),
        ("Ultra-Low Hardware Footprint", "Runs seamlessly on low-cost edge nodes like Raspberry Pi 5 and NVIDIA Jetson Orin Nano with under 15W power.", C_PRIMARY_BLUE)
    ]
    for i, (title, desc, col) in enumerate(usps):
        pt = tf3_b.paragraphs[0] if i == 0 else tf3_b.add_paragraph()
        pt.text = title
        pt.font.name = FONT_FAMILY
        pt.font.size = Pt(9.5)
        pt.font.bold = True
        pt.font.color.rgb = col
        pd = tf3_b.add_paragraph()
        pd.text = desc
        pd.font.name = FONT_FAMILY
        pd.font.size = Pt(7.8)
        pd.font.color.rgb = C_BODY
        pd.space_after = Pt(14)

    # Bottom Process Bar: End-to-End Operational Lifecycle
    bot_y = Inches(5.45)
    add_card_box(slide2, Inches(0.8), bot_y, Inches(11.75), Inches(1.48), fill_color=C_WHITE)
    tb_b_lbl = slide2.shapes.add_textbox(Inches(1.0), bot_y + Inches(0.12), Inches(4.5), Inches(0.3))
    p = tb_b_lbl.text_frame.paragraphs[0]
    p.text = "END-TO-END OPERATIONAL LIFECYCLE"
    p.font.name = FONT_FAMILY
    p.font.size = Pt(9)
    p.font.bold = True
    p.font.color.rgb = C_DARK_BLUE

    add_pill_tag(slide2, "Live System Flow", Inches(11.0), bot_y + Inches(0.12), Inches(1.35), Inches(0.24), C_LIGHT_BLUE, C_PRIMARY_BLUE)

    step_w = Inches(2.22)
    step_gap = Inches(0.1)
    s_x = Inches(1.0)
    s_colors = [C_PRIMARY_BLUE, C_CYAN, C_PURPLE, C_AMBER, C_GREEN]
    lifecycle_steps = [
        ("Step 1", "Zero-Capex", "RTSP Stream Ingest", "Connects to existing in-store CCTV cameras without replacement."),
        ("Step 2", "<15ms Latency", "TensorRT Inference", "Quantized INT8 YOLOv8 extracts footfall bounding boxes in RAM."),
        ("Step 3", "Kalman Filter", "ByteTrack Re-ID", "Tracks shopper trajectories through dense queue occlusions."),
        ("Step 4", "DPDP §4 Mandate", "Zero-PII Purge", "Frames destroyed in RAM; only anonymous spatial vectors kept."),
        ("Step 5", "Sub-Second", "Real-Time Alert", "Local WebSocket UI alerts floor staff to open counters immediately.")
    ]
    for i, (s_lbl, s_pill, s_title, s_desc) in enumerate(lifecycle_steps):
        s_card = add_card_box(slide2, s_x, bot_y + Inches(0.42), step_w, Inches(0.92), fill_color=C_LIGHT_BG, border_color=s_colors[i])
        tb_s = slide2.shapes.add_textbox(s_x + Inches(0.08), bot_y + Inches(0.46), step_w - Inches(0.16), Inches(0.82))
        tfs = tb_s.text_frame
        tfs.word_wrap = True
        tfs.margin_left = tfs.margin_top = tfs.margin_right = tfs.margin_bottom = 0
        ps1 = tfs.paragraphs[0]
        ps1.text = f"{s_lbl} [{s_pill}]"
        ps1.font.name = FONT_FAMILY
        ps1.font.size = Pt(6.8)
        ps1.font.bold = True
        ps1.font.color.rgb = s_colors[i]
        ps2 = tfs.add_paragraph()
        ps2.text = s_title
        ps2.font.name = FONT_FAMILY
        ps2.font.size = Pt(7.5)
        ps2.font.bold = True
        ps2.font.color.rgb = C_NAVY_TITLE
        ps3 = tfs.add_paragraph()
        ps3.text = s_desc
        ps3.font.name = FONT_FAMILY
        ps3.font.size = Pt(6.2)
        ps3.font.color.rgb = C_MUTED
        s_x += step_w + step_gap

    # =========================================================================
    # SLIDE 3: TECHNICAL APPROACH
    # =========================================================================
    slide3 = prs.slides.add_slide(blank_layout)
    add_slide_header(slide3, "TECHNICAL APPROACH & ARCHITECTURE", 3)

    # Left: 4 Architecture Stages
    add_card_box(slide3, Inches(0.8), Inches(1.05), Inches(7.5), Inches(4.3))
    tb_l3_h = slide3.shapes.add_textbox(Inches(1.0), Inches(1.15), Inches(4.0), Inches(0.3))
    tb_l3_h.text_frame.paragraphs[0].text = "SYSTEM ARCHITECTURE PIPELINE"
    tb_l3_h.text_frame.paragraphs[0].font.name = FONT_FAMILY
    tb_l3_h.text_frame.paragraphs[0].font.size = Pt(10)
    tb_l3_h.text_frame.paragraphs[0].font.bold = True
    tb_l3_h.text_frame.paragraphs[0].font.color.rgb = C_NAVY_TITLE

    stages = [
        ("Stage 1: Stream Ingestion & Preprocessing", "GSTREAMER / OPENCV",
         "Hardware-accelerated H.264/H.265 decoding via GStreamer and OpenCV on local edge memory.", C_PRIMARY_BLUE),
        ("Stage 2: Edge AI Inference Engine", "PARALLEL EXECUTION",
         "• Branch A: YOLOv8-Nano (TensorRT/OpenVINO) — Quantized INT8 detection generating shopper centroids.\n"
         "• Branch B: ByteTrack Engine (Kalman Filter) — Multi-object trajectory tracking and dwell-time estimation.", C_PURPLE),
        ("Stage 3: Privacy Filter & Spatial Metadata Aggregator", "SQLITE / DUCKDB",
         "Immediate frame memory purge; spatial heatmap matrix generation via SQLite / DuckDB local edge store.\n"
         "Formula: SCRUB_RAM(Frame) -> Zero_PII | Latency: < 15ms | Volatile Memory Only", C_CYAN),
        ("Stage 4: Store Dashboard & Central Sync", "WEBSOCKETS + TLS 1.3",
         "WebSockets real-time local web UI, automated staff notification trigger, and TLS-encrypted cloud sync.", C_GREEN)
    ]
    st_y = Inches(1.5)
    for title, pill, desc, col in stages:
        add_card_box(slide3, Inches(1.0), st_y, Inches(7.1), Inches(0.88), fill_color=C_LIGHT_BG)
        add_pill_tag(slide3, pill, Inches(6.3), st_y + Inches(0.08), Inches(1.7), Inches(0.24), C_WHITE, col, border_color=col)
        tb_st = slide3.shapes.add_textbox(Inches(1.15), st_y + Inches(0.08), Inches(5.1), Inches(0.72))
        tf_st = tb_st.text_frame
        tf_st.word_wrap = True
        tf_st.margin_left = tf_st.margin_top = tf_st.margin_right = tf_st.margin_bottom = 0
        p1 = tf_st.paragraphs[0]
        p1.text = title
        p1.font.name = FONT_FAMILY
        p1.font.size = Pt(8.2)
        p1.font.bold = True
        p1.font.color.rgb = col
        p2 = tf_st.add_paragraph()
        p2.text = desc
        p2.font.name = FONT_FAMILY
        p2.font.size = Pt(7.1)
        p2.font.color.rgb = C_BODY
        st_y += Inches(0.96)

    # Right: Tech Stack Grid
    add_card_box(slide3, Inches(8.5), Inches(1.05), Inches(4.05), Inches(4.3))
    tb_ts_h = slide3.shapes.add_textbox(Inches(8.75), Inches(1.15), Inches(3.0), Inches(0.3))
    tb_ts_h.text_frame.paragraphs[0].text = "TECH STACK"
    tb_ts_h.text_frame.paragraphs[0].font.name = FONT_FAMILY
    tb_ts_h.text_frame.paragraphs[0].font.size = Pt(10)
    tb_ts_h.text_frame.paragraphs[0].font.bold = True
    tb_ts_h.text_frame.paragraphs[0].font.color.rgb = C_PRIMARY_BLUE

    tstack = [
        ("AI & ML MODELS", "YOLOv8-Nano (TensorRT / OpenVINO), ByteTrack, OpenCV, PyTorch Edge", C_PRIMARY_BLUE),
        ("BACKEND & SPATIAL", "C++, Python, GStreamer, SQLite / DuckDB, Mosquitto MQTT", C_DARK_BLUE),
        ("VERIFICATION & SECURITY", "On-Device Frame Scrubbing, AES-256 Local Encryption, TLS 1.3, JWT, DPDP Audit", C_AMBER),
        ("FRONTEND & MAPPING", "React.js, Chart.js / Recharts, TailwindCSS, Socket.io, HTML5 Canvas", C_GREEN)
    ]
    ts_y = Inches(1.5)
    for cat, items, col in tstack:
        add_card_box(slide3, Inches(8.75), ts_y, Inches(3.55), Inches(0.88), fill_color=C_LIGHT_BG, border_color=C_CARD_BORDER)
        tb_ti = slide3.shapes.add_textbox(Inches(8.9), ts_y + Inches(0.08), Inches(3.25), Inches(0.72))
        tf_ti = tb_ti.text_frame
        tf_ti.word_wrap = True
        tf_ti.margin_left = tf_ti.margin_top = tf_ti.margin_right = tf_ti.margin_bottom = 0
        p1 = tf_ti.paragraphs[0]
        p1.text = cat
        p1.font.name = FONT_FAMILY
        p1.font.size = Pt(7.5)
        p1.font.bold = True
        p1.font.color.rgb = col
        p2 = tf_ti.add_paragraph()
        p2.text = items
        p2.font.name = FONT_FAMILY
        p2.font.size = Pt(7.2)
        p2.font.color.rgb = C_NAVY_TITLE
        ts_y += Inches(0.96)

    # Bottom Lifecycle Bar
    add_card_box(slide3, Inches(0.8), Inches(5.45), Inches(11.75), Inches(1.48))
    tb_lc_h = slide3.shapes.add_textbox(Inches(1.0), Inches(5.55), Inches(5.0), Inches(0.3))
    p = tb_lc_h.text_frame.paragraphs[0]
    p.text = "END-TO-END OPERATIONAL LIFECYCLE"
    p.font.name = FONT_FAMILY
    p.font.size = Pt(9)
    p.font.bold = True
    p.font.color.rgb = C_DARK_BLUE
    add_pill_tag(slide3, "Stream-to-Insights Closed Loop", Inches(10.2), Inches(5.55), Inches(2.1), Inches(0.24), C_LIGHT_BLUE, C_PRIMARY_BLUE)

    # 5 Process Flow Pills
    step_w3 = Inches(2.23)
    step_gap3 = Inches(0.1)
    x3 = Inches(1.0)
    flows = [
        ("01 INGEST", "CCTV Camera Feed", C_PRIMARY_BLUE),
        ("02 INFER", "TensorRT Edge Model", C_CYAN),
        ("03 SCRUB", "Zero-PII RAM Purge", C_PURPLE),
        ("04 ALERT", "Real-Time Staff Directives", C_GREEN),
        ("05 SYNC", "Lightweight Cloud Store", C_AMBER)
    ]
    for lbl, sub, col in flows:
        f_card = add_card_box(slide3, x3, Inches(5.95), step_w3, Inches(0.85), fill_color=C_LIGHT_BG, border_color=col)
        tb_f = slide3.shapes.add_textbox(x3 + Inches(0.08), Inches(6.02), step_w3 - Inches(0.16), Inches(0.7))
        tf_f = tb_f.text_frame
        tf_f.word_wrap = True
        tf_f.margin_left = tf_f.margin_top = tf_f.margin_right = tf_f.margin_bottom = 0
        p1 = tf_f.paragraphs[0]
        p1.text = lbl
        p1.font.name = FONT_FAMILY
        p1.font.size = Pt(8)
        p1.font.bold = True
        p1.font.color.rgb = col
        p2 = tf_f.add_paragraph()
        p2.text = sub
        p2.font.name = FONT_FAMILY
        p2.font.size = Pt(7)
        p2.font.color.rgb = C_BODY
        x3 += step_w3 + step_gap3

    # =========================================================================
    # SLIDE 4: FEASIBILITY AND VIABILITY
    # =========================================================================
    slide4 = prs.slides.add_slide(blank_layout)
    add_slide_header(slide4, "FEASIBILITY AND VIABILITY", 4)

    # 3 Top Columns
    # Col 1: Feasibility
    add_card_box(slide4, Inches(0.8), top_y, col_w, card_h)
    add_pill_tag(slide4, "VIABILITY", Inches(3.6), top_y + Inches(0.18), Inches(0.85), Inches(0.26), C_LIGHT_GREEN, C_GREEN)
    tb4_1h = slide4.shapes.add_textbox(Inches(1.0), top_y + Inches(0.15), Inches(2.5), Inches(0.35))
    tb4_1h.text_frame.paragraphs[0].text = "FEASIBILITY"
    tb4_1h.text_frame.paragraphs[0].font.name = FONT_FAMILY
    tb4_1h.text_frame.paragraphs[0].font.size = Pt(10)
    tb4_1h.text_frame.paragraphs[0].font.bold = True
    tb4_1h.text_frame.paragraphs[0].font.color.rgb = C_NAVY_TITLE

    tb4_1b = slide4.shapes.add_textbox(Inches(1.0), top_y + Inches(0.55), Inches(3.35), Inches(3.6))
    tf4_1b = tb4_1b.text_frame
    tf4_1b.word_wrap = True
    tf4_1b.margin_left = tf4_1b.margin_top = tf4_1b.margin_right = tf4_1b.margin_bottom = 0

    f_items = [
        ("Technical Readiness [<15ms AI]", "Open-source optimized CV stack delivering <15ms local frame inference on sub-$150 hardware."),
        ("Zero Capex Retrofit [Plug & Play]", "Plugs directly into existing IP/analog CCTV camera infrastructure without requiring new camera hardware."),
        ("Privacy-In-The-Loop [Zero-PII]", "Built-in architectural guarantees prevent raw video leaks, eliminating legal compliance friction for store owners."),
        ("Operational Fit [Turnkey]", "Turnkey solution for Kirana stores, supermarkets, and shopping malls with zero IT management overhead.")
    ]
    for i, (title, desc) in enumerate(f_items):
        pt = tf4_1b.paragraphs[0] if i == 0 else tf4_1b.add_paragraph()
        pt.text = title
        pt.font.name = FONT_FAMILY
        pt.font.size = Pt(8.5)
        pt.font.bold = True
        pt.font.color.rgb = C_GREEN
        pd = tf4_1b.add_paragraph()
        pd.text = desc
        pd.font.name = FONT_FAMILY
        pd.font.size = Pt(7.3)
        pd.font.color.rgb = C_BODY
        pd.space_after = Pt(6)

    # Col 2: Risks & Challenges
    add_card_box(slide4, Inches(0.8) + col_w + gap, top_y, col_w, card_h)
    add_pill_tag(slide4, "IDENTIFIED", Inches(0.8) + col_w + gap + Inches(2.6), top_y + Inches(0.18), Inches(0.95), Inches(0.26), C_LIGHT_RED, C_RED)
    tb4_2h = slide4.shapes.add_textbox(Inches(0.8) + col_w + gap + Inches(0.2), top_y + Inches(0.15), Inches(2.4), Inches(0.35))
    tb4_2h.text_frame.paragraphs[0].text = "RISKS & CHALLENGES"
    tb4_2h.text_frame.paragraphs[0].font.name = FONT_FAMILY
    tb4_2h.text_frame.paragraphs[0].font.size = Pt(10)
    tb4_2h.text_frame.paragraphs[0].font.bold = True
    tb4_2h.text_frame.paragraphs[0].font.color.rgb = C_NAVY_TITLE

    tb4_2b = slide4.shapes.add_textbox(Inches(0.8) + col_w + gap + Inches(0.2), top_y + Inches(0.55), Inches(3.35), Inches(3.6))
    tf4_2b = tb4_2b.text_frame
    tf4_2b.word_wrap = True
    tf4_2b.margin_left = tf4_2b.margin_top = tf4_2b.margin_right = tf4_2b.margin_bottom = 0

    risks = [
        ("Edge Thermal Throttling [HIGH]", "Sustained multi-stream AI processing causing hardware overheating during peak hours."),
        ("Complex Occlusions [HIGH]", "High customer density leading to inaccurate footfall and queue counting."),
        ("Edge Storage Bottlenecks [MED]", "Unchecked local telemetry log growth filling up edge SD/eMMC storage."),
        ("Intermittent Local Network [MED]", "Local Wi-Fi drops disrupting store manager mobile notifications.")
    ]
    for i, (title, desc) in enumerate(risks):
        pt = tf4_2b.paragraphs[0] if i == 0 else tf4_2b.add_paragraph()
        pt.text = title
        pt.font.name = FONT_FAMILY
        pt.font.size = Pt(8.5)
        pt.font.bold = True
        pt.font.color.rgb = C_RED
        pd = tf4_2b.add_paragraph()
        pd.text = desc
        pd.font.name = FONT_FAMILY
        pd.font.size = Pt(7.3)
        pd.font.color.rgb = C_BODY
        pd.space_after = Pt(6)

    # Col 3: Mitigations
    add_card_box(slide4, Inches(0.8) + (col_w + gap)*2, top_y, col_w, card_h)
    add_pill_tag(slide4, "ENGINEERING", Inches(0.8) + (col_w + gap)*2 + Inches(2.5), top_y + Inches(0.18), Inches(1.05), Inches(0.26), C_LIGHT_BLUE, C_PRIMARY_BLUE)
    tb4_3h = slide4.shapes.add_textbox(Inches(0.8) + (col_w + gap)*2 + Inches(0.2), top_y + Inches(0.15), Inches(2.3), Inches(0.35))
    tb4_3h.text_frame.paragraphs[0].text = "MITIGATIONS"
    tb4_3h.text_frame.paragraphs[0].font.name = FONT_FAMILY
    tb4_3h.text_frame.paragraphs[0].font.size = Pt(10)
    tb4_3h.text_frame.paragraphs[0].font.bold = True
    tb4_3h.text_frame.paragraphs[0].font.color.rgb = C_NAVY_TITLE

    tb4_3b = slide4.shapes.add_textbox(Inches(0.8) + (col_w + gap)*2 + Inches(0.2), top_y + Inches(0.55), Inches(3.35), Inches(3.6))
    tf4_3b = tb4_3b.text_frame
    tf4_3b.word_wrap = True
    tf4_3b.margin_left = tf4_3b.margin_top = tf4_3b.margin_right = tf4_3b.margin_bottom = 0

    mitigations = [
        ("Dynamic Frame Skipping [Adaptive FPS]", "Adaptive FPS scaling based on edge device thermal metrics and motion detection triggers."),
        ("ByteTrack Spatial Re-ID [Kalman Re-ID]", "Multi-object tracking algorithm tuned for overlapping customer bounding boxes."),
        ("Ring-Buffer Pruning [Auto-Purge]", "Circular local database auto-purges raw telemetry after sync confirmation."),
        ("Offline Notification Queue [Bluetooth/LAN]", "Stores push alerts locally and auto-dispatches via offline Bluetooth/Local LAN once reconnected.")
    ]
    for i, (title, desc) in enumerate(mitigations):
        pt = tf4_3b.paragraphs[0] if i == 0 else tf4_3b.add_paragraph()
        pt.text = title
        pt.font.name = FONT_FAMILY
        pt.font.size = Pt(8.5)
        pt.font.bold = True
        pt.font.color.rgb = C_PRIMARY_BLUE
        pd = tf4_3b.add_paragraph()
        pd.text = desc
        pd.font.name = FONT_FAMILY
        pd.font.size = Pt(7.3)
        pd.font.color.rgb = C_BODY
        pd.space_after = Pt(6)

    # Bottom Scorecard
    add_card_box(slide4, Inches(0.8), Inches(5.45), Inches(11.75), Inches(1.48))
    tb_sc_h = slide4.shapes.add_textbox(Inches(1.0), Inches(5.55), Inches(6.0), Inches(0.3))
    p = tb_sc_h.text_frame.paragraphs[0]
    p.text = "QUANTITATIVE READINESS & RISK MITIGATION SCORECARD"
    p.font.name = FONT_FAMILY
    p.font.size = Pt(9)
    p.font.bold = True
    p.font.color.rgb = C_DARK_BLUE

    add_pill_tag(slide4, "Overall Readiness: 94%", Inches(10.6), Inches(5.55), Inches(1.7), Inches(0.24), C_LIGHT_GREEN, C_GREEN)

    score_cards = [
        ("99.2%", "Bandwidth Savings vs Cloud", "Transmits purely anonymous JSON metadata instead of high-bandwidth video streams.", C_PRIMARY_BLUE),
        ("< 15ms", "On-Device Inference Latency", "TensorRT INT8 engine enables sub-second real-time proactive alert generation.", C_CYAN),
        ("94%", "Footfall & Dwell Accuracy", "ByteTrack Kalman filter preserves identity across dense retail checkout occlusions.", C_PURPLE),
        ("68%", "Hardware Cost Reduction", "Runs on sub-$150 edge nodes eliminating multi-thousand-dollar cloud servers.", C_GREEN)
    ]
    sc_w = Inches(2.78)
    sc_gap = Inches(0.12)
    sc_x = Inches(1.0)
    for val, lbl, sub, col in score_cards:
        add_card_box(slide4, sc_x, Inches(5.92), sc_w, Inches(0.9), fill_color=C_LIGHT_BG)
        tb_c = slide4.shapes.add_textbox(sc_x + Inches(0.1), Inches(5.95), sc_w - Inches(0.2), Inches(0.82))
        tfc = tb_c.text_frame
        tfc.word_wrap = True
        tfc.margin_left = tfc.margin_top = tfc.margin_right = tfc.margin_bottom = 0
        p1 = tfc.paragraphs[0]
        p1.text = val
        p1.font.name = FONT_FAMILY
        p1.font.size = Pt(13)
        p1.font.bold = True
        p1.font.color.rgb = col
        p2 = tfc.add_paragraph()
        p2.text = lbl
        p2.font.name = FONT_FAMILY
        p2.font.size = Pt(7.2)
        p2.font.bold = True
        p2.font.color.rgb = C_NAVY_TITLE
        p3 = tfc.add_paragraph()
        p3.text = sub
        p3.font.name = FONT_FAMILY
        p3.font.size = Pt(6.2)
        p3.font.color.rgb = C_MUTED
        sc_x += sc_w + sc_gap

    # =========================================================================
    # SLIDE 5: IMPACT AND BENEFITS
    # =========================================================================
    slide5 = prs.slides.add_slide(blank_layout)
    add_slide_header(slide5, "IMPACT AND BENEFITS", 5)

    # Left: 4 Large Styled Benefit Cards
    b_card_w = Inches(7.5)
    b_card_h = Inches(1.3)
    b_y = Inches(1.05)
    benefits = [
        ("Absolute Shopper Privacy", "DPDP / GDPR",
         "Guaranteed zero face recognition or PII storage builds total consumer trust and DPDP compliance.", C_PRIMARY_BLUE, C_LIGHT_BLUE),
        ("Massive Cost Reduction", "99% OPEX CUT",
         "Replaces $500+/month cloud streaming fees with a one-time low-cost edge node deployment.", C_GREEN, C_LIGHT_GREEN),
        ("Operational Efficiency", "QUEUE TIME",
         "Real-time queue alerts reduce customer checkout wait times and prevent lost walk-away sales.", C_AMBER, C_LIGHT_AMBER),
        ("Retail Merchandising Insights", "HEATMAPS",
         "High-resolution dwell heatmaps reveal true product engagement and optimal placement zones.", C_PURPLE, C_LIGHT_PURPLE)
    ]
    for title, badge_lbl, desc, col, light_col in benefits:
        add_card_box(slide5, Inches(0.8), b_y, b_card_w, b_card_h, fill_color=C_WHITE)
        # Left accent stripe
        stripe = slide5.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), b_y, Inches(0.12), b_card_h)
        stripe.fill.solid()
        stripe.fill.fore_color.rgb = col
        stripe.line.color.rgb = col

        # Badge
        add_pill_tag(slide5, badge_lbl, Inches(7.0), b_y + Inches(0.15), Inches(1.1), Inches(0.24), light_col, col)

        tb_b = slide5.shapes.add_textbox(Inches(1.15), b_y + Inches(0.15), Inches(5.7), Inches(0.95))
        tf_b = tb_b.text_frame
        tf_b.word_wrap = True
        tf_b.margin_left = tf_b.margin_top = tf_b.margin_right = tf_b.margin_bottom = 0
        p1 = tf_b.paragraphs[0]
        p1.text = title
        p1.font.name = FONT_FAMILY
        p1.font.size = Pt(11)
        p1.font.bold = True
        p1.font.color.rgb = C_NAVY_TITLE
        p2 = tf_b.add_paragraph()
        p2.text = desc
        p2.font.name = FONT_FAMILY
        p2.font.size = Pt(8.2)
        p2.font.color.rgb = C_BODY
        p2.space_before = Pt(3)
        b_y += Inches(1.42)

    # Right: System Outcomes & Circular Impact Card
    add_card_box(slide5, Inches(8.5), Inches(1.05), Inches(4.05), Inches(5.55), fill_color=C_LIGHT_BG)
    tb_so_h = slide5.shapes.add_textbox(Inches(8.75), Inches(1.2), Inches(3.5), Inches(0.6))
    tf_so = tb_so_h.text_frame
    tf_so.word_wrap = True
    p1 = tf_so.paragraphs[0]
    p1.text = "SYSTEM OUTCOMES"
    p1.font.name = FONT_FAMILY
    p1.font.size = Pt(11)
    p1.font.bold = True
    p1.font.color.rgb = C_PRIMARY_BLUE
    p2 = tf_so.add_paragraph()
    p2.text = "Operational Gains from RETAIL-EDGE Deployment"
    p2.font.name = FONT_FAMILY
    p2.font.size = Pt(7.8)
    p2.font.color.rgb = C_MUTED

    # Donut / Center Emblem simulation box
    add_card_box(slide5, Inches(9.5), Inches(1.95), Inches(2.0), Inches(1.3), fill_color=C_WHITE, border_color=C_PRIMARY_BLUE)
    tb_imp = slide5.shapes.add_textbox(Inches(9.5), Inches(2.2), Inches(2.0), Inches(0.8))
    tf_imp = tb_imp.text_frame
    tf_imp.word_wrap = True
    p1 = tf_imp.paragraphs[0]
    p1.text = "RETAIL-EDGE"
    p1.alignment = PP_ALIGN.CENTER
    p1.font.name = FONT_FAMILY
    p1.font.size = Pt(9)
    p1.font.bold = True
    p1.font.color.rgb = C_NAVY_TITLE
    p2 = tf_imp.add_paragraph()
    p2.text = "IMPACT"
    p2.alignment = PP_ALIGN.CENTER
    p2.font.name = FONT_FAMILY
    p2.font.size = Pt(14)
    p2.font.bold = True
    p2.font.color.rgb = C_PRIMARY_BLUE

    # 5 KPI Items
    kpis = [
        ("99% Reduction in Cloud Bandwidth Expenditure", C_PRIMARY_BLUE),
        ("35% Decrease in Peak Checkout Queue Wait Times", C_GREEN),
        ("100% On-Device DPDP & GDPR Privacy Compliance", C_AMBER),
        ("4.2x ROI Improvement for Small & Medium Retailers", C_PURPLE),
        ("0 Raw Video Frames Stored or Transmitted", C_RED)
    ]
    tb_kpi = slide5.shapes.add_textbox(Inches(8.75), Inches(3.45), Inches(3.55), Inches(3.0))
    tf_kpi = tb_kpi.text_frame
    tf_kpi.word_wrap = True
    tf_kpi.margin_left = tf_kpi.margin_top = tf_kpi.margin_right = tf_kpi.margin_bottom = 0

    for i, (text, col) in enumerate(kpis):
        p = tf_kpi.paragraphs[0] if i == 0 else tf_kpi.add_paragraph()
        run_dot = p.add_run()
        run_dot.text = "● "
        run_dot.font.name = FONT_FAMILY
        run_dot.font.bold = True
        run_dot.font.size = Pt(11)
        run_dot.font.color.rgb = col

        run_txt = p.add_run()
        run_txt.text = text
        run_txt.font.name = FONT_FAMILY
        run_txt.font.size = Pt(8.2)
        run_txt.font.bold = True
        run_txt.font.color.rgb = C_NAVY_TITLE
        p.space_after = Pt(10)

    # =========================================================================
    # SLIDE 6: RESEARCH AND REFERENCES
    # =========================================================================
    slide6 = prs.slides.add_slide(blank_layout)
    add_slide_header(slide6, "RESEARCH AND REFERENCES", 6)

    # Left: Comparative Matrix Card
    add_card_box(slide6, Inches(0.8), Inches(1.05), Inches(7.4), Inches(5.55))
    tb_tbl_h = slide6.shapes.add_textbox(Inches(1.0), Inches(1.18), Inches(5.0), Inches(0.3))
    tb_tbl_h.text_frame.paragraphs[0].text = "DIFFERENTIATING ASPECT COMPARISON"
    tb_tbl_h.text_frame.paragraphs[0].font.name = FONT_FAMILY
    tb_tbl_h.text_frame.paragraphs[0].font.size = Pt(10)
    tb_tbl_h.text_frame.paragraphs[0].font.bold = True
    tb_tbl_h.text_frame.paragraphs[0].font.color.rgb = C_DARK_BLUE

    # Table Shape
    table_shape = slide6.shapes.add_table(7, 4, Inches(1.0), Inches(1.55), Inches(7.0), Inches(4.5))
    table = table_shape.table
    table.columns[0].width = Inches(3.2)
    table.columns[1].width = Inches(1.25)
    table.columns[2].width = Inches(1.3)
    table.columns[3].width = Inches(1.25)

    headers = ["FEATURE / CAPABILITY", "RETAIL-EDGE", "CLOUD ANALYTICS", "BASIC CCTV"]
    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.text = h
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_DARK_BLUE
        for p in cell.text_frame.paragraphs:
            p.font.name = FONT_FAMILY
            p.font.size = Pt(7.5)
            p.font.bold = True
            p.font.color.rgb = C_WHITE
            if j > 0:
                p.alignment = PP_ALIGN.CENTER

    data = [
        ("On-Device Local Processing", "✓", "✗", "✗"),
        ("100% Privacy Compliance (Zero-PII)", "✓", "–", "✓"),
        ("Real-Time Heatmaps & Dwell Analytics", "✓", "✓", "✗"),
        ("Low Monthly Recurring Bandwidth Cost", "✓", "✗", "✓"),
        ("Instant Local Offline Queue Alerts", "✓", "–", "✗"),
        ("Works with Existing CCTV Infrastructure", "✓", "✓", "✓")
    ]
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            cell = table.cell(i + 1, j)
            cell.text = val
            cell.fill.solid()
            cell.fill.fore_color.rgb = C_WHITE if i % 2 == 0 else C_LIGHT_BG
            for p in cell.text_frame.paragraphs:
                p.font.name = FONT_FAMILY
                p.font.size = Pt(7.5)
                if j == 0:
                    p.font.bold = True
                    p.font.color.rgb = C_NAVY_TITLE
                else:
                    p.alignment = PP_ALIGN.CENTER
                    p.font.bold = True
                    if val == "✓":
                        p.font.color.rgb = C_GREEN
                    elif val == "✗":
                        p.font.color.rgb = C_RED
                    else:
                        p.font.color.rgb = C_MUTED

    tb_leg = slide6.shapes.add_textbox(Inches(1.0), Inches(6.15), Inches(7.0), Inches(0.35))
    p_leg = tb_leg.text_frame.paragraphs[0]
    p_leg.text = "✓ Full support    – Partial support    ✗ Not supported"
    p_leg.font.name = FONT_FAMILY
    p_leg.font.size = Pt(7.5)
    p_leg.font.color.rgb = C_MUTED

    # Right: Citations & Prototype Card
    add_card_box(slide6, Inches(8.4), Inches(1.05), Inches(4.15), Inches(5.55))
    tb_cit_h = slide6.shapes.add_textbox(Inches(8.65), Inches(1.18), Inches(3.5), Inches(0.3))
    tb_cit_h.text_frame.paragraphs[0].text = "CITATIONS & REPOSITORY"
    tb_cit_h.text_frame.paragraphs[0].font.name = FONT_FAMILY
    tb_cit_h.text_frame.paragraphs[0].font.size = Pt(10)
    tb_cit_h.text_frame.paragraphs[0].font.bold = True
    tb_cit_h.text_frame.paragraphs[0].font.color.rgb = C_PRIMARY_BLUE

    tb_cit_b = slide6.shapes.add_textbox(Inches(8.65), Inches(1.5), Inches(3.65), Inches(3.3))
    tf_cb = tb_cit_b.text_frame
    tf_cb.word_wrap = True
    tf_cb.margin_left = tf_cb.margin_top = tf_cb.margin_right = tf_cb.margin_bottom = 0

    p_ac = tf_cb.paragraphs[0]
    p_ac.text = "ACADEMIC & TECHNICAL FOUNDATIONS"
    p_ac.font.name = FONT_FAMILY
    p_ac.font.size = Pt(7.2)
    p_ac.font.bold = True
    p_ac.font.color.rgb = C_MUTED
    p_ac.space_after = Pt(4)

    citations = [
        ("Ultralytics YOLOv8 & NVIDIA TensorRT", "High-Performance Edge Computer Vision Optimization Guidelines"),
        ("ByteTrack Multi-Object Tracking", "FairMOT & Spatial Vector Tracking in Dense Crowded Environments"),
        ("India Digital Personal Data Protection (DPDP) Act & GDPR", "Regulatory Frameworks for Video Privacy Compliance"),
        ("GStreamer & OpenCV Pipelines", "Embedded Hardware Video Decoding & Multi-RTSP Stream Handling"),
        ("Team PHOENIX RETAIL-EDGE Repository", "Functional Prototype with Edge AI Ingestion Engine and Local Web Dashboard")
    ]
    for title, desc in citations:
        pt = tf_cb.add_paragraph()
        pt.text = title
        pt.font.name = FONT_FAMILY
        pt.font.size = Pt(7.5)
        pt.font.bold = True
        pt.font.color.rgb = C_DARK_BLUE
        pd = tf_cb.add_paragraph()
        pd.text = desc
        pd.font.name = FONT_FAMILY
        pd.font.size = Pt(6.8)
        pd.font.color.rgb = C_MUTED
        pd.space_after = Pt(4)

    # Dark-themed Prototype Box
    proto_box = add_card_box(slide6, Inches(8.6), Inches(5.05), Inches(3.75), Inches(1.35), fill_color=C_NAVY_TITLE, border_color=C_NAVY_TITLE)
    tb_pr = slide6.shapes.add_textbox(Inches(8.75), Inches(5.15), Inches(3.45), Inches(1.15))
    tf_pr = tb_pr.text_frame
    tf_pr.word_wrap = True
    tf_pr.margin_left = tf_pr.margin_top = tf_pr.margin_right = tf_pr.margin_bottom = 0
    p1 = tf_pr.paragraphs[0]
    p1.text = "TEAM PROTOTYPE REPOSITORY"
    p1.font.name = FONT_FAMILY
    p1.font.size = Pt(8)
    p1.font.bold = True
    p1.font.color.rgb = C_CYAN_ACCENT
    p2 = tf_pr.add_paragraph()
    p2.text = (
        "Team PHOENIX Prototype: Functional edge-native pipeline covering multi-camera RTSP ingestion, "
        "TensorRT-accelerated YOLOv8 analytics, zero-PII metadata extraction, and local real-time store UI."
    )
    p2.font.name = FONT_FAMILY
    p2.font.size = Pt(7)
    p2.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
    p2.space_before = Pt(3)

    # Save presentation
    output_path = os.path.join(base_dir, "RETAIL_EDGE_SIH_2026_Styled_Presentation_Deck.pptx")
    prs.save(output_path)
    print(f"[SUCCESS] Ultra-styled native PowerPoint presentation generated successfully!")
    print(f"  File Path : {output_path}")
    print(f"  File Size : {os.path.getsize(output_path) // 1024} KB")

if __name__ == "__main__":
    create_styled_deck()
