# Head C Provider Comparison

## Full Golden-Set Evaluation

| Provider | Questions | Tool Choice Accuracy | Groundedness | Out-of-Scope Refusal | Avg. Latency |  Avg. Cost / Query |
| -------- | --------: | -------------------: | -----------: | -------------------: | -----------: | -----------------: |
| Rule     |        40 |               90.62% |       84.21% |                 100% |     0.4758 s |                 $0 |
| OpenAI   |        40 |                 100% |         100% |                 100% |     3.1107 s |          $0.000092 |
| Ollama   |        40 |               96.88% |     94.74%\* |                 100% |   356.8017 s | $0 hosted API cost |

## Ollama Semantic Grounding Validation

After the groundedness evaluator was improved, a targeted policy-only
evaluation was run for Ollama to avoid repeating the extremely slow
40-question CPU evaluation.

Results:

- Policy questions evaluated: 19
- Tool-choice accuracy: 94.74%
- Groundedness: 94.74%
- Correctly routed policy answers with semantic grounding: 18 / 18
- One failure: P13
- P13 was routed to `retention_score` instead of `policy_search`
- All answers that correctly used `policy_search` passed the semantic
  groundedness threshold.
- French policy questions also passed semantic grounding.

## Interpretation

### Rule Provider

The Rule Provider is the fastest and has no hosted API cost. However,
its keyword-based routing is less flexible than the LLM providers.
Its main failures came from questions whose wording did not match the
configured keyword patterns.

### OpenAI Provider

The OpenAI Provider achieved the strongest overall result:

- 100% tool-choice accuracy
- 100% groundedness
- 100% out-of-scope refusal rate
- approximately 3.1 seconds average latency

Its total API cost for the 40-question evaluation was only about
$0.0037.

### Ollama Provider

The Ollama Provider performed well in accuracy and grounding while
keeping all language-model inference local.

However, on the current CPU-only machine, latency was very high.
The full evaluation averaged approximately 357 seconds per question.

The targeted semantic-grounding validation confirmed that when Ollama
selected the correct policy tool, its generated answers remained
supported by the retrieved evidence.

## Important Groundedness Note

The original full Ollama evaluation was completed before the
groundedness metric was strengthened.

Therefore, its original 94.74% groundedness value was based primarily
on expected-source citation correctness.

The later 19-question policy-only run added semantic evidence checking
and confirmed that 18 of 18 correctly routed policy answers passed the
stronger grounding test.

The Rule and OpenAI full evaluations were rerun using the improved
groundedness calculation.
