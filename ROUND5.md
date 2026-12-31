# Round 5 — Precision, Performance and Final Certification

Official Nift **v4.25.0** is now the primary runtime; v4.24.0 remains as a compatibility configuration (`.nift/config.v424.json`). The declarative task graph is in `.nift/config.v425.json` and active `.nift/config.json` (also `scripts/enable_v425_tasks.sh` / `scripts/enable_v424_config.sh`). Tasks expose clean, incremental, verification, recovery and repository-specific maintenance operations.

All code changes and verification were rerun on the isolated Round 5 Linode g6-dedicated-4 host (4 vCPU/8 GB); raw evidence is in the campaign `evidence/round5/` archive and in `benchmarks/`/`verification/`. The canonical report is generated from `r5-manifest.json`.

## Published results

- 58 pages; final verifier **0 issues**; negative controls 10/10 (both variants); upstream MkDocs Material baseline rerun recorded in campaign evidence.
- Cold build **0.80 s faithful / 0.76 s agent**; Nift build 0.05/0.05 s; settled no-change 0.12/0.12 s; single document edit 0.23/0.23 s; shared template rebuild 0.17 s for 58 pages.

## Honest gaps

Cold &lt;0.5 s and no-change &lt;75 ms targets remain missed; startup and filesystem work dominate this small workload.

## Variant

This repository is the agent-optimised variant. Verification and benchmark evidence for both variants is retained in `verification/` and the campaign archive.
