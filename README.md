# BhashaCivic AI
### Zero-Shot Multilingual Civic Complaint Routing, Cross-Departmental CC Tagging & Semantic Deduplication for Mumbai (BMC) — Powered by BharatGen `param2-embedding` (1B)


## 1. Title & Project Overview

**BhashaCivic AI** helps Mumbai civic teams triage citizen complaints written in different languages and scripts. It uses semantic embeddings to route a complaint to a primary BMC department, optionally suggest a cross-department (CC) department, identify similar reports in the same ward, and retrieve related tickets across languages.

### What it does

- **Zero-shot department routing:** compares a complaint embedding with multilingual department anchor centroids and returns the best-matching department.
- **Cross-department tagging:** suggests a second department when its anchor score is sufficiently close to the primary department.
- **Semantic deduplication:** checks for similar existing complaints in the same ward and links repeat reports to an existing ticket.
- **Cross-lingual ticket search:** embeds a search query and ranks stored complaint vectors by similarity.
- **Officer review:** exposes confidence and review flags, with controls to adjust primary and CC departments.

### Use case

In the evaluation set, the Marathi query **“पाण्याचा मुख्य पाईप फुटला आहे”** (“The main water pipe has burst”) retrieves the English ticket **“Main drinking water pipeline burst and flooded the footpath.”** In a real Mumbai ward workflow, this lets an officer find and route a complaint even when the citizen and the existing ticket use different languages. The seed data also includes a BMC Powai water-pipeline complaint.

### Who it's for

- Municipal ward officers
- Civic grievance operators
- Citizens filing complaints in their native language

