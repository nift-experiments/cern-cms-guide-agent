# HANDOVER — CMS Open Data Guide — agent-optimised (agent)

## Status: verified migration complete for declared scope

- Pinned upstream: https://github.com/cernopendata/cms-opendata-guide @ `fe78ed7f63a664f8ca3a50af2d487eb81b09340a`.
- Nift: certified v4.24.0, binary SHA-256 `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`, no core modifications.
- Verification: 0 issues: full route/content comparison against pinned MkDocs baseline; negative controls 10/10 detected.
- Performance (local host, NOT Linode-certified): Local workstation medians: cold full 0.527 s, settled no-change 0.067 s (0 pages), single doc edit 0.073 s (1 page), template edit 0.085 s (58 pages); public payload 6.70 MB vs faithful 7.06 MB; generated contexts 1.19 MB vs 1.53 MB.
- Evidence files: `verification/` (committed reports) and campaign `evidence/provenance.json`, `evidence/benchmarks_*.json`, `evidence/incremental_tests.json`.

## Entry points

- Preparation/publication scripts are under `scripts/` (see README reproduce commands).
- `mode.json` distinguishes faithful vs agent-optimised repository.
- `source/upstream.json` records pinned revision and scope.

## Current limitations / handover notes

- All published timings in this campaign are local exploratory measurements. No Linode instance was provisioned; estimated Linode expenditure for this campaign is US$0.00. A future round should repeat the benchmark matrix on a Linode per campaign protocol.
- Generated output and upstream source can be recreated from the pinned revision; large outputs are gitignored.
- See `investigation/KNOWN-DIVERGENCES.md` for explicit scope boundaries and divergences.
- Do not modify Nift core; report any core issue with a minimal reproduction separately.
