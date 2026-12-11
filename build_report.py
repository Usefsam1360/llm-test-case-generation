"""Builds report/Prompt_Engineering_Project_Report.pdf (and report/Evidence_Appendix.pdf) from the data in this repository."""
import csv, os  # csv reads the scoring sheet; os builds file paths

# ReportLab draws the PDF: page size, units, colours, text styles and layout blocks.
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Preformatted, PageBreak

# --- Paths and settings ---
HERE = os.path.dirname(os.path.abspath(__file__))
EV = HERE  # evidence (data, prompts, outputs, scores) is read from this repository
REPORT_DIR = os.path.join(HERE, "report")  # where the PDFs are written
# Printed in Section 6 so the reader can find the code and data.
REPO_URL = "https://github.com/Usefsam1360/llm-test-case-generation"

# --- Text styles ---
# The guideline requires 12 pt font and 1.5 line spacing: 12 pt with 18 pt leading = 1.5 spacing.
BODY = ParagraphStyle("body", fontName="Times-Roman", fontSize=12, leading=18, alignment=TA_JUSTIFY, spaceAfter=8)
# Section headings; keepWithNext stops a heading being left alone at the bottom of a page.
H1 = ParagraphStyle("h1", fontName="Times-Bold", fontSize=12, leading=18, spaceBefore=10, spaceAfter=2, keepWithNext=1)
H2 = ParagraphStyle("h2", fontName="Times-BoldItalic", fontSize=12, leading=18, spaceBefore=2, spaceAfter=0, keepWithNext=1)
TITLE = ParagraphStyle("title", fontName="Times-Bold", fontSize=14, leading=20, alignment=TA_CENTER)
SUB = ParagraphStyle("sub", fontName="Times-Roman", fontSize=12, leading=18, alignment=TA_CENTER, spaceAfter=4)
QUOTE = ParagraphStyle("quote", parent=BODY, leftIndent=18, rightIndent=18, fontName="Times-Italic", alignment=0)
CELL = ParagraphStyle("cell", fontName="Times-Roman", fontSize=12, leading=15)
CELLB = ParagraphStyle("cellb", parent=CELL, fontName="Times-Bold")
CAP = ParagraphStyle("cap", fontName="Times-Italic", fontSize=12, leading=18, alignment=TA_CENTER, spaceBefore=2, spaceAfter=6)
# Small fixed-width font, used only in the appendix for raw prompts and outputs.
MONO = ParagraphStyle("mono", fontName="Courier", fontSize=8.5, leading=10.5, spaceBefore=0, spaceAfter=6)
REF = ParagraphStyle("ref", parent=BODY, leftIndent=18, firstLineIndent=-18, alignment=0, spaceAfter=2)

# Short helpers so the report text below stays readable.
P = lambda t: Paragraph(t, BODY)
H = lambda t: Paragraph(t, H1)
H_2 = lambda t: Paragraph(t, H2)
# Escape characters that ReportLab would read as markup.
esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

# The Courier font has no Unicode symbols, so these are swapped for plain ASCII before printing.
ASCII = {"—": "-", "–": "-", "−": "-", "→": "->", "≤": "<=", "≥": ">=",
         "Σ": "Sum", "×": "x", "‘": "'", "’": "'", "“": '"', "”": '"',
         "…": "...", "≠": "!=", " ": " "}


def read(p):
    """Read a text file from the repository and make it safe to print in Courier."""
    t = open(os.path.join(EV, p), encoding="utf-8").read()
    for k, v in ASCII.items():
        t = t.replace(k, v)
    return "".join(ch if ord(ch) < 128 else "?" for ch in t)


