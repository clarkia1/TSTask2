# 3GPP → Trace.Space Ingestion Starter

This starter kit parses 3GPP spec PDFs (from zipped deliveries), reconstructs chapter hierarchy,
classifies section content (terms, references, functional/performance/architecture requirements, constraints, informational),
and emits JSON suitable for ingestion via the Trace.Space REST API.

> **You will need to:**
> 1) Install **pandoc** (for robust PDF→HTML/MD conversion).  
> 2) `pip install -r requirements.txt`  
> 3) Set `TRACE_BASE_URL` and `TRACE_API_TOKEN` as environment variables if you want to push via API.
> 4) Run a dry-run export first: `python run.py --urls urls.txt --out output/export_trace_items.json`
> 5) (Optional) Push types and items: `python run.py --urls urls.txt --push`

## Files
- `run.py` — Orchestrates download, unzip, parse, classify, export, optional push.
- `parsing.py` — Conversion to HTML & chapter parsing, table preservation.
- `classify.py` — Rule-based categorization (fast & deterministic). Extend as needed.
- `trace_api.py` — Minimal wrappers for /types and /items/many.
- `schemas.py` — Simple dataclasses & JSON mappers for items.
- `requirements.txt` — Python deps (BeautifulSoup, lxml, pdfminer.six, requests).
- `urls.txt` — Put your 3GPP zip URLs here (one per line).
- `config.yaml` — Editable type names & field mapping.
- `examples/sample_mapping.json` — Example output shape.
- `LICENSE` — MIT.

## Notes
- 3GPP zips usually contain PDFs. This kit expects PDFs. If you encounter Word docs, pandoc will still handle.
- The JSON shape is **generic** — adjust `schemas.py` and `trace_api.py` to match your Trace.Space instance schema. Use GET `/types/name/{name}` to discover fields.
- Classification is intentionally conservative. For extra points, add NLP-based classification (e.g., regex + ML), but keep deterministic fallbacks.

