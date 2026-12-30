# Migration status — CMS Open Data Guide — agent-optimised

**Status:** complete for declared campaign scope; verified, with Round 2 temporary-Linode benchmark samples and documented limitations.

- Faithful/agent mode: agent
- Corpus: 58 authored Markdown pages -> 58 routes; llms.txt + data/nav.json + data/docs.json exports
- Verification: Round 2: 0 issues against pinned MkDocs baseline on both variants; negative controls 10/10; Linode Lighthouse initially exposed agent template CLS 0.945, fixed by restoring semantic layout classes and rebuilding; responsive overflow audit 0/224.
- Limitations: Linode samples are raw (no 95% CI); expanded ROOT Reference has one known TOC anchor issue; Open Data batch maintenance has 2-3/31,671 route divergences; upstream rights/scope caveats in `KNOWN-DIVERGENCES.md`; no generated `public/` artifacts committed.
