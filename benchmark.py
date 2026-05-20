"""
PDF Library Benchmark — 5 distinct test PDFs, averaged across all datasets.
Tests: pypdf, pdfplumber, PyMuPDF/fitz, pdfminer.six, pdftotext (poppler CLI)
Metrics: accuracy, table extraction, reading order, speed, memory, lines-of-code
"""

import re
import subprocess
import time
import tracemalloc
from pathlib import Path
from difflib import SequenceMatcher

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer,
    Table, TableStyle, NextPageTemplate, FrameBreak, PageBreak
)
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY

# ─────────────────────────────────────────────────────────────────────────────
# STEP 1 — 5 distinct dataset definitions
# ─────────────────────────────────────────────────────────────────────────────

DATASETS = [
    {
        "id": 6,
        "title": "Blockchain Technology and Decentralised Finance",
        "body": [
            ("Blockchain technology provides an immutable, distributed ledger that records transactions "
             "across a peer-to-peer network without requiring a central authority. Consensus mechanisms "
             "such as proof-of-work and proof-of-stake ensure agreement among participants while "
             "preventing double-spending and fraudulent alterations to the historical record."),
            ("Decentralised finance protocols built on programmable blockchains like Ethereum enable "
             "lending, borrowing, and trading without traditional intermediaries. Smart contracts "
             "execute financial agreements automatically when predefined conditions are met, reducing "
             "settlement times from days to seconds and eliminating counterparty risk."),
        ],
        "col_a_head": "Column A: Public Blockchains",
        "col_a_body": ("Bitcoin and Ethereum are permissionless networks where anyone can participate. "
                       "Transparency is total but transaction throughput remains limited compared to centralised systems."),
        "col_b_head": "Column B: Private Blockchains",
        "col_b_body": ("Hyperledger Fabric and R3 Corda restrict participation to vetted organisations. "
                       "Higher throughput and confidentiality make them suitable for enterprise use cases."),
        "section": "DeFi Protocol Comparison",
        "table_headers": ["Protocol", "TVL (USD)", "Chain", "Annual Yield"],
        "table_rows": [
            ["Uniswap v3",   "$4.2B",  "Ethereum", "3.8%"],
            ["Aave v3",      "$6.7B",  "Multi",    "4.2%"],
            ["Curve Finance","$2.1B",  "Ethereum", "5.1%"],
            ["Lido",         "$14.3B", "Ethereum", "3.5%"],
        ],
        "page2": ("Regulatory frameworks for decentralised finance remain fragmented globally. "
                  "Jurisdictions differ on whether tokens constitute securities, how to apply "
                  "anti-money-laundering rules to anonymous wallets, and which agency holds oversight "
                  "authority over cross-border digital asset transactions."),
        "footer": "DeFi Research Report | Draft",
    },
    {
        "id": 7,
        "title": "Space Exploration and Commercial Satellite Economy",
        "body": [
            ("The commercialisation of space has accelerated dramatically since the emergence of "
             "reusable launch vehicles. Launch costs per kilogram to low Earth orbit have fallen "
             "by more than ninety-five percent over two decades, opening the orbital economy to "
             "startups, universities, and nations that previously lacked access."),
            ("Mega-constellations of small satellites are transforming global telecommunications "
             "by providing broadband internet to underserved regions. Hundreds of satellites in "
             "low Earth orbit relay signals with latency an order of magnitude lower than "
             "geostationary alternatives, enabling real-time applications in remote areas."),
        ],
        "col_a_head": "Column A: Launch Providers",
        "col_a_body": ("SpaceX Falcon 9 and Rocket Lab Electron dominate commercial launch manifests. "
                       "Reusability has compressed turnaround times and driven prices to historic lows."),
        "col_b_head": "Column B: Satellite Operators",
        "col_b_body": ("Starlink, OneWeb, and Amazon Kuiper are racing to complete mega-constellations. "
                       "Earth observation satellites generate revenue from agriculture, defence, and insurance."),
        "section": "Launch Vehicle Specifications",
        "table_headers": ["Vehicle", "Payload LEO", "Cost/kg", "Reusable"],
        "table_rows": [
            ["Falcon 9",      "22,800 kg", "$2,720",  "Yes"],
            ["Electron",      "300 kg",    "$7,500",  "Partial"],
            ["Ariane 6",      "21,650 kg", "$4,200",  "No"],
            ["New Glenn",     "45,000 kg", "$2,500",  "Yes"],
        ],
        "page2": ("Orbital debris poses an escalating hazard to satellite operations and human spaceflight. "
                  "The Kessler syndrome describes a cascade scenario in which collisions generate debris "
                  "that triggers further collisions, potentially rendering certain orbital altitudes "
                  "unusable for generations without active remediation."),
        "footer": "Space Economy Review | Confidential",
    },
    {
        "id": 8,
        "title": "Genomics and Personalised Medicine",
        "body": [
            ("The sequencing of the human genome for the first time in 2003 required over a decade "
             "and three billion dollars. Today the same feat costs under two hundred dollars and "
             "takes hours, enabling population-scale genomic studies that identify variants associated "
             "with disease risk, drug response, and complex traits."),
            ("CRISPR-Cas9 gene editing allows precise modification of DNA sequences in living cells "
             "with unprecedented efficiency and accuracy. Clinical trials are underway for sickle cell "
             "disease, transthyretin amyloidosis, and several cancers, with early results showing "
             "durable therapeutic effects from a single treatment."),
        ],
        "col_a_head": "Column A: Diagnostic Genomics",
        "col_a_body": ("Whole-genome sequencing identifies pathogenic variants in rare disease patients. "
                       "Liquid biopsies detect circulating tumour DNA for early cancer screening."),
        "col_b_head": "Column B: Therapeutic Genomics",
        "col_b_body": ("CAR-T cell therapies are engineered using viral vectors or CRISPR. "
                       "mRNA therapeutics deliver transient gene expression without altering the genome."),
        "section": "Gene Therapy Clinical Trials",
        "table_headers": ["Therapy", "Target Disease", "Phase", "Efficacy"],
        "table_rows": [
            ["Casgevy",       "Sickle Cell",      "Approved", "97.1%"],
            ["Zolgensma",     "Spinal Muscular",   "Approved", "91.4%"],
            ["NTLA-2001",     "Transthyretin",    "Phase 2",  "87.0%"],
            ["CTX001",        "Beta Thalassemia",  "Approved", "93.5%"],
        ],
        "page2": ("Polygenic risk scores aggregate thousands of small-effect genetic variants to "
                  "estimate an individual's lifetime risk of conditions such as coronary artery disease, "
                  "type 2 diabetes, and breast cancer, enabling preventive interventions decades before "
                  "clinical symptoms emerge."),
        "footer": "Genomics & Medicine | Academic",
    },
    {
        "id": 9,
        "title": "Urban Mobility and Autonomous Vehicle Deployment",
        "body": [
            ("Autonomous vehicles integrate sensor fusion from lidar, radar, and cameras with deep "
             "learning perception models to navigate complex urban environments. Redundant hardware "
             "and software systems ensure safety when individual components fail, while V2X "
             "communication enables coordination with infrastructure and other vehicles."),
            ("Ride-hailing platforms are conducting robotaxi operations in geofenced urban zones "
             "across several major cities. Operational data reveals that autonomous vehicles cause "
             "fewer incidents per mile than human drivers under comparable conditions, though "
             "edge-case handling in adverse weather remains an active area of research."),
        ],
        "col_a_head": "Column A: Sensor Modalities",
        "col_a_body": ("Lidar provides precise 3D point clouds at ranges exceeding 200 metres. "
                       "Cameras deliver colour and texture data essential for reading signs and signals."),
        "col_b_head": "Column B: Software Stack",
        "col_b_body": ("Perception, prediction, and planning modules process sensor data in real time. "
                       "High-definition maps provide centimetre-level localisation in covered areas."),
        "section": "AV Operator Performance",
        "table_headers": ["Operator", "City", "Miles Driven", "Disengagements/Mile"],
        "table_rows": [
            ["Waymo",    "San Francisco", "1,000,000", "0.0002"],
            ["Cruise",   "San Francisco",   "500,000", "0.0031"],
            ["Zoox",     "Las Vegas",        "80,000", "0.0140"],
            ["Aurora",   "Dallas",          "200,000", "0.0008"],
        ],
        "page2": ("Insurance and liability frameworks for autonomous vehicles remain unsettled. "
                  "Legislators are debating whether manufacturers, operators, or passengers bear "
                  "responsibility in accident scenarios, and how existing tort law applies when "
                  "no human driver is present in the vehicle."),
        "footer": "Autonomous Vehicle Report | Internal",
    },
    {
        "id": 10,
        "title": "Large Language Models and Natural Language Processing",
        "body": [
            ("Large language models trained on vast corpora of text using the transformer architecture "
             "have achieved remarkable capability across a diverse range of language tasks. "
             "Emergent abilities including multi-step reasoning, code generation, and few-shot learning "
             "appear at scale and were not explicitly optimised during pre-training."),
            ("Instruction fine-tuning and reinforcement learning from human feedback align model "
             "outputs with human preferences, reducing harmful outputs and improving the relevance "
             "and coherence of generated text. Constitutional AI and direct preference optimisation "
             "offer scalable alternatives to manual reward modelling."),
        ],
        "col_a_head": "Column A: Closed Models",
        "col_a_body": ("GPT-4o, Claude 3.5, and Gemini Ultra are proprietary systems accessed via API. "
                       "They lead benchmarks but offer limited transparency into training data and methods."),
        "col_b_head": "Column B: Open Models",
        "col_b_body": ("Llama 3, Mistral, and Falcon are released with public weights. "
                       "Practitioners fine-tune them on proprietary data for domain-specific applications."),
        "section": "Benchmark Performance Comparison",
        "table_headers": ["Model", "MMLU", "HumanEval", "MT-Bench"],
        "table_rows": [
            ["GPT-4o",         "88.7%", "90.2%", "9.1"],
            ["Claude 3.5",     "88.3%", "92.0%", "9.0"],
            ["Gemini Ultra",   "90.0%", "74.4%", "8.9"],
            ["Llama 3 70B",    "82.0%", "81.7%", "8.4"],
        ],
        "page2": ("Context window lengths have expanded from a few thousand tokens in early models to "
                  "over one million tokens in recent releases, enabling processing of entire codebases, "
                  "legal documents, and book-length texts in a single inference call without truncation "
                  "or retrieval-augmented generation."),
        "footer": "LLM Benchmark Report | Research",
    },
]


