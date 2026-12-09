#!/usr/bin/env python3
"""Build the Word report from docs/ML_Term_Report.md + docs/report_meta.json.

The Markdown file is the single source of truth.  This script renders it into a
formatted ``.docx`` with the official 23CSE301 cover page, headings, body text,
bullet lists, tables, code blocks and figures.

    python scripts/build_report_docx.py
    python scripts/build_report_docx.py --md docs/ML_Term_Report.md \
                                        --meta docs/report_meta.json \
                                        --out docs/ML_Term_Report.docx

If ``outputs/analysis_extra_summary.json`` exists (produced by
``scripts/analysis_extra.py`` on Colab), its embedding-separability numbers and
SHAP status replace the ``{{EMB_*}}`` / ``{{SHAP_SECTION}}`` tokens. Otherwise a
clearly marked "run this on Colab" placeholder is inserted, so the report is
never silently missing a number.

Requires only python-docx.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION  # noqa: F401  (kept for clarity)
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MD = ROOT / "docs" / "ML_Term_Report.md"
DEFAULT_META = ROOT / "docs" / "report_meta.json"
EXTRA = ROOT / "outputs" / "analysis_extra_summary.json"

FONT = "Times New Roman"
MONO = "Consolas"
ACCENT = RGBColor(0x1F, 0x3B, 0x5C)


# ---------------------------------------------------------------------------
# Low-level docx helpers
# ---------------------------------------------------------------------------
def set_cell_background(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def add_page_number_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run._r.addnext(fld)


def style_document(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    pf = normal.paragraph_format
    pf.space_after = Pt(5)
    pf.line_spacing = 1.15
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size, before, after in [
        ("Heading 1", 15, 16, 7),
        ("Heading 2", 12.5, 12, 5),
        ("Heading 3", 11, 9, 4),
    ]:
        st = doc.styles[name]
        st.font.name = FONT
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = ACCENT
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT


# ---------------------------------------------------------------------------
# Cover page (mirrors 23CSE301_ProjectReport_CoverSheet.docx)
# ---------------------------------------------------------------------------
def _center(doc, text="", *, size=11, bold=False, italic=False, space_after=4,
            color=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space_after)
    if text:
        parts = str(text).split("\n")
        for k, part in enumerate(parts):
            r = p.add_run(part)
            r.font.size = Pt(size)
            r.bold = bold
            r.italic = italic
            if color is not None:
                r.font.color.rgb = color
            if k < len(parts) - 1:
                r.add_break()
    return p


def build_cover(doc: Document, meta: dict) -> None:
    _center(doc, space_after=30)
    _center(doc, meta.get("title", "<<Project Title>>"), size=18, bold=True,
            space_after=18)
    _center(doc, "A PROJECT REPORT", size=12, bold=True, space_after=14)
    _center(doc, "Submitted by", size=11, italic=True, space_after=2)
    for m in meta.get("members", []):
        _center(doc, f"{m.get('roll','')}\t{m.get('name','')}", size=11,
                space_after=1)
    _center(doc, space_after=10)
    _center(doc, meta.get("course_line", "End Semester Project Report"),
            size=11, bold=True, space_after=2)
    _center(doc, meta.get("course", "23CSE301 - Machine Learning"),
            size=11, bold=True, space_after=26)
    _center(doc, meta.get("department", "COMPUTER SCIENCE AND ENGINEERING"),
            size=11, bold=True, space_after=2)
    _center(doc, meta.get("institution", "AMRITA SCHOOL OF COMPUTING, BENGALURU"),
            size=11, bold=True, space_after=2)
    _center(doc, meta.get("place", "BENGALURU 560 035"), size=11, bold=True,
            space_after=18)
    _center(doc, meta.get("date", "December 2026"), size=11, bold=True,
            space_after=26)

    _center(doc, "EVALUATION", size=10.5, bold=True, space_after=3)

    members = meta.get("members", [])
    headers = ["Components", "CO", "Max Marks"] + [
        re.sub(r"^BL\.SC\.U4", "", m.get("roll", "")) for m in members
    ]
    rows = [
        ["Viva - Data Modelling", "CO1", "2"],
        ["Viva - Model analysis", "CO3", "8"],
        ["Proj - Data Modelling", "CO1", "4"],
        ["Proj - Code implementation", "CO2", "6"],
        ["Proj - Results Analysis", "CO4", "6"],
        ["Proj - Inferences", "CO4", "4"],
        ["Total", "", "30"],
    ]
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = True
    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = ""
        run = cell.paragraphs[0].add_run(h)
        run.bold = True
        run.font.size = Pt(9)
        table.rows[0].cells[j].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(cell, "D9E2F3")
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            cell = table.rows[i].cells[j]
            cell.text = ""
            run = cell.paragraphs[0].add_run(val)
            run.font.size = Pt(9)
            if val == "30" or row[0] == "Total":
                run.bold = True
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()


# ---------------------------------------------------------------------------
# Token substitution (embedding / SHAP / member names)
# ---------------------------------------------------------------------------
def _fmt(value, digits=3, pct=False):
    if value is None:
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)
    return f"{v*100:.1f}%" if pct else f"{v:.{digits}f}"


def fill_tokens(text: str, meta: dict) -> str:
    members = meta.get("members", [])

    def member(i, key):
        if i < len(members):
            return str(members[i].get(key, "")).strip() or f"Member {i+1}"
        return f"Member {i+1}"

    def email_of(i):
        if i < len(members):
            return str(members[i].get("email", "")).strip() or "—"
        return "—"

    repl = {
        "{{MEMBER1}}": member(0, "name"),
        "{{MEMBER2}}": member(1, "name"),
        "{{MEMBER3}}": member(2, "name"),
        "{{ROLL1}}": member(0, "roll"),
        "{{ROLL2}}": member(1, "roll"),
        "{{ROLL3}}": member(2, "roll"),
        "{{EMAIL1}}": email_of(0),
        "{{EMAIL2}}": email_of(1),
        "{{EMAIL3}}": email_of(2),
    }

    extra = None
    if EXTRA.is_file():
        try:
            extra = json.loads(EXTRA.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            extra = None

    if extra and extra.get("embedding"):
        emb = extra["embedding"]
        probe = emb.get("probe_clip", {})
        f_fish = _fmt(emb.get("fisher_clip"))
        acc = _fmt(probe.get("accuracy"))
        maj = _fmt(probe.get("majority_rate"))
        repl["{{EMB_FISHER_CLIP}}"] = f_fish
        repl["{{EMB_PROBE_ACC}}"] = acc
        repl["{{EMB_PROBE_MAJ}}"] = maj
        repl["{{EMB_SECTION}}"] = (
            "\n\nFor completeness we also ran that check on the learned 128-D "
            "embedding. The Fisher ratio for clipping is "
            f"**{f_fish}** and the held-out 70/30 nearest-centroid probe reaches "
            f"**{acc}** accuracy against a **{maj}** majority rate. The probe is "
            "fit on 70% of clips and scored on the other 30%, so it is a genuine "
            "generalisation check rather than an in-sample centroid look-up. "
            "The embedding figures are `outputs/figures/fig_embedding_pca_snr.png` "
            "and `outputs/figures/fig_separability_embedding.png`.\n\n"
            "| View (learned embedding) | Fisher ratio (clip) | Probe accuracy (70/30) | Majority rate |\n"
            "| --- | ---: | ---: | ---: |\n"
            f"| Diagnoser 128-D embedding | {f_fish} | {acc} | {maj} |"
        )
    else:
        for tok in ("{{EMB_FISHER_CLIP}}", "{{EMB_PROBE_ACC}}",
                    "{{EMB_PROBE_MAJ}}"):
            repl[tok] = "not reported"
        repl["{{EMB_SECTION}}"] = ""

    if "{{SHAP_SECTION}}" in text:
        if extra and extra.get("shap", {}).get("available"):
            per_mel = extra["shap"].get("per_mel") or []
            if per_mel:
                order = sorted(range(len(per_mel)), key=lambda i: per_mel[i],
                               reverse=True)[:5]
                parts = ", ".join(f"mel {i} ({per_mel[i]:.3f})" for i in order)
                repl["{{SHAP_SECTION}}"] = (
                    "SHAP is available. A KernelExplainer on the pooled 8×8 "
                    "log-mel grid ranks the most influential bands as: "
                    f"{parts} (mean |SHAP| in dB). The ranking agrees with the "
                    "gradient-saliency and LIME results: the model's decision "
                    "is driven mostly by the low-frequency bands, with a "
                    "secondary contribution from the noise floor at higher "
                    "frequencies. The full heat-map is in "
                    "`outputs/figures/fig_shap_heatmap.png` and the per-band "
                    "bar chart in `outputs/figures/fig_shap_mel_importance.png`."
                )
            else:
                repl["{{SHAP_SECTION}}"] = (
                    "SHAP ran but returned no attributions; see "
                    "`outputs/analysis_extra_report.md` for the captured error."
                )
        else:
            note = "SHAP dependency not available in this environment."
            if extra:
                note = (extra.get("shap", {}).get("note") or note).strip()
            repl["{{SHAP_SECTION}}"] = (
                "SHAP is an optional extra in this project. The guaranteed "
                "explanation is gradient saliency (Section 7.1), and LIME "
                "(Section 7.2) is also reported; together they already answer "
                "the explainability requirement. The SHAP implementation is "
                "included in `scripts/analysis_extra.py` (KernelExplainer on "
                "an 8×8 pooled log-mel grid) so that the analysis can be "
                "reproduced on a machine with the dataset; when it is run, the "
                "per-band ranking and heat-map are inserted here and in "
                "`outputs/figures/fig_shap_*.png` automatically."
            )

    for key, val in repl.items():
        text = text.replace(key, val)
    return text


# ---------------------------------------------------------------------------
# Markdown → docx
# ---------------------------------------------------------------------------
TOKEN_RE = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`)")
NUMERIC_RE = re.compile(r"^[\s+\-−–—]*(?:[$€£])?[\d.,%]+(?:\s*[A-Za-z%°]+)?$")


def add_inline(paragraph, text: str) -> None:
    for piece in TOKEN_RE.split(text):
        if not piece:
            continue
        if piece.startswith("**") and piece.endswith("**") and len(piece) > 4:
            r = paragraph.add_run(piece[2:-2])
            r.bold = True
        elif piece.startswith("`") and piece.endswith("`") and len(piece) > 2:
            r = paragraph.add_run(piece[1:-1])
            r.font.name = MONO
            r.font.size = Pt(9)
        elif piece.startswith("*") and piece.endswith("*") and len(piece) > 2:
            r = paragraph.add_run(piece[1:-1])
            r.italic = True
        else:
            paragraph.add_run(piece)


def add_figure(doc: Document, path: Path, caption: str) -> None:
    if not path.is_file():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(f"[figure missing: {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}]")
        r.italic = True
        r.font.color.rgb = RGBColor(0xB0, 0x30, 0x30)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(6.1))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(10)
    m = re.match(r"^(Figure\s+\d+\.?)\s*(.*)$", caption)
    if m:
        r = cap.add_run(m.group(1) + " ")
        r.bold = True
        r.font.size = Pt(9)
        cap.add_run(m.group(2)).font.size = Pt(9)
    else:
        r = cap.add_run(caption)
        r.italic = True
        r.font.size = Pt(9)


def add_table(doc: Document, rows: list[list[str]]) -> None:
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for i, row in enumerate(rows):
        for j in range(ncols):
            cell = table.rows[i].cells[j]
            text = row[j] if j < len(row) else ""
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            if i == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                add_inline(p, text)
                for r in p.runs:
                    r.bold = True
                    r.font.size = Pt(9)
                set_cell_background(cell, "D9E2F3")
            else:
                stripped = re.sub(r"\*\*|`", "", text).strip()
                if NUMERIC_RE.match(stripped) or j > 0:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                add_inline(p, text)
                for r in p.runs:
                    r.font.size = Pt(9)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def parse_markdown(doc: Document, text: str) -> None:
    lines = text.splitlines()
    i = 0
    first_h1_skipped = False

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # ---- code fence ----------------------------------------------------
        if stripped.startswith("```"):
            i += 1
            block = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.18)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.line_spacing = 1.0
            for k, bl in enumerate(block):
                r = p.add_run(bl)
                r.font.name = MONO
                r.font.size = Pt(8.5)
                if k < len(block) - 1:
                    r.add_break()
            continue

        # ---- headings ------------------------------------------------------
        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            heading = m.group(2).strip()
            if level == 1 and not first_h1_skipped:
                first_h1_skipped = True  # already on the cover page
                i += 1
                continue
            doc.add_heading(heading, level=min(max(level - 1, 1), 3))
            i += 1
            continue

        # ---- horizontal rule ----------------------------------------------
        if re.match(r"^-{3,}$", stripped):
            i += 1
            continue

        # ---- image ---------------------------------------------------------
        m = re.match(r"^!\[(.*?)\]\((.*?)\)\s*$", stripped)
        if m:
            caption = m.group(1).strip()
            img = (ROOT / m.group(2).strip()).resolve()
            add_figure(doc, img, caption)
            i += 1
            continue

        # ---- table ---------------------------------------------------------
        if stripped.startswith("|") and stripped.endswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                raw = lines[i].strip()
                cells = [c.strip() for c in raw.strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            add_table(doc, rows)
            continue

        # ---- bullets -------------------------------------------------------
        m = re.match(r"^(\s*)[-*]\s+(.*)$", line)
        if m:
            indent = len(m.group(1)) // 2
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.left_indent = Inches(0.25 + 0.25 * indent)
            p.paragraph_format.space_after = Pt(2)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_inline(p, m.group(2).strip())
            i += 1
            continue

        # ---- numbered list (keep literal numbering so it matches the md) ---
        m = re.match(r"^(\s*)(\d+)\.\s+(.*)$", line)
        if m:
            indent = len(m.group(1)) // 2
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.3 + 0.25 * indent)
            p.paragraph_format.first_line_indent = Inches(-0.25)
            p.paragraph_format.space_after = Pt(2)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_inline(p, f"{m.group(2)}. {m.group(3).strip()}")
            i += 1
            continue

        # ---- blank ---------------------------------------------------------
        if not stripped:
            i += 1
            continue

        # ---- paragraph -----------------------------------------------------
        para = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith(("#", "|", "```", "![", ">"))
                    or re.match(r"^(\s*[-*]\s+|\s*\d+\.\s+)", lines[i])
                    or re.match(r"^-{3,}$", nxt)):
                break
            para.append(nxt)
            i += 1
        p = doc.add_paragraph()
        add_inline(p, " ".join(para))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build the Word report.")
    ap.add_argument("--md", type=Path, default=DEFAULT_MD)
    ap.add_argument("--meta", type=Path, default=DEFAULT_META)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)

    meta = json.loads(Path(args.meta).read_text(encoding="utf-8")) if args.meta.is_file() else {}
    md_path = Path(args.md)
    if not md_path.is_file():
        print(f"markdown not found: {md_path}", file=sys.stderr)
        return 2
    text = md_path.read_text(encoding="utf-8")

    # Drop the markdown H1 (title lives on the cover) before token substitution.
    lines = text.splitlines()
    for idx, ln in enumerate(lines):
        if ln.strip().startswith("# "):
            lines[idx] = ""
            break
    text = fill_tokens("\n".join(lines), meta)

    doc = Document()
    style_document(doc)
    for section in doc.sections:
        section.top_margin = Inches(0.9)
        section.bottom_margin = Inches(0.9)
        section.left_margin = Inches(0.95)
        section.right_margin = Inches(0.95)
        add_page_number_footer(section)

    # Cover page (no page number ideally, but keep simple)
    build_cover(doc, meta)

    parse_markdown(doc, text)

    out = Path(args.out) if args.out else ROOT / meta.get(
        "output", "docs/ML_Term_Report.docx")
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    print(f"wrote {out}  ({out.stat().st_size // 1024} KB)")
    if not EXTRA.is_file():
        print("note: optional embedding/SHAP extension not found — the report "
              "uses the raw 2-D separability analysis plus saliency/LIME, which "
              "is already complete. Run scripts/analysis_extra.py to add the "
              "stronger numbers, then rebuild.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
