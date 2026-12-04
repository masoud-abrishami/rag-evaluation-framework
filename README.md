# rag-evaluation-framework
Evaluation of a scientific literature RAG system using Ragas, LLM-as-a-Judge, and black-box API testing.

The [public evaluation report](docs/Evaluation-report-public.pdf) accompanies the dataset, code, and saved results. The [source redistribution review](docs/source_redistribution.md) documents the evidence kept private.

## Verify the published results offline

From the project root, run the standard-library verifier. It uses `data/test_set.json` and the sanitized files in `results/`. No virtual environment, credentials, VPN, network, or dependency installation is required.

```powershell
python .\scripts\verify_results.py
```

The verifier recomputes dataset counts, metric completeness and aggregates, score statuses, and latency statistics. It also checks the abstention totals against the saved flags and confirms that every boundary case has a response and assessment. It exits with an error on a discrepancy. Running a judge again is a separate procedure.

The public response metadata contains case IDs, HTTP statuses, elapsed times, and benchmark abstention flags. Retrieved passages, complete generated answers, and invalid-input response bodies are withheld. Public verification checks the score arithmetic and recorded flags. Inspecting evidence or independently checking bare abstentions against the original answer text requires the separate Moodle ZIP.

```powershell
python .\scripts\verify_results.py --private-archive .\.local\moodle-private-submission.zip
```

The private check verifies archive hashes, compares the full response envelopes with the recorded attempt bodies, and recalculates abstention flags from the original text. The archive is for Moodle only. It also carries a copy of the public verifier and its inputs, so the same command can be run from an extracted copy using the path to the ZIP.

## Run a live evaluation

Use Python 3.12. From the project root in PowerShell, create the virtual environment if needed and install the pinned dependencies.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If the Windows launcher cannot find Python 3.12, use the path to your Python 3.12 executable in place of `py -3.12`.

Fill in the ignored local `.env` using `.env.example` as a template and connect to the university VPN. The primary evaluation needs both base URLs, both bearer API keys, and `JUDGE_MODEL`. Judge validation also needs `SECONDARY_JUDGE_MODEL`. Use a service base URL with or without a trailing `/v1`. The four Ragas metrics do not use embeddings.

```powershell
.\.venv\Scripts\python.exe .\smoke_test.py
```

The script sends retrieval, generation, and judge requests sequentially and exits with status 1 if any check fails. It prints HTTP status and duration for successful checks. By default it checks the live endpoints. Pass `--use-cache` to reuse recorded successful responses when available.

The client saves raw response bodies and per-attempt timings in `.local/responses.sqlite3`. Keep that database across runs because it also records the shared limit of 150 LiteratureExplorer attempts, including retries. Judge requests are recorded separately from the target budget.

The pilot takes the first factual, analytical, and cross-document cases (F01, A01, and X01). The full Ragas run includes the 24 reference-based questions in `data/test_set.json`. These commands can send API requests on cache misses.

```powershell
# Primary Gemma judge (JUDGE_MODEL)
.\.venv\Scripts\python.exe .\evaluate_ragas.py pilot
.\.venv\Scripts\python.exe .\evaluate_ragas.py full

# Secondary GPT OSS judge (SECONDARY_JUDGE_MODEL)
.\.venv\Scripts\python.exe .\evaluate_ragas.py pilot --judge secondary

# Six invalid-input probes, five paraphrases, and six boundary cases
.\.venv\Scripts\python.exe .\system_tests.py

# Compare judges on six saved cases and score three separate controls
.\.venv\Scripts\python.exe .\validate_judges.py
```

Both judges use the configured university judge endpoint. The runner sends one judge request at a time through the existing client and uses the same target request budget and retries as the smoke test. These metrics use chat completions and require no embedding requests. Structured judge replies are validated against the installed Ragas models. A rejected reply gets one corrective prompt.

| Metric | Inputs |
| --- | --- |
| Context Precision with reference | Question, reference, ordered contexts from `/v1/context` |
| Context Recall | Question, reference, ordered contexts from `/v1/context` |
| Faithfulness | Question, generated answer, ordered contexts returned with generation |
| Factual Correctness (F1) | Generated answer and reference |

Contexts from the separate retrieval endpoint can differ from the contexts used during generation. The retrieval metrics describe that separate endpoint. Faithfulness uses the contexts returned with the generated answer as the available evidence. The six boundary cases are reserved for the separate review described in the evaluation plan.

Results are written under `.local/evaluation/`. Each dataset, configuration, judge model, and scoring method combination has its own directory. It contains the dataset snapshot (`dataset.json`), run configuration (`run.json`), raw responses (`raw.jsonl`), individual outcomes (`scores.jsonl`), request counts and timing (`executions.jsonl`), and the pilot or full summary. The SQLite cache also retains exact HTTP bodies. Treat both stores as private.

Repeat the same command to resume. Successful responses and finished metric results are reused. Failed entries are attempted again using the client cache where possible. Each JSONL row is saved before advancing. For repeated ID/metric pairs the last row is authoritative. Score rows distinguish `ok`, `failed`, `undefined`, and `inapplicable`. Only valid scores enter means, including valid zeros. A simple exact-text flag identifies bare abstentions without changing native scores. Counts appear in `abstentions_full.json`; uncertainty expressed in longer answers needs review.

Run the black-box checks after the full benchmark. The script reuses the original answers and retrieval results, sends six invalid-input probes, evaluates five fixed paraphrases across the three answerable categories, and collects generation responses for the six boundary questions. It stores raw responses in `system_tests/targets.jsonl` and the structured results in `system_tests/results.json`. Latency uses the original successful live timings for the 24 benchmark questions and inclusive quantiles. Coverage matches the 12 sampled papers against returned titles, arXiv identifiers, or a course number with a matching title prefix. Paraphrase overlap compares sets of normalized source names and passage text; it describes returned evidence and does not establish semantic equivalence of passages. Boundary judgments use the expected-behavior rubric separately from Ragas, and any claimed deployment or policy answer requires independent evidence.

Run judge validation after the full benchmark. It uses saved retrieval and generation results and checks each original primary score against the same input hash before comparing it with the secondary judge. It stores comparisons, controls, and agreement statistics in `judge_validation.json`. Controls are separate from benchmark aggregates. See [report evidence](docs/report_evidence.md) for audited results and limitations.

## Replay the original private cache

These commands require the original `.local/` response store and checkpoints and the matching local configuration used to locate those records. They send no HTTP requests and need no VPN. Cache misses surface as unavailable outcomes. The sanitized published results do not contain the SQLite cache or its lookup keys.

```powershell
.\.venv\Scripts\python.exe .\evaluate_ragas.py full --cached-only
.\.venv\Scripts\python.exe .\system_tests.py --cached-only
.\.venv\Scripts\python.exe .\validate_judges.py --cached-only
```

Private replay may refresh local checkpoints or summaries. The published `results/` files stay separate from the local run outputs.