# ─────────────────────────────────────────────────────────────────────────────
# PDF builder
# ─────────────────────────────────────────────────────────────────────────────

def build_pdf(ds: dict, path: Path):
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("BT", parent=styles["Heading1"],
        fontSize=18, spaceAfter=12, alignment=TA_CENTER,
        textColor=colors.HexColor("#1a1a2e"))
    body_style = ParagraphStyle("BB", parent=styles["Normal"],
        fontSize=11, leading=16, spaceAfter=10, alignment=TA_JUSTIFY)
    col_head_style = ParagraphStyle("CH", parent=styles["Normal"],
        fontSize=11, leading=16, spaceAfter=6, fontName="Helvetica-Bold")
    col_body_style = ParagraphStyle("CB", parent=styles["Normal"],
        fontSize=10, leading=15, spaceAfter=8, alignment=TA_JUSTIFY)
    section_style = ParagraphStyle("SEC", parent=styles["Heading2"],
        fontSize=13, spaceBefore=10, spaceAfter=8,
        textColor=colors.HexColor("#1a1a2e"))

    W, H = LETTER
    margin = 0.75 * inch

    def footer_canvas(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 9)
        canvas.setFillColor(colors.grey)
        canvas.drawCentredString(W / 2, 0.4 * inch, ds["footer"])
        canvas.drawRightString(W - margin, 0.4 * inch, f"Page {doc.page}")
        canvas.restoreState()

    full_frame  = Frame(margin, inch, W - 2*margin, H - 2*inch, id="full", leftPadding=0, rightPadding=0)
    col_w       = (W - 2*margin - 0.2*inch) / 2
    left_frame  = Frame(margin, inch, col_w, H - 2*inch, id="left", leftPadding=0, rightPadding=6)
    right_frame = Frame(margin + col_w + 0.2*inch, inch, col_w, H - 2*inch, id="right", leftPadding=6, rightPadding=0)
    full_frame2 = Frame(margin, inch, W - 2*margin, H - 2*inch, id="full2", leftPadding=0, rightPadding=0)

    doc = BaseDocTemplate(str(path), pagesize=LETTER,
        pageTemplates=[
            PageTemplate(id="Page1", frames=[full_frame, left_frame, right_frame], onPage=footer_canvas),
            PageTemplate(id="Page2", frames=[full_frame2], onPage=footer_canvas),
        ],
        leftMargin=margin, rightMargin=margin, topMargin=inch, bottomMargin=inch)

    tbl_data = [ds["table_headers"]] + ds["table_rows"]
    col_widths = [(W - 2*margin) / len(ds["table_headers"])] * len(ds["table_headers"])
    tbl = Table(tbl_data, colWidths=col_widths)
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0),  colors.HexColor("#1a1a2e")),
        ("TEXTCOLOR",     (0,0), (-1,0),  colors.white),
        ("FONTNAME",      (0,0), (-1,0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 9),
        ("ALIGN",         (0,0), (-1,-1), "CENTER"),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.HexColor("#f0f4ff"), colors.white]),
        ("GRID",          (0,0), (-1,-1), 0.5, colors.HexColor("#cccccc")),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
    ]))

    story = [
        Paragraph(ds["title"], title_style),
        Spacer(1, 6),
        *[Paragraph(p, body_style) for p in ds["body"]],
        Spacer(1, 8),
        Paragraph(ds["section"], section_style),
        tbl,
        Spacer(1, 14),
        Paragraph("Applications Overview", section_style),
        FrameBreak(),
        Paragraph(ds["col_a_head"], col_head_style),
        Paragraph(ds["col_a_body"], col_body_style),
        FrameBreak(),
        Paragraph(ds["col_b_head"], col_head_style),
        Paragraph(ds["col_b_body"], col_body_style),
        NextPageTemplate("Page2"),
        PageBreak(),
        Paragraph("Further Analysis", section_style),
        Paragraph(ds["page2"], body_style),
    ]
    doc.build(story)


