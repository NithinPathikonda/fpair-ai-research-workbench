# Multi-Source Paper Ingestion

Papers in this lab can come from **any research database, industry journal, patent, or local file**—across any domain (AI/ML, rubber & polymer tech, manufacturing, biotech, robotics, etc.)—all normalized into a common format for AI/ML synthesis.

## Supported / Planned Source Channels (`connectors/`)

| Source | Best For | Primary Identifier |
| :--- | :--- | :--- |
| **arXiv** | Core AI/ML preprints (includes lossless `.tex` source) | `arXiv ID` / URL |
| **DAIR.AI Weekly** | Pre-vetted, highest-impact weekly AI breakthroughs (`dair-ai/AI-Papers-of-the-Week`) | arXiv ID / weekly markdown tables |
| **OpenAlex** | Cross-domain academic coverage across 250M+ works (materials, chem, engineering, ML) | OpenAlex ID / DOI |
| **Semantic Scholar** | Citation graphs, influential citations, cross-paper lineage | S2 ID / DOI / arXiv |
| **Crossref / DOI** | Journal papers (IEEE, Elsevier, ACS, Rubber Chemistry & Technology, etc.) | DOI |
| **PubMed / EuropePMC** | Biotech, healthcare, pharma, bioinformatics | PMID / PMCID |
| **Patents / Industry Docs** | Google Patents, technical datasheets, standards | Patent ID / URL |
| **Local PDFs / Markdown** | Internal reports, downloaded PDFs, scanned lab papers | File path in `sources/raw/` |

## Normalization Standard

Every ingested paper (regardless of source or domain) should be stored in `sources/raw/<source>_<id>/` with:
- Original artifact (`.pdf` and/or `.tex`)
- Unified `metadata.json` (`title`, `authors`, `year`, `source`, `domain`, `url_or_doi`, `code_repo`)
- Extracted clean text / Markdown (`extracted.md`) ready for AI/ML deconstruction in `library/`.
