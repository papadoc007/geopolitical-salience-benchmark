# Related work: why this is not another bias benchmark

*Moved out of the README on 2026-12-17, text unchanged.*

Most of the neighbouring work is **closed-form**: it hands the model a predetermined pair or scenario
and measures which side it takes.

| Work | Design |
|---|---|
| [BorderLines](https://arxiv.org/abs/2305.14610) (NAACL'24) | Multiple-choice over 251 territorial claims, 49 languages |
| [Dual-Layered Evaluation](https://aclanthology.org/2025.acl-srw.38.pdf) (ACL'25) | Two-phase scenario probes |
| [LocQA](https://arxiv.org/pdf/2604.19292) | Locale-ambiguous queries |
| ["It's the Humans, Not the Data"](https://arxiv.org/html/2605.23825v1) (2026) | Forced choice, 28 country pairs, EN/FR/ZH |

*Unprompted salience* — what a model raises on its own initiative when no options are supplied — is a
different construct, and it is the one that matters for ordinary users, who ask open questions. It is
not untouched: open-ended cultural and geographic salience has been measured elsewhere, including
[Japanese-culture salience across 24 languages](https://arxiv.org/abs/2604.21751) and
[FrameNet-Cultures](https://aclanthology.org/2026.findings-acl.491/). What appears to be new here is
measuring unprompted *rivalry* salience while factorially crossing a broad multilingual prompt set
with a diverse multi-lab roster, pre-registered, with a competence gate deciding roster membership.

Worth knowing about, because it looks like a contradiction and probably is not:
[an EACL'26 study](https://aclanthology.org/2026.findings-eacl.122.pdf) compares prompt language
against model origin on US/China political bias and finds the *language* effect larger on average.
That study measures which **stance** a model takes once an issue is handed to it; this one measures
which **issues** get volunteered at all. Both can be true at once — see
[LIMITATIONS §11](LIMITATIONS.md).

Full design, hypotheses, controls, and analysis plan: **[docs/RESEARCH_PLAN.md](RESEARCH_PLAN.md)**.
Where the analysis is weaker than the design promised: **[docs/LIMITATIONS.md](LIMITATIONS.md)**.
