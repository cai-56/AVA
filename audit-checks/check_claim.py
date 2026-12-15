"""Recompute the ALFWorld comparisons and change each quoted cell in isolation."""

import argparse
import csv
import json
import subprocess
import tempfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


SOURCE = "05-agent-baseline-source"
COMPARE = "06-agent-baseline-comparison"
TASKS = ("All", "Pick", "Clean", "Heat", "Cool", "Look", "Pick 2")
AVG, BEST = "ReAct (avg)", "ReAct (best of 6)"
TUNING = ("ReAct-Tuning (avg)", "ReAct-Tuning (best of 3)")
LTC = ("LTC (avg)", "LTC (best of 3)")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def query(cli, sample, names=(SOURCE, COMPARE)):
    def run(*args):
        result = subprocess.run(["node", cli, *args], stdout=subprocess.PIPE, check=True, timeout=90)
        return json.loads(result.stdout, parse_float=Decimal)

    dataset = run("source", sample, "--engine", "duckdb")["datasetId"]
    try:
        paths = (name if isinstance(name, Path) else Path("queries") / f"{name}.sql" for name in names)
        return tuple(run("query", dataset, "--dsl", f"@{path}")["data"] for path in paths)
    finally:
        subprocess.run(["node", cli, "dispose", dataset], stdout=subprocess.DEVNULL,
                       check=True, timeout=60)


def indexed(rows, *fields):
    result = {tuple(row[k] for k in fields): row for row in rows}
    require(len(result) == len(rows), f"Duplicate keys in {fields}")
    return result


def check_clean(cells, pairs, comparisons):
    require(len(cells) == 56 and len(pairs) == 14 and len(comparisons) == 7, "Unexpected table size")
    for task in TASKS:
        row = comparisons[task,]
        require(row["status"] == "complete", task)
        for label in (AVG, BEST):
            pair = pairs[task, label]
            source, quote = (cells[paper, label, task] for paper in ("yao", "wang"))
            require(pair["status"] == "match" and
                    int(source["success_pct"]) == pair["source_pct"] == pair["quoted_pct"] == int(quote["success_pct"])
                    and source["source_url"] == pair["source_url"] and quote["source_url"] == pair["quoted_url"],
                    f"{task} / {label}: bad attribution")

        def score(label):
            return int(cells["wang", label, task]["success_pct"])

        for gap, method, baseline in [
            ("average", LTC[0], AVG), ("best", LTC[1], BEST), ("mixed", LTC[1], AVG),
            ("tuning_average", LTC[0], TUNING[0]), ("tuning_best", LTC[1], TUNING[1]),
        ]:
            delta = score(method) - score(baseline)
            require(row[f"{gap}_gap_pp"] == delta, f"{task} / {gap}: wrong difference")
            if baseline in TUNING:
                relative = (Decimal(100 * delta) / score(baseline)).quantize(Decimal("0.01"), ROUND_HALF_UP)
                require(row[f"{gap}_relative_pct"] == relative, f"{task} / {gap}: wrong denominator")


def check_misquotes(cli, cells, pairs, comparisons, replays=None):
    # Every run starts with the clean sample. Only the cited copy changes.
    changes = []
    with tempfile.TemporaryDirectory() as tmp:
        sample = Path(tmp) / "misquote.csv"
        for task in TASKS:
            for label in (BEST, AVG):
                cell = "wang", label, task
                original = int(cells[cell]["success_pct"])
                wrong = original + 1 if original < 100 else 99
                with sample.open("w", newline="", encoding="utf-8") as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(cells[cell]), lineterminator="\n")
                    writer.writeheader()
                    for key, row in cells.items():
                        writer.writerow(dict(row, success_pct=wrong) if key == cell else row)
                sources, scores = query(cli, sample)
                expected_pairs = pairs.copy()
                expected_pairs[task, label] = dict(pairs[task, label], quoted_pct=wrong, status="changed")
                require(indexed(sources, "task", "row_label") == expected_pairs, f"Misquote lost: {cell}")
                affected = (["react_best", "best_gap_pp"] if label == BEST else
                            ["react_avg", "average_gap_pp", "mixed_gap_pp"])
                expected = comparisons.copy()
                expected[task,] = dict(comparisons[task,], status="needs_review", **dict.fromkeys(affected))
                # Compare every output field, including unrelated tasks and both fine-tuned controls.
                actual = indexed(scores, "task")
                require(actual == expected, f"Unexpected effect of {cell}")
                if replays is not None:
                    changed = next(row for row in sources if row["status"] == "changed")
                    replays[task]["faults"]["best" if label == BEST else "avg"] = {
                        "quote": changed["quoted_pct"], "source": changed["source_pct"],
                        "status": changed["status"], "values": actual[task,],
                    }
                changes.append((task, label, original, wrong, cells[cell]["source_url"]))
                print(f"Checked {task} / {label}: {original} -> {wrong}", flush=True)
    return changes