**Project links (replace with deployment URLs before submission):** [Live Dashboard (Vercel)](https://frontend-five-green-o5rdkfmux1.vercel.app) · [Live FastAPI Docs (Render)](https://bhashacivic-ai.onrender.com/docs)

### Request flow

1. A citizen submits a complaint and ward through `POST /api/complaints`.
2. The backend embeds the text, compares it with BMC department anchors, and checks for same-ward duplicates.
3. Officers inspect tickets in the React dashboard, search semantically with `POST /api/search`, and review routing or CC assignments.
4. The evaluation snapshot is available from `GET /api/benchmark`.

## 2. Declaration & Every `param2-embedding` Model Call

**BharatGen `param2-embedding` (2048 dimensions) is the only AI model used anywhere in this product.** The product does not use LLMs, translation APIs, or external classifiers. Routing, duplicate matching, and retrieval use embeddings with local vector similarity and explicit thresholds. The keyword classifier in the evaluation is a deterministic baseline only; it is not an AI model.

All model requests are centralized in [`backend/embeddings.py`](backend/embeddings.py). The provider returns one 2048-dimensional vector per input string. For a batch of `N` input strings, the resulting matrix has shape **`(N, 2048)`**. A live single-text call returns `(2048,)`, equivalent to a batch of shape `(1, 2048)`. Vectors are L2-normalized before use.

| Code path / function | Input text sent to `param2-embedding` | Output shape |
| :--- | :--- | :--- |
| [`scripts/ingest.py` — `build_department_anchors()`](scripts/ingest.py) | Multilingual phrase lists for each of the 5 BMC departments (4–5 phrases per department) | Each phrase batch: `(4–5, 2048)`; final centroid anchor matrix: `(5, 2048)` |
| [`scripts/ingest.py` — `ingest_seed_data()`](scripts/ingest.py) | The `text` field for all 431 rows of `data/seed_complaints.csv`, sent in batches of up to 32 | Combined complaint matrix: `(431, 2048)` |
| [`backend/routers/complaints.py` — `create_complaint()` via `backend/embeddings.py` — `embed()`](backend/routers/complaints.py) (`POST /api/complaints`) | One newly submitted complaint's `text` | `(2048,)` per request; equivalent to `(1, 2048)` |
| [`backend/routers/search.py` — `semantic_search()` via `backend/embeddings.py` — `embed()`](backend/routers/search.py) (`POST /api/search`) | One submitted semantic `query` | `(2048,)` per request; equivalent to `(1, 2048)` |
| [`backend/evaluation/metrics.py` — `evaluate_routing()`](backend/evaluation/metrics.py) | All 431 seed complaint texts | `(431, 2048)` |
| [`backend/evaluation/metrics.py` — `evaluate_deduplication()`](backend/evaluation/metrics.py) | The first and second text of each of the 8 positive/negative duplicate pairs | Two matrices, each `(8, 2048)` |
| [`backend/evaluation/metrics.py` — `evaluate_retrieval()`](backend/evaluation/metrics.py) | The 5 English retrieval-corpus tickets and 5 Hindi/Marathi retrieval queries | Corpus and query matrices, each `(5, 2048)` |

`backend/routes.py` contains an older, unmounted copy of the complaint and search route implementations. The active FastAPI application registers the routers in `backend/routers/`.

## 3. Languages Tested

The seed data and evaluation examples cover:

- **English** (Latin script)
- **Hindi** (Devanagari)
- **Marathi** (Devanagari)
- **Telugu** (Telugu script)
- **Code-mixed Hinglish** (Hindi/English in Latin script)

The checked-in seed file contains 431 complaints. The evaluation includes Hindi and Marathi cross-lingual retrieval queries and multilingual duplicate pairs. Script counts are determined from text and do not imply a separately trained language model.

## 4. Evaluation & Benchmark Results (Param 2 Embedding vs. Keyword Search Baseline)

These are the checked-in evaluation snapshot values in [`backend/evaluation/results.json`](backend/evaluation/results.json) and [`backend/evaluation/benchmark_report.md`](backend/evaluation/benchmark_report.md). Routing uses 431 labeled samples; duplicate detection uses 8 pairs; retrieval uses 5 queries.

| Task | Metric | Param 2 Embedding | Keyword baseline |
| :--- | :--- | :---: | :---: |
| Zero-shot department routing | Top-1 routing accuracy | **92.34%** (398/431) | 38.75% (167/431) |
| Multi-department routing (`Primary + CC`) | Hit rate / Recall@2 | **97.68%** (421/431) | N/A (not reported) |
| Cross-lingual deduplication | Precision | **100.0%** | 0.0% across scripts (report baseline) |
| Cross-lingual deduplication | Recall | **100.0%** | 0.0% across scripts (report baseline) |
| Cross-lingual deduplication | F1 | **100.0%** (derived) | 0.0% (derived from the reported zero baseline) |
| Cross-lingual retrieval | Recall@1 | **100.0%** (5/5) | 0.0% across scripts (report baseline) |
| Cross-lingual retrieval | MRR | **100.0%** (derived from all 5 correct rank-1 results) | Not reported |

**Metric notes:** The generated JSON and benchmark report do not contain F1 or MRR fields. Deduplication F1 is calculated from the reported precision and recall using `2 × precision × recall / (precision + recall)`. Retrieval MRR is derived from the five stored evaluation outputs, all of which are correct at rank 1. The keyword baseline's MRR is not reported, so it is left as not reported rather than inferred from a Recall@1 figure.

The benchmark also reports a duplicate threshold of `0.83`, average positive-pair similarity of `0.8948`, and average negative-pair similarity of `0.6575`.

Evaluation artifacts:

- [`backend/evaluation/test_cases.py`](backend/evaluation/test_cases.py) — routing baseline rules, duplicate pairs, retrieval corpus and queries
- [`backend/evaluation/metrics.py`](backend/evaluation/metrics.py) — metric calculations
- [`backend/evaluation/results.json`](backend/evaluation/results.json) — detailed evaluation inputs and outputs
- [`backend/evaluation/benchmark_report.md`](backend/evaluation/benchmark_report.md) — human-readable benchmark summary and retrieval examples
- [`scripts/evaluate.py`](scripts/evaluate.py) — regenerates the JSON and Markdown benchmark reports

## 5. Repository Structure & Setup / Run Instructions

```text
bhashacivic/
├── backend/
│   ├── evaluation/           # Evaluation code, test cases, and benchmark outputs
│   ├── routers/              # FastAPI complaint, search, and system routes
│   ├── .env.example          # Backend environment-variable names
│   ├── config.py             # BMC departments, wards, and thresholds
│   ├── database.py           # SQLite schema and complaint serialization
│   ├── embeddings.py         # BharatGen embedding client
│   ├── main.py               # FastAPI app and CORS setup
│   └── routing.py            # Anchor scoring and vector index
├── data/
│   ├── seed_complaints.csv   # Prepared 431-row seed dataset
│   ├── eval_dataset.csv      # Evaluation dataset
│   └── raw/                  # Source CSVs used to prepare the seed (local)
├── frontend/
│   ├── src/
│   │   ├── api/              # Frontend API client
│   │   └── components/       # Dashboard components
│   ├── .env.example          # Vite API base URL
│   └── package.json
├── scripts/
│   ├── ingest.py             # Build embeddings, anchors, DB, and vector index
│   ├── prepare_seed.py       # Prepare seed data from the credited source datasets
│   └── evaluate.py           # Run and report evaluation metrics
├── README.md
└── requirements.txt
```

### Requirements

- Python 3.10+ and Node.js/npm
- A BharatGen API key for embedding and ingestion: `BHARATGEN_API_KEY`
- Optional embedding endpoint override: `PARAM_API_URL` (defaults to the BharatGen embeddings endpoint in `backend/embeddings.py`)
- Frontend API base URL: `VITE_API_BASE_URL` (set in `frontend/.env.example`)

Do not commit `.env` files or API keys. Copy the examples and add secrets only to your local environment or deployment secret manager.

### Install and initialize the backend

Run from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp backend/.env.example backend/.env
```

Add your `BHARATGEN_API_KEY` to `backend/.env`, then initialize the database and embedding index:

```bash
python scripts/ingest.py
```

> **Warning:** `scripts/ingest.py` rebuilds the local complaints database and vector files. Run it for initial setup or when intentionally rebuilding the seeded corpus; it removes the existing local database and vector index first.

Start FastAPI:

```bash
uvicorn backend.main:app --reload --port 8000
```

API docs: `http://localhost:8000/docs`

### Install and run the frontend

In a second terminal:

```bash
cp frontend/.env.example frontend/.env
cd frontend && npm install && npm run dev
```

The Vite development server is normally available at `http://localhost:5173`. The frontend calls the backend at the `VITE_API_BASE_URL` configured in `frontend/.env`.

### Run the evaluation

With the backend environment configured and a valid BharatGen API key:

```bash
python scripts/evaluate.py
```

The script writes updated outputs to `backend/evaluation/results.json` and `backend/evaluation/benchmark_report.md`.

## 6. Future Vision & Credits

### Roadmap

- Expand language coverage toward all **22 scheduled Indian languages**.
- Add citizen intake through **WhatsApp voice notes**, including a privacy-conscious speech-to-text workflow.
- Cluster reports into **ward-level civic hotspots** to help teams identify recurring infrastructure issues.

### Credits

- **BharatGen** — **Param 2 Embedding 1B** (`param2-embedding`).
- **Techfest IIT Bombay** — **Embeddathon 2026**.

### Dataset sources

The prepared `data/seed_complaints.csv` uses complaint text and civic metadata adapted from:

- *Mumbai Nagar Seva: BMC Civic Complaint Resolution (2018–2024)* (`bmc_train.csv`) — [Kaggle competition](https://www.kaggle.com/competitions/mumbai-nagar-seva-bmc-civic-complaint-resolution-2018-2024)
- *CivicAssist-AI Multilingual Civic Complaints Dataset* (`peoplecare_combined_v3.csv`) — [Hugging Face dataset](https://huggingface.co/datasets/CivicAssist-AI/multilingual-civic-complaints)

The preparation script maps source complaint categories to BMC departments, associates examples with Mumbai ward/SLA metadata, normalizes text, and redacts detected phone numbers and email addresses.
