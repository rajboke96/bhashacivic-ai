import json
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent


def save_reports(report: dict) -> None:
    json_path = EVAL_DIR / "results.json"
    md_path = EVAL_DIR / "benchmark_report.md"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    r, d, q = report["routing"], report["deduplication"], report["retrieval"]
    lines = [
        "# BhashaCivic AI — Evaluation Benchmark Report",
        "",
        "| Task | Metric | Param 2 Embedding | Keyword Baseline |",
        "| :--- | :--- | :---: | :---: |",
        f"| **Zero-Shot Department Routing** | Top-1 Accuracy | **{r['top1_accuracy_pct']}%** ({r['top1_correct']}/{r['total_samples']}) | {r['keyword_accuracy_pct']}% ({r['keyword_correct']}/{r['total_samples']}) |",
        f"| **Multi-Dept Routing (`Primary + CC`)** | Hit Rate (`Recall@2`) | **{r['multi_dept_hit_rate_pct']}%** ({r['multi_dept_hits']}/{r['total_samples']}) | N/A |",
        f"| **Cross-Lingual Deduplication** | Precision / Recall | **{d['precision_pct']}% / {d['recall_pct']}%** ({d['avg_pos_sim']} vs {d['avg_neg_sim']}) | 0.0% across scripts |",
        f"| **Cross-Lingual Retrieval** | Recall@1 / Recall@3 | **{q['recall_at_1_pct']}% / {q['recall_at_3_pct']}%** | 0.0% across scripts |",
        "",
        "## Cross-Lingual Retrieval Queries & Outputs",
        "",
        "| Query | Language | Top Returned English Ticket | Similarity | Correct |",
        "| :--- | :---: | :--- | :---: | :---: |",
    ]
    for item in q["queries"]:
        lines.append(f"| {item['query']} | {item['language']} | {item['returned']} | {item['similarity']} | {'✅' if item['correct'] else '❌'} |")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
