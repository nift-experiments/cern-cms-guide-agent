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

0 issues: full route/content comparison against pinned MkDocs baseline; negative controls 10/10 detected.

## Benchmark evidence (local workstation; not Linode-certified)

Local workstation medians: cold full 0.527 s, settled no-change 0.067 s (0 pages), single doc edit 0.073 s (1 page), template edit 0.085 s (58 pages); public payload 6.70 MB vs faithful 7.06 MB; generated contexts 1.19 MB vs 1.53 MB.
