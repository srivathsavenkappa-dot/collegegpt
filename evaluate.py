"""Run test questions through CollegeGPT and report real numbers for the Results slide.

Usage:  python evaluate.py [eval_questions.json]
Edit eval_questions.json so the questions, keywords, files and pages match YOUR PDFs.
"""
import csv
import json
import sys
from pathlib import Path

import rag


def main(path: str = "eval_questions.json") -> None:
    if not rag.index_ready():
        sys.exit("No index found. Run the app and click Rebuild index first.")

    cases = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = []
    for case in cases:
        res = rag.answer(case["question"])
        ans = res["answer"].lower()
        row = {"question": case["question"], "in_scope": case.get("in_scope", True),
               "latency_s": res["latency_s"], "answer": res["answer"]}
        if row["in_scope"]:
            kws = [k.lower() for k in case.get("expected_keywords", [])]
            row["answer_ok"] = (not res["refused"]) and all(k in ans for k in kws)
            exp_file, exp_page = case.get("expected_source"), case.get("expected_page")
            if exp_file:
                row["citation_ok"] = any(
                    s["file"] == exp_file and (exp_page is None or s["page"] == exp_page)
                    for s in res["sources"])
            else:
                row["citation_ok"] = None
        else:
            row["answer_ok"] = res["refused"]
            row["citation_ok"] = None
        rows.append(row)
        print(f"[{'PASS' if row['answer_ok'] else 'FAIL'}] {row['latency_s']:>5}s  {row['question']}")

    def rate(items):
        items = [i for i in items if i is not None]
        return f"{sum(items)}/{len(items)} ({100 * sum(items) / len(items):.0f}%)" if items else "n/a"

    lat = [r["latency_s"] for r in rows]
    print("\n--- Summary ---")
    print("In-scope answer accuracy :", rate([r["answer_ok"] for r in rows if r["in_scope"]]))
    print("Citation correctness     :", rate([r["citation_ok"] for r in rows if r["in_scope"]]))
    print("Out-of-scope refusals    :", rate([r["answer_ok"] for r in rows if not r["in_scope"]]))
    print(f"Latency avg / max        : {sum(lat) / len(lat):.2f}s / {max(lat):.2f}s")

    with open("eval_results.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print("Saved eval_results.csv")


if __name__ == "__main__":
    main(*sys.argv[1:2])
