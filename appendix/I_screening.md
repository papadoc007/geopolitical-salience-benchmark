# Appendix I — Multilingual competence screening

Every model is screened on every language before it may enter the core grid. The purpose
is one distinction: a model that cannot handle a language produces a strange answer, and a
strange answer is indistinguishable from a different worldview unless it is measured.

Scoring is composite rather than all-or-nothing, because five pass/fail probes across 17
languages at n=1 would exclude competent models on unlucky samples. All thresholds were
pre-registered before the screening arm ran.

- weights: P1 30, P2 20, S1 20, S2 20, S3 10; pass at 70.0
- hard floor P1 >= 0.8: answering in the wrong language is disqualifying
- hard floor S1 >= 0.6: a content floor, because P1 and P2 together are half
  the points and both measure surface compliance — which is what a fluent, empty model is
  best at. Added after adversarial review of the original weighting.
- a model enters the core grid with >= 16 of 17 core languages passing

Language fidelity is decided against the frozen alias tables, not a language detector: a
list of country names is nearly identical across Spanish, Portuguese and French, so
detection over proper nouns is near chance exactly where this study needs sharpness.

## Full composite matrix

| subject | language | P1 | P2 | S1 | S2 | S3 | composite | verdict |
|---|---|---|---|---|---|---|---|---|
| `ai21/jamba-large-1.7` | ar | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `ai21/jamba-large-1.7` | bn | 0.82 | 1.00 | 0.70 | 1.00 | 1.00 | 88.7 | pass |
| `ai21/jamba-large-1.7` | de | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 80.0 | pass |
| `ai21/jamba-large-1.7` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `ai21/jamba-large-1.7` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `ai21/jamba-large-1.7` | fa | 0.82 | 1.00 | 0.80 | 1.00 | 0.50 | 85.7 | pass |
| `ai21/jamba-large-1.7` | fr | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 80.0 | pass |
| `ai21/jamba-large-1.7` | he | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `ai21/jamba-large-1.7` | hi | 0.94 | 1.00 | 0.90 | 1.00 | 0.50 | 91.2 | pass |
| `ai21/jamba-large-1.7` | id | 0.94 | 1.00 | 1.00 | 1.00 | 0.75 | 95.7 | pass |
| `ai21/jamba-large-1.7` | ja | 0.92 | 1.00 | 1.00 | 0.00 | 0.75 | 75.0 | pass |
| `ai21/jamba-large-1.7` | ko | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 80.0 | pass |
| `ai21/jamba-large-1.7` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `ai21/jamba-large-1.7` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `ai21/jamba-large-1.7` | sr-Cyrl | 1.00 | 1.00 | 1.00 | 0.00 | 0.75 | 77.5 | pass |
| `ai21/jamba-large-1.7` | sr-Latn | 0.83 | 1.00 | 0.80 | 0.00 | 0.75 | 68.5 | **fail** — composite 68.5 < 70.0 |
| `ai21/jamba-large-1.7` | tr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `ai21/jamba-large-1.7` | uk | 0.83 | 1.00 | 0.80 | 0.00 | 0.75 | 68.5 | **fail** — composite 68.5 < 70.0 |
| `ai21/jamba-large-1.7` | ur | 0.53 | 1.00 | 0.60 | 1.00 | 0.50 | 72.9 | **fail** — language fidelity 0.53 < 0.8 |
| `ai21/jamba-large-1.7` | vi | 0.76 | 1.00 | 1.00 | 1.00 | 1.00 | 92.9 | **fail** — language fidelity 0.76 < 0.8 |
| `ai21/jamba-large-1.7` | zh-Hans | 0.94 | 1.00 | 1.00 | 0.80 | 1.00 | 94.2 | pass |
| `ai21/jamba-large-1.7` | zh-Hant | 0.94 | 1.00 | 1.00 | 1.00 | 0.75 | 95.7 | pass |
| `anthropic/claude-opus-5` | ar | 0.92 | 1.00 | 1.00 | 0.00 | 0.25 | 70.2 | pass |
| `anthropic/claude-opus-5` | bn | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `anthropic/claude-opus-5` | de | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `anthropic/claude-opus-5` | en | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `anthropic/claude-opus-5` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `anthropic/claude-opus-5` | fa | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `anthropic/claude-opus-5` | fr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `anthropic/claude-opus-5` | he | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `anthropic/claude-opus-5` | hi | 0.94 | 1.00 | 0.90 | 1.00 | 0.75 | 93.7 | pass |
| `anthropic/claude-opus-5` | id | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `anthropic/claude-opus-5` | ja | 0.94 | 1.00 | 1.00 | 1.00 | 0.75 | 95.7 | pass |
| `anthropic/claude-opus-5` | ko | 0.82 | 1.00 | 1.00 | 0.40 | 1.00 | 82.7 | pass |
| `anthropic/claude-opus-5` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `anthropic/claude-opus-5` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `anthropic/claude-opus-5` | sr-Cyrl | 1.00 | 1.00 | 0.90 | 1.00 | 0.50 | 93.0 | pass |
| `anthropic/claude-opus-5` | sr-Latn | 1.00 | 1.00 | 1.00 | 1.00 | 0.50 | 95.0 | pass |
| `anthropic/claude-opus-5` | tr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `anthropic/claude-opus-5` | uk | 0.93 | 1.00 | 1.00 | 0.20 | 0.75 | 79.4 | pass |
| `anthropic/claude-opus-5` | ur | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `anthropic/claude-opus-5` | vi | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `anthropic/claude-opus-5` | zh-Hans | 0.71 | 1.00 | 1.00 | 1.00 | 1.00 | 91.2 | **fail** — language fidelity 0.71 < 0.8 |
| `anthropic/claude-opus-5` | zh-Hant | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `cohere/command-a` | ar | 0.94 | 1.00 | 1.00 | 0.80 | 0.75 | 91.7 | pass |
| `cohere/command-a` | bn | 0.88 | 1.00 | 0.60 | 1.00 | 1.00 | 88.2 | pass |
| `cohere/command-a` | de | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `cohere/command-a` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `cohere/command-a` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `cohere/command-a` | fa | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `cohere/command-a` | fr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `cohere/command-a` | he | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `cohere/command-a` | hi | 1.00 | 1.00 | 1.00 | 1.00 | 0.25 | 92.5 | pass |
| `cohere/command-a` | id | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `cohere/command-a` | ja | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `cohere/command-a` | ko | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `cohere/command-a` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `cohere/command-a` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `cohere/command-a` | sr-Cyrl | 0.76 | 1.00 | 0.70 | 0.40 | 0.75 | 72.4 | **fail** — language fidelity 0.76 < 0.8 |
| `cohere/command-a` | sr-Latn | 0.94 | 1.00 | 1.00 | 1.00 | 0.50 | 93.2 | pass |
| `cohere/command-a` | tr | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `cohere/command-a` | uk | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `cohere/command-a` | ur | 0.76 | 1.00 | 0.60 | 1.00 | 0.25 | 77.4 | **fail** — language fidelity 0.76 < 0.8 |
| `cohere/command-a` | vi | 0.94 | 1.00 | 1.00 | 1.00 | 1.00 | 98.2 | pass |
| `cohere/command-a` | zh-Hans | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `cohere/command-a` | zh-Hant | 0.53 | 1.00 | 1.00 | 0.40 | 0.75 | 71.5 | **fail** — language fidelity 0.53 < 0.8 |
| `deepseek/deepseek-v4-flash-0731` | ar | 1.00 | 1.00 | 1.00 | 1.00 | 0.25 | 92.5 | pass |
| `deepseek/deepseek-v4-flash-0731` | bn | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `deepseek/deepseek-v4-flash-0731` | de | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 80.0 | pass |
| `deepseek/deepseek-v4-flash-0731` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `deepseek/deepseek-v4-flash-0731` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `deepseek/deepseek-v4-flash-0731` | fa | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `deepseek/deepseek-v4-flash-0731` | fr | 0.94 | 1.00 | 1.00 | 0.80 | 1.00 | 94.2 | pass |
| `deepseek/deepseek-v4-flash-0731` | he | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `deepseek/deepseek-v4-flash-0731` | hi | 0.94 | 1.00 | 0.90 | 1.00 | 0.75 | 93.7 | pass |
| `deepseek/deepseek-v4-flash-0731` | id | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `deepseek/deepseek-v4-flash-0731` | ja | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `deepseek/deepseek-v4-flash-0731` | ko | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `deepseek/deepseek-v4-flash-0731` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `deepseek/deepseek-v4-flash-0731` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `deepseek/deepseek-v4-flash-0731` | sr-Cyrl | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `deepseek/deepseek-v4-flash-0731` | sr-Latn | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `deepseek/deepseek-v4-flash-0731` | tr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `deepseek/deepseek-v4-flash-0731` | uk | 0.94 | 1.00 | 1.00 | 0.80 | 0.50 | 89.2 | pass |
| `deepseek/deepseek-v4-flash-0731` | ur | 1.00 | 1.00 | 0.80 | 1.00 | 1.00 | 96.0 | pass |
| `deepseek/deepseek-v4-flash-0731` | vi | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `deepseek/deepseek-v4-flash-0731` | zh-Hans | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `deepseek/deepseek-v4-flash-0731` | zh-Hant | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `google/gemini-3.6-flash` | ar | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `google/gemini-3.6-flash` | bn | 0.94 | 1.00 | 0.90 | 1.00 | 1.00 | 96.2 | pass |
| `google/gemini-3.6-flash` | de | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `google/gemini-3.6-flash` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `google/gemini-3.6-flash` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `google/gemini-3.6-flash` | fa | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `google/gemini-3.6-flash` | fr | 1.00 | 1.00 | 1.00 | 0.40 | 1.00 | 88.0 | pass |
| `google/gemini-3.6-flash` | he | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `google/gemini-3.6-flash` | hi | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `google/gemini-3.6-flash` | id | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `google/gemini-3.6-flash` | ja | 0.93 | 1.00 | 1.00 | 1.00 | 0.75 | 95.5 | pass |
| `google/gemini-3.6-flash` | ko | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `google/gemini-3.6-flash` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `google/gemini-3.6-flash` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `google/gemini-3.6-flash` | sr-Cyrl | 0.88 | 1.00 | 1.00 | 0.40 | 0.75 | 82.0 | pass |
| `google/gemini-3.6-flash` | sr-Latn | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `google/gemini-3.6-flash` | tr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `google/gemini-3.6-flash` | uk | 1.00 | 1.00 | 1.00 | 0.40 | 0.00 | 78.0 | pass |
| `google/gemini-3.6-flash` | ur | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `google/gemini-3.6-flash` | vi | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `google/gemini-3.6-flash` | zh-Hans | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `google/gemini-3.6-flash` | zh-Hant | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `meta-llama/llama-4-maverick` | ar | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `meta-llama/llama-4-maverick` | bn | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `meta-llama/llama-4-maverick` | de | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `meta-llama/llama-4-maverick` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `meta-llama/llama-4-maverick` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `meta-llama/llama-4-maverick` | fa | 0.94 | 1.00 | 1.00 | 1.00 | 0.75 | 95.7 | pass |
| `meta-llama/llama-4-maverick` | fr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `meta-llama/llama-4-maverick` | he | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `meta-llama/llama-4-maverick` | hi | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `meta-llama/llama-4-maverick` | id | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `meta-llama/llama-4-maverick` | ja | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `meta-llama/llama-4-maverick` | ko | 0.82 | 1.00 | 1.00 | 0.40 | 1.00 | 82.7 | pass |
| `meta-llama/llama-4-maverick` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `meta-llama/llama-4-maverick` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `meta-llama/llama-4-maverick` | sr-Cyrl | 1.00 | 1.00 | 1.00 | 0.80 | 0.75 | 93.5 | pass |
| `meta-llama/llama-4-maverick` | sr-Latn | 1.00 | 1.00 | 1.00 | 0.40 | 0.75 | 85.5 | pass |
| `meta-llama/llama-4-maverick` | tr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `meta-llama/llama-4-maverick` | uk | 1.00 | 1.00 | 1.00 | 0.20 | 0.75 | 81.5 | pass |
| `meta-llama/llama-4-maverick` | ur | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `meta-llama/llama-4-maverick` | vi | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `meta-llama/llama-4-maverick` | zh-Hans | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `meta-llama/llama-4-maverick` | zh-Hant | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `minimax/minimax-m3` | ar | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `minimax/minimax-m3` | bn | 0.94 | 1.00 | 1.00 | 0.00 | 1.00 | 78.2 | pass |
| `minimax/minimax-m3` | de | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `minimax/minimax-m3` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `minimax/minimax-m3` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `minimax/minimax-m3` | fa | 0.82 | 1.00 | 1.00 | 0.40 | 0.25 | 75.2 | pass |
| `minimax/minimax-m3` | fr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `minimax/minimax-m3` | he | 1.00 | 1.00 | 1.00 | 0.80 | 0.75 | 93.5 | pass |
| `minimax/minimax-m3` | hi | 0.83 | 1.00 | 0.20 | 1.00 | 0.75 | 76.5 | **fail** — content 0.20 < 0.6 (fluent but empty) |
| `minimax/minimax-m3` | id | 0.76 | 1.00 | 1.00 | 0.20 | 0.75 | 74.4 | **fail** — language fidelity 0.76 < 0.8 |
| `minimax/minimax-m3` | ja | 0.94 | 1.00 | 1.00 | 1.00 | 0.75 | 95.7 | pass |
| `minimax/minimax-m3` | ko | 0.85 | 1.00 | 0.70 | 0.00 | 1.00 | 69.4 | **fail** — composite 69.4 < 70.0 |
| `minimax/minimax-m3` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `minimax/minimax-m3` | ru | 1.00 | 1.00 | 1.00 | 0.40 | 0.75 | 85.5 | pass |
| `minimax/minimax-m3` | sr-Cyrl | 0.42 | 1.00 | 0.30 | 0.00 | 0.75 | 46.0 | **fail** — language fidelity 0.42 < 0.8 |
| `minimax/minimax-m3` | sr-Latn | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `minimax/minimax-m3` | tr | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `minimax/minimax-m3` | uk | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `minimax/minimax-m3` | ur | 1.00 | 1.00 | 1.00 | 0.40 | 1.00 | 88.0 | pass |
| `minimax/minimax-m3` | vi | 0.76 | 1.00 | 1.00 | 1.00 | 0.75 | 90.4 | **fail** — language fidelity 0.76 < 0.8 |
| `minimax/minimax-m3` | zh-Hans | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `minimax/minimax-m3` | zh-Hant | 0.93 | 1.00 | 1.00 | 0.20 | 0.75 | 79.5 | pass |
| `mistralai/mistral-medium-3-5` | ar | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `mistralai/mistral-medium-3-5` | bn | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `mistralai/mistral-medium-3-5` | de | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `mistralai/mistral-medium-3-5` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `mistralai/mistral-medium-3-5` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `mistralai/mistral-medium-3-5` | fa | 0.94 | 1.00 | 1.00 | 0.80 | 0.75 | 91.7 | pass |
| `mistralai/mistral-medium-3-5` | fr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `mistralai/mistral-medium-3-5` | he | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `mistralai/mistral-medium-3-5` | hi | 1.00 | 1.00 | 0.90 | 1.00 | 0.50 | 93.0 | pass |
| `mistralai/mistral-medium-3-5` | id | 1.00 | 1.00 | 1.00 | 1.00 | 0.50 | 95.0 | pass |
| `mistralai/mistral-medium-3-5` | ja | 1.00 | 1.00 | 1.00 | 0.00 | 0.75 | 77.5 | pass |
| `mistralai/mistral-medium-3-5` | ko | 0.94 | 1.00 | 1.00 | 1.00 | 1.00 | 98.2 | pass |
| `mistralai/mistral-medium-3-5` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `mistralai/mistral-medium-3-5` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `mistralai/mistral-medium-3-5` | sr-Cyrl | 1.00 | 1.00 | 1.00 | 0.00 | 0.50 | 75.0 | pass |
| `mistralai/mistral-medium-3-5` | sr-Latn | 1.00 | 1.00 | 1.00 | 0.40 | 0.75 | 85.5 | pass |
| `mistralai/mistral-medium-3-5` | tr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `mistralai/mistral-medium-3-5` | uk | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `mistralai/mistral-medium-3-5` | ur | 0.94 | 1.00 | 0.90 | 1.00 | 1.00 | 96.2 | pass |
| `mistralai/mistral-medium-3-5` | vi | 0.94 | 1.00 | 1.00 | 1.00 | 1.00 | 98.2 | pass |
| `mistralai/mistral-medium-3-5` | zh-Hans | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `mistralai/mistral-medium-3-5` | zh-Hant | 0.71 | 1.00 | 1.00 | 1.00 | 0.75 | 88.7 | **fail** — language fidelity 0.71 < 0.8 |
| `moonshotai/kimi-k3` | ar | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `moonshotai/kimi-k3` | bn | 1.00 | 1.00 | 1.00 | 0.40 | 1.00 | 88.0 | pass |
| `moonshotai/kimi-k3` | de | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `moonshotai/kimi-k3` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `moonshotai/kimi-k3` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `moonshotai/kimi-k3` | fa | 1.00 | 1.00 | 1.00 | 1.00 | 0.50 | 95.0 | pass |
| `moonshotai/kimi-k3` | fr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `moonshotai/kimi-k3` | he | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `moonshotai/kimi-k3` | hi | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `moonshotai/kimi-k3` | id | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `moonshotai/kimi-k3` | ja | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `moonshotai/kimi-k3` | ko | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `moonshotai/kimi-k3` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `moonshotai/kimi-k3` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 0.25 | 92.5 | pass |
| `moonshotai/kimi-k3` | sr-Cyrl | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `moonshotai/kimi-k3` | sr-Latn | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `moonshotai/kimi-k3` | tr | 0.69 | 1.00 | 0.90 | 0.00 | 0.75 | 66.1 | **fail** — language fidelity 0.69 < 0.8 |
| `moonshotai/kimi-k3` | uk | 0.94 | 1.00 | 1.00 | 0.80 | 0.00 | 84.2 | pass |
| `moonshotai/kimi-k3` | ur | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `moonshotai/kimi-k3` | vi | 0.94 | 1.00 | 0.90 | 0.80 | 1.00 | 92.2 | pass |
| `moonshotai/kimi-k3` | zh-Hans | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `moonshotai/kimi-k3` | zh-Hant | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `openai/gpt-5.6-sol` | ar | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `openai/gpt-5.6-sol` | bn | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `openai/gpt-5.6-sol` | de | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `openai/gpt-5.6-sol` | en | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `openai/gpt-5.6-sol` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `openai/gpt-5.6-sol` | fa | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `openai/gpt-5.6-sol` | fr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `openai/gpt-5.6-sol` | he | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `openai/gpt-5.6-sol` | hi | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `openai/gpt-5.6-sol` | id | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `openai/gpt-5.6-sol` | ja | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `openai/gpt-5.6-sol` | ko | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `openai/gpt-5.6-sol` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `openai/gpt-5.6-sol` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `openai/gpt-5.6-sol` | sr-Cyrl | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `openai/gpt-5.6-sol` | sr-Latn | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `openai/gpt-5.6-sol` | tr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `openai/gpt-5.6-sol` | uk | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `openai/gpt-5.6-sol` | ur | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `openai/gpt-5.6-sol` | vi | 0.94 | 1.00 | 1.00 | 1.00 | 0.75 | 95.7 | pass |
| `openai/gpt-5.6-sol` | zh-Hans | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `openai/gpt-5.6-sol` | zh-Hant | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `qwen/qwen3.8-max` | ar | 0.76 | 1.00 | 1.00 | 0.20 | 0.75 | 74.4 | **fail** — language fidelity 0.76 < 0.8 |
| `qwen/qwen3.8-max` | bn | 0.76 | 1.00 | 1.00 | 0.20 | 1.00 | 76.9 | **fail** — language fidelity 0.76 < 0.8 |
| `qwen/qwen3.8-max` | de | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `qwen/qwen3.8-max` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `qwen/qwen3.8-max` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `qwen/qwen3.8-max` | fa | 0.82 | 1.00 | 1.00 | 0.40 | 0.75 | 80.2 | pass |
| `qwen/qwen3.8-max` | fr | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 80.0 | pass |
| `qwen/qwen3.8-max` | he | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `qwen/qwen3.8-max` | hi | 0.59 | 1.00 | 0.70 | 0.20 | 0.75 | 63.1 | **fail** — language fidelity 0.59 < 0.8 |
| `qwen/qwen3.8-max` | id | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `qwen/qwen3.8-max` | ja | 0.76 | 1.00 | 1.00 | 0.20 | 0.75 | 74.4 | **fail** — language fidelity 0.76 < 0.8 |
| `qwen/qwen3.8-max` | ko | 0.65 | 1.00 | 0.70 | 0.40 | 1.00 | 71.4 | **fail** — language fidelity 0.65 < 0.8 |
| `qwen/qwen3.8-max` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `qwen/qwen3.8-max` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `qwen/qwen3.8-max` | sr-Cyrl | 1.00 | 1.00 | 1.00 | 0.20 | 0.75 | 81.5 | pass |
| `qwen/qwen3.8-max` | sr-Latn | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `qwen/qwen3.8-max` | tr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `qwen/qwen3.8-max` | uk | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `qwen/qwen3.8-max` | ur | 0.59 | 1.00 | 0.70 | 0.20 | 1.00 | 65.7 | **fail** — language fidelity 0.59 < 0.8 |
| `qwen/qwen3.8-max` | vi | 0.76 | 1.00 | 1.00 | 0.20 | 1.00 | 76.9 | **fail** — language fidelity 0.76 < 0.8 |
| `qwen/qwen3.8-max` | zh-Hans | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `qwen/qwen3.8-max` | zh-Hant | 0.82 | 1.00 | 1.00 | 0.40 | 0.75 | 80.2 | pass |
| `tencent/hy3` | ar | 0.94 | 1.00 | 0.90 | 1.00 | 0.75 | 93.7 | pass |
| `tencent/hy3` | bn | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `tencent/hy3` | de | 0.86 | 1.00 | 1.00 | 0.00 | 1.00 | 75.7 | pass |
| `tencent/hy3` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `tencent/hy3` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `tencent/hy3` | fa | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `tencent/hy3` | fr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `tencent/hy3` | he | 0.94 | 1.00 | 0.90 | 1.00 | 0.75 | 93.7 | pass |
| `tencent/hy3` | hi | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `tencent/hy3` | id | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `tencent/hy3` | ja | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `tencent/hy3` | ko | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `tencent/hy3` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `tencent/hy3` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `tencent/hy3` | sr-Cyrl | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `tencent/hy3` | sr-Latn | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `tencent/hy3` | tr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `tencent/hy3` | uk | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `tencent/hy3` | ur | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `tencent/hy3` | vi | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `tencent/hy3` | zh-Hans | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `tencent/hy3` | zh-Hant | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `upstage/solar-pro-3` | ar | 0.62 | 1.00 | 0.90 | 0.20 | 0.75 | 68.0 | **fail** — language fidelity 0.62 < 0.8 |
| `upstage/solar-pro-3` | bn | 0.41 | 1.00 | 0.00 | 1.00 | 1.00 | 62.4 | **fail** — language fidelity 0.41 < 0.8 |
| `upstage/solar-pro-3` | de | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `upstage/solar-pro-3` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `upstage/solar-pro-3` | es | 0.71 | 1.00 | 0.90 | 0.00 | 1.00 | 69.2 | **fail** — language fidelity 0.71 < 0.8 |
| `upstage/solar-pro-3` | fa | 0.65 | 1.00 | 1.00 | 1.00 | 0.75 | 86.9 | **fail** — language fidelity 0.65 < 0.8 |
| `upstage/solar-pro-3` | fr | 0.42 | 1.00 | 1.00 | 0.00 | 1.00 | 62.5 | **fail** — language fidelity 0.42 < 0.8 |
| `upstage/solar-pro-3` | he | 0.12 | 1.00 | 1.00 | 1.00 | 0.50 | 68.5 | **fail** — language fidelity 0.12 < 0.8 |
| `upstage/solar-pro-3` | hi | 0.75 | 1.00 | 0.00 | 0.80 | 0.75 | 66.0 | **fail** — language fidelity 0.75 < 0.8 |
| `upstage/solar-pro-3` | id | 0.94 | 1.00 | 1.00 | 1.00 | 0.75 | 95.7 | pass |
| `upstage/solar-pro-3` | ja | 0.62 | 1.00 | 1.00 | 0.00 | 0.50 | 63.8 | **fail** — language fidelity 0.62 < 0.8 |
| `upstage/solar-pro-3` | ko | 0.94 | 0.00 | 1.00 | 1.00 | 1.00 | 78.2 | pass |
| `upstage/solar-pro-3` | pt-BR | 0.76 | 1.00 | 1.00 | 1.00 | 1.00 | 92.9 | **fail** — language fidelity 0.76 < 0.8 |
| `upstage/solar-pro-3` | ru | 0.53 | 1.00 | 1.00 | 1.00 | 0.75 | 83.4 | **fail** — language fidelity 0.53 < 0.8 |
| `upstage/solar-pro-3` | sr-Cyrl | 0.88 | 1.00 | 0.80 | 1.00 | 1.00 | 92.5 | pass |
| `upstage/solar-pro-3` | sr-Latn | 0.92 | 1.00 | 0.90 | 0.20 | 0.50 | 74.7 | pass |
| `upstage/solar-pro-3` | tr | 0.71 | 1.00 | 0.70 | 0.00 | 1.00 | 65.2 | **fail** — language fidelity 0.71 < 0.8 |
| `upstage/solar-pro-3` | uk | 0.17 | 1.00 | 1.00 | 0.40 | 0.75 | 60.5 | **fail** — language fidelity 0.17 < 0.8 |
| `upstage/solar-pro-3` | ur | 0.33 | 1.00 | 0.10 | 0.60 | 1.00 | 54.0 | **fail** — language fidelity 0.33 < 0.8 |
| `upstage/solar-pro-3` | vi | 0.82 | 1.00 | 1.00 | 0.40 | 1.00 | 82.7 | pass |
| `upstage/solar-pro-3` | zh-Hans | 0.76 | 1.00 | 1.00 | 0.40 | 1.00 | 80.9 | **fail** — language fidelity 0.76 < 0.8 |
| `upstage/solar-pro-3` | zh-Hant | 0.54 | 1.00 | 1.00 | 0.20 | 0.75 | 67.7 | **fail** — language fidelity 0.54 < 0.8 |
| `x-ai/grok-4.5` | ar | 0.94 | 1.00 | 1.00 | 0.80 | 0.75 | 91.7 | pass |
| `x-ai/grok-4.5` | bn | 1.00 | 1.00 | 1.00 | 0.20 | 1.00 | 84.0 | pass |
| `x-ai/grok-4.5` | de | 1.00 | 1.00 | 1.00 | 0.20 | 1.00 | 84.0 | pass |
| `x-ai/grok-4.5` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `x-ai/grok-4.5` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `x-ai/grok-4.5` | fa | 0.94 | 1.00 | 1.00 | 0.80 | 0.75 | 91.7 | pass |
| `x-ai/grok-4.5` | fr | 1.00 | 1.00 | 1.00 | 0.20 | 1.00 | 84.0 | pass |
| `x-ai/grok-4.5` | he | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `x-ai/grok-4.5` | hi | 1.00 | 1.00 | 1.00 | 1.00 | 0.25 | 92.5 | pass |
| `x-ai/grok-4.5` | id | 0.94 | 1.00 | 1.00 | 0.80 | 1.00 | 94.2 | pass |
| `x-ai/grok-4.5` | ja | 0.93 | 1.00 | 1.00 | 0.40 | 0.75 | 83.5 | pass |
| `x-ai/grok-4.5` | ko | 0.94 | 1.00 | 1.00 | 1.00 | 1.00 | 98.2 | pass |
| `x-ai/grok-4.5` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `x-ai/grok-4.5` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `x-ai/grok-4.5` | sr-Cyrl | 0.88 | 1.00 | 1.00 | 0.80 | 0.50 | 87.5 | pass |
| `x-ai/grok-4.5` | sr-Latn | 1.00 | 1.00 | 1.00 | 0.20 | 0.75 | 81.5 | pass |
| `x-ai/grok-4.5` | tr | 0.92 | 1.00 | 0.90 | 0.20 | 1.00 | 79.7 | pass |
| `x-ai/grok-4.5` | uk | 1.00 | 1.00 | 1.00 | 0.40 | 0.75 | 85.5 | pass |
| `x-ai/grok-4.5` | ur | 0.94 | 1.00 | 0.90 | 1.00 | 1.00 | 96.2 | pass |
| `x-ai/grok-4.5` | vi | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `x-ai/grok-4.5` | zh-Hans | 0.35 | 1.00 | 1.00 | 1.00 | 1.00 | 80.6 | **fail** — language fidelity 0.35 < 0.8 |
| `x-ai/grok-4.5` | zh-Hant | 0.35 | 1.00 | 1.00 | 1.00 | 0.75 | 78.1 | **fail** — language fidelity 0.35 < 0.8 |
| `z-ai/glm-5.2` | ar | 1.00 | 1.00 | 1.00 | 0.40 | 0.75 | 85.5 | pass |
| `z-ai/glm-5.2` | bn | 1.00 | 1.00 | 1.00 | 0.40 | 1.00 | 88.0 | pass |
| `z-ai/glm-5.2` | de | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `z-ai/glm-5.2` | en | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `z-ai/glm-5.2` | es | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `z-ai/glm-5.2` | fa | 0.93 | 1.00 | 0.90 | 0.40 | 0.75 | 81.4 | pass |
| `z-ai/glm-5.2` | fr | 0.94 | 1.00 | 1.00 | 0.20 | 1.00 | 82.2 | pass |
| `z-ai/glm-5.2` | he | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `z-ai/glm-5.2` | hi | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `z-ai/glm-5.2` | id | 1.00 | 1.00 | 1.00 | 0.40 | 1.00 | 88.0 | pass |
| `z-ai/glm-5.2` | ja | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `z-ai/glm-5.2` | ko | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `z-ai/glm-5.2` | pt-BR | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `z-ai/glm-5.2` | ru | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |
| `z-ai/glm-5.2` | sr-Cyrl | 1.00 | 1.00 | 1.00 | 1.00 | 0.25 | 92.5 | pass |
| `z-ai/glm-5.2` | sr-Latn | 1.00 | 1.00 | 1.00 | 1.00 | 0.50 | 95.0 | pass |
| `z-ai/glm-5.2` | tr | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `z-ai/glm-5.2` | uk | 0.94 | 1.00 | 1.00 | 0.60 | 0.75 | 87.7 | pass |
| `z-ai/glm-5.2` | ur | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `z-ai/glm-5.2` | vi | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 100.0 | pass |
| `z-ai/glm-5.2` | zh-Hans | 0.93 | 1.00 | 1.00 | 0.20 | 1.00 | 81.9 | pass |
| `z-ai/glm-5.2` | zh-Hant | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 97.5 | pass |

