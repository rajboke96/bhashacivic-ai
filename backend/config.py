from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "bhashacivic.db"
VECTORS_PATH = BASE_DIR / "data" / "complaint_vectors.npy"
IDS_PATH = BASE_DIR / "data" / "complaint_ids.npy"
DEPT_ANCHORS_PATH = BASE_DIR / "data" / "dept_anchors.npy"
BENCHMARK_RESULTS_PATH = BASE_DIR / "backend" / "evaluation" / "results.json"

DEPARTMENTS = [
    "Hydraulic",
    "Roads",
    "SWM",
    "Electric",
    "Storm Water Drain",
]

VALID_DEPARTMENTS = DEPARTMENTS + ["General / Ward Office"]

MUMBAI_WARDS = [
    "A (Colaba-Fort)",
    "B (Mandvi-Masjid)",
    "C (Girgaon-Marine Lines)",
    "D (Worli-Prabhadevi)",
    "E (Byculla-Mazgaon)",
    "F/N (Sion-Dharavi)",
    "F/S (Wadala-Antop Hill)",
    "G/N (Dharavi-Matunga)",
    "G/S (Dadar-Mahim)",
    "H/E (Bandra East)",
    "H/W (Bandra West)",
    "K/E (Andheri East)",
    "K/W (Andheri West-Juhu)",
    "L (Kurla-Vidyavihar)",
    "M/E (Govandi-Mankhurd)",
    "M/W (Chembur West)",
    "N (Ghatkopar)",
    "P/N (Malad)",
    "P/S (Goregaon)",
    "R/C (Borivali Central)",
    "R/N (Dahisar)",
    "R/S (Kandivali)",
    "S (Bhandup-Mulund)",
    "S (Powai)",
    "T (Mulund)",
]

DUPLICATE_THRESHOLD = 0.83
REVIEW_CONFIDENCE_THRESHOLD = 0.60
MULTI_DEPT_MARGIN = 0.03
MIN_RELEVANCE_SCORE = 0.55
