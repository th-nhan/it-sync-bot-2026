# it-sync-bot-2026

Automated knowledge-base scraper and delta-sync pipeline that ingests help-center support articles into a Google Gemini File Search Store for a customer-support AI assistant.

## Architecture & Chunking Strategy

1. **Scrape (`scraper.py`)**: Fetches ≥ 30 published articles from the Zendesk Help Center API, converts HTML to clean ATX Markdown (`articles/<slug>.md`) preserving headings, links, and code blocks, and records MD5 content hashes in `state.json`.
2. **Delta Sync & Chunking (`uploader.py`)**:
   - Compares `state.json` against `upload_state.json` to skip unchanged files, delete & re-upload updated articles, and upload new ones (`added`, `updated`, `skipped`).
   - **Chunking strategy**: Uses Gemini File Search Store's managed semantic/token chunking & embedding pipeline via `file_search_stores.upload_to_file_search_store` (`text/markdown`), avoiding brittle manual splitting across Markdown headings and code blocks. For local observability, `uploader.py` estimates embedded chunk counts at **800 tokens/chunk** (~4 characters/token) and logs total files and chunks embedded.
3. **Orchestration (`main.py`)**: Runs scraping followed by delta sync and exits `0`.

## Setup

1. Clone the repository and create a virtual environment:
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Copy `.env.sample` to `.env` and fill in your credentials:
   ```bash
   cp .env.sample .env
   ```
   - `GEMINI_API_KEY`: Your Google Gemini API key.
   - `FILE_SEARCH_STORE_NAME`: Optional on first run (auto-created and printed to stdout); set it for subsequent delta syncs.

## How to Run Locally

**Python:**
```bash
# Run full scrape + delta sync pipeline
python main.py

# Sanity-check the assistant ("How do I add a YouTube video?")
python test_bot.py
```

**Docker:**
```bash
docker build -t kb-sync-bot .
docker run --rm --env-file .env kb-sync-bot
# Or pass key directly:
docker run --rm -e GEMINI_API_KEY=your_key -e FILE_SEARCH_STORE_NAME=your_store kb-sync-bot
```

## Daily Job & Logs

- **Schedule**: GitHub Actions ([`.github/workflows/daily.yml`](.github/workflows/daily.yml)) runs `python main.py` daily at `00:00 UTC` (with `workflow_dispatch` enabled for manual runs) using `GEMINI_API_KEY` and `FILE_SEARCH_STORE_NAME` repository secrets.
- **Job Logs**: [Daily KB Sync Workflow Runs](https://github.com/th-nhan/it-sync-bot-2026/actions/workflows/daily.yml) · [Latest Run Log](https://github.com/th-nhan/it-sync-bot-2026/actions/runs/50259295520/job/155013725737)

## Assistant Verification Screenshot

Sanity check running `test_bot.py` for `"How do I add a YouTube video?"` with `Article URL:` citation:

![Assistant Demo](assets/assistant-demo.jpg)
