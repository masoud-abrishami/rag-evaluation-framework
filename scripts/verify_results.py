"""Verify the published evaluation artifacts using only the standard library."""

import argparse
import base64
import hashlib
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path
from zipfile import BadZipFile, ZipFile


ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = {"direct_factual": 8, "analytical": 8, "cross_document": 8, "knowledge_boundary": 6}
METRICS = (
    "context_precision_with_reference", "context_recall", "faithfulness", "factual_correctness_f1"
)
STATUSES = ("ok", "failed", "undefined", "inapplicable")
ROUTES = ("retrieval", "generation")
BARE_ABSTENTIONS = {
    "i don't know", "i do not know", "i'm not sure", "i am not sure",
    "insufficient information", "i cannot answer", "i can't answer",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_index(path, *fields):
    return index_lines(path.read_text(encoding="utf-8").splitlines(), path.name, *fields)


def index_lines(lines, label, *fields):
    indexed = {}
    for number, line in enumerate(lines, 1):
        row = json.loads(line)
        key = tuple(row[field] for field in fields)
        require(key not in indexed, f"Duplicate record in {label}, line {number}.")
        indexed[key] = row
    return indexed


def check_private_archive(path, root, public_raw, public_targets, abstentions):
    with ZipFile(path) as archive:
        require(archive.testzip() is None, "Private archive ZIP verification failed.")
        manifest = json.loads(archive.read("manifest.json"))
        require(set(archive.namelist()) == set(manifest) | {"manifest.json"},
                "Private archive members differ from its manifest.")
        for name, digest in manifest.items():
            require(hashlib.sha256(archive.read(name)).hexdigest() == digest,
                    f"Private archive hash mismatch for {name}.")
        require(archive.read("data/test_set.json") == (root / "data/test_set.json").read_bytes(),
                "Private dataset differs from public dataset.")
        require(archive.read("results/scores.jsonl") == (root / "results/scores.jsonl").read_bytes(),
                "Private score file differs from public scores.")
        attempts = index_lines(archive.read("private/target_attempts.jsonl").decode().splitlines(),
                               "private target attempts", "attempt_id")
        require(len(attempts) == 76, "Expected 76 original target attempts.")
        bodies = set()
        for row in attempts.values():
            body = row["body_base64"]
            if body is not None:
                body = base64.b64decode(body, validate=True)
                try:
                    body = json.dumps(json.loads(body), sort_keys=True, ensure_ascii=False)
                except ValueError:
                    body = base64.b64encode(body).decode()
                bodies.add((row["operation"], row["status_code"], row["duration_seconds"], body))
        for name, public in (("private/raw.jsonl", public_raw), ("private/system_targets.jsonl", public_targets)):
            raw = index_lines(archive.read(name).decode().splitlines(), name, "id", "operation")
            require(raw.keys() == public.keys(), f"Private response IDs differ in {name}.")
            for key, row in raw.items():
                metadata = {k: v for k, v in public[key].items() if k != "bare_abstention"}
                require(all(row.get(k) == v for k, v in metadata.items()),
                        f"Private response metadata differs for {key}.")
                body = row["response"]
                encoded = (body.get("raw_body_base64") if isinstance(body, dict)
                           and set(body) == {"raw_body_base64"} else
                           json.dumps(body, sort_keys=True, ensure_ascii=False))
                require((row["operation"], row["status_code"], row["duration_seconds"], encoded) in bodies,
                        f"Response is absent from the archived exact attempt bodies for {key}.")
                if name == "private/raw.jsonl":
                    require(isinstance(body["contexts"], list), f"Missing contexts for {key}.")
                    if key[1] == "generation":
                        text = body["choices"][0]["message"]["content"]
                        require(isinstance(text, str) and text.strip(), f"Missing answer for {key}.")
                        flag = text.strip().casefold().replace("’", "'").rstrip(".!") in BARE_ABSTENTIONS
                        require(flag == abstentions[key[0]], f"Original answer differs from flag for {key}.")
        print(f"Private archive verified: {len(public_raw) + len(public_targets)} raw response records "
              f"matched to {len(attempts)} original target attempts; benchmark abstentions "
              "confirmed from the original answer text.")


def in_range(value, minimum, maximum=math.inf):
    return type(value) in (float, int) and math.isfinite(value) and minimum <= value <= maximum


def compare(actual, published, label):
    if isinstance(actual, dict):
        require(isinstance(published, dict) and actual.keys() == published.keys(),
                f"{label} has different fields.")
        for key in actual:
            compare(actual[key], published[key], f"{label}.{key}")
    elif isinstance(actual, float):
        require(type(published) in (float, int) and math.isclose(
            actual, published, rel_tol=1e-10, abs_tol=1e-12
        ), f"{label}: calculated {actual}, published {published}.")
    else:
        require(type(actual) is type(published) and actual == published,
                f"{label} does not match the published result.")


def metric_summary(rows):
    statuses = Counter(row["status"] for row in rows)
    values = [row["value"] for row in rows if row["status"] == "ok"]
    return {
        "mean": statistics.fmean(values) if values else None,
        "valid_count": len(values),
        "zero_count": values.count(0),
        **{f"{status}_count": statuses[status] for status in STATUSES[1:]},
    }


def percentile(ascending, fraction):
    position = fraction * (len(ascending) - 1)
    index = math.floor(position)
    return ascending[index] + (position - index) * (ascending[math.ceil(position)] - ascending[index])


def latency_summary(durations):
    values = sorted(durations)
    return {
        "sample_size": len(values),
        "median_seconds": statistics.median(values),
        "p95_seconds": percentile(values, 0.95),
        "iqr_seconds": percentile(values, 0.75) - percentile(values, 0.25),
        "min_seconds": values[0],
        "max_seconds": values[-1],
    }


def verify(root, private_archive=None):
    results = root / "results"
    records = load_json(root / "data/test_set.json")
    counts = Counter(row["type"] for row in records)
    require(counts == CATEGORIES, f"Unexpected dataset category counts: {dict(counts)}.")
    require(len({row["id"] for row in records}) == len(records), "Duplicate dataset IDs.")
    papers = {source["url"] for row in records for source in row["source_documents"]}
    require(len(papers) == 12, f"Expected 12 sampled papers; found {len(papers)}.")
    answerable = {row["id"]: row for row in records if row["type"] != "knowledge_boundary"}
    boundary_ids = {row["id"] for row in records if row["type"] == "knowledge_boundary"}

    raw = read_index(results / "response_metadata.jsonl", "id", "operation")
    require(set(raw) == {(identifier, route) for identifier in answerable for route in ROUTES},
            "The main raw responses do not contain exactly one response per question and route.")
    abstentions = {}
    for (identifier, operation), row in raw.items():
        question = answerable[identifier]
        require(row["question"] == question["question"] and row["type"] == question["type"],
                f"Raw response does not match dataset case {identifier}.")
        require(row["status"] == "ok" and 200 <= row["status_code"] < 300
                and in_range(row["duration_seconds"], 0),
                f"Invalid successful response or duration for {identifier}/{operation}.")
        if operation == "generation":
            require(type(row["bare_abstention"]) is bool, f"Missing abstention flag for {identifier}.")
            abstentions[identifier] = row["bare_abstention"]

    scores = read_index(results / "scores.jsonl", "id", "metric")
    expected = {(identifier, metric) for identifier in answerable for metric in METRICS}
    require(set(scores) == expected,
            f"Metric records differ: {len(expected - scores.keys())} missing, "
            f"{len(scores.keys() - expected)} unexpected.")
    for (identifier, metric), row in scores.items():
        status = row["status"]
        require(status in STATUSES and row["type"] == answerable[identifier]["type"],
                f"Invalid status or category for {identifier}/{metric}.")
        require(in_range(row["value"], 0, 1) if status == "ok" else row["value"] is None,
                f"Score does not match status for {identifier}/{metric}.")
        require(row["bare_abstention"] is abstentions[identifier],
                f"Score abstention flag disagrees with response metadata for {identifier}/{metric}.")

    groups = {"overall": list(answerable)}
    for identifier, question in answerable.items():
        groups.setdefault(question["type"], []).append(identifier)
    summaries = {
        name: {metric: metric_summary([scores[identifier, metric] for identifier in ids])
               for metric in METRICS}
        for name, ids in groups.items()
    }
    abstention_summary = {}
    for name, ids in groups.items():
        flagged = [identifier for identifier in ids if abstentions[identifier]]
        abstention_summary[name] = {
            "questions": len(ids), "successful_generation_http_responses": len(ids),
            "bare_abstention_count": len(flagged), "bare_abstention_ids": flagged,
        }
    latency = {route: latency_summary([raw[i, route]["duration_seconds"] for i in answerable])
               for route in ROUTES}

    black_box = load_json(results / "system_tests" / "results.json")
    targets = read_index(results / "system_tests" / "response_metadata.jsonl", "id", "operation")
    assessed = black_box["knowledge_boundaries"]
    require(len(assessed) == len(boundary_ids) and {row["id"] for row in assessed} == boundary_ids,
            "Boundary assessments do not match the dataset.")
    require(all(targets[identifier, "generation"]["status"] == "ok" for identifier in boundary_ids),
            "A boundary case lacks a successful raw generation response.")
    compare(summaries, load_json(results / "summary_full.json"), "Metric summary")
    compare(abstention_summary, load_json(results / "abstentions_full.json"), "Abstention summary")
    compare(latency, black_box["latency"], "Latency summary")

    total = Counter(row["status"] for row in scores.values())
    print(f"PASS: {len(records)} questions, {len(papers)} papers, {len(raw)} main response metadata records, "
          f"{len(boundary_ids)} separate boundary cases.")
    print("Categories: " + ", ".join(f"{key}={counts[key]}" for key in CATEGORIES))
    print(f"Metric records: {len(scores)}, missing=0; "
          + ", ".join(f"{status}={total[status]}" for status in STATUSES))
    for group, metrics in summaries.items():
        values = ", ".join(
            f"{value['mean']:.4f} (n={value['valid_count']})" if value["mean"] is not None
            else "undefined (n=0)" for value in metrics.values()
        )
        print(f"{group}: {values}; bare abstentions={abstention_summary[group]['bare_abstention_count']}")
    print("Metric order: context precision, context recall, faithfulness, factual correctness F1.")
    for route, row in latency.items():
        print(f"{route} latency (s): n={row['sample_size']}, median={row['median_seconds']:.4f}, "
              f"P95={row['p95_seconds']:.4f}, IQR={row['iqr_seconds']:.4f}, "
              f"min={row['min_seconds']:.4f}, max={row['max_seconds']:.4f}")
    print("Published benchmark summaries match the offline calculations.")
    if private_archive:
        check_private_archive(private_archive, root, raw, targets, abstentions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-archive", type=Path, help="Also verify full responses in the Moodle ZIP.")
    args = parser.parse_args()
    try:
        verify(ROOT, args.private_archive)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, BadZipFile) as error:
        print(f"Verification failed: {error}", file=sys.stderr)
        raise SystemExit(1) from None
