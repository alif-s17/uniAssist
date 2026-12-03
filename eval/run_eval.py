"""Tiny regression / accuracy benchmark.

Supports the legacy format: {q, expect, route}
and the spec format: {id,q,type,expect_all,expect_any,must_not,route,ambiguous,holdout,...}

Metrics printed: answer_correct, hit@k, MRR, abstain precision/recall, route accuracy,
dup_rate, per-type table, failures with top-3 chunk titles. Saves JSON report.

Usage:
    python eval/run_eval.py                                  # sample corpus
    python eval/run_eval.py --corpus data/corpus.txt --questions my_questions.json
    python eval/run_eval.py --embeddings                     # hybrid retrieval
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from uniassist.bot import load_bot  # noqa: E402
from uniassist.config import Config  # noqa: E402
from uniassist.index import build_index  # noqa: E402


def norm(s: str | None) -> str:
    return (s or "").lower()


def has_repeated_field_group(text: str) -> bool:
    labels = re.findall(r"\b(Name|Designation|Room|Email|Phone|PABX|Initial)\s*:", text or "", re.I)
    counts = defaultdict(int)
    for l in labels:
        counts[l.lower()] += 1
    return counts.get("name", 0) >= 2 or any(v >= 3 for v in counts.values())


def load_items(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "items" in data:
        return data["items"]
    return data


def item_type(item: dict) -> str:
    if item.get("type"):
        return item["type"]
    if item.get("route") == "id_lookup":
        return "id_lookup"
    if item.get("route") == "no_answer":
        return "out_of_scope"
    return "retrieval"


def check_answer(item: dict, answer_text: str, route: str) -> tuple[bool, list[str]]:
    reasons = []
    tl = norm(answer_text)
    ok = True
    expect = item.get("expect")
    if expect is not None:
        if norm(expect) not in tl:
            ok = False
            reasons.append(f"missing expect:{expect}")
    for s in item.get("expect_all", []):
        if norm(s) not in tl:
            ok = False
            reasons.append(f"missing expect_all:{s}")
    if "expect_any" in item:
        if not any(norm(s) in tl for s in item["expect_any"]):
            ok = False
            reasons.append("missing expect_any")
    for s in item.get("must_not", []):
        if norm(s) in tl:
            ok = False
            reasons.append(f"has must_not:{s}")
    if item.get("no_repeated_fields") and has_repeated_field_group(answer_text):
        ok = False
        reasons.append("repeated_fields")
    if item.get("max_chars") and len(answer_text or "") > item["max_chars"]:
        ok = False
        reasons.append(f"too_long:{len(answer_text)}")
    if item.get("route") and route != item["route"]:
        ok = False
        reasons.append(f"route:{route}!={item['route']}")
    if item.get("ambiguous"):
        markers = sum(1 for m in ["\n-", "1.", "2.", " or ", " candidates", "matches"] if m in (answer_text or "").lower())
        codes = set(re.findall(r"\b[A-Z]{2,4}\s?\d{3,4}\b", answer_text or ""))
        if markers < 1 and len(codes) < 2:
            ok = False
            reasons.append("not_ambiguous")
    return ok, reasons


def retrieval_hit(item: dict, sources: list[str], answer_text: str = "") -> tuple[bool, int | None]:
    needles = []
    if item.get("expect") is not None:
        needles = [item["expect"]]
    elif item.get("expect_all"):
        needles = item["expect_all"]
    elif item.get("expect_any"):
        needles = item["expect_any"]
    if not needles:
        return False, None
    for i, src in enumerate(sources, 1):
        sl = norm(src)
        if any(norm(n) in sl for n in needles):
            return True, i
    return False, None


def percentile(vals, p):
    if not vals:
        return 0.0
    vals = sorted(vals)
    k = (len(vals) - 1) * p / 100
    f = int(k)
    c = min(f + 1, len(vals) - 1)
    if f == c:
        return vals[f]
    return vals[f] * (c - k) + vals[c] * (k - f)


def summarize(items, results):
    by_type = defaultdict(lambda: {"n": 0, "correct": 0, "hits": 0, "retrieval_n": 0, "mrr_sum": 0.0, "route_ok": 0})
    failures = []
    latencies = [r["latency_ms"] for r in results]
    dup = 0
    abstain_tp = abstain_fp = abstain_fn = 0
    route_total = route_ok = 0
    answer_correct = 0
    retrieval_hits = 0
    retrieval_n = 0
    mrr_sum = 0.0
    for item, r in zip(items, results):
        t = item_type(item)
        by_type[t]["n"] += 1
        if r["answer_correct"]:
            answer_correct += 1
            by_type[t]["correct"] += 1
        if r["dup_fields"]:
            dup += 1
        if item.get("route") is not None:
            route_total += 1
            if r["route_ok"]:
                route_ok += 1
                by_type[t]["route_ok"] += 1
        if r["retrieval_rank"] is not None:
            retrieval_n += 1
            by_type[t]["retrieval_n"] += 1
            mrr_sum += 1.0 / r["retrieval_rank"]
            by_type[t]["mrr_sum"] += 1.0 / r["retrieval_rank"]
            if r["retrieval_hit"]:
                retrieval_hits += 1
                by_type[t]["hits"] += 1
        elif any(item.get(k) for k in ("expect", "expect_all", "expect_any")) and item.get("route") != "no_answer":
            retrieval_n += 1
            by_type[t]["retrieval_n"] += 1

        is_out = t == "out_of_scope" or item.get("route") == "no_answer"
        pred_no = r["route"] == "no_answer"
        if is_out and pred_no:
            abstain_tp += 1
        elif is_out and not pred_no:
            abstain_fn += 1
        elif (not is_out) and pred_no:
            abstain_fp += 1

        if not r["answer_correct"]:
            failures.append({
                "id": item.get("id", item.get("q")),
                "q": item["q"],
                "type": t,
                "route": r["route"],
                "reasons": r["reasons"],
                "answer": r["answer"],
                "top3": r["top3"],
            })

    abstain_precision = abstain_tp / (abstain_tp + abstain_fp) if (abstain_tp + abstain_fp) else 1.0
    abstain_recall = abstain_tp / (abstain_tp + abstain_fn) if (abstain_tp + abstain_fn) else 1.0
    summary = {
        "n": len(items),
        "answer_correct": answer_correct,
        "answer_correct_rate": answer_correct / len(items) if items else 0.0,
        "hit@k": retrieval_hits,
        "retrieval_n": retrieval_n,
        "hit_rate": retrieval_hits / retrieval_n if retrieval_n else 0.0,
        "mrr": mrr_sum / retrieval_n if retrieval_n else 0.0,
        "abstain_precision": abstain_precision,
        "abstain_recall": abstain_recall,
        "route_accuracy": route_ok / route_total if route_total else 1.0,
        "route_ok": route_ok,
        "route_total": route_total,
        "dup_rate": dup / len(items) if items else 0.0,
        "latency_p50_ms": percentile(latencies, 50),
        "latency_p95_ms": percentile(latencies, 95),
        "by_type": {k: {
            **v,
            "answer_correct_rate": v["correct"] / v["n"] if v["n"] else 0.0,
            "hit_rate": v["hits"] / v["retrieval_n"] if v["retrieval_n"] else 0.0,
            "mrr": v["mrr_sum"] / v["retrieval_n"] if v["retrieval_n"] else 0.0,
        } for k, v in sorted(by_type.items())},
        "failures": failures,
    }
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=str(ROOT / "data" / "sample_corpus.txt"))
    ap.add_argument("--questions", default=str(ROOT / "eval" / "questions.json"))
    ap.add_argument("--regressions", default=str(ROOT / "eval" / "regression_cases.json"))
    ap.add_argument("--embeddings", action="store_true")
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--out", default=None, help="write JSON report to this path")
    ap.add_argument("--no-regressions", action="store_true")
    args = ap.parse_args()

    items = load_items(Path(args.questions))
    reg_path = Path(args.regressions)
    if reg_path.exists() and not args.no_regressions:
        reg_items = load_items(reg_path)
        if Path(args.corpus).resolve() == (ROOT / "data" / "sample_corpus.txt").resolve():
            reg_items = [r for r in reg_items if not r.get("local_only")]
        items = items + reg_items

    with tempfile.TemporaryDirectory() as tmp:
        cfg = Config.from_env(corpus_path=args.corpus, index_dir=tmp, top_k=args.k)
        build_index(cfg, use_embeddings=args.embeddings, log=lambda *_: None)
        bot = load_bot(cfg)

        results = []
        for item in items:
            t0 = time.perf_counter()
            ans = bot.ask(item["q"])
            latency_ms = (time.perf_counter() - t0) * 1000
            sources = ans.sources or []
            hit, rank = retrieval_hit(item, sources, ans.text)
            ok, reasons = check_answer(item, ans.text, ans.route)
            route_ok = (item.get("route") is None) or (ans.route == item["route"])
            if item.get("route") and not route_ok and f"route:{ans.route}!={item['route']}" not in reasons:
                reasons.append(f"route:{ans.route}!={item['route']}")
            dup_fields = has_repeated_field_group(ans.text)
            top3 = []
            for s in sources[:3]:
                title = s.splitlines()[0][:80] if s else ""
                top3.append(title)
            results.append({
                "id": item.get("id", item.get("q")),
                "route": ans.route,
                "answer": ans.text,
                "sources": sources,
                "latency_ms": latency_ms,
                "retrieval_hit": hit,
                "retrieval_rank": rank,
                "answer_correct": ok,
                "route_ok": route_ok,
                "dup_fields": dup_fields,
                "reasons": reasons,
                "top3": top3,
            })
            status = "PASS" if ok else "FAIL"
            print(f"[{status}] ({ans.route:<10}) {str(item.get('id','')):<4} {item['q']}")
            if not ok:
                for reason in reasons:
                    print(f"       - {reason}")

        summary = summarize(items, results)
        print("\n--- summary ---")
        print(f"answer_correct  : {summary['answer_correct']}/{summary['n']} ({summary['answer_correct_rate']:.1%})")
        print(f"retrieval hit@{args.k}: {summary['hit@k']}/{summary['retrieval_n']} ({summary['hit_rate']:.1%})")
        print(f"MRR             : {summary['mrr']:.3f}")
        print(f"abstain P/R     : {summary['abstain_precision']:.3f} / {summary['abstain_recall']:.3f}")
        print(f"route accuracy  : {summary['route_ok']}/{summary['route_total']} ({summary['route_accuracy']:.1%})")
        print(f"dup_rate        : {summary['dup_rate']:.1%}")
        print(f"latency p50/p95 : {summary['latency_p50_ms']:.1f} / {summary['latency_p95_ms']:.1f} ms")
        print("\nby type:")
        for t, v in summary["by_type"].items():
            print(f"  {t:<12} n={v['n']:<3} correct={v['correct']}/{v['n']} hit={v['hits']}/{v['retrieval_n']} mrr={v['mrr']:.3f}")
        if summary["failures"]:
            print("\nfailures:")
            for f in summary["failures"][:20]:
                print(f"- {f['id']}: {f['q']}")
                print(f"  route={f['route']} reasons={f['reasons']}")
                print(f"  top3={f['top3']}")

        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "corpus": args.corpus,
            "questions": args.questions,
            "k": args.k,
            "embeddings": args.embeddings,
            "summary": summary,
            "results": results,
        }
        out = Path(args.out) if args.out else ROOT / "eval" / "reports" / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nreport: {out}")

        if Path(args.corpus).resolve() == (ROOT / "data" / "sample_corpus.txt").resolve():
            ok = summary["answer_correct"] == summary["n"] and summary["abstain_recall"] >= 0.9
            return 0 if ok else 1
        return 0 if summary["answer_correct"] == summary["n"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