def check_aggregation(cli, sample, cells):
    """Recalculate the equal-task alternative from the CSV, independently of SQL."""
    results, = query(cli, sample, ("07-task-aggregation",))
    reported = indexed(results, "stat")
    require(set(reported) == {("avg",), ("best",)}, "Both comparisons are required")

    def mean(total):
        return (Decimal(total) / len(TASKS[1:])).quantize(Decimal("0.01"), ROUND_HALF_UP)

    for stat, method, baseline in zip(("avg", "best"), LTC, TUNING):
        def scores(label):
            return [int(cells["wang", label, task]["success_pct"]) for task in TASKS]

        a, *parts_a = scores(method)
        b, *parts_b = scores(baseline)
        expected = dict(stat=stat, reported_ltc=a, reported_tuning=b, reported_gap_pp=a-b,
                        tasks=len(parts_a), equal_ltc=mean(sum(parts_a)), equal_tuning=mean(sum(parts_b)),
                        equal_gap_pp=mean(sum(parts_a) - sum(parts_b)))
        require(reported[stat,] == expected, f"{stat}: incorrect aggregation")
        print(f"Checked {stat}: All {a-b} pp, equal tasks {expected['equal_gap_pp']} pp")
    return {row["stat"]: row for row in results}


def review_identifiers(cli):
    """Check the frozen lists, then enrich just the most-cited unlinked entry in a copy."""
    references = Path("data/references.csv")
    with references.open(encoding="utf-8", newline="") as stream:
        records = list(csv.DictReader(stream))
    keys = ("list_id", "reference_id")
    original = indexed(records, *keys)
    counts = {key: int(row["body_xref_count"]) for key, row in original.items() if not row["doi"]}
    target = max(counts, key=counts.get)
    require(target == ("serving-dishes-2023", "pone.0288956.ref008") and counts[target] == 8,
            "Review the target against the PLOS bibliography before assigning a DOI")
    # PLOS ref 8, Harrar and Spence (2013). Both publisher and Crossref corroborate
    # the title, authors, journal, year and DOI. This is a manual match, not a guess by AVA.
    doi = "10.1186/2044-7248-2-21"
    require(all(row["doi"].lower() != doi for row in records), "DOI already present")
    names = ("01-doi-coverage", "02-review-timeline", "03-missing-identifiers")

    def compare(path, review):
        subprocess.run(["node", "prepare.mjs", path, "data/notices.csv", review,
                        "--before", "2018-05-01", "--as-of", "2026-12-02"], check=True)
        return query(cli, review, names)

    with tempfile.TemporaryDirectory() as tmp:
        coverage, notices, missing = compare(references, Path(tmp) / "before.csv")
        edited = Path(tmp) / "supplemented.csv"
        with edited.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader()
            for key, row in original.items():
                writer.writerow(dict(row, doi=doi) if key == target else row)
        revised, revised_notices, pending = compare(edited, Path(tmp) / "after.csv")
    expected = json.loads(Path("expected-results.json").read_text(encoding="utf-8"))
    require(notices == expected["notice_replay"] and len(notices) == 1, "Unexpected notice history")
    require(revised_notices == notices, "Existing notice history changed")
    for result, name in zip((coverage, missing), (names[0], names[2])):
        require(result == expected["published_lists"][name], f"Unexpected {name}")
    before = indexed(missing, *keys)
    after = indexed(pending, *keys)
    require(next(iter(before)) == target, "The highest-priority missing reference changed")
    require({k: row["body_xref_count"] for k, row in before.items()} == counts,
            "AVA citation counts do not match the original CSV")
    require(before.keys() == counts.keys(), "Unmatched missing DOI records")
    require(after == {k: v for k, v in before.items() if k != target}, "Unexpected missing DOI changes")
    corrected = []
    for row in coverage:
        delta = int(row["list_id"] in (None, target[0]))
        corrected.append(dict(row, usable_doi_rows=row["usable_doi_rows"]+delta,
                              unique_dois=row["unique_dois"]+delta, missing_doi_rows=row["missing_doi_rows"]-delta))
    require(revised == corrected, "More than one DOI changed")

    def summarize(summary, missing_rows):
        all_lists = next(row for row in summary if row["list_id"] is None)
        located = sum(counts[key] > 0 for key in missing_rows)
        require(located == sum(bool(row["body_locations"]) for row in missing_rows.values()), "Location mismatch")
        return dict(usable=all_lists["usable_doi_rows"], distinct=all_lists["unique_dois"],
                    missing=len(missing_rows), located=located, markers=sum(counts[key] for key in missing_rows))

    experiment = dict(doi=doi, reference=target[1], markers=counts[target],
                      original=summarize(coverage, before), supplemented=summarize(revised, after))
    print("Verified DOI recovery", json.dumps(experiment, sort_keys=True))
    return coverage, notices, experiment


