# Baseline — CMS Open Data Guide — agent-optimised (agent)

- Upstream repository: https://github.com/cernopendata/cms-opendata-guide
- Pinned commit: `fe78ed7f63a664f8ca3a50af2d487eb81b09340a`
- Upstream technology: MkDocs + Material + pymdownx
- Licence/rights: No explicit upstream licence file was found. Upstream content is not redistributed; experiment tooling/templates Apache-2.0.
- Source model: Compact flat Nift HTML template, data-driven navigation JSON, reduced chrome and shared vanilla search controller.
- Corpus counts: 58 authored Markdown pages -> 58 routes; llms.txt + data/nav.json + data/docs.json exports
- Nift version: v4.24.0 (certified release; binary SHA-256 `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`)

## Reproduction boundary

Generation/verification commands are listed in the repository README. Upstream source is acquired at the pinned commit and never modified. Outputs, generated contexts and local toolchains are gitignored. Where upstream generators are retained (Doxygen XML for C++, MkDocs baseline for CMS comparison), their role and measured cost are documented in the campaign report.

## Verification evidence

Round 2: 0 issues against pinned MkDocs baseline on both variants; negative controls 10/10; Linode Lighthouse initially exposed agent template CLS 0.945, fixed by restoring semantic layout classes and rebuilding; responsive overflow audit 0/224.

## Benchmark evidence (temporary Linode Round 2 raw samples; R1 local in archive)

Round 2 Linode (raw samples, no 95% CI): cold 0.95 s vs MkDocs Material 1.60-1.66 s; settled no-change 0.075 s (0 rebuilt); doc edit 0.150 s (1 page); template edit 0.102 s (58 pages). Public 6.70 MB; generated 1.19 MB; search 281 KB; agent adds llms.txt/nav/docs indexes.
