from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.evaluation.metrics import evaluate_deduplication, evaluate_retrieval, evaluate_routing
from backend.evaluation.report import save_reports


def main() -> None:
    report = {
        "routing": evaluate_routing(),
        "deduplication": evaluate_deduplication(),
        "retrieval": evaluate_retrieval(),
    }
    save_reports(report)
    print(f"Top-1 Routing: {report['routing']['top1_accuracy_pct']}% | Keyword Baseline: {report['routing']['keyword_accuracy_pct']}%")
    print(f"Multi-Dept Hit Rate: {report['routing']['multi_dept_hit_rate_pct']}% | Dedup P/R: {report['deduplication']['precision_pct']}%/{report['deduplication']['recall_pct']}%")
    print("Saved evaluation/results.json and evaluation/benchmark_report.md")


if __name__ == "__main__":
    main()
