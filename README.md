# AI-Assisted Software Test Case Generation

A controlled comparison of four prompt designs for generating functional test cases from a software
requirements specification (SRS) with a large language model. This is the code and data for a Prompt
Engineering & Generative AI course project. The report is in [`report/`](report/).

## Research question

Which prompt features improve the coverage, grounding and boundary testing of LLM-generated test cases,
and which make no measurable difference?

## Design

Each prompt adds exactly one feature to the one before it, so the effect of each feature can be isolated.

| Prompt | File | Adds |
|---|---|---|
| A | [`prompts/A_zero_shot.txt`](prompts/A_zero_shot.txt) | Zero-shot baseline |
| B | [`prompts/B_structured.txt`](prompts/B_structured.txt) | Role, grounding constraint, output schema, a place for unspecified behaviour |
| D | [`prompts/D_structured_boundary.txt`](prompts/D_structured_boundary.txt) | B + an explicit boundary-value-analysis instruction |
| C | [`prompts/C_example_guided.txt`](prompts/C_example_guided.txt) | D + two few-shot examples from an unrelated requirement |

- **Input document:** [`data/srs.txt`](data/srs.txt), a synthetic four-requirement SRS for an event ticket booking system.
- **Runs:** each prompt was run 3 times (12 runs) on Claude Sonnet 5.5, on 29 November 2026. Every run was an isolated session that saw only its prompt and the SRS, never the checklist or other outputs.
- **Checklist:** [`evaluation/checklist.txt`](evaluation/checklist.txt), 11 scenarios fixed before any run.
- **Scores:** [`evaluation/scores.tsv`](evaluation/scores.tsv), one row per run, with the test IDs that cover each scenario and every deduction listed.
- **Raw outputs:** [`outputs/`](outputs/), all 12 saved verbatim (`A1.txt` is Prompt A, run 1).

## Results

| Prompt | Coverage | Tests (mean) | Unsupported (mean) | Boundary pairs (per run, max 3) | Req. ID field | Labelling errors |
|---|---|---|---|---|---|---|
| A: zero-shot | 11/11 | 48.0 | 5.5% | 0, 1, 2 | 0/3 runs | 0 |
| B: structured | 11/11 | 47.0 | 0.0% | 3, 2, 2 | 3/3 runs | 1 |
| D: B + boundary | 11/11 | 57.3 | 0.0% | 3, 3, 3 | 3/3 runs | 4 |
| C: D + examples | 11/11 | 52.0 | 0.0% | 3, 3, 3 | 3/3 runs | 0 |

1. **Coverage reached a ceiling.** Every run, including every zero-shot run, covered all 11 scenarios.
2. **Grounding removed unsupported assertions.** These fell from 5.5% of tests (A) to 0% (B, C, D).
3. **The boundary instruction made boundary testing systematic.** Every D and C run scored 3 out of 3.
4. **Few-shot examples added no measurable benefit** over the boundary instruction alone.
5. **The model's own coverage summaries overstated what it tested.** Always check its output independently.

## Reproduce

```bash
pip install -r requirements.txt
python summarise_scores.py   # recompute the results table from evaluation/scores.tsv
python build_report.py       # rebuild report/*.pdf from the data in this repository
python run_experiment.py     # re-run all 12 generations via the Anthropic API (needs ANTHROPIC_API_KEY)
```

`run_experiment.py` writes new outputs to `outputs_rerun/` and never touches the original `outputs/`.

- **How the original runs differ.** The original 12 runs were made through isolated Claude Code sessions, not the API, so each prompt was preceded by a one-sentence "answer as a plain chat model" wrapper. The script sends the same wrapper by default; use `--no-wrapper` to omit it.
- **Fallback model.** The script enables the API's server-side refusal fallback. If the model declines a request, another model answers it, and `runs.jsonl` records which model served each run.

## Limitations

- **Small document.** The SRS has only four requirements.
- **Few runs.** Three runs per prompt is too few for significance testing.
- **One model family.** All runs used Claude models.
- **One rater.** Judgement-based metrics were scored by a single rater, with AI assistance in drafting the scoring notes.
- **Nothing was executed.** No tests were run, because the system is not implemented.
