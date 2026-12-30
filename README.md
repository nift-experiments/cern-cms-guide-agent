# CMS Open Data Guide — agent-optimised — Nift migration (agent)

**Operation Hadron Banana · unofficial Nift Labs experiment · certified Nift v4.24.0**  
_Nift binary SHA-256 `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`; no Nift core changes._  
Not affiliated with, authorised by, sponsored by or endorsed by CERN or the upstream project.

## Pinned inputs and licences

- Upstream: https://github.com/cernopendata/cms-opendata-guide @ `fe78ed7f63a664f8ca3a50af2d487eb81b09340a`
- Stack: MkDocs + Material + pymdownx
- Rights: No explicit upstream licence file was found. Upstream content is not redistributed; experiment tooling/templates Apache-2.0.
- See `ATTRIBUTION.md`, `source/upstream.json`, `investigation/BASELINE.md` and `LICENSE`.

## Architecture

Compact flat Nift HTML template, data-driven navigation JSON, reduced chrome and shared vanilla search controller.

- Routes/corpus: 58 authored Markdown pages -> 58 routes; llms.txt + data/nav.json + data/docs.json exports
- Verification: 0 issues: full route/content comparison against pinned MkDocs baseline; negative controls 10/10 detected.
- Performance (agent, local workstation, **not Linode-certified**): Local workstation medians: cold full 0.527 s, settled no-change 0.067 s (0 pages), single doc edit 0.073 s (1 page), template edit 0.085 s (58 pages); public payload 6.70 MB vs faithful 7.06 MB; generated contexts 1.19 MB vs 1.53 MB.

## Reproduce

```sh
pip install -r requirements.txt   # Python-Markdown/pymdownx/PyYAML/bs4/lxml as needed
PYTHONPATH=<deps> python3 scripts/publish.py --source-dir <pinned>/docs --all --force; python3 scripts/verify.py --site public --baseline <pinned-mkdocs-site>
```

Generated contexts and output trees are gitignored. Upstream source is fetched at the pinned revision; see `investigation/BASELINE.md`.

## Known limitations

- Benchmarks were measured on a local Linux workstation, not a dedicated Linode; they are exploratory comparisons, not statistically certified Linode publication results. See campaign `evidence/provenance.json` and `HANDOVER.md`.
- This is an experimental migration of the stated scope, not a claim of complete upstream replacement (see `investigation/KNOWN-DIVERGENCES.md`).
- No official CERN endorsement or production deployment is implied.

## Licence

Experiment tooling/templates Apache-2.0. Upstream content and scientific data remain under upstream terms/notices.
