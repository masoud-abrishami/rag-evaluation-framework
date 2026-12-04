# Source redistribution review

The benchmark and black-box response logs contain 325 returned passage records, including 137 distinct passage texts from 31 API source labels. Multiple labels can identify the same paper. The inventory below uses the PDF label prefixes returned by the API, which can differ from course-list indices. It covers the actual retrieved collection, including papers outside the 12 sampled references.

The permissions below apply to the linked public editions. The API returns a filename and a page number without an edition identifier or a rights statement. A title match does not establish that the passages were extracted from the linked edition, and the course reading list does not state a public redistribution grant for the response dumps.

- **CC BY 4.0** allows sharing when its conditions are met, including credit, a license link, and an indication of changes. Confirm that the passage is from that edition and check for separately credited third-party material. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **arXiv-only** marks arXiv's perpetual non-exclusive license. It grants arXiv distribution rights and does not directly grant downstream reuse permission. A separate license, permission, or applicable exception would need to cover publication of those excerpts. [arXiv permissions and reuse](https://info.arxiv.org/help/license/reuse.html)
- **CC BY-NC-ND 4.0** has noncommercial and no-derivatives conditions. Confirm the conditions apply to the exact G-Eval edition and extracted material before release. [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/)

| API label | Public source checked | License shown or unresolved issue |
| --- | --- | --- |
| 001 | [Attention Is All You Need](https://arxiv.org/html/1706.03762) | arXiv-only; separate tables/figures permission does not cover prose |
| 005 | [AI Agents That Matter](https://arxiv.org/html/2407.01502v1) | arXiv-only |
| 008 | [A Survey on Large Language Model based Autonomous Agents](https://arxiv.org/html/2308.11432) | CC BY 4.0 |
| 011 | [Toward Efficient Agents](https://arxiv.org/html/2601.14192) | CC BY 4.0 |
| 017, 037 | [ReAct](https://arxiv.org/html/2210.03629v3) | CC BY 4.0 |
| 019 | [On the Brittle Foundations of ReAct Prompting](https://arxiv.org/html/2405.13966) | CC BY 4.0 |
| 020 | [When combinations of humans and AI are useful](https://www.nature.com/articles/s41562-024-02024-1) | CC BY 4.0 for the journal edition, subject to third-party credits |
| 028, 039 | [Precise Zero-Shot Dense Retrieval without Relevance Labels](https://arxiv.org/html/2212.10496v1) | arXiv-only |
| 029 | [Sufficient Context](https://arxiv.org/html/2411.06037v3) | CC BY 4.0 |
| 036 | [Plan-and-Act](https://arxiv.org/html/2503.09572v3) | arXiv-only |
| 038 | [Reflexion](https://arxiv.org/html/2303.11366v4) | CC BY 4.0 |
| 056 | [ReasoningBank](https://arxiv.org/html/2509.25140) | arXiv-only |
| 065 | [DSPy](https://arxiv.org/html/2310.03714v1) | arXiv-only |
| 068 | [Generative Agents](https://arxiv.org/html/2304.03442v2) | arXiv-only |
| 070 | [LLM Social Simulations Are a Promising Research Method](https://arxiv.org/html/2504.02234) | CC BY 4.0 |
| 095 | [What Happens During Autonomous Deep Research After the User Steps Away?](https://arxiv.org/html/2609.33509) | CC BY 4.0 |
| 099 | [Democratizing AI scientists using ToolUniverse](https://arxiv.org/html/2509.23426) | CC BY 4.0 |
| 102 | [A Survey of Vibe Coding with Large Language Models](https://arxiv.org/html/2510.12399) | CC BY 4.0 |
| 109 | [PARNESS](https://arxiv.org/html/2605.05258) | arXiv-only; retrieved title is truncated |
| 134 | [G-Eval](https://arxiv.org/html/2303.16634) | CC BY-NC-ND 4.0; scope and edition need confirmation |
| 137 | [Holistic Agent Leaderboard](https://arxiv.org/html/2510.11977) | arXiv-only |
| 138 | [Self-Preference Bias in LLM-as-a-Judge](https://arxiv.org/html/2410.21819v2) | CC BY 4.0 |
| 139 | [Agent-as-a-Judge](https://arxiv.org/html/2410.10934) | CC BY 4.0 |
| 143 | [AstaBench](https://arxiv.org/abs/2510.21652) | CC BY 4.0 via arXiv license link |
| 154 | [Agents Are Systems, Not Models](https://arxiv.org/html/2610.01618) | CC BY 4.0 |
| 165 | [MELON](https://proceedings.mlr.press/v267/zhu25z.html) | Downstream license not verified |
| 169 | [Ctrl-Z](https://arxiv.org/html/2504.10374) | CC BY 4.0 |
| 177 | [Emergent Abilities of Large Language Models](https://arxiv.org/html/2206.07682) | CC BY 4.0 |
| 181 | [Agentic World Modeling](https://arxiv.org/html/2604.22748) | arXiv-only |

**Publication treatment** — The public response export withholds verbatim passages for all labels because exact-edition provenance was not verified. It also withholds complete generated answers and error bodies that could repeat source text. The complete original responses are preserved privately for Moodle review. Public offline verification uses recorded response status, timing, abstention flags, and saved scores. The private archive is needed to validate those flags against original answer text and inspect or re-score the underlying evidence.
