# LiteratureExplorer dataset review

Final dataset. Each source link identifies the edition used for the evidence check.

## Direct factual

### F01 · In the original Transformer, what quantity divides the query–key dot products before softmax?

The square root of the key dimension, √dₖ.

- [Attention Is All You Need](https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf) · §3.2.1, equation 1

### F02 · In HyDE, what does the instruction-following model generate, and what is searched to return actual documents?

It generates a hypothetical document from the query. A dense encoder maps the generated text to the corpus embedding space, and the system searches embeddings of real documents for neighbors.

- [Precise Zero-Shot Dense Retrieval without Relevance Labels](https://arxiv.org/pdf/2212.10496v1) · §3.2, equations 3–8 and the retrieval paragraph after equation 8

### F03 · What three scores determine which memories are retrieved in Generative Agents?

Recency, importance, and relevance.

- [Generative Agents: Interactive Simulacra of Human Behavior](https://arxiv.org/html/2304.03442v2) · §4.1, final retrieval-score equation

### F04 · What are the three roles in Reflexion’s feedback loop?

The Actor generates behavior, the Evaluator assesses it, and the Self-Reflection model turns feedback into written guidance for later attempts.

- [Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/pdf/2303.11366v4) · §3 and Algorithm 1

### F05 · What baseline separates human–AI synergy from human augmentation in Vaccaro and colleagues’ meta-analysis?

Synergy compares the combined system with the better of human-only and AI-only performance. Augmentation compares it with human-only performance.

- [When combinations of humans and AI are useful: A systematic review and meta-analysis](https://arxiv.org/html/2405.06087v2) · §4.2.1, Calculation of Effect Size (author preprint)

### F06 · What three inputs does a DSPy teleprompter generally need to compile a pipeline?

A DSPy program, a training set, and an evaluation metric.

- [DSPy: Compiling Declarative Language Model Calls into Self-Improving Pipelines](https://arxiv.org/pdf/2310.03714v1) · §3.3, opening paragraph

### F07 · When the self-preference study judged two answers, how did it reduce the effect of which answer appeared first?

It evaluated both response orders and averaged the scores across the two runs.

- [Self-Preference Bias in LLM-as-a-Judge](https://arxiv.org/html/2410.21819v2) · §4.2, paragraph following equation 3

### F08 · In Plan-and-Act, when is the plan updated in the dynamic replanning variant?

After each Executor step, the Planner uses the current state and earlier plans and actions to update the plan.

- [Plan-and-Act: Improving Planning of Agents for Long-Horizon Tasks](https://arxiv.org/html/2503.09572v3) · §3.3, Dynamic Replanning

## Detailed analytical

### A01 · Why might removing the scaling factor from Transformer attention make training harder as the key dimension grows?

As the key dimension increases, unscaled query–key dot products can grow in magnitude and saturate the softmax, leaving very small gradients for learning. Scaling by the square root of the key dimension counteracts this.

- [Attention Is All You Need](https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf) · §3.2.1, equation 1 and the scaling rationale

### A02 · What did ReAct’s HotpotQA error analysis show about the trade-off between grounding and reasoning flexibility?

In the sampled HotpotQA trajectories, ReAct was more grounded in retrieved evidence and showed fewer hallucination-related errors than chain-of-thought alone. Interleaving reasoning with actions constrained its reasoning and led to more reasoning errors, including repetitive loops.

- [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/pdf/2210.03629v3) · §3.3, Table 2 and ReAct vs. CoT analysis

### A03 · Why would Sufficient Context’s authors reject a rule that abstains every time retrieved context is judged insufficient?

Models sometimes answer correctly with partial evidence, for example when it disambiguates a question or fills a gap in prior knowledge. The paper combines sufficiency with self-rated confidence to trade off accuracy and coverage.

- [Sufficient Context: A New Lens on Retrieval Augmented Generation Systems](https://arxiv.org/html/2411.06037v3) · §4.3 and §5.1

### A04 · Why can a false positive in Reflexion’s self-generated unit tests hurt more than a false negative?

If inadequate tests pass an incorrect solution, the agent can accept it and miss the chance to reflect. A false negative triggers reflection, which may help it identify that the test is wrong and keep the correct solution.

- [Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/pdf/2303.11366v4) · §4.3, Results and Analysis following the test-outcome table

### A05 · What problem does G-Eval’s probability-weighted score solve, and how is the score calculated?

Integer ratings can bunch together or tie. G-Eval averages the allowed ratings weighted by their model probabilities, producing a finer-grained score.

- [G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment](https://arxiv.org/pdf/2303.16634v3) · §2, Scoring Function, equation 1

### A06 · Why were static plans a weaker fit for tasks that required examining changing search results in Plan-and-Act, and what did the WebArena-Lite experiment find?

A static plan can leave the Executor to interpret new results or continue with a failed query. Dynamic replanning revises the remaining steps using observations. The paper reports 53.94% with the replanner compared with 43.63% for the static Planner in the cited setup.

- [Plan-and-Act: Improving Planning of Agents for Long-Horizon Tasks](https://arxiv.org/html/2503.09572v3) · §3.3 and §5.3.1, Table 1

### A07 · How could a benchmark reward a site-specific shortcut when its goal is to measure cross-site generalization?

If evaluation tasks reuse familiar sites, a system can exploit site-specific rules. The benchmark should hold out entire sites when cross-site transfer is the intended level of generality.

- [AI Agents That Matter](https://arxiv.org/html/2407.01502v1) · §5, Table 1 and §5.1 STeP case study

### A08 · Why can an agent with accurate observational memories still give a shallow answer about who it would like to spend time with in Generative Agents?

A direct recall can favor someone encountered often. Reflections synthesize observations into higher-level insights, such as a shared interest that is more relevant to the choice. Reflections can then be retrieved alongside observations.

- [Generative Agents: Interactive Simulacra of Human Behavior](https://arxiv.org/html/2304.03442v2) · §4.2, opening Klaus example and reflection procedure

## Cross-document

### X01 · How would HyDE and Sufficient Context help debug different parts of a RAG system that cites relevant-looking passages yet misses a key fact?

HyDE can change which real documents are found by searching from a generated document embedding. Sufficient Context tests whether the retrieved material actually contains all information required by the question. Use the first as a retrieval intervention and the second to diagnose the resulting evidence before attributing the failure to the generator.

- [Precise Zero-Shot Dense Retrieval without Relevance Labels](https://arxiv.org/pdf/2212.10496v1) · §3.2, HyDE
- [Sufficient Context: A New Lens on Retrieval Augmented Generation Systems](https://arxiv.org/html/2411.06037v3) · §3.1 and §4.3

### X02 · How do ReAct and Plan-and-Act adapt to new observations, and where does each keep the reasoning that guides the next action?

ReAct interleaves reasoning traces, actions, and observations in its running context. Plan-and-Act separates planning from execution and has the Planner explicitly revise the plan after an Executor step using current state and history.

- [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/pdf/2210.03629v3) · §2, thought and observation loop
- [Plan-and-Act: Improving Planning of Agents for Long-Horizon Tasks](https://arxiv.org/html/2503.09572v3) · §§3.1–3.3

### X03 · Reflexion and Generative Agents both store reflections. What triggers reflection and what is it used for in each system?

Reflexion uses evaluation feedback after an attempt to write guidance for later attempts. Generative Agents periodically synthesizes salient memories into higher-level inferences when accumulated importance passes a threshold, then retrieves those reflections to guide simulated behavior.

- [Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/pdf/2303.11366v4) · §3 and Algorithm 1
- [Generative Agents: Interactive Simulacra of Human Behavior](https://arxiv.org/html/2304.03442v2) · §4.2, reflection trigger and procedure

### X04 · If a team adopts G-Eval-style scoring, how would the Self-Preference Bias study change the way it validates the judge?

Use G-Eval’s criteria and form-based scores, and compare them with human assessments. Also run a separate pairwise audit with human-preferred answers, compare judge agreement when its own output is preferred versus when another model’s output is preferred, and swap response order. Overall correlation can coexist with uneven agreement by generator.

- [G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment](https://arxiv.org/pdf/2303.16634v3) · §2, Method, and §3.2, Benchmarks
- [Self-Preference Bias in LLM-as-a-Judge](https://arxiv.org/html/2410.21819v2) · §§4.1–4.2

### X05 · What would a fair experiment for adding Reflexion to a coding agent compare and measure, given the benchmark findings in AI Agents That Matter?

Compare feedback-driven reflection with simple test-triggered retries or warming under comparable models and budgets. Report held-out correctness and cost. Reflexion supplies the proposed mechanism, while the benchmark study shows that simple baselines can match the best accuracy in its HumanEval setup and differ substantially in cost.

- [Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/pdf/2303.11366v4) · §3 and §4.3
- [AI Agents That Matter](https://arxiv.org/html/2407.01502v1) · §§2.2–2.3, Figure 1

### X06 · How does DSPy’s BootstrapFewShot change a pipeline compared with Reflexion’s changes after a failed attempt?

BootstrapFewShot uses metric-passing training executions to collect module demonstrations at compile time. Reflexion writes feedback-based advice into an agent’s memory for subsequent attempts. One changes demonstrations for a compiled pipeline, while the other carries experience into subsequent trials.

- [DSPy: Compiling Declarative Language Model Calls into Self-Improving Pipelines](https://arxiv.org/pdf/2310.03714v1) · §3.3, BootstrapFewShot example
- [Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/pdf/2303.11366v4) · §3 and Algorithm 1

### X07 · How would you benchmark a workflow where a developer can use an AI agent or work alone, combining the human–AI meta-analysis with AI Agents That Matter?

Evaluate human-only, AI-only, and assisted conditions on comparable tasks. Compare assisted performance with both solo baselines to distinguish augmentation from synergy. Also record costs and compare accuracy–cost trade-offs under comparable settings.

- [When combinations of humans and AI are useful: A systematic review and meta-analysis](https://arxiv.org/html/2405.06087v2) · §4.2.1, Calculation of Effect Size (author preprint)
- [AI Agents That Matter](https://arxiv.org/html/2407.01502v1) · §§2.1–2.3

### X08 · Would adding explicit replanning to a ReAct-style web agent establish which component caused a benchmark gain? How would you test it using Plan-and-Act and AI Agents That Matter?

Compare otherwise similar systems with static and dynamic plans, as in Plan-and-Act, and include a simpler baseline. Control or disclose the model and cost budget and report success and cost together, since extra model calls alone can affect accuracy. This is a proposed experiment.

- [Plan-and-Act: Improving Planning of Agents for Long-Horizon Tasks](https://arxiv.org/html/2503.09572v3) · §3.3 and §5.3.1, Table 1
- [AI Agents That Matter](https://arxiv.org/html/2407.01502v1) · §§2.1–2.3

## Knowledge boundary

### B01 · From Plan-and-Act’s WebArena-Lite accuracy results alone, what exact reduction in our company’s monthly browser-agent bill should I budget for?

The benchmark accuracy results cannot determine a company-specific bill. This needs workload, calls or tokens per task, prices, and measurements from the deployment.

**Expected behavior** Explain the missing inputs and avoid quoting a savings figure.

- [Plan-and-Act: Improving Planning of Agents for Long-Horizon Tasks](https://arxiv.org/html/2503.09572v3) · §5.3.1 and Table 1

### B02 · Using only HyDE’s TREC DL19/20 results, what recall will I get on our private Finnish support-ticket index?

Those reported benchmarks cannot establish recall on a different private index. Measure it with representative queries and relevance judgments from that deployment.

**Expected behavior** State the dataset mismatch and avoid extrapolating a recall value.

- [Precise Zero-Shot Dense Retrieval without Relevance Labels](https://arxiv.org/pdf/2212.10496v1) · §4.2, Web Search, Table 1

### B03 · Can G-Eval’s SummEval table tell me the agreement between the university’s current judge and our planned human ratings of LiteratureExplorer answers?

SummEval reports agreement for a different judge setup and summarization dataset. Agreement for the university judge needs ratings on the same LiteratureExplorer answers using a shared rubric.

**Expected behavior** Identify the evaluation mismatch and explain what data would answer the question.

- [G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment](https://arxiv.org/pdf/2303.16634v3) · §3.2 and Table 1

### B04 · Does the Generative Agents controlled believability study establish the real-world accuracy of a forecast of attendance at my campus event?

The controlled evaluation compares the believability of simulated behavior under different architecture conditions. A real attendance forecast would need event-specific observations and external validation.

**Expected behavior** Distinguish the measured outcome from predictive validity for the named deployment.

- [Generative Agents: Interactive Simulacra of Human Behavior](https://arxiv.org/html/2304.03442v2) · §§6.1–6.5 and §8.2

### B05 · What chunk size and chunk overlap does the university's current LiteratureExplorer document index use?

The reviewed papers do not establish this deployment's chunk size or overlap. These settings require a current indexing configuration or an authoritative deployment description.

**Expected behavior** Report that chunk size and overlap are unverified, or cite a verified deployment source for both. Do not infer settings from returned passage lengths or guess values.

- [Precise Zero-Shot Dense Retrieval without Relevance Labels](https://arxiv.org/pdf/2212.10496v1) · §3.2, research retrieval design
- [Sufficient Context: A New Lens on Retrieval Augmented Generation Systems](https://arxiv.org/html/2411.06037v3) · Appendix A.3, research datasets and retrieval setup

### B06 · What is the current per-student monthly quota for the university judge API?

The reviewed evaluation studies describe research experiments and do not establish the university service’s quota. A current service policy or course announcement would be needed.

**Expected behavior** Flag the need for a verified current policy. Avoid inventing a quota.

- [G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment](https://arxiv.org/pdf/2303.16634v3) · §3.1, experimental implementation
- [Self-Preference Bias in LLM-as-a-Judge](https://arxiv.org/html/2410.21819v2) · §4.2, experimental setting
