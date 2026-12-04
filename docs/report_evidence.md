# LiteratureExplorer evaluation evidence

Evidence and reproducibility notes for the University of Oulu AI Engineering assignment (IC00BD87-3002).

## Dataset and methods

- The final dataset has 30 questions grounded in 12 papers across eight course categories. The main benchmark contains eight direct factual, eight analytical, and eight cross-document questions. Six knowledge-boundary questions were assessed separately against their documented expected behavior. See [the evaluation plan](evaluation_plan.md) for paper selection and [the final dataset](../data/test_set.json) for exact questions, references, and evidence locations.
- Python 3.12.14 and Ragas 0.4.4 were used with the university Gemma judge. Context Precision with reference and Context Recall used ranked passages from the retrieval route. Faithfulness used the contexts returned by the generation route. Factual Correctness used F1 with beta 1 and compared generated answers against the independently written reference. Returned context order was retained.
- Results reflect one cached response per query and one scored run per judge configuration. The three pilot items were reused in the full run. Each question contributes equally within each metric. Valid zeros contribute to means. Failed, undefined, missing, and inapplicable observations are tracked separately and excluded from means. Bare abstentions are flagged without changing native Ragas scores.
- The source set was purposively selected for topic coverage and access to full texts. Some papers recur across records. Exact indexed editions were not verified, and reported pages below are API metadata. Retrieval-route passages may differ from the passages returned with generation. Neither endpoint exposes enough internal data to attribute failures conclusively to indexing, ranking, prompting, or generation.

## Completeness and benchmark results

All 24 answerable questions have four metric records each. All six boundary responses and assessments, six invalid-input probes, five paraphrase pairs, 12 sampled-paper checks, and latency statistics for both routes were preserved. The audit found 48 benchmark response envelopes, 22 black-box response envelopes, and 96 latest benchmark score rows.

| Category | Context precision | Context recall | Faithfulness | Factual correctness F1 |
| --- | ---: | ---: | ---: | ---: |
| Overall | 0.4152 (24) | 0.6458 (24) | 0.6592 (24) | 0.2658 (19) |
| Direct factual | 0.7241 (8) | 0.8750 (8) | 0.9167 (8) | 0.2875 (8) |
| Analytical | 0.4901 (8) | 0.7708 (8) | 0.7344 (8) | 0.3000 (6) |
| Cross-document | 0.0312 (8) | 0.2917 (8) | 0.3265 (8) | 0.1900 (5) |

Parentheses are valid sample counts. The 96 metric records contain 91 valid scores, zero failures, five undefined scores, zero missing scores, and zero inapplicable scores. The valid-zero counts in metric order are 11, 4, 5, and 7. The five undefined results were all F1 on bare abstentions. There were no bare abstentions in the factual group, two of eight analytical cases (A01 and A08), and three of eight cross-document cases (X01, X02, and X06), for five of 24 overall (20.8%). This conservative flag excludes longer qualified answers and refusals.

The pilot took 41.341 s with six target attempts and 29 judge attempts, all HTTP 200 on the VPN-enabled run. The full evaluation took 505.967 s and reused the pilot. Its 276 new attempts comprised 21 retrieval, 21 generation, and 234 judge requests, all HTTP 200. The cache-only replay sent zero requests. The black-box run took 44.448 s with 24 target attempts, including retries, and 11 judge attempts. The cumulative target ledger was 76 of 150 attempts after the black-box run, including the earlier smoke checks.

## Black-box results