def table(rows, widths):
    """Build a table with a bold, grey header row and a thin grid. widths = column widths."""
    data = [[Paragraph(esc(str(c)), CELLB if i == 0 else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2), ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6e6e6"))]))
    return t


# --- Load the evaluation data ---
# One row per run (A1 ... C3) with the manually scored metrics.
scores = list(csv.DictReader(open(os.path.join(EV, "evaluation", "scores.tsv"), encoding="utf-8"), delimiter="\t"))
# Look up a run by its ID, e.g. by["D3"].
by = {r["run"]: r for r in scores}
mean = lambda v: sum(v) / len(v)
# Format a number to one decimal place.
f1 = lambda x: f"{x:.1f}"


def group(g):
    """Collect the metrics of the three runs of prompt g (e.g. "A" -> A1, A2, A3)."""
    runs = [by[g + str(i)] for i in (1, 2, 3)]
    return dict(cases=[int(r["cases"]) for r in runs],
                uns=[int(r["unsupported"]) / int(r["cases"]) * 100 for r in runs],
                pairs=[int(r["R2_pairs_of_3"]) for r in runs],
                unspec=[int(r["unspecified_items"]) for r in runs],
                errs=[int(r["errors"]) for r in runs])


# Metrics for every prompt; the numbers in the report text and Table 1 are computed from these.
G = {k: group(k) for k in "ABDC"}


def page(c, d):
    """Draw the page number at the bottom centre of every page."""
    c.saveState(); c.setFont("Times-Roman", 10)
    c.drawCentredString(A4[0] / 2, 1.1 * cm, str(d.page)); c.restoreState()


def build(path, story, title):
    """Write the list of blocks (story) to a PDF on A4 with 2.54 cm (1 inch) margins."""
    SimpleDocTemplate(path, pagesize=A4, leftMargin=2.54 * cm, rightMargin=2.54 * cm, topMargin=2.54 * cm,
                      bottomMargin=2.54 * cm, title=title, author="").build(story, onFirstPage=page, onLaterPages=page)


# ---------------- Main report ----------------
# The report is built as a list of blocks (s), one section at a time, following the 9 mandatory sections.

# Title page header with authors and date.
s = [Paragraph("AI-Assisted Software Test Case Generation: A Controlled Comparison of Prompt Designs", TITLE),
     Paragraph("Prompt Engineering &amp; Generative AI | Project Report", SUB),
     Paragraph("Youssef Samara (2355579) | Ahmet Arslan (2369128) | 11 December 2026", SUB)]

s += [H("1. Introduction"),
      P("Writing functional test cases by hand is slow, and boundary conditions are easily missed. Large language "
        "models (LLMs) can propose test cases from a requirements document in seconds, but they may omit cases, "
        "assert behaviour the document never states, or overstate their own coverage. This project measures how "
        "prompt design affects the quality of LLM-generated test cases. Research question: <i>which prompt "
        "features improve the coverage, grounding and boundary testing of generated tests, and which make no "
        "measurable difference?</i>")]

s += [H("2. Project Description"),
      P("An LLM receives the requirements of a fictional event ticket booking system and generates black-box "
        "functional tests. Four prompt designs were each run three times (12 runs). Every run was a fresh, "
        "isolated session that saw only its prompt and the document, never the evaluation checklist or other "
        "outputs. Outputs were saved verbatim and scored against a checklist fixed before any run. The system is "
        "not implemented, so the tests are designs, not executed tests.")]

s += [H("3. Data / Document Description"),
      P("The input is an original synthetic software requirements specification (SRS) with no personal data. "
        "<b>R1:</b> quantity must be an integer from 1 to 4; others are rejected. <b>R2:</b> a valid quantity "
        "above available seats is rejected; equal is permitted. <b>R3:</b> an accepted booking gets a unique "
        "reference, status CONFIRMED, and reduces seats by the quantity. <b>R4:</b> cancelling a CONFIRMED booking "
        "sets CANCELLED and restores seats; cancelling an unknown or CANCELLED booking is rejected without "
        "changing availability. The document has two numeric limits, an equality rule and a type constraint, and "
        "is silent on error messages, booking lookup and concurrency, which tests whether the model invents "
        "behaviour.")]

s += [H("4. Methodology"),
      P("Workflow: document preparation, prompt design, checklist definition, isolated generation, manual "
        "scoring. The SRS was enclosed in explicit delimiters (<font name='Courier'>&lt;&lt;&lt;DOCUMENT ... "
        "DOCUMENT&gt;&gt;&gt;</font>) in every prompt. The checklist has 11 scenarios: quantities 0, 1, 4, 5 and a "
        "non-integer (R1); quantity equal to and above availability (R2); correct booking state (R3); and "
        "cancelling a CONFIRMED, an already CANCELLED and an unknown booking (R4)."),
      P("<b>Metrics:</b> (1) <i>coverage</i>, scenarios with a correct input and expected result, out of 11; "
        "(2) <i>unsupported rate</i>, tests asserting behaviour not in the SRS and not flagged as unspecified, "
        "divided by total tests; (3) <i>boundary pairs</i>, availability levels A = 1, 2, 3 at which both "
        "quantity = A (accept) and A + 1 (reject) are tested (max 3); (4) <i>traceability</i>, a requirement-ID "
        "field on every test; (5) <i>labelling errors</i>, tests whose description contradicts their input.")]

# Prompt B is quoted in full in Section 5.
B_TEXT = ("Act as a software test engineer. Use only the requirements document below. Generate functional tests "
          "for every requirement, including positive, negative and boundary cases. For each test, provide ID, "
          "requirement ID, precondition/input and expected result. Verify state changes and do not invent "
          "features; identify unspecified behaviour separately.")
s += [H("5. Prompt Engineering"),
      P("Each prompt adds exactly one feature to the previous one, so each feature's effect can be isolated "
        "(OpenAI, n.d.; White et al., 2023)."),
      P("<b>Prompt A (zero-shot baseline):</b> <i>“Generate functional test cases for the following "
        "software requirements document.”</i>"),
      P("<b>Prompt B (role, grounding, schema):</b> <i>“" + B_TEXT + "”</i> It adds a role, a grounding "
        "constraint, an output schema and a legitimate place for uncertain behaviour."),
      P("<b>Prompt D (B + boundary rule):</b> adds <i>“For every numeric limit, test both sides of the "
        "boundary (the last valid value and the first invalid value), and include the case where the requested "
        "quantity is exactly equal to the available seats.”</i>, applying boundary value analysis "
        "(ISTQB, 2023)."),
      P("<b>Prompt C (D + few-shot examples):</b> adds two demonstrations from an unrelated limit (“maximum "
        "of 10”: input 10 accepted, 11 rejected) in the required format. Examples give in-context learning "
        "without changing model weights (Brown et al., 2020); C versus D isolates their effect.")]

s += [H("6. Tools and Models"),
      P("Generation: Claude Sonnet 5.5 (Anthropic), default sampling, 12 isolated sessions on 29 November 2026, "
        "no tools available to the model. Orchestration: Claude Code (Claude Opus 5.5), which launched the "
        "sessions and saved outputs verbatim, and assisted in drafting scoring notes. Analysis and typesetting: "
        "Python 3 with ReportLab. No fine-tuning or retrieval was needed, as the whole document fits in the prompt."),
      P(f"<b>GitHub repository:</b> {REPO_URL}. It contains the SRS, all four prompts, the checklist, the "
        "per-run scoring sheet, all 12 raw outputs, a script that re-runs the experiment through the Anthropic "
        "API, a script that recomputes Table 1, and the script that typesets this report.")]

# Table 1: one row per prompt, computed from the scoring sheet (same numbers as summarise_scores.py).
res = [["Prompt", "Coverage", "Tests", "Unsupported", "Boundary pairs", "Req. ID", "Errors"]]
for name, k in [("A: zero-shot", "A"), ("B: structured", "B"), ("D: B + boundary", "D"), ("C: D + examples", "C")]:
    g = G[k]
    res.append([name, "11/11", f"{f1(mean(g['cases']))}", f"{f1(mean(g['uns']))}%",
                f"{', '.join(map(str, g['pairs']))}", "3/3 runs" if by[k + "1"]["req_id_column"] == "yes" else "0/3 runs",
                str(sum(g["errs"]))])
s += [H("7. Results and Discussion"),
      table(res, [3.5 * cm, 2.1 * cm, 1.4 * cm, 2.6 * cm, 2.2 * cm, 1.9 * cm, 1.6 * cm]),
      Paragraph("Table 1. Results over three independent runs per prompt (tests and unsupported rate are means; boundary pairs listed per run)", CAP),
      H_2("Coverage reached a ceiling."),
      P("All 12 runs, including every zero-shot run, covered all 11 scenarios. For a short, clear SRS, basic "
        "coverage does not distinguish prompts; a metric every condition maximises measures nothing. The "
        "differences appear in finer measures."),
      H_2("Sample outputs."),
      P("Table 2 reproduces generated test cases verbatim. Rows 1–4 show how each prompt expressed the same "
        "R2 boundary scenario (quantity 4 with 3 seats available); rows 5–6 show how prompts A and B handled "
        "a feature the SRS does not define."),
      # Table 2: real test cases copied verbatim from the saved outputs.
      table([["#", "Run", "Generated test case (verbatim)", "Observation"],
             ["1", "A1", "TC-16 | Quantity exceeds available by 1 | qty=4, avail=3 | Rejected. Avail=3, no booking created.",
              "Correct, but no requirement ID, so not traceable"],
             ["2", "B2", "T14 | R2 | A=3; quantity=4 (one above available, valid by R1) | Rejected. No booking. Available seats remain 3 (implied).",
              "Traced to R2; marks the inferred state check"],
             ["3", "D3", "TC-R2-03 | R2 | A=3. qty=4 (first invalid: available+1) | Rejected. A=3. No booking.",
              "Names the boundary explicitly, mirroring the instruction"],
             ["4", "C1", "T-R2-02 | R2 | A=3, quantity=4 (exceeds by 1, first invalid) | Rejected. A=3, no booking created.",
              "Same quality as D; examples added nothing visible"],
             ["5", "A3", "TC-33 | Retrieve a booking by its reference | Returns status CONFIRMED and the booked quantity",
              "Unsupported: the SRS defines no lookup feature"],
             ["6", "B2", "T31 | R3 | Booking accepted, then query the booking by its reference (if a lookup exists) | "
              "Status = CONFIRMED ... dependent on a read capability that the SRS does not define (see U7).",
              "Same idea, correctly flagged as unspecified"]],
            [0.7 * cm, 1.2 * cm, 9.5 * cm, 4.5 * cm]),
      Paragraph("Table 2. Sample outputs from the generated test suites", CAP),
      H_2("Grounding removed unsupported assertions."),
      P(f"Zero-shot runs asserted unstated behaviour in {f1(mean(G['A']['uns']))}% of tests; B, C and D in 0%. "
        "Table 2 (rows 5 and 6) shows the pattern: run A3 asserts a booking-lookup feature that the SRS never "
        "defines, while under Prompt B the same idea is explicitly flagged as unspecified. Run A1 similarly "
        "required that “the error message identifies the quantity problem”, although the SRS defines no "
        "error messages. Unspecified-behaviour lists grew from "
        f"{f1(mean(G['A']['unspec']))} to {f1(mean(G['B']['unspec']))} items: the model kept the idea but put it "
        "in the place the prompt provided."),
      H_2("The boundary rule made boundary testing systematic."),
      P(f"Boundary pairs rose from {f1(mean(G['A']['pairs']))} (A) and {f1(mean(G['B']['pairs']))} (B) to the "
        "maximum of 3 in every D and C run, producing regular ladders such as D3's "
        "“A=2, qty=2: accepted; A=2, qty=3: rejected, A=2”. The cost was length "
        f"({f1(mean(G['D']['cases']))} tests per run versus {f1(mean(G['B']['cases']))} for B), partly redundant."),
      H_2("Few-shot examples added no measurable benefit."),
      P(f"Prompt C matched D on every quality metric with slightly fewer tests ({f1(mean(G['C']['cases']))}) and no "
        f"labelling errors (D: {sum(G['D']['errs'])}). With three runs, this difference is too small to claim."),
      H_2("Critical evaluation."),
      P("Manual reading found errors the metrics miss. D1 described quantity 5 as “valid under R1 "
        "(1-4)” and 4.0001 as “just below the upper bound”; B3 called quantity 4 at availability 3 "
        "“AS minus one”. The expected results were still correct, but the labels would mislead a "
        "reviewer. D1 and D3 also claimed in their own summaries to test A + 1 “at A = 1 through 4”, "
        "which is impossible at A = 4. <b>The model's description of its coverage was less reliable than its "
        "tests</b> and must be checked independently."),
      P("<b>Limitations:</b> a four-requirement SRS (ceiling effects likely), three runs per prompt (no "
        "significance testing), one model family, a single rater for the judgement-based metrics (the per-run "
        "scores and all 12 raw outputs are published in the repository for checking), and no executed tests.")]

s += [H("8. Conclusion"),
      P("Across 12 isolated runs, even a zero-shot prompt achieved full scenario coverage, so coverage alone "
        "cannot rank prompts. Grounding plus an explicit place for unspecified behaviour was the most valuable "
        "feature, reducing unsupported assertions from about 5.5% to 0%. An explicit boundary rule made boundary "
        "testing systematic, while added examples gave no further measurable gain. Recommendation: use a "
        "structured, grounded prompt with a boundary rule, and always review outputs, including the model's own "
        "coverage claims. <b>Future work:</b> a longer, ambiguous SRS; ten or more runs with significance tests; "
        "several model families; two raters with inter-rater agreement; and executing the tests against a "
        "prototype using mutation testing.")]

s += [H("9. References"),
      Paragraph("Brown, T.B. et al. (2020) ‘Language models are few-shot learners’, <i>Advances in Neural "
                "Information Processing Systems</i>, 33, pp. 1877–1901. https://arxiv.org/abs/2005.14165", REF),
      Paragraph("ISTQB (2023) <i>Certified Tester Foundation Level Syllabus v4.0</i>, Section 4.2: Black-Box Test "
                "Techniques. https://www.istqb.org", REF),
      Paragraph("OpenAI (n.d.) <i>Prompt engineering</i>. https://platform.openai.com/docs/guides/prompt-engineering "
                "(Accessed: 29 November 2026).", REF),
      Paragraph("White, J. et al. (2023) ‘A prompt pattern catalog to enhance prompt engineering with "
                "ChatGPT’, arXiv:2302.11382. https://arxiv.org/abs/2302.11382", REF)]

# Write the main report.
build(os.path.join(REPORT_DIR, "Prompt_Engineering_Project_Report.pdf"), s, "AI-Assisted Software Test Case Generation")

# ---------------- Evidence appendix (separate file) ----------------
# Optional supporting PDF: the SRS, every prompt, the checklist, all scores and all 12 raw outputs.
e = [Paragraph("Evidence Appendix: AI-Assisted Software Test Case Generation", TITLE), Paragraph("Supporting material", SUB),
     H("A. Requirements document"), Preformatted(read("data/srs.txt"), MONO, maxLineLength=100),
     H("B. Prompts exactly as sent"),
     P("Each prompt was preceded by: “You are being used as a plain chat LLM. Do not use any tools and do not "
       "read any files. Reply only with your answer to the user message below, exactly as you would in a normal chat.”")]
for fn, label in [("A_zero_shot.txt", "Prompt A"), ("B_structured.txt", "Prompt B"),
                  ("D_structured_boundary.txt", "Prompt D"), ("C_example_guided.txt", "Prompt C")]:
    e += [H_2(label), Preformatted(read("prompts/" + fn), MONO, maxLineLength=100)]
e += [H("C. Checklist and scoring rules"), Preformatted(read("evaluation/checklist.txt"), MONO, maxLineLength=100),
      H("D. Per-run scoring sheet")]
# Table D1: headline scores per run.
d1 = [["Run", "Tests", "Covered", "Unsupported", "Boundary pairs", "Unspecified items", "Errors"]]
d1 += [[r["run"], r["cases"], r["covered"] + "/11", r["unsupported"], r["R2_pairs_of_3"], r["unspecified_items"], r["errors"]] for r in scores]
e += [table(d1, [1.4 * cm, 1.6 * cm, 2.0 * cm, 2.4 * cm, 2.6 * cm, 2.8 * cm, 2.0 * cm]), Paragraph("Table D1", CAP)]
# Table D2: which test IDs cover each checklist scenario S1-S11.
d2 = [["Run", "Test IDs covering S1-S11"]] + [[r["run"], ", ".join(f"S{i}: {r['S'+str(i)]}" for i in range(1, 12))] for r in scores]
e += [table(d2, [1.4 * cm, 15.0 * cm]), Paragraph("Table D2", CAP)]
# Table D3: every deduction, listed so it can be checked.
d3 = [["Run", "Unsupported assertions", "Labelling errors"]] + [[r["run"], r["unsupported_ids"], r["error_ids"]] for r in scores if r["unsupported"] != "0" or r["errors"] != "0"]
e += [table(d3, [1.4 * cm, 8.4 * cm, 6.6 * cm]), Paragraph("Table D3", CAP), PageBreak(), H("E. Raw outputs (all 12 runs, verbatim)")]
# Append every raw output exactly as generated.
for run in ["A1", "A2", "A3", "B1", "B2", "B3", "D1", "D2", "D3", "C1", "C2", "C3"]:
    e += [H_2(f"Run {run}"), Preformatted(read(f"outputs/{run}.txt"), MONO, maxLineLength=105)]
build(os.path.join(REPORT_DIR, "Evidence_Appendix.pdf"), e, "Evidence Appendix")
print("built")