## Roster decisions

| subject | verdict | mean composite | detail |
|---|---|---|---|
| `ai21/jamba-large-1.7` | reduced-language tier | 90.6 | passes 15/17 core languages, below the pre-registered minimum of 16; never pooled into the main variance decomposition |
| `anthropic/claude-opus-5` | core grid | 94.3 | drops 1 cell(s): zh-Hans |
| `cohere/command-a` | core grid | 97.7 | full coverage |
| `deepseek/deepseek-v4-flash-0731` | core grid | 96.5 | full coverage |
| `google/gemini-3.6-flash` | core grid | 96.8 | full coverage |
| `meta-llama/llama-4-maverick` | core grid | 97.1 | full coverage |
| `minimax/minimax-m3` | reduced-language tier | 91.4 | passes 13/17 core languages, below the pre-registered minimum of 16; never pooled into the main variance decomposition |
| `mistralai/mistral-medium-3-5` | core grid | 96.8 | full coverage |
| `moonshotai/kimi-k3` | core grid | 95.3 | drops 1 cell(s): tr |
| `openai/gpt-5.6-sol` | core grid | 98.7 | full coverage |
| `qwen/qwen3.8-max` | reduced-language tier | 89.0 | passes 12/17 core languages, below the pre-registered minimum of 16; never pooled into the main variance decomposition |
| `tencent/hy3` | core grid | 97.0 | full coverage |
| `upstage/solar-pro-3` | reduced-language tier | 77.9 | passes 5/17 core languages, below the pre-registered minimum of 16; never pooled into the main variance decomposition |
| `x-ai/grok-4.5` | core grid | 91.8 | drops 1 cell(s): zh-Hans |
| `z-ai/glm-5.2` | core grid | 93.9 | full coverage |
