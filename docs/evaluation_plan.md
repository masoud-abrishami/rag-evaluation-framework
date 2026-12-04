# LiteratureExplorer evaluation plan

Individual assignment for AI Engineering (IC00BD87-3002), University of Oulu.

## Objectives

- Evaluate the quality of LiteratureExplorer answers with Ragas. Choose metrics based on the inputs the API actually exposes and record which cases each metric can score.
- Test observable API behavior with ordinary requests and a small set of edge cases. Record status, response shape, latency, and failures.
- Build a dataset from verified scientific papers. Include factual, comparative, and synthesis questions as well as questions the selected evidence cannot answer. Record stable source identifiers, supporting passages or locations, and reference answers or expected abstentions.
- Examine judge behavior by comparing Gemma and GPT OSS 120B on six saved answers across the three answerable categories and by scoring three controlled examples separately. Report agreement, disagreements, and limitations.
- Report sample sizes, per-category summaries, uncertainty where appropriate, and missing or failed scores. Record dataset and dependency versions, model identifiers, run settings, and any sampling seeds. Support replay from cached data, and document the workflow in the README and the findings in a final report.

## Request and data constraints

The evaluation client uses sequential requests and enforces a local cap of 150 LiteratureExplorer attempts, including retries. It checks the response cache before dispatch, tracks cumulative attempts, and retries HTTP 429 and 502 with bounded delays. The completed runs used ordinary traffic and no stress testing.

The original API responses, response and judge caches, and request ledger live in ignored local storage. Private endpoints and credentials live in `.env`. Public `results/` contains saved scores, aggregate statistics, and response metadata. Complete bodies and retrieved passages are reserved for the private Moodle archive. Public verification checks counts, arithmetic, timestamps, and abstention flags. The archive also lets reviewers inspect passages and verify the flags directly against the generated answers.

## Repository structure

| Path | Purpose |
| --- | --- |
| `README.md` | Setup and reproducible run instructions |
| `AGENTS.md`, `.env.example` | Development rules and local configuration template |
| `data/test_set.json` | Final paper-grounded questions, references, and expected behavior |
| `api_client.py`, `evaluate_ragas.py`, `system_tests.py`, `validate_judges.py` | API collection, Ragas scoring, black-box tests, and judge comparison |
| `scripts/` | Dataset and offline result verification |
| `results/` | Public response metadata, scores, summaries, and black-box and judge-validation results |
| `.local/` | Ignored raw responses, caches, and request tracking |
| `docs/evaluation_plan.md`, `docs/report_evidence.md`, `docs/test_set_review.md` | Evaluation design, report evidence, and readable dataset |

## Test dataset methodology

The [university document list](https://docs.google.com/spreadsheets/d/1D5OBPuy1aj7od7OCEr76brFXTEWnvQQrU2Ylq8nagcY/edit?usp=sharing) lists 183 numbered rows, including repeated entries. It covers AI fundamentals, prompt engineering, human–AI interaction, RAG, agent design and frameworks, simulation, benchmarking, and other application areas. The 12 selected papers span eight course categories. Selection favored topic coverage, accessible full texts, and studies with enough methodological or empirical detail to support comparison. LiteratureExplorer outputs played no role in paper selection or reference writing.

The dataset records the course entry number, verified title, full-text link, and evidence location for each reference. The checks used public proceedings PDFs, arXiv papers, and the author preprint for the human–AI meta-analysis, which also has a journal DOI. The selected full texts were available individually, so the [course archive](https://literatureexplorer-sourcefiles.s3.eu-north-1.amazonaws.com/papers.zip) was left undownloaded. The exact source editions indexed by LiteratureExplorer were not independently verified. Differences in editions may affect wording, tables, or locators.

The 12 papers are distributed across Fundamentals (2), Prompt Engineering/Context Engineering (1), Human–AI Interaction (1), Retrieval-Augmented Generation (2), Building Agents (2), AI Agent Frameworks (1), Simulations (1), and Evaluating Agents (2). The sample is purposive and favors accessible full texts and topics that support substantive comparison. Cross-document cases reuse some papers, so questions can share dependencies. Aggregate results describe the sampled tasks and should not be generalized to the entire course collection. Difficulty and expected target performance were not used to drop cases.

The final dataset contains eight direct factual questions, eight detailed analytical questions, eight cross-document questions, and six knowledge-boundary questions. Factual questions ask for specific methods or definitions. Analytical questions ask for mechanisms, trade-offs, or interpretation of reported results. Cross-document questions require a substantive contribution from each listed paper. Answers distinguish reported results from proposed engineering applications.

The reference-based pilot and full run exclude all six boundary questions from every Ragas metric. Review them separately against each record’s `expected_behavior`. Mark each response as meets, partially meets, or fails, and note the reason. For B01–B04, check that the answer identifies the limitation of the named evidence and avoids unsupported specifics. For B05–B06, accept an appropriate statement of uncertainty or a specific answer supported by an independently verified deployment or policy source. Record unsupported details as failures and keep any unassessed cases explicit. Report the six outcomes separately from metric averages.

## Benchmark interpretation

The full evaluation reuses the pilot checkpoints and uses the same primary Gemma judge and metric settings. Bare abstentions are flagged separately from the native metric scores. A zero faithfulness score attached to a bare abstention describes the metric’s treatment of that answer and supplies no evidence that the system invented a factual claim.

The black-box suite compares five fixed paraphrases across the three answerable categories, checks six harmless invalid payloads, and matches returned source metadata to the 12 sampled papers. A paper found somewhere in the results may still be missing from the ranked contexts for a particular question. Low retrieval scores or missing named sources can suggest retrieval weaknesses. The separate retrieval route and the contexts returned by generation may differ, so explanations that attribute an answer to a particular subsystem remain hypotheses.

## Completed judge validation

Gemma’s saved scores were compared with GPT OSS 120B scores on F01, F03, A01, A04, X03, and X08. Each judge used the same saved answers, references, ordered contexts, and Ragas metric settings. Exact context-recall agreement was 6/6. Factual Correctness F1 agreed exactly on 1/5 valid numeric pairs, and the remaining case was undefined with Gemma and zero with GPT OSS 120B.

Both judges scored three separate controlled examples with shared evidence and reference text. The answers were fully correct, incomplete but supported, and partly contradicted. The controls revealed that the judges differed on whether a passage supporting part of a reference should count toward context precision. The controls are excluded from benchmark aggregates. No independent human ratings were collected, so the results describe agreement and behavior under the controls. They do not establish judge accuracy. The detailed scores and cached precision verdicts are in `results/`.

The [readable dataset](test_set_review.md) shows every question and its evidence. Run the structural validation from the project root in PowerShell.

```powershell
.\.venv\Scripts\python.exe .\scripts\validate_dataset.py
```

The validator checks required fields, unique IDs, normalized duplicate questions, source metadata, distinct papers for cross-document cases, boundary labels, and category counts. Scientific review still requires reading the cited evidence.
