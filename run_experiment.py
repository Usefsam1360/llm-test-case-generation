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
import argparse                          # reads command-line options such as --runs
import json                              # writes one JSON line of metadata per run
import os                                # builds file paths that work on any OS
from datetime import datetime, timezone  # timestamps each run in UTC

import anthropic                         # official Anthropic Python SDK

# Folder this script lives in, so paths work no matter where it is run from.
HERE = os.path.dirname(os.path.abspath(__file__))

# Model used in the original study. Every run uses the same model so that only the prompt changes.
MODEL = "claude-sonnet-5-5"

# The four prompt designs, in the order they build on each other:
# A = zero-shot, B = structured, D = B + boundary rule, C = D + few-shot examples.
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
    """Send one prompt as a brand-new conversation and return (response, generated text)."""
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,                        # room for a long list of test cases
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",                     # if the model declines, the API retries on a fallback model
        messages=[{"role": "user", "content": prompt_text}],  # single user turn = no shared history
    )
    # The reply can contain several content blocks; keep only the text ones and join them.
    text = "".join(b.text for b in response.content if b.type == "text")
    return response, text


def main():
    # --- Command-line options ---
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)        # repetitions per prompt
    ap.add_argument("--no-wrapper", action="store_true")  # send the prompt without the wrapper sentence
    args = ap.parse_args()

    # The client reads ANTHROPIC_API_KEY from the environment.
    client = anthropic.Anthropic()

    # New outputs go to a separate folder so the original study's outputs are never overwritten.
    out_dir = os.path.join(HERE, "outputs_rerun")
    os.makedirs(out_dir, exist_ok=True)

    # runs.jsonl is opened in append mode so repeated executions keep earlier metadata.
    with open(os.path.join(out_dir, "runs.jsonl"), "a", encoding="utf-8") as log:
        for key, fname in PROMPTS.items():
            # Load the prompt text (it already contains the SRS between delimiters).
            with open(os.path.join(HERE, "prompts", fname), encoding="utf-8") as f:
                prompt = f.read()
            if not args.no_wrapper:
                prompt = WRAPPER + prompt

            for i in range(1, args.runs + 1):
                run_id = f"{key}{i}"  # e.g. "A1" = Prompt A, run 1

                # Call the API; on any error, report it and move on to the next run.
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

                # A refusal means neither the model nor its fallback answered, so there is nothing to save.
                if response.stop_reason == "refusal":
                    print(f"{run_id}: declined by the model and its fallback; nothing saved")
                    continue

                # Save the generated test cases exactly as returned.
                with open(os.path.join(out_dir, f"{run_id}.txt"), "w", encoding="utf-8") as f:
                    f.write(text)

                # Record which model actually answered, token usage and settings, for reproducibility.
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


# Run main() only when the file is executed directly, not when it is imported.
if __name__ == "__main__":
    main()