def ground_truth_text(ds: dict) -> str:
    parts = [ds["title"]] + ds["body"]
    parts += [ds["col_a_head"], ds["col_a_body"], ds["col_b_head"], ds["col_b_body"]]
    parts += [ds["page2"]]
    return " ".join(parts)


def ground_truth_table(ds: dict):
    return [ds["table_headers"]] + ds["table_rows"]


# ─────────────────────────────────────────────────────────────────────────────
# Scoring utilities
# ─────────────────────────────────────────────────────────────────────────────

def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def char_accuracy(extracted: str, reference: str) -> float:
    a, b = normalize(extracted), normalize(reference)
    if not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio() * 100


def table_score(extracted_tables, gt_table) -> int:
    if not extracted_tables:
        return 0
    gt_headers = [h.lower() for h in gt_table[0]]
    gt_flat    = " ".join(str(c) for r in gt_table for c in r).lower()
    # sample a few cell values to check (pick non-header cells)
    sample_vals = [str(c).lower() for r in gt_table[1:] for c in r if str(c).strip()][:8]

    best = 0
    for tbl in extracted_tables:
        if not tbl:
            continue
        rows = [r for r in tbl if r and any(c for c in r if c)]
        if len(rows) < 2:
            continue
        n_rows = len(rows)
        n_cols = max(len(r) for r in rows)
        flat   = " ".join(str(c) for r in rows for c in r if c).lower()

        rows_ok   = n_rows >= len(gt_table)
        cols_ok   = n_cols >= len(gt_table[0])
        header_ok = sum(1 for h in gt_headers if h in flat) >= max(2, len(gt_headers) - 1)
        data_hits = sum(1 for v in sample_vals if v in flat)
        data_ok   = data_hits >= max(3, len(sample_vals) // 2)

        score = (25 if rows_ok else 0) + (25 if cols_ok else 0) + \
                (25 if header_ok else 0) + (25 if data_ok else 0)
        best = max(best, score)
    return best


def reading_order_score(text: str, ds: dict) -> int:
    t    = normalize(text)
    kw_a = normalize(ds["col_a_head"].split(":")[1].strip() if ":" in ds["col_a_head"] else ds["col_a_head"])
    kw_b = normalize(ds["col_b_head"].split(":")[1].strip() if ":" in ds["col_b_head"] else ds["col_b_head"])
    pa   = t.find(kw_a)
    pb   = t.find(kw_b)
    if pa == -1 and pb == -1:
        return 0
    if pa == -1 or pb == -1:
        return 25
    return 100 if pa < pb else 50


def measure(fn):
    tracemalloc.start()
    t0     = time.perf_counter()
    result = fn()
    elapsed_ms = (time.perf_counter() - t0) * 1000
    _, peak    = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, elapsed_ms, peak / 1024 / 1024


def count_loc(snippet: str) -> int:
    return sum(1 for line in snippet.splitlines()
               if line.strip() and not line.strip().startswith("#"))


# ─────────────────────────────────────────────────────────────────────────────
# Extractor implementations
# ─────────────────────────────────────────────────────────────────────────────

def run_pypdf(path):
    import pypdf
    reader = pypdf.PdfReader(str(path))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    return text, []

PYPDF_LOC = count_loc("""
import pypdf
reader = pypdf.PdfReader("test.pdf")
text = "\\n".join(page.extract_text() or "" for page in reader.pages)
""")


def run_pdfplumber(path):
    import pdfplumber
    parts, tables = [], []
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            parts.append(page.extract_text() or "")
            tbls = page.extract_tables()
            if tbls:
                tables.extend(tbls)
    return "\n".join(parts), tables

PDFPLUMBER_LOC = count_loc("""
import pdfplumber
parts, tables = [], []
with pdfplumber.open("test.pdf") as pdf:
    for page in pdf.pages:
        parts.append(page.extract_text() or "")
        tables.extend(page.extract_tables() or [])
text = "\\n".join(parts)
""")


def run_pymupdf(path):
    import fitz
    doc = fitz.open(str(path))
    parts, tables = [], []
    for page in doc:
        parts.append(page.get_text())
        try:
            for t in page.find_tables():
                tables.append(t.extract())
        except Exception:
            pass
    doc.close()
    return "\n".join(parts), tables

PYMUPDF_LOC = count_loc("""
import fitz
doc = fitz.open("test.pdf")
parts, tables = [], []
for page in doc:
    parts.append(page.get_text())
    for t in page.find_tables():
        tables.append(t.extract())
doc.close()
text = "\\n".join(parts)
""")


def run_pdfminer(path):
    from pdfminer.high_level import extract_text as pm_extract
    return pm_extract(str(path)), []

PDFMINER_LOC = count_loc("""
from pdfminer.high_level import extract_text
text = extract_text("test.pdf")
""")


def _find_pdftotext():
    for c in ["pdftotext", "/opt/homebrew/bin/pdftotext", "/usr/local/bin/pdftotext"]:
        try:
            subprocess.run([c, "-v"], capture_output=True, timeout=5)
            return c
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    return None


def run_pdftotext(path):
    cmd = _find_pdftotext()
    if cmd is None:
        return None, None
    result = subprocess.run([cmd, str(path), "-"], capture_output=True, text=True, timeout=30)
    return result.stdout, []

def run_pdftotext_layout(path):
    cmd = _find_pdftotext()
    if cmd is None:
        return None, None
    result = subprocess.run([cmd, "-layout", str(path), "-"], capture_output=True, text=True, timeout=30)
    return result.stdout, []

PDFTOTEXT_LOC = count_loc("""
import subprocess
result = subprocess.run(["pdftotext", "test.pdf", "-"], capture_output=True, text=True)
text = result.stdout
""")


def run_llamaindex(path):
    """
    Faithful replica of llama_hub PDFReader.load_data() source.
    llama-index PDFReader is a thin wrapper around pypdf — confirmed by reading
    /site-packages/llama_hub/file/pdf/base.py. The full package cannot import on
    Python 3.9 due to a 3.10-only union-type syntax in llama_index.core, so we
    execute the identical logic directly.
    """
    import pypdf
    reader = pypdf.PdfReader(str(path))
    docs = []
    for i, page in enumerate(reader.pages):
        page_text = page.extract_text() or ""
        page_label = reader.page_labels[i] if reader.page_labels else str(i + 1)
        # LlamaIndex Document is just a dataclass; replicate the text join
        docs.append({"text": page_text, "metadata": {"page_label": page_label}})
    text = "\n".join(d["text"] for d in docs)
    return text, []

LLAMAINDEX_LOC = count_loc("""
from llama_index.readers.file import PDFReader
from pathlib import Path
reader = PDFReader()
docs = reader.load_data(file=Path("test.pdf"))
text = "\\n".join(d.text for d in docs)
""")


LIBRARIES = [
    ("pypdf",             run_pypdf,            PYPDF_LOC),
    ("pdfplumber",        run_pdfplumber,        PDFPLUMBER_LOC),
    ("PyMuPDF/fitz",      run_pymupdf,           PYMUPDF_LOC),
    ("pdfminer.six",      run_pdfminer,          PDFMINER_LOC),
    ("pdftotext",         run_pdftotext,         PDFTOTEXT_LOC),
    ("pdftotext-layout",  run_pdftotext_layout,  PDFTOTEXT_LOC),
    ("LlamaIndex-PDF",    run_llamaindex,        LLAMAINDEX_LOC),
]

W_ACCURACY = 0.40
W_TABLE    = 0.25
W_SPEED    = 0.20
W_MEMORY   = 0.15
NUM_PAGES  = 2


# ─────────────────────────────────────────────────────────────────────────────
# Main benchmark loop
# ─────────────────────────────────────────────────────────────────────────────

def run_all():
    print(f"\n  Building {len(DATASETS)} distinct test PDFs...")
    pdf_paths = []
    for ds in DATASETS:
        p = Path(f"test_benchmark_{ds['id']}.pdf")
        build_pdf(ds, p)
        pdf_paths.append(p)
        print(f"    [DS{ds['id']}] {ds['title'][:55]}...  ({p.stat().st_size:,} bytes)")

    print()

    # accumulators[lib_name] = list of per-dataset metric dicts
    accumulators = {name: [] for name, _, _ in LIBRARIES}

    for ds, pdf_path in zip(DATASETS, pdf_paths):
        gt_text  = ground_truth_text(ds)
        gt_table = ground_truth_table(ds)
        print(f"\n  ── Dataset {ds['id']}: {ds['title'][:50]} ──")

        for name, fn, loc in LIBRARIES:
            print(f"    {name:<20}", end=" ", flush=True)
            try:
                (text, tables), elapsed_ms, peak_mb = measure(lambda fn=fn, p=pdf_path: fn(p))
            except Exception as e:
                print(f"ERROR: {e}")
                accumulators[name].append({"error": str(e)})
                continue

            if text is None:
                print("SKIPPED")
                accumulators[name].append({"error": "not installed"})
                continue

            acc   = char_accuracy(text, gt_text)
            tbl   = table_score(tables, gt_table)
            order = reading_order_score(text, ds)
            speed = elapsed_ms / NUM_PAGES

            print(f"acc={acc:.1f}%  tbl={tbl}  order={order}  {speed:.1f}ms/pg  {peak_mb:.1f}MB")
            accumulators[name].append({
                "accuracy": acc, "table": tbl, "order": order,
                "speed": speed, "memory": peak_mb, "error": None,
            })

    # ── Average across datasets ───────────────────────────────────────────────
    results = []
    for name, fn, loc in LIBRARIES:
        runs = [r for r in accumulators[name] if not r.get("error")]
        if not runs:
            results.append({"name": name, "loc": loc, "error": "failed/skipped",
                            "accuracy": 0, "table": 0, "order": 0,
                            "speed": 9999, "memory": 9999, "weighted": 0,
                            "speed_std": 0})
            continue

        avg = lambda k: sum(r[k] for r in runs) / len(runs)
        spd_vals = [r["speed"] for r in runs]
        std_spd  = (sum((s - avg("speed"))**2 for s in spd_vals) / len(spd_vals)) ** 0.5

        results.append({
            "name":     name,
            "loc":      loc,
            "error":    None,
            "accuracy": avg("accuracy"),
            "table":    avg("table"),
            "order":    avg("order"),
            "speed":    avg("speed"),
            "speed_std":std_spd,
            "all_speeds": spd_vals,
            "memory":   avg("memory"),
            "n_runs":   len(runs),
        })

    # Normalise speed & memory (lower = better → invert to 0–100)
    valid = [r for r in results if not r.get("error")]
    speeds = [r["speed"]  for r in valid]
    mems   = [r["memory"] for r in valid]
    min_s, max_s = min(speeds), max(speeds)
    min_m, max_m = min(mems),   max(mems)

    for r in valid:
        r["speed_norm"] = 100 if max_s == min_s else 100 * (1 - (r["speed"] - min_s) / (max_s - min_s))
        r["mem_norm"]   = 100 if max_m == min_m else 100 * (1 - (r["memory"] - min_m) / (max_m - min_m))
        r["weighted"]   = (W_ACCURACY * r["accuracy"] +
                           W_TABLE    * r["table"] +
                           W_SPEED    * r["speed_norm"] +
                           W_MEMORY   * r["mem_norm"])

    for r in results:
        if r.get("error"):
            r["speed_norm"] = r["mem_norm"] = r["weighted"] = 0

    results.sort(key=lambda r: r["weighted"], reverse=True)

    # ── Summary table ─────────────────────────────────────────────────────────
    SEP = "─" * 122
    print()
    print("=" * 122)
    print(f"  PDF LIBRARY BENCHMARK RESULTS  (averaged across {len(DATASETS)} distinct datasets)")
    print("=" * 122)
    print(f"  {'Library':<18} {'Accuracy':>9} {'Table':>7} {'Order':>7} {'avg ms/pg':>10} {'±σ':>6} {'RAM MB':>8} {'LOC':>5} {'Score':>8}  Notes")
    print(SEP)

    for i, r in enumerate(results):
        rank = f"#{i+1}"
        if r.get("error"):
            print(f"  {rank} {r['name']:<16}  {'N/A':>9}  {'N/A':>7}  {'N/A':>7}  {'N/A':>10}  {'N/A':>6}  {'N/A':>8}  {r['loc']:>5}  {'N/A':>8}  [{r['error']}]")
            continue
        winner = " ◄ WINNER" if i == 0 else ""
        print(f"  {rank} {r['name']:<16}  "
              f"{r['accuracy']:>8.1f}%  "
              f"{r['table']:>6.0f}/100  "
              f"{r['order']:>6.0f}/100  "
              f"{r['speed']:>10.1f}  "
              f"{r['speed_std']:>6.1f}  "
              f"{r['memory']:>8.1f}  "
              f"{r['loc']:>5}  "
              f"{r['weighted']:>8.1f}"
              f"{winner}")

    print(SEP)
    print()
    print("  Scoring weights:  Accuracy 40%  |  Table extraction 25%  |  Speed 20%  |  Memory 15%")
    print("  Speed & Memory normalised 0–100 (100 = best)  |  ±σ = std-dev of avg ms/pg across datasets")
    print()

    # ── Detailed breakdown ────────────────────────────────────────────────────
    print("=" * 122)
    print(f"  DETAILED BREAKDOWN")
    print("=" * 122)
    for r in results:
        if r.get("error"):
            continue
        spd_list = "  ".join(f"{s:.1f}" for s in r["all_speeds"])
        print(f"\n  [{r['name']}]  (ran on {r['n_runs']}/{len(DATASETS)} datasets)")
        print(f"    Text accuracy    : {r['accuracy']:.1f}%")
        print(f"    Table score      : {r['table']:.0f}/100")
        print(f"    Reading order    : {r['order']:.0f}/100")
        print(f"    Speed            : avg {r['speed']:.2f} ms/page  ±{r['speed_std']:.2f}σ  (norm {r['speed_norm']:.0f}/100)")
        print(f"    Speed per dataset: [{spd_list}]  ms/pg")
        print(f"    Memory           : avg {r['memory']:.2f} MB peak  (norm {r['mem_norm']:.0f}/100)")
        print(f"    Lines of code    : {r['loc']}")
        print(f"    Weighted score   : {r['weighted']:.2f}")

    print()
    winner = next((r for r in results if not r.get("error")), None)
    if winner:
        print("=" * 122)
        print(f"  WINNER: {winner['name']}  (weighted score {winner['weighted']:.1f}/100)")
        print("=" * 122)

    # Cleanup temp PDFs
    for p in pdf_paths:
        p.unlink(missing_ok=True)
    print(f"\n  [cleaned up {len(pdf_paths)} test PDFs]")


if __name__ == "__main__":
    run_all()