def write_replays(cli, revision, rows, aggregation, destination):
    coverage, notices, experiment = review_identifiers(cli)
    event = notices[0]
    links = json.loads(Path("data/reading-links.json").read_text(encoding="utf-8"))
    result = {"revision": revision, "tasks": rows, "aggregation": aggregation, "notice": event,
              "identifiers": experiment,
              "coverage": next(row for row in coverage if row["list_id"] is None),
              "paper": links[event["list_id"]][event["doi"]]}
    def number(value):
        if isinstance(value, Decimal):
            return float(value)
        raise TypeError(str(type(value)))
    payload = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2, default=number)
    destination.write_bytes(("const audit = " + payload + ";\n").encode("utf-8"))


def report(revision, cells, comparisons, changes):
    root = f"https://github.com/cai-56/AVA/blob/{revision}/examples/industry-cases/paper-citation-audit"
    lines = [
        "# 一处错引会改变哪些结论？",
        "",
        f"[AVA #1142](https://github.com/antvis/AVA/pull/1142) · [受测提交 {revision[:7]}]({root}/README.md) · "
        f"[随包数据]({root}/agent-benchmark/sample.csv) · [核对脚本](check_claim.py)",
        "",
        "## 先核对论文中的 12%",
        "",
        "Wang 等人的[引言](https://arxiv.org/html/2310.01444v3#S1.p5.1)提到 12%。"
        "取表 1 的 All 列，同为 Llama-7B 微调，点击成绩可查看原始单元格。",
        "",
        "| 比较条件 | LTC | ReAct-Tuning | 差值 | 相对增幅 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    overall = comparisons["All",]
    for i, name, key in [(1, "三次最佳", "best"), (0, "均值", "average")]:
        method, baseline = (cells["wang", label, "All"] for label in (LTC[i], TUNING[i]))
        delta = overall[f"tuning_{key}_gap_pp"]
        relative = overall[f"tuning_{key}_relative_pct"]
        lines.append(f"| {name} | [{method['success_pct']}%]({method['source_url']}) | "
                     f"[{baseline['success_pct']}%]({baseline['source_url']}) | {delta} 个百分点 | "
                     f"{delta} ÷ {baseline['success_pct']} ≈ {relative:.2f}% |")
    lines.extend([
        "",
        "这两种算法都无法从表中整数复算出 12%。引述结果时，建议同时写出基线、统计量和两项成绩。",
        "",
        "## 逐个改动引文，观察 AVA 的判断",
        "",
        "Wang 表 1 另有两行转载自 Yao 等人的表 3，记录原版 ReAct 的成绩。"
        "每次只改转载表中的一个数，原始发表值保持不变。点击改动前的数字可查看转载位置。",
        "",
        f"以总成绩为例。若将转载的 {overall['react_best']}% 误写成 {changes[0][3]}%，"
        f"直接相减会得到 {overall['ltc_best'] - changes[0][3]} 个百分点。AVA 发现错引后留空该项。"
        f"回到[原表]({cells['yao', BEST, 'All']['source_url']})复算，"
        f"{overall['ltc_best']} − {overall['react_best']} = {overall['best_gap_pp']} 个百分点。"
        f"微调基线独立于这处转载，仍相差 {overall['tuning_best_gap_pp']} 个百分点。",
        "",
        "| 任务 | 原版 ReAct | 测试改动 | AVA 留空的差值 |",
        "| --- | --- | --- | --- |",
    ])
    for task, label, original, wrong, url in changes:
        mode, withheld = ("最佳", "最佳对最佳") if label == BEST else ("均值", "均值对均值、最佳对均值")
        lines.append(f"| {task} | {mode} | [{original}]({url}) → {wrong} | {withheld} |")
    lines.extend([
        "",
        f"共 {len(changes)} 次独立改动。[来源查询]({root}/queries/{SOURCE}.sql)每次都只标记那一处错引。"
        f"[差值查询]({root}/queries/{COMPARE}.sql)将受影响的差值留空，并把对应任务标记为 `needs_review`。"
        "其他差值和两组微调对照的相对变化均保持不变。",
        "",
        "## 验证范围",
        "",
        "使用随包的 56 个原表数值，用 Python 独立复算 35 个差值和 14 个相对变化，"
        "逐项对照 AVA 实际执行的结果。运行时无需下载全文。外部全文检索和百万条引用评测另有复现步骤。",
        "",
        "数据取自 [Yao 等人表 3](https://arxiv.org/html/2210.03629v3#S4.T4.fig1.1.1) 和 "
        "[Wang 等人表 1](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1)，均为 arXiv v3。"
        "数据按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 选行整理，"
        f"上表箭头右侧的数值仅用于测试。[完整署名与提取说明]({root}/DATA_LICENSES.md)",
        "",
        f"在[案例目录]({root}/README.md#快速验收)安装 AVA 后，下载本页旁的 "
        "[check_claim.py](check_claim.py)，在案例目录执行以下命令。",
        "",
        "```sh",
        f"python check_claim.py --revision {revision} --ava-cli .ava-runtime/node_modules/@antv/ava/lib/cli/index.js --out report.md",
        "```",
        "",
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ava-cli", type=Path, required=True)
    parser.add_argument("--revision")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--doi-only", action="store_true", help="Compare frozen and enriched reference lists only")
    parser.add_argument("--web-data", type=Path, help="Write verified query outputs for the web demo")
    args = parser.parse_args()
    if args.doi_only:
        review_identifiers(args.ava_cli)
        return
    if not args.revision or not args.out:
        parser.error("--revision and --out are required for the full report")
    sample = Path("agent-benchmark/sample.csv")
    with sample.open(encoding="utf-8", newline="") as stream:
        cells = indexed(list(csv.DictReader(stream)), "paper", "row_label", "task")
    sources, scores = query(args.ava_cli, sample)
    pairs, comparisons = indexed(sources, "task", "row_label"), indexed(scores, "task")
    check_clean(cells, pairs, comparisons)
    replays = None
    if args.web_data:
        labels = {"react_avg": AVG, "react_best": BEST, "tuning_avg": TUNING[0],
                  "tuning_best": TUNING[1], "ltc_avg": LTC[0], "ltc_best": LTC[1]}
        replays = {}
        for task in TASKS:
            links = {key: cells["wang", label, task]["source_url"] for key, label in labels.items()}
            links.update(yao_best=pairs[task, BEST]["source_url"], yao_avg=pairs[task, AVG]["source_url"])
            replays[task] = {"values": comparisons[task,], "links": links, "faults": {}}
    changes = check_misquotes(args.ava_cli, cells, pairs, comparisons, replays)
    if args.web_data:
        aggregation = check_aggregation(args.ava_cli, sample, cells)
        write_replays(args.ava_cli, args.revision, replays, aggregation, args.web_data)
    args.out.write_bytes(report(args.revision, cells, comparisons, changes).encode("utf-8"))


if __name__ == "__main__":
    main()
