# Known divergences and scope limits

- Declared upstream scope is the pinned revision `fe78ed7f63a664f8ca3a50af2d487eb81b09340a`; later upstream changes are out of scope.
- Generated HTML routes are reproduced in Nift output layout; deployment path mapping is documented in the campaign report when it differs from upstream hosting (e.g. reference guide under `/reference/` instead of `/doc/master/`).
- Local verification checks content, symbol, link/anchor, search, sitemap and metadata parity. It is not a comprehensive WCAG certification and does not guarantee pixel-identical upstream theme rendering.
- Upstream content/licence limits: No explicit upstream licence file was found. Upstream content is not redistributed; experiment tooling/templates Apache-2.0.
- Benchmark provenance: Round 2 host is a deleted temporary Linode g6-dedicated-4; timings are raw samples without 95% confidence intervals; see campaign report limitations.
- Any legacy upstream broken links or out-of-scope docs are redirected/handled explicitly in scripts and documented in campaign evidence; see repository verification reports and campaign `evidence/feasibility-matrix.json`.
