"""
Generates the 6-slide Smart India Hackathon presentation deck for RETAIL-EDGE
using the EXACT extracted SIH logo and emblem from the original template PDF.
Replicates the exact layout, card containers, color scheme, badges, icons, and typography.
"""

import os
import base64
import subprocess
import sys
import time

def get_base64_image(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    header_logo_path = os.path.join(base_dir, "sih_header_logo.png")
    large_emblem_path = os.path.join(base_dir, "sih_large_emblem.png")

    if not os.path.isfile(header_logo_path) or not os.path.isfile(large_emblem_path):
        print("[ERROR] Missing extracted logo assets.")
        sys.exit(1)

    header_logo_b64 = get_base64_image(header_logo_path)
    large_emblem_b64 = get_base64_image(large_emblem_path)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>RETAIL-EDGE — Smart India Hackathon 2026 Presentation Deck</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
  @page {{
    size: 297mm 210mm; /* A4 Landscape */
    margin: 0;
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    color: #1e293b;
    background: #ffffff;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}

  .slide {{
    width: 297mm;
    height: 210mm;
    page-break-after: always;
    position: relative;
    background: #ffffff;
    padding: 18mm 24mm 14mm 24mm;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  /* Top Right SIH Header Logo on ALL slides */
  .sih-corner-logo {{
    position: absolute;
    top: 13mm;
    right: 22mm;
    height: 48px;
    width: auto;
    z-index: 20;
    object-fit: contain;
  }}

  .slide-title-bg {{
    background: #ffffff;
  }}

  .team-phoenix-badge {{
    background: #0f172a;
    color: #ffffff;
    font-size: 8pt;
    font-weight: 800;
    padding: 5px 14px;
    border-radius: 999px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }}

  .slide-header-row {{
    display: flex;
    align-items: center;
    gap: 14px;
    margin-bottom: 12px;
  }}

  .slide-main-title {{
    font-size: 20pt;
    font-weight: 900;
    color: #1e3a8a;
    letter-spacing: -0.01em;
  }}

  /* Slide 1 Elements */
  .title-hero-block {{
    text-align: center;
    margin-top: 10mm;
  }}

  .title-main-h1 {{
    font-size: 29pt;
    font-weight: 900;
    color: #1e3a8a;
    letter-spacing: -0.02em;
    margin-bottom: 6px;
  }}

  .title-sub-h2 {{
    font-size: 13.5pt;
    font-weight: 800;
    color: #0f172a;
    margin-bottom: 4px;
  }}

  .title-italic-tag {{
    font-size: 10.5pt;
    color: #64748b;
    font-style: italic;
    font-weight: 500;
  }}

  .title-meta-grid {{
    display: grid;
    grid-template-columns: 1.25fr 1fr;
    gap: 20px;
    align-items: center;
    margin-top: 6mm;
    padding: 0 6mm;
  }}

  .title-bullets {{
    display: flex;
    flex-direction: column;
    gap: 10px;
    font-size: 9.8pt;
    line-height: 1.4;
  }}

  .title-bullets .bullet-item {{
    display: flex;
    align-items: flex-start;
    gap: 10px;
  }}

  .title-bullets .bullet-dot {{
    color: #2563eb;
    font-size: 12pt;
    line-height: 1;
    margin-top: 2px;
  }}

  .title-bullets strong {{
    color: #0f172a;
    font-weight: 800;
  }}

  .title-bulb-container {{
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
  }}

  .title-emblem-img {{
    height: 245px;
    width: auto;
    object-fit: contain;
  }}

  .title-bottom-tagline {{
    text-align: right;
    font-size: 11pt;
    font-style: italic;
    font-weight: 800;
    color: #1e293b;
    letter-spacing: 0.02em;
    margin-top: 4px;
  }}

  /* Card Containers */
  .card {{
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 12px 14px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.02);
  }}

  .card-title-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
    padding-bottom: 6px;
    border-bottom: 1px solid #f1f5f9;
  }}

  .card-h3 {{
    font-size: 9pt;
    font-weight: 800;
    color: #0f172a;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    display: flex;
    align-items: center;
    gap: 7px;
  }}

  .pill-tag {{
    font-size: 7pt;
    font-weight: 800;
    padding: 2px 7px;
    border-radius: 4px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-family: 'JetBrains Mono', monospace;
  }}
  .pill-blue {{ background: #eff6ff; color: #2563eb; border: 1px solid #bfdbfe; }}
  .pill-green {{ background: #f0fdf4; color: #16a34a; border: 1px solid #bbf7d0; }}
  .pill-amber {{ background: #fffbeb; color: #d97706; border: 1px solid #fde68a; }}
  .pill-purple {{ background: #faf5ff; color: #9333ea; border: 1px solid #e9d5ff; }}

  /* Slide 2: 3-Column Layout */
  .grid-3col {{
    display: grid;
    grid-template-columns: 1.15fr 1.25fr 1.1fr;
    gap: 12px;
    flex: 1;
    margin-bottom: 10px;
  }}

  .pillar-list {{
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}

  .pillar-item {{
    display: flex;
    gap: 9px;
    align-items: flex-start;
  }}

  .pillar-icon {{
    width: 26px;
    height: 26px;
    border-radius: 6px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    margin-top: 2px;
  }}
  .picon-blue {{ background: #eff6ff; color: #2563eb; }}
  .picon-purple {{ background: #faf5ff; color: #9333ea; }}
  .picon-teal {{ background: #ecfeff; color: #0891b2; }}
  .picon-green {{ background: #f0fdf4; color: #16a34a; }}

  .pillar-text h4 {{
    font-size: 8pt;
    font-weight: 800;
    color: #0f172a;
    margin-bottom: 2px;
  }}
  .pillar-text p {{
    font-size: 7.2pt;
    color: #475569;
    line-height: 1.35;
  }}

  /* Pipeline Workflow Vertical */
  .pipeline-flow {{
    display: flex;
    flex-direction: column;
    gap: 6px;
  }}

  .pipe-step {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 6px 10px;
  }}

  .pipe-left {{
    display: flex;
    align-items: center;
    gap: 8px;
  }}

  .pipe-num {{
    background: #0f172a;
    color: #ffffff;
    font-size: 7.5pt;
    font-weight: 800;
    width: 20px;
    height: 20px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: 'JetBrains Mono', monospace;
  }}

  .pipe-title {{
    font-size: 7.5pt;
    font-weight: 800;
    color: #0f172a;
  }}
  .pipe-sub {{
    font-size: 6.8pt;
    color: #64748b;
    line-height: 1.25;
  }}

  .pipe-arrow {{
    text-align: center;
    color: #94a3b8;
    font-size: 9pt;
    line-height: 1;
    margin: -3px 0;
  }}

  .usp-item {{
    margin-bottom: 9px;
  }}
  .usp-item:last-child {{ margin-bottom: 0; }}
  .usp-title {{
    font-size: 8pt;
    font-weight: 800;
    margin-bottom: 2px;
  }}
  .usp-red {{ color: #dc2626; }}
  .usp-green {{ color: #16a34a; }}
  .usp-blue {{ color: #2563eb; }}
  .usp-desc {{
    font-size: 7.2pt;
    color: #475569;
    line-height: 1.35;
  }}

  /* Bottom Process Strip */
  .bottom-strip {{
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 8px 12px;
  }}

  .strip-title-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 6px;
  }}

  .strip-steps-grid {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 8px;
  }}

  .strip-step-card {{
    border-radius: 5px;
    padding: 6px 8px;
    border-left: 3px solid;
    background: #f8fafc;
  }}
  .sstep-1 {{ border-color: #2563eb; }}
  .sstep-2 {{ border-color: #06b6d4; }}
  .sstep-3 {{ border-color: #9333ea; }}
  .sstep-4 {{ border-color: #f59e0b; }}
  .sstep-5 {{ border-color: #10b981; }}

  .sstep-badge-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 3px;
  }}
  .sstep-label {{ font-size: 6.8pt; font-weight: 800; color: #0f172a; text-transform: uppercase; }}
  .sstep-pill {{ font-size: 6pt; font-weight: 700; color: #64748b; font-family: 'JetBrains Mono', monospace; }}
  .sstep-heading {{ font-size: 7.5pt; font-weight: 800; color: #0f172a; margin-bottom: 2px; }}
  .sstep-text {{ font-size: 6.5pt; color: #64748b; line-height: 1.25; }}

  /* Slide Footer */
  .slide-footer {{
    display: flex;
    justify-content: flex-end;
    font-size: 7.5pt;
    color: #94a3b8;
    font-family: 'JetBrains Mono', monospace;
    margin-top: 4px;
  }}

  /* Slide 3 Layout */
  .s3-grid {{
    display: grid;
    grid-template-columns: 1.75fr 1.15fr;
    gap: 12px;
    flex: 1;
    margin-bottom: 10px;
  }}

  .stage-box {{
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 7px 10px;
    margin-bottom: 6px;
  }}
  .stage-box:last-child {{ margin-bottom: 0; }}

  .stage-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 4px;
  }}
  .stage-title {{ font-size: 7.8pt; font-weight: 800; color: #0f172a; display: flex; align-items: center; gap: 6px; }}
  .stage-desc {{ font-size: 7pt; color: #475569; line-height: 1.35; }}

  .stage2-branches {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin-top: 4px;
  }}
  .branch-card {{
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 5px;
    padding: 5px 8px;
  }}
  .branch-title {{ font-size: 7pt; font-weight: 800; color: #0f172a; display: flex; justify-content: space-between; margin-bottom: 2px; }}
  .branch-text {{ font-size: 6.5pt; color: #64748b; line-height: 1.25; }}

  .formula-box {{
    background: #0f172a;
    color: #38bdf8;
    border-radius: 4px;
    padding: 4px 8px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 6.8pt;
    margin-top: 4px;
    display: flex;
    justify-content: space-between;
  }}

  .tech-stack-grid {{
    display: flex;
    flex-direction: column;
    gap: 7px;
  }}
  .ts-group h5 {{
    font-size: 6.8pt;
    font-weight: 800;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 4px;
  }}
  .ts-pills {{
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
  }}
  .ts-pill {{
    background: #f1f5f9;
    border: 1px solid #cbd5e1;
    color: #1e293b;
    padding: 3px 7px;
    border-radius: 4px;
    font-size: 6.5pt;
    font-weight: 700;
    font-family: 'JetBrains Mono', monospace;
  }}

  .lifecycle-bar {{
    display: flex;
    border-radius: 5px;
    overflow: hidden;
    margin-top: 6px;
    height: 22px;
  }}
  .lbar-step {{
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 6.8pt;
    font-weight: 800;
    color: #ffffff;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }}

  /* Slide 4 Layout */
  .s4-top-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 12px;
    flex: 1;
    margin-bottom: 10px;
  }}

  .risk-item {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 6px;
    padding-bottom: 5px;
    border-bottom: 1px solid #f8fafc;
  }}
  .risk-item:last-child {{ margin-bottom: 0; border: none; padding-bottom: 0; }}
  .risk-left h5 {{ font-size: 7.5pt; font-weight: 800; color: #0f172a; margin-bottom: 2px; }}
  .risk-left p {{ font-size: 6.8pt; color: #64748b; line-height: 1.25; }}
  .badge-high {{ background: #fef2f2; color: #ef4444; border: 1px solid #fca5a5; font-size: 6pt; font-weight: 800; padding: 2px 5px; border-radius: 3px; font-family: 'JetBrains Mono', monospace; }}
  .badge-med {{ background: #fffbeb; color: #f59e0b; border: 1px solid #fde68a; font-size: 6pt; font-weight: 800; padding: 2px 5px; border-radius: 3px; font-family: 'JetBrains Mono', monospace; }}

  .scorecard-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
  }}
  .score-card {{
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 8px 10px;
  }}
  .score-val {{
    font-size: 14pt;
    font-weight: 900;
    color: #2563eb;
    font-family: 'JetBrains Mono', monospace;
  }}
  .score-label {{
    font-size: 7pt;
    font-weight: 800;
    color: #0f172a;
    margin-top: 2px;
  }}
  .score-sub {{
    font-size: 6.2pt;
    color: #64748b;
    margin-top: 2px;
    line-height: 1.2;
  }}

  /* Slide 5 Layout */
  .s5-grid {{
    display: grid;
    grid-template-columns: 1.2fr 1fr;
    gap: 16px;
    flex: 1;
  }}
  .benefit-card-list {{
    display: flex;
    flex-direction: column;
    gap: 10px;
  }}
  .bcard {{
    display: flex;
    gap: 12px;
    align-items: center;
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 12px 14px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.02);
  }}
  .bcard-icon {{
    width: 38px;
    height: 38px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }}
  .bcard-content {{
    flex: 1;
  }}
  .bcard-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 3px;
  }}
  .bcard-title {{ font-size: 9pt; font-weight: 800; color: #0f172a; }}
  .bcard-desc {{ font-size: 7.5pt; color: #64748b; line-height: 1.35; }}

  /* Donut Chart */
  .donut-box {{
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 10px;
  }}
  .donut-svg-wrap {{
    position: relative;
    width: 130px;
    height: 130px;
    margin-bottom: 12px;
  }}
  .donut-center-text {{
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    text-align: center;
    font-size: 7.5pt;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.1;
  }}

  .kpi-legend-list {{
    display: flex;
    flex-direction: column;
    gap: 6px;
    width: 100%;
  }}
  .kpi-item {{
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 7.5pt;
    color: #334155;
    font-weight: 600;
  }}
  .kpi-dot {{
    width: 9px;
    height: 9px;
    border-radius: 50%;
    flex-shrink: 0;
  }}

  /* Slide 6 Layout */
  .s6-grid {{
    display: grid;
    grid-template-columns: 1.55fr 1fr;
    gap: 14px;
    flex: 1;
  }}

  .matrix-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 7.2pt;
    margin-top: 4px;
  }}
  .matrix-table th {{
    background: #1e3a8a;
    color: #ffffff;
    padding: 6px 8px;
    text-align: center;
    font-weight: 800;
    font-size: 6.8pt;
    letter-spacing: 0.04em;
  }}
  .matrix-table th:first-child {{ text-align: left; }}
  .matrix-table td {{
    padding: 5px 8px;
    border-bottom: 1px solid #e2e8f0;
    text-align: center;
    font-weight: 700;
  }}
  .matrix-table td:first-child {{ text-align: left; color: #1e293b; font-weight: 600; }}
  .check-green {{ color: #16a34a; font-size: 9pt; }}
  .cross-red {{ color: #dc2626; font-size: 9pt; }}
  .dash-gray {{ color: #94a3b8; font-size: 9pt; }}

  .ref-list {{
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 6px;
  }}
  .ref-item {{
    display: flex;
    flex-direction: column;
  }}
  .ref-title {{ font-size: 7.2pt; font-weight: 800; color: #1e3a8a; }}
  .ref-desc {{ font-size: 6.5pt; color: #64748b; line-height: 1.25; }}

  .team-proto-box {{
    background: #0f172a;
    color: #f8fafc;
    border-radius: 6px;
    padding: 10px 12px;
    margin-top: 10px;
  }}
  .team-proto-head {{
    font-size: 7.5pt;
    font-weight: 800;
    color: #38bdf8;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 4px;
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  .team-proto-desc {{
    font-size: 6.8pt;
    color: #cbd5e1;
    line-height: 1.35;
  }}
</style>
</head>
<body>

<!-- ========================================== -->
<!-- SLIDE 1: TITLE SLIDE                       -->
<!-- ========================================== -->
<div class="slide slide-title-bg">
  <!-- Exact SIH Top Right Logo -->
  <img class="sih-corner-logo" src="data:image/png;base64,{header_logo_b64}" alt="Smart India Hackathon 2026">

  <div class="title-hero-block">
    <h1 class="title-main-h1">SMART INDIA HACKATHON 2026</h1>
    <h2 class="title-sub-h2">RETAIL-EDGE — On-Device Edge-Native Retail Intelligence & Privacy-First Analytics Engine</h2>
    <div class="title-italic-tag">Autonomous Edge Computer Vision, Multi-Counter Queue Dwell, and DPDP-Compliant Retail Insights</div>
  </div>

  <div class="title-meta-grid">
    <div class="title-bullets">
      <div class="bullet-item">
        <span class="bullet-dot">●</span>
        <div><strong>Problem Statement ID</strong> — SIH26204</div>
      </div>
      <div class="bullet-item">
        <span class="bullet-dot">●</span>
        <div><strong>Problem Statement Title</strong> — On-Device Edge-Native Video Analytics System for Privacy-Compliant Retail Intelligence</div>
      </div>
      <div class="bullet-item">
        <span class="bullet-dot">●</span>
        <div><strong>Organization</strong> — Ministry of Micro, Small & Medium Enterprises (MSME) / Retailers Association</div>
      </div>
      <div class="bullet-item">
        <span class="bullet-dot">●</span>
        <div><strong>Theme</strong> — Smart Automation & Retail Technology</div>
      </div>
      <div class="bullet-item">
        <span class="bullet-dot">●</span>
        <div><strong>PS Category</strong> — Software / Hardware-Software Hybrid</div>
      </div>
      <div class="bullet-item">
        <span class="bullet-dot">●</span>
        <div><strong>Team ID</strong> — [N/A]</div>
      </div>
      <div class="bullet-item">
        <span class="bullet-dot">●</span>
        <div><strong>Team Name</strong> — PHOENIX</div>
      </div>
    </div>

    <div class="title-bulb-container">
      <!-- Exact Extracted SIH Brain-Bulb Emblem -->
      <img class="title-emblem-img" src="data:image/png;base64,{large_emblem_b64}" alt="SIH Brain Bulb Emblem">
    </div>
  </div>

  <div class="title-bottom-tagline">
    Ingest. Analyze. Protect. Optimize.
  </div>
</div>

<!-- ========================================== -->
<!-- SLIDE 2: PROPOSED SOLUTION                 -->
<!-- ========================================== -->
<div class="slide">
  <!-- Exact SIH Top Right Logo -->
  <img class="sih-corner-logo" src="data:image/png;base64,{header_logo_b64}" alt="Smart India Hackathon 2026">

  <div>
    <div class="slide-header-row">
      <h2 class="slide-main-title">PROPOSED SOLUTION: RETAIL-EDGE</h2>
      <div class="team-phoenix-badge">TEAM PHOENIX</div>
    </div>

    <div class="grid-3col">
      <!-- Column 1: Core Modules -->
      <div class="card">
        <div class="card-title-bar">
          <div class="card-h3">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#2563eb" stroke-width="2.5"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg>
            CORE MODULES
          </div>
          <span class="pill-tag pill-blue">4 PILLARS</span>
        </div>

        <div class="pillar-list">
          <div class="pillar-item">
            <div class="pillar-icon picon-blue">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M23 7l-7 5 7 5V7z"/><rect x="1" y="5" width="15" height="14" rx="2" ry="2"/></svg>
            </div>
            <div class="pillar-text">
              <h4>Multi-Camera Edge Ingestion</h4>
              <p>Zero-latency RTSP video stream processing directly on local low-power hardware (NVIDIA Jetson / Raspberry Pi).</p>
            </div>
          </div>

          <div class="pillar-item">
            <div class="pillar-icon picon-purple">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>
            </div>
            <div class="pillar-text">
              <h4>On-Device Computer Vision & Analytics</h4>
              <p>Automated footfall counting, heatmap generation, queue length tracking, and customer dwell-time estimation.</p>
            </div>
          </div>

          <div class="pillar-item">
            <div class="pillar-icon picon-teal">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
            </div>
            <div class="pillar-text">
              <h4>Zero-Cloud Privacy Safeguard</h4>
              <p>Immediate local frame scrubbing and feature extraction ensuring 100% GDPR/DPDP-compliant zero-PII data processing.</p>
            </div>
          </div>

          <div class="pillar-item">
            <div class="pillar-icon picon-green">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>
            </div>
            <div class="pillar-text">
              <h4>Real-Time Local Alert Engine</h4>
              <p>On-site instant notification system for queue bottlenecks, shelf stockouts, and floor staff optimization.</p>
            </div>
          </div>
        </div>
      </div>

      <!-- Column 2: Pipeline Workflow -->
      <div class="card">
        <div class="card-title-bar">
          <div class="card-h3">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="2.5"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/></svg>
            PIPELINE WORKFLOW
          </div>
          <span class="pill-tag pill-green">EXECUTION</span>
        </div>

        <div class="pipeline-flow">
          <div class="pipe-step">
            <div class="pipe-left">
              <div class="pipe-num">01</div>
              <div>
                <div class="pipe-title">Local Stream Capture</div>
                <div class="pipe-sub">Multi-channel RTSP stream ingestion from existing CCTV cameras to edge.</div>
              </div>
            </div>
            <span class="pill-tag pill-blue">RTSP + CCTV</span>
          </div>
          <div class="pipe-arrow">&darr;</div>

          <div class="pipe-step">
            <div class="pipe-left">
              <div class="pipe-num">02</div>
              <div>
                <div class="pipe-title">On-Device AI Inference</div>
                <div class="pipe-sub">TensorRT YOLOv8 & ByteTrack extract anonymized spatial vectors.</div>
              </div>
            </div>
            <span class="pill-tag pill-purple">YOLOv8 + TensorRT</span>
          </div>
          <div class="pipe-arrow">&darr;</div>

          <div class="pipe-step">
            <div class="pipe-left">
              <div class="pipe-num">03</div>
              <div>
                <div class="pipe-title">Privacy Scrubbing & Aggregation</div>
                <div class="pipe-sub">Frames discarded in volatile RAM; raw feeds to numeric metadata.</div>
              </div>
            </div>
            <span class="pill-tag pill-amber">RAM Purge</span>
          </div>
          <div class="pipe-arrow">&darr;</div>

          <div class="pipe-step">
            <div class="pipe-left">
              <div class="pipe-num">04</div>
              <div>
                <div class="pipe-title">Local Insights & Sync</div>
                <div class="pipe-sub">Lightweight encrypted metadata pushed to local UI and multi-store cloud.</div>
              </div>
            </div>
            <span class="pill-tag pill-green">Store UI + MQTT</span>
          </div>
        </div>
      </div>

      <!-- Column 3: Key USPs -->
      <div class="card">
        <div class="card-title-bar">
          <div class="card-h3">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2.5"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
            KEY USPS
          </div>
          <span class="pill-tag pill-amber">INNOVATIONS</span>
        </div>

        <div>
          <div class="usp-item">
            <div class="usp-title usp-red">Zero-Cloud Video Dependency</div>
            <div class="usp-desc">Eliminates expensive cloud bandwidth/storage costs by executing 100% of video inference locally.</div>
          </div>

          <div class="usp-item">
            <div class="usp-title usp-green">Uncompromising Privacy Protection</div>
            <div class="usp-desc">No faces or raw video ever leave the building, fully safeguarding shopper identity and regulatory compliance.</div>
          </div>

          <div class="usp-item">
            <div class="usp-title usp-blue">Ultra-Low Hardware Footprint</div>
            <div class="usp-desc">Runs seamlessly on low-cost edge nodes like Raspberry Pi 5 and NVIDIA Jetson Orin Nano with under 15W power.</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Bottom Strip: End-to-End Operational Lifecycle -->
    <div class="bottom-strip">
      <div class="strip-title-row">
        <div class="card-h3">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#2563eb" stroke-width="2.5"><path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/></svg>
          END-TO-END OPERATIONAL LIFECYCLE
        </div>
        <span class="pill-tag pill-blue">Live System Flow</span>
      </div>

      <div class="strip-steps-grid">
        <div class="strip-step-card sstep-1">
          <div class="sstep-badge-row">
            <span class="sstep-label">Step 1</span>
            <span class="sstep-pill">Zero-Capex</span>
          </div>
          <div class="sstep-heading">RTSP Stream Ingest</div>
          <div class="sstep-text">Connects directly to existing in-store IP/CCTV cameras without replacing hardware.</div>
        </div>

        <div class="strip-step-card sstep-2">
          <div class="sstep-badge-row">
            <span class="sstep-label">Step 2</span>
            <span class="sstep-pill">&lt;15ms Latency</span>
          </div>
          <div class="sstep-heading">TensorRT Inference</div>
          <div class="sstep-text">Quantized INT8 YOLOv8 model extracts footfall bounding boxes in volatile RAM.</div>
        </div>

        <div class="strip-step-card sstep-3">
          <div class="sstep-badge-row">
            <span class="sstep-label">Step 3</span>
            <span class="sstep-pill">Kalman Filter</span>
          </div>
          <div class="sstep-heading">ByteTrack Spatial Re-ID</div>
          <div class="sstep-text">Tracks shopper trajectories through dense queue occlusions without identity switching.</div>
        </div>

        <div class="strip-step-card sstep-4">
          <div class="sstep-badge-row">
            <span class="sstep-label">Step 4</span>
            <span class="sstep-pill">DPDP §4 Mandate</span>
          </div>
          <div class="sstep-heading">Zero-PII Frame Purge</div>
          <div class="sstep-text">Raw video frames are destroyed in RAM; only anonymous spatial vectors are retained.</div>
        </div>

        <div class="strip-step-card sstep-5">
          <div class="sstep-badge-row">
            <span class="sstep-label">Step 5</span>
            <span class="sstep-pill">Sub-Second</span>
          </div>
          <div class="sstep-heading">Real-Time Action Alert</div>
          <div class="sstep-text">Local WebSocket UI alerts floor staff to open counters or restock aisles immediately.</div>
        </div>
      </div>
    </div>
  </div>

  <div class="slide-footer">2</div>
</div>

<!-- ========================================== -->
<!-- SLIDE 3: TECHNICAL APPROACH                -->
<!-- ========================================== -->
<div class="slide">
  <!-- Exact SIH Top Right Logo -->
  <img class="sih-corner-logo" src="data:image/png;base64,{header_logo_b64}" alt="Smart India Hackathon 2026">

  <div>
    <div class="slide-header-row">
      <h2 class="slide-main-title">TECHNICAL APPROACH & ARCHITECTURE</h2>
      <div class="team-phoenix-badge">TEAM PHOENIX</div>
    </div>

    <div class="s3-grid">
      <!-- Left: 4 Stages -->
      <div>
        <div class="stage-box">
          <div class="stage-top">
            <div class="stage-title">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#2563eb" stroke-width="2.5"><path d="M23 7l-7 5 7 5V7z"/><rect x="1" y="5" width="15" height="14" rx="2" ry="2"/></svg>
              Stage 1: Stream Ingestion & Preprocessing
            </div>
            <span class="pill-tag pill-blue">GSTREAMER / OPENCV</span>
          </div>
          <div class="stage-desc">Hardware-accelerated H.264/H.265 decoding via GStreamer and OpenCV on local edge memory.</div>
        </div>

        <div class="stage-box">
          <div class="stage-top">
            <div class="stage-title">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#9333ea" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>
              Stage 2: Edge AI Inference Engine
            </div>
            <span class="pill-tag pill-purple">PARALLEL EXECUTION</span>
          </div>
          <div class="stage2-branches">
            <div class="branch-card">
              <div class="branch-title">
                <span>Branch A: YOLOv8-Nano</span>
                <span class="pill-tag pill-blue">TensorRT / OpenVINO</span>
              </div>
              <div class="branch-text">Quantized INT8 object detection generating shopper bounding boxes and spatial centroids.</div>
            </div>
            <div class="branch-card">
              <div class="branch-title">
                <span>Branch B: ByteTrack Engine</span>
                <span class="pill-tag pill-purple">Kalman Filter</span>
              </div>
              <div class="branch-text">Multi-object trajectory tracking, queue dwell-time measurement, and footfall heatmaps.</div>
            </div>
          </div>
        </div>

        <div class="stage-box">
          <div class="stage-top">
            <div class="stage-title">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" stroke-width="2.5"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
              Stage 3: Privacy Filter & Spatial Metadata Aggregator
            </div>
            <span class="pill-tag pill-blue">SQLITE / DUCKDB</span>
          </div>
          <div class="stage-desc">Immediate frame memory purge; spatial heatmap matrix generation via SQLite / DuckDB local edge store.</div>
          <div class="formula-box">
            <span>SCRUB_RAM(Frame) &rarr; Zero_PII</span>
            <span>Latency: &lt; 15ms | State: Volatile Memory Only</span>
          </div>
        </div>

        <div class="stage-box">
          <div class="stage-top">
            <div class="stage-title">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="2.5"><rect x="2" y="3" width="20" height="14" rx="2" ry="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>
              Stage 4: Store Dashboard & Central Sync
            </div>
            <span class="pill-tag pill-green">WEBSOCKETS + TLS 1.3</span>
          </div>
          <div class="stage-desc">WebSockets real-time local web UI, automated staff notification trigger, and TLS-encrypted cloud sync.</div>
        </div>
      </div>

      <!-- Right: Tech Stack Grid -->
      <div class="card">
        <div class="card-title-bar">
          <div class="card-h3">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#2563eb" stroke-width="2.5"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>
            TECH STACK
          </div>
        </div>

        <div class="tech-stack-grid">
          <div class="ts-group">
            <h5>AI & ML MODELS</h5>
            <div class="ts-pills">
              <span class="ts-pill">YOLOv8-Nano</span>
              <span class="ts-pill">TensorRT</span>
              <span class="ts-pill">OpenVINO</span>
              <span class="ts-pill">ByteTrack</span>
              <span class="ts-pill">PyTorch Edge</span>
            </div>
          </div>

          <div class="ts-group">
            <h5>BACKEND & SPATIAL</h5>
            <div class="ts-pills">
              <span class="ts-pill">C++</span>
              <span class="ts-pill">Python</span>
              <span class="ts-pill">GStreamer</span>
              <span class="ts-pill">SQLite / DuckDB</span>
              <span class="ts-pill">Mosquitto MQTT</span>
            </div>
          </div>

          <div class="ts-group">
            <h5>VERIFICATION & SECURITY</h5>
            <div class="ts-pills">
              <span class="ts-pill">Frame Scrubbing</span>
              <span class="ts-pill">AES-256</span>
              <span class="ts-pill">TLS 1.3</span>
              <span class="ts-pill">JWT</span>
              <span class="ts-pill">DPDP Audit</span>
            </div>
          </div>

          <div class="ts-group">
            <h5>FRONTEND & MAPPING</h5>
            <div class="ts-pills">
              <span class="ts-pill">React.js</span>
              <span class="ts-pill">Chart.js</span>
              <span class="ts-pill">TailwindCSS</span>
              <span class="ts-pill">Socket.io</span>
              <span class="ts-pill">HTML5 Canvas</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Bottom: End-to-End Operational Lifecycle Bar -->
    <div class="bottom-strip">
      <div class="strip-title-row">
        <div class="card-h3">END-TO-END OPERATIONAL LIFECYCLE</div>
        <span class="pill-tag pill-blue">Stream-to-Insights Closed Loop</span>
      </div>
      <div class="lifecycle-bar">
        <div class="lbar-step" style="background: #2563eb;">Ingest Stream</div>
        <div class="lbar-step" style="background: #0284c7;">Infer Locally</div>
        <div class="lbar-step" style="background: #7c3aed;">Scrub Frames</div>
        <div class="lbar-step" style="background: #16a34a;">Alert Staff</div>
        <div class="lbar-step" style="background: #ea580c;">Sync Telemetry</div>
      </div>
    </div>
  </div>

  <div class="slide-footer">3</div>
</div>

<!-- ========================================== -->
<!-- SLIDE 4: FEASIBILITY AND VIABILITY         -->
<!-- ========================================== -->
<div class="slide">
  <!-- Exact SIH Top Right Logo -->
  <img class="sih-corner-logo" src="data:image/png;base64,{header_logo_b64}" alt="Smart India Hackathon 2026">

  <div>
    <div class="slide-header-row">
      <h2 class="slide-main-title">FEASIBILITY AND VIABILITY</h2>
      <div class="team-phoenix-badge">TEAM PHOENIX</div>
    </div>

    <div class="s4-top-grid">
      <!-- Card 1: Feasibility -->
      <div class="card">
        <div class="card-title-bar">
          <div class="card-h3">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="2.5"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
            FEASIBILITY
          </div>
          <span class="pill-tag pill-green">VIABILITY</span>
        </div>

        <div class="pillar-list">
          <div>
            <div class="usp-title" style="display: flex; justify-content: space-between;">
              <span>Technical Readiness</span>
              <span class="pill-tag pill-green">&lt;15ms AI</span>
            </div>
            <div class="usp-desc">Open-source optimized CV stack delivering &lt;15ms local frame inference on sub-$150 hardware.</div>
          </div>

          <div>
            <div class="usp-title" style="display: flex; justify-content: space-between;">
              <span>Zero Capex Retrofit</span>
              <span class="pill-tag pill-blue">Plug & Play</span>
            </div>
            <div class="usp-desc">Plugs directly into existing IP/analog CCTV camera infrastructure without requiring new camera hardware.</div>
          </div>

          <div>
            <div class="usp-title" style="display: flex; justify-content: space-between;">
              <span>Privacy-In-The-Loop</span>
              <span class="pill-tag pill-purple">Zero-PII</span>
            </div>
            <div class="usp-desc">Built-in architectural guarantees prevent raw video leaks, eliminating legal compliance friction for store owners.</div>
          </div>

          <div>
            <div class="usp-title" style="display: flex; justify-content: space-between;">
              <span>Operational Fit</span>
              <span class="pill-tag pill-amber">Turnkey</span>
            </div>
            <div class="usp-desc">Turnkey solution for Kirana stores, supermarkets, and shopping malls with zero IT management overhead.</div>
          </div>
        </div>
      </div>

      <!-- Card 2: Risks & Challenges -->
      <div class="card">
        <div class="card-title-bar">
          <div class="card-h3">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#ef4444" stroke-width="2.5"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
            RISKS & CHALLENGES
          </div>
          <span class="pill-tag pill-amber">IDENTIFIED</span>
        </div>

        <div>
          <div class="risk-item">
            <div class="risk-left">
              <h5>Edge Thermal Throttling</h5>
              <p>Multi-stream AI processing causing hardware overheating during peak hours.</p>
            </div>
            <span class="badge-high">HIGH</span>
          </div>

          <div class="risk-item">
            <div class="risk-left">
              <h5>Complex Occlusions</h5>
              <p>High customer density leading to inaccurate footfall and queue counting.</p>
            </div>
            <span class="badge-high">HIGH</span>
          </div>

          <div class="risk-item">
            <div class="risk-left">
              <h5>Edge Storage Bottlenecks</h5>
              <p>Unchecked local telemetry log growth filling up edge SD/eMMC storage.</p>
            </div>
            <span class="badge-med">MED</span>
          </div>

          <div class="risk-item">
            <div class="risk-left">
              <h5>Intermittent Local Network</h5>
              <p>Local Wi-Fi drops disrupting store manager mobile notifications.</p>
            </div>
            <span class="badge-med">MED</span>
          </div>
        </div>
      </div>

      <!-- Card 3: Mitigations -->
      <div class="card">
        <div class="card-title-bar">
          <div class="card-h3">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#2563eb" stroke-width="2.5"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
            MITIGATIONS
          </div>
          <span class="pill-tag pill-blue">ENGINEERING</span>
        </div>

        <div class="pillar-list">
          <div>
            <div class="usp-title" style="display: flex; justify-content: space-between;">
              <span>Dynamic Frame Skipping</span>
              <span class="pill-tag pill-blue">Adaptive FPS</span>
            </div>
            <div class="usp-desc">Adaptive FPS scaling based on edge device thermal metrics and motion detection triggers.</div>
          </div>

          <div>
            <div class="usp-title" style="display: flex; justify-content: space-between;">
              <span>ByteTrack Spatial Re-ID</span>
              <span class="pill-tag pill-purple">Kalman Re-ID</span>
            </div>
            <div class="usp-desc">Multi-object tracking algorithm tuned for overlapping customer bounding boxes.</div>
          </div>

          <div>
            <div class="usp-title" style="display: flex; justify-content: space-between;">
              <span>Ring-Buffer Pruning</span>
              <span class="pill-tag pill-amber">Auto-Purge</span>
            </div>
            <div class="usp-desc">Circular local database auto-purges raw telemetry after sync confirmation.</div>
          </div>

          <div>
            <div class="usp-title" style="display: flex; justify-content: space-between;">
              <span>Offline Notification Queue</span>
              <span class="pill-tag pill-green">Bluetooth/LAN</span>
            </div>
            <div class="usp-desc">Stores push alerts locally and auto-dispatches via offline Bluetooth/LAN once reconnected.</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Bottom: Quantitative Readiness & Risk Mitigation Scorecard -->
    <div class="bottom-strip">
      <div class="strip-title-row">
        <div class="card-h3">QUANTITATIVE READINESS & RISK MITIGATION SCORECARD</div>
        <span class="pill-tag pill-green">Overall Readiness: 94%</span>
      </div>

      <div class="scorecard-grid">
        <div class="score-card">
          <div class="score-val">99.2%</div>
          <div class="score-label">Bandwidth Savings vs Cloud</div>
          <div class="score-sub">Transmits purely anonymous JSON metadata instead of high-bandwidth video streams.</div>
        </div>

        <div class="score-card">
          <div class="score-val">&lt; 15ms</div>
          <div class="score-label">On-Device Inference Latency</div>
          <div class="score-sub">TensorRT INT8 engine enables sub-second real-time proactive alert generation.</div>
        </div>

        <div class="score-card">
          <div class="score-val">94%</div>
          <div class="score-label">Footfall & Dwell Accuracy</div>
          <div class="score-sub">ByteTrack Kalman filter preserves identity across dense retail checkout occlusions.</div>
        </div>

        <div class="score-card">
          <div class="score-val">68%</div>
          <div class="score-label">Hardware Cost Reduction</div>
          <div class="score-sub">Runs on sub-$150 edge nodes eliminating multi-thousand-dollar cloud servers.</div>
        </div>
      </div>
    </div>
  </div>

  <div class="slide-footer">4</div>
</div>

<!-- ========================================== -->
<!-- SLIDE 5: IMPACT AND BENEFITS               -->
<!-- ========================================== -->
<div class="slide">
  <!-- Exact SIH Top Right Logo -->
  <img class="sih-corner-logo" src="data:image/png;base64,{header_logo_b64}" alt="Smart India Hackathon 2026">

  <div>
    <div class="slide-header-row">
      <h2 class="slide-main-title">IMPACT AND BENEFITS</h2>
      <div class="team-phoenix-badge">TEAM PHOENIX</div>
    </div>

    <div class="s5-grid">
      <!-- Left: Categorized Benefits -->
      <div class="benefit-card-list">
        <div class="bcard">
          <div class="bcard-icon" style="background: #eff6ff; color: #2563eb;">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
          </div>
          <div class="bcard-content">
            <div class="bcard-head">
              <span class="bcard-title">Absolute Shopper Privacy</span>
              <span class="pill-tag pill-blue">DPDP / GDPR</span>
            </div>
            <div class="bcard-desc">Guaranteed zero face recognition or PII storage builds total consumer trust and DPDP compliance.</div>
          </div>
        </div>

        <div class="bcard">
          <div class="bcard-icon" style="background: #f0fdf4; color: #16a34a;">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>
          </div>
          <div class="bcard-content">
            <div class="bcard-head">
              <span class="bcard-title">Massive Cost Reduction</span>
              <span class="pill-tag pill-green">99% OPEX CUT</span>
            </div>
            <div class="bcard-desc">Replaces $500+/month cloud streaming fees with a one-time low-cost edge node deployment.</div>
          </div>
        </div>

        <div class="bcard">
          <div class="bcard-icon" style="background: #fffbeb; color: #d97706;">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
          </div>
          <div class="bcard-content">
            <div class="bcard-head">
              <span class="bcard-title">Operational Efficiency</span>
              <span class="pill-tag pill-amber">QUEUE TIME</span>
            </div>
            <div class="bcard-desc">Real-time queue alerts reduce customer checkout wait times and prevent lost walk-away sales.</div>
          </div>
        </div>

        <div class="bcard">
          <div class="bcard-icon" style="background: #faf5ff; color: #9333ea;">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg>
          </div>
          <div class="bcard-content">
            <div class="bcard-head">
              <span class="bcard-title">Retail Merchandising Insights</span>
              <span class="pill-tag pill-purple">HEATMAPS</span>
            </div>
            <div class="bcard-desc">High-resolution dwell heatmaps reveal true product engagement and optimal placement zones.</div>
          </div>
        </div>
      </div>

      <!-- Right: System Outcomes & Donut Chart -->
      <div class="card donut-box">
        <div class="card-title-bar" style="width: 100%;">
          <div class="card-h3">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#2563eb" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><path d="M12 2a10 10 0 0 1 10 10"/></svg>
            SYSTEM OUTCOMES
          </div>
        </div>
        <div style="font-size: 7.2pt; color: #64748b; margin-bottom: 12px;">Operational Gains from RETAIL-EDGE Deployment</div>

        <div class="donut-svg-wrap">
          <svg width="130" height="130" viewBox="0 0 100 100">
            <circle cx="50" cy="50" r="38" fill="none" stroke="#2563eb" stroke-width="14" stroke-dasharray="75 165" stroke-dashoffset="25"/>
            <circle cx="50" cy="50" r="38" fill="none" stroke="#10b981" stroke-width="14" stroke-dasharray="60 180" stroke-dashoffset="-50"/>
            <circle cx="50" cy="50" r="38" fill="none" stroke="#f59e0b" stroke-width="14" stroke-dasharray="45 195" stroke-dashoffset="-110"/>
            <circle cx="50" cy="50" r="38" fill="none" stroke="#8b5cf6" stroke-width="14" stroke-dasharray="35 205" stroke-dashoffset="-155"/>
            <circle cx="50" cy="50" r="38" fill="none" stroke="#ef4444" stroke-width="14" stroke-dasharray="25 215" stroke-dashoffset="-190"/>
          </svg>
          <div class="donut-center-text">
            RETAIL-EDGE<br><span style="color: #2563eb; font-weight: 900;">IMPACT</span>
          </div>
        </div>

        <div class="kpi-legend-list">
          <div class="kpi-item">
            <div class="kpi-dot" style="background: #2563eb;"></div>
            <span>99% Reduction in Cloud Bandwidth Expenditure</span>
          </div>
          <div class="kpi-item">
            <div class="kpi-dot" style="background: #10b981;"></div>
            <span>35% Decrease in Peak Checkout Queue Wait Times</span>
          </div>
          <div class="kpi-item">
            <div class="kpi-dot" style="background: #f59e0b;"></div>
            <span>100% On-Device DPDP & GDPR Privacy Compliance</span>
          </div>
          <div class="kpi-item">
            <div class="kpi-dot" style="background: #8b5cf6;"></div>
            <span>4.2x ROI Improvement for Small & Medium Retailers</span>
          </div>
          <div class="kpi-item">
            <div class="kpi-dot" style="background: #ef4444;"></div>
            <span>0 Raw Video Frames Stored or Transmitted</span>
          </div>
        </div>
      </div>
    </div>
  </div>

  <div class="slide-footer">5</div>
</div>

<!-- ========================================== -->
<!-- SLIDE 6: RESEARCH AND REFERENCES           -->
<!-- ========================================== -->
<div class="slide">
  <!-- Exact SIH Top Right Logo -->
  <img class="sih-corner-logo" src="data:image/png;base64,{header_logo_b64}" alt="Smart India Hackathon 2026">

  <div>
    <div class="slide-header-row">
      <h2 class="slide-main-title">RESEARCH AND REFERENCES</h2>
      <div class="team-phoenix-badge">TEAM PHOENIX</div>
    </div>

    <div class="s6-grid">
      <!-- Left: Comparative Analysis Matrix -->
      <div class="card">
        <div class="card-title-bar">
          <div class="card-h3">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#2563eb" stroke-width="2.5"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
            DIFFERENTIATING ASPECT COMPARISON
          </div>
        </div>

        <table class="matrix-table">
          <thead>
            <tr>
              <th style="width: 46%;">FEATURE / CAPABILITY</th>
              <th style="width: 18%;">RETAIL-EDGE</th>
              <th style="width: 18%;">CLOUD ANALYTICS</th>
              <th style="width: 18%;">BASIC CCTV</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>On-Device Local Processing</td>
              <td><span class="check-green">&#10003;</span></td>
              <td><span class="cross-red">&#10007;</span></td>
              <td><span class="cross-red">&#10007;</span></td>
            </tr>
            <tr>
              <td>100% Privacy Compliance (Zero-PII)</td>
              <td><span class="check-green">&#10003;</span></td>
              <td><span class="dash-gray">&ndash;</span></td>
              <td><span class="check-green">&#10003;</span></td>
            </tr>
            <tr>
              <td>Real-Time Heatmaps & Dwell Analytics</td>
              <td><span class="check-green">&#10003;</span></td>
              <td><span class="check-green">&#10003;</span></td>
              <td><span class="cross-red">&#10007;</span></td>
            </tr>
            <tr>
              <td>Low Monthly Recurring Bandwidth Cost</td>
              <td><span class="check-green">&#10003;</span></td>
              <td><span class="cross-red">&#10007;</span></td>
              <td><span class="check-green">&#10003;</span></td>
            </tr>
            <tr>
              <td>Instant Local Offline Queue Alerts</td>
              <td><span class="check-green">&#10003;</span></td>
              <td><span class="dash-gray">&ndash;</span></td>
              <td><span class="cross-red">&#10007;</span></td>
            </tr>
            <tr>
              <td>Works with Existing CCTV Infrastructure</td>
              <td><span class="check-green">&#10003;</span></td>
              <td><span class="check-green">&#10003;</span></td>
              <td><span class="check-green">&#10003;</span></td>
            </tr>
          </tbody>
        </table>

        <div style="font-size: 6.5pt; color: #64748b; margin-top: 10px; display: flex; gap: 14px;">
          <span><span class="check-green">&#10003;</span> Full support</span>
          <span><span class="dash-gray">&ndash;</span> Partial support</span>
          <span><span class="cross-red">&#10007;</span> Not supported</span>
        </div>
      </div>

      <!-- Right: Citations & Repository -->
      <div class="card" style="display: flex; flex-direction: column; justify-content: space-between;">
        <div>
          <div class="card-title-bar">
            <div class="card-h3">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#2563eb" stroke-width="2.5"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
              CITATIONS & REPOSITORY
            </div>
          </div>

          <div style="font-size: 6.8pt; font-weight: 800; color: #64748b; text-transform: uppercase; margin-bottom: 4px;">
            ACADEMIC & TECHNICAL FOUNDATIONS
          </div>

          <div class="ref-list">
            <div class="ref-item">
              <div class="ref-title">Ultralytics YOLOv8 & NVIDIA TensorRT</div>
              <div class="ref-desc">High-Performance Edge Computer Vision Optimization Guidelines</div>
            </div>

            <div class="ref-item">
              <div class="ref-title">ByteTrack Multi-Object Tracking</div>
              <div class="ref-desc">FairMOT & Spatial Vector Tracking in Dense Crowded Environments</div>
            </div>

            <div class="ref-item">
              <div class="ref-title">India Digital Personal Data Protection (DPDP) Act & GDPR</div>
              <div class="ref-desc">Regulatory Frameworks for Video Privacy Compliance</div>
            </div>

            <div class="ref-item">
              <div class="ref-title">GStreamer & OpenCV Pipelines</div>
              <div class="ref-desc">Embedded Hardware Video Decoding & Multi-RTSP Stream Handling</div>
            </div>

            <div class="ref-item">
              <div class="ref-title">Team PHOENIX RETAIL-EDGE Repository</div>
              <div class="ref-desc">Functional Prototype with Edge AI Ingestion Engine and Local Web Dashboard</div>
            </div>
          </div>
        </div>

        <div class="team-proto-box">
          <div class="team-proto-head">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
            TEAM PROTOTYPE REPOSITORY
          </div>
          <div class="team-proto-desc">
            Team PHOENIX Prototype: Functional edge-native pipeline covering multi-camera RTSP ingestion, TensorRT-accelerated YOLOv8 analytics, zero-PII metadata extraction, and local real-time store UI.
          </div>
        </div>
      </div>
    </div>
  </div>

  <div class="slide-footer">6</div>
</div>

</body>
</html>
"""

    html_path = os.path.join(base_dir, "RETAIL_EDGE_SIH_Presentation_Deck.html")
    pdf_path = os.path.join(base_dir, "RETAIL_EDGE_SIH_2026_Presentation_Deck.pdf")

    print(f"[*] Writing 6-slide SIH presentation deck HTML with exact logos to: {html_path}")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    edge_bin = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    if not os.path.isfile(edge_bin):
        edge_bin = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"

    if not os.path.isfile(edge_bin):
        print(f"[ERROR] Edge executable not found at {edge_bin}")
        sys.exit(1)

    print(f"[*] Compiling to 6-slide landscape PDF ({pdf_path}) via Edge headless...")
    cmd = [
        edge_bin,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path
    ]

    res = subprocess.run(cmd, capture_output=True, text=True)
    time.sleep(1.5)

    if os.path.isfile(pdf_path) and os.path.getsize(pdf_path) > 1000:
        print(f"\n[SUCCESS] 6-Slide PDF Presentation Deck generated successfully!")
        print(f"  PDF Path  : {pdf_path}")
        print(f"  File Size : {os.path.getsize(pdf_path) // 1024} KB")
    else:
        print(f"[FAIL] PDF generation failed. Stderr: {res.stderr}")
        sys.exit(1)

if __name__ == "__main__":
    main()
