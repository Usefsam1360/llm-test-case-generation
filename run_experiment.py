"""Re-run the prompt comparison through the Anthropic API.

Each prompt in prompts/ is sent RUNS times. Every call is a separate request with no
shared history, so each run is an isolated generation, as in the original study.
Outputs go to outputs_rerun/ (the original outputs in outputs/ are never overwritten),
with one metadata line per run in outputs_rerun/runs.jsonl.

Usage:
    pip install -r requirements.txt
    export ANTHROPIC_API_KEY=...        # or `ant auth login`
    python run_experiment.py            # 4 prompts x 3 runs
    python run_experiment.py --runs 10  # more repetitions
"""
import argparse
import json
import os
from datetime import datetime, timezone

import anthropic

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = "claude-sonnet-5-5"  # model used in the original study
PROMPTS = {
    "A": "A_zero_shot.txt",
    "B": "B_structured.txt",
    "D": "D_structured_boundary.txt",
    "C": "C_example_guided.txt",
}
# The original runs were sent through isolated Claude Code sessions, so each prompt was
# preceded by this sentence. It is identical across conditions; --no-wrapper drops it.
WRAPPER = ("You are being used as a plain chat LLM. Do not use any tools and do not read any files. "
           "Reply only with your answer to the user message below, exactly as you would in a normal chat."
           "\n\n=== USER MESSAGE ===\n")


def run_once(client, prompt_text):
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # if the model declines, the API retries on a fallback model
        messages=[{"role": "user", "content": prompt_text}],
    )
    text = "".join(b.text for b in response.content if b.type == "text")
    return response, text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--no-wrapper", action="store_true")
    args = ap.parse_args()

    client = anthropic.Anthropic()
    out_dir = os.path.join(HERE, "outputs_rerun")
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(out_dir, "runs.jsonl"), "a", encoding="utf-8") as log:
        for key, fname in PROMPTS.items():
            with open(os.path.join(HERE, "prompts", fname), encoding="utf-8") as f:
                prompt = f.read()
            if not args.no_wrapper:
                prompt = WRAPPER + prompt
            for i in range(1, args.runs + 1):
                run_id = f"{key}{i}"
                try:
                    response, text = run_once(client, prompt)
                except anthropic.RateLimitError:
                    print(f"{run_id}: rate limited, skipped; re-run later")
                    continue
                except anthropic.APIStatusError as e:
                    print(f"{run_id}: API error {e.status_code}: {e.message}")
                    continue
                except anthropic.APIConnectionError:
                    print(f"{run_id}: network error, skipped")
                    continue
                if response.stop_reason == "refusal":
                    print(f"{run_id}: declined by the model and its fallback; nothing saved")
                    continue
                with open(os.path.join(out_dir, f"{run_id}.txt"), "w", encoding="utf-8") as f:
                    f.write(text)
                log.write(json.dumps({
                    "run": run_id,
                    "time": datetime.now(timezone.utc).isoformat(),
                    "requested_model": MODEL,
                    "served_by": response.model,
                    "stop_reason": response.stop_reason,
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens,
                    "wrapper": not args.no_wrapper,
                }) + "\n")
                print(f"{run_id}: saved ({response.usage.output_tokens} output tokens, model {response.model})")


if __name__ == "__main__":
    main()