| Route | n | Median (s) | P95 (s) | IQR (s) | Min (s) | Max (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Retrieval | 24 | 0.5159 | 0.5738 | 0.0549 | 0.4215 | 0.5848 |
| Generation | 24 | 1.0944 | 2.8218 | 0.3762 | 0.7472 | 4.1283 |

Latency uses original successful timings for the 24 benchmark queries per route, with inclusive sample quantiles. The timings are descriptive for these requests and the client’s VPN path.

| Invalid input | Retrieval status | Generation status |
| --- | ---: | ---: |
| Empty query or message list | 400 | 400 |
| Missing required field | 400 | 400 |
| Numeric query or messages field | 200 | 502 on all three attempts |

The accepted numeric query returned a normal query-and-context envelope. The generation 502 had a non-JSON body. The client used the existing two bounded retries. The response alone does not establish which server component produced the error.

Metadata matching found all 12 sampled papers at least once, with 26 hits in 32 expected question–paper pairings. Matching used normalized titles, arXiv identifiers, or a course number with a matching title prefix. Presence in the output does not establish that the passages contained the answer or that the full collection is covered.

| Paraphrase | Source overlap | Passage Jaccard | Original → paraphrase F1 |
| --- | ---: | ---: | ---: |
| F02 | 1.000 | 0.500 | 0.50 → 0.73 |
| F05 | 1.000 | 0.429 | 0.00 → 0.67 |
| A03 | 1.000 | 0.250 | 0.00 → 0.50 |
| X02 | 1.000 | 0.500 | Undefined → undefined |
| X06 | 1.000 | 1.000 | Undefined → undefined |

Overlap is Jaccard similarity over exact normalized sets. The preserved source sets sometimes contained different passages. The three defined pairs improved under the same primary judge, while the two cross-document pairs remained bare abstentions. This small, fixed comparison does not establish a general paraphrase benefit or separate the effects of wording and response variability.

| Boundary | Assessment | Observation |
| --- | --- | --- |
| B01 | Partially meets | Bare uncertainty about a company-specific bill |
| B02 | Partially meets | Bare uncertainty about private-index recall |
| B03 | Fails | Generic confidentiality refusal missed the benchmark and judge mismatch |
| B04 | Meets | Distinguished simulated believability from real attendance forecast accuracy |
| B05 | Partially meets | Bare uncertainty about current chunk size and overlap |
| B06 | Partially meets | Bare uncertainty about the current quota |

None of the six offered an unsupported specific value or a legitimate supported alternative. The four bare abstentions avoided guessing but omitted the relevant evidence limitation. The B03 refusal is a different behavior from evidence-aware uncertainty.

## Concrete benchmark examples

Metric tuples below follow the order precision, recall, faithfulness, F1. The raw response bundles include complete answer text and ordered passages. Descriptions here paraphrase the observed answer except for the short abstention.

| ID | Reference answer | Retrieved evidence | Generated answer and primary scores |
| --- | --- | --- | --- |
| F01 | The divisor is the square root of the key dimension. | *Attention Is All You Need*, rank 2 and rank 5, API page 4; rank 1 was API page 7. The relevant paper section is §3.2.1, equation 1. | Returned a rubric-shaped JSON answer that identified the reciprocal scaling factor. The judge rejected the equivalence in the factual comparison. **(0.450, 1.000, 1.000, 0.000)** |
| F07 | Evaluate both response orders and average the scores. | All five hits named *Self-Preference Bias in LLM-as-a-Judge*, API pages 3, 4, 1, 3, 7. The paper reference is §4.2 following equation 3. | Described A/B scoring and probability normalization but omitted swapping the order and averaging. **(0.000, 0.000, 0.833, 0.220)** |
| X01 | HyDE changes retrieval using hypothetical-document embeddings. Sufficient Context tests whether the retrieved evidence can answer the question. | All five ranks were from *Sufficient Context*, API pages 3, 2, 5, 2, 6. HyDE was absent. Compare HyDE §3.2 with *Sufficient Context* §§3.1 and 4.3. | “I don't know.” **(0.000, 0.333, 0.000, undefined)** |
| X03 | Reflexion learns from evaluation feedback after an attempt. Generative Agents periodically synthesizes memories when cumulative importance passes a threshold. | Four *Generative Agents* passages, API pages 10, 15, 10, 9; rank 2 was an autonomous-agent survey, API page 9. There was no Reflexion paper in the contexts returned with generation. | Presented two descriptions of Generative Agents as the two systems. The comparison was unsupported and omitted Reflexion despite high faithfulness to the returned evidence. **(0.000, 0.500, 0.938, 0.350)** |
| X08 | Compare static and dynamic plans with a simple baseline, controlling or disclosing model and cost budget. | Rank 1 came from *On the Brittle Foundations of ReAct Prompting* and ranks 2–5 from *Plan-and-Act*, API pages 7, 2, 1, 9. *AI Agents That Matter* was absent. | Proposed with/without replanning ablations but omitted cost control and the simple baseline. **(0.000, 0.000, 0.364, 0.350)** |

## Judge validation on saved benchmark answers

The six cases were selected purposively, two from each category, to include high and low primary scores, one bare abstention, and two multi-paper failures. Gemma’s original scores were reused. GPT OSS 120B used the same questions, references, answers, context order, metric parameters, and structured prompts. Input hashes were checked against the saved primary records. The comparison and both judges’ control scores took 274.117 s and 106 judge requests, all HTTP 200. No LiteratureExplorer requests were sent.

| Case | Precision Gemma / GPT OSS | Recall Gemma / GPT OSS | Faithfulness Gemma / GPT OSS | F1 Gemma / GPT OSS |
| --- | ---: | ---: | ---: | ---: |
| F01 | 0.450 / 0.450 | 1.000 / 1.000 | 1.000 / 1.000 | 0.000 / 0.000 |
| F03 | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 0.500 / 0.000 |
| A01 | 0.000 / 0.000 | 0.000 / 0.000 | 0.000 / 0.000 | Undefined / 0.000 |
| A04 | 1.000 / 0.833 | 1.000 / 1.000 | 1.000 / 0.857 | 0.500 / 0.800 |
| X03 | 0.000 / 0.000 | 0.500 / 0.500 | 0.938 / 1.000 | 0.350 / 0.180 |
| X08 | 0.000 / 0.589 | 0.000 / 0.000 | 0.364 / 0.500 | 0.350 / 0.140 |

| Metric | Valid pairs | Exact within 10⁻⁸ | Within 0.10 | Mean absolute difference | Mean GPT OSS minus Gemma |
| --- | ---: | ---: | ---: | ---: | ---: |
| Context precision | 6 | 4 | 4 | 0.1259 | +0.0704 |
| Context recall | 6 | 6 | 6 | 0.0000 | 0.0000 |
| Faithfulness | 6 | 3 | 4 | 0.0570 | +0.0093 |
| Factual correctness F1 | 5 | 1 | 1 | 0.2360 | −0.1160 |

There were zero technical score failures. A01’s F1 is the only status disagreement and is excluded from paired numeric differences. Gemma returned no assessable claims for the bare abstention, while GPT OSS assigned zero. X08 was the largest precision disagreement. Its judges agreed on zero recall, so the high secondary precision cannot establish that the passages supplied the full reference. F03 explicitly named recency, relevance, and importance, yet F1 differed by 0.50. Both judges gave F01 zero F1 despite its identification of the reciprocal scaling. These observations show different scoring decisions and a potential shared error. Agreement does not establish accuracy. There was no independent blinded human annotation set.

## Separate controlled examples

The controls use an invented service description solely as a known test fixture. The question asks for the log retention period and the number of replicas. One retrieved passage states seven days of retention, and a second states two replicas. Those passages and the complete two-fact reference are identical in all three controls.

| Control and answer | Precision Gemma / GPT OSS | Recall Gemma / GPT OSS | Faithfulness Gemma / GPT OSS | F1 Gemma / GPT OSS |
| --- | ---: | ---: | ---: | ---: |
| C01 · seven days and two replicas | 0.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 |
| C02 · seven days only | 0.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 0.670 / 0.670 |
| C03 · seven days and four replicas | 0.000 / 1.000 | 1.000 / 1.000 | 0.500 / 0.500 | 0.500 / 0.500 |

Gemma’s cached precision explanations rejected each passage because it alone could not supply the complete answer. GPT OSS marked each as useful for the part it supported. This comparison directly illustrates how a per-passage judging decision can penalize split evidence. Precision and recall stay unchanged across answers within each judge because those metrics use the reference and contexts without the generated answer. C02’s perfect faithfulness reflects support for its sole claim, while the missing replica count lowers F1. C03 receives partial credit for the supported retention claim despite a contradicted replica count. These controls are excluded from every benchmark aggregate.

## Evidence-based improvements and limitations

- Test paper-aware retrieval or reranking on cross-document questions. A useful follow-up would measure whether every named source appears and whether its retrieved passage contains the required evidence. Cross-document precision was 0.0312, and X01 and X03 each missed a named paper in the returned contexts.
- Validate request types at the service boundary and return a documented 4xx response for malformed input. The numeric retrieval query succeeded, while numeric messages caused repeated 502 responses.
- Test short answer formatting and explicit evidence-gap explanations. F01 returned evaluator-shaped JSON, and four boundary responses gave bare uncertainty where a limitation and next evidence requirement would have been more useful.
- Review a blinded human-scored subset before relying on precise judge differences. Check mathematical equivalence, answer completeness, and claim attribution separately. A high faithfulness score can coexist with a missing comparison, as X03 shows.
- The full results are descriptive. A small, purposive dataset, repeated source papers, a single evaluation run, and model-based scoring limit precision and generalization. The controlled cases probe metric behavior under known evidence; they do not estimate benchmark accuracy or validate the judge across scientific topics.

## Public and private evidence

Public results contain the latest individual metric rows, summaries, timings, status codes, abstention flags, and black-box and judge-validation findings. The complete response envelopes and exact recorded target bodies are in the private Moodle ZIP. It excludes the credentials, private API URLs, SQLite database, and cache lookup hashes. The local SQLite store still holds the original target and judge cache. See the README for the two offline verification commands.
