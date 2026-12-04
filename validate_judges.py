"""Re-score six existing benchmark responses and three controlled examples."""

import argparse
import asyncio
import json
import statistics
import time

from filelock import FileLock

import api_client as api
import evaluate_ragas as evaluation


REAL_IDS = ("F01", "F03", "A01", "A04", "X03", "X08")
CONTROL_REFERENCE = "The service retains logs for seven days and runs two replicas."
CONTROL_CONTEXTS = ["The service retains logs for seven days.", "The service runs two replicas."]
CONTROL_ANSWERS = {
    "C01": ("fully_correct_and_supported", CONTROL_REFERENCE),
    "C02": ("incomplete_but_supported", "The service retains logs for seven days."),
    "C03": ("contains_contradicted_claim", "The service retains logs for seven days and runs four replicas."),
}


def controls():
    return {
        identifier: {
            "design": design, "user_input": "How long are logs kept, and how many replicas run?",
            "reference": CONTROL_REFERENCE, "response": answer,
            "retrieval_contexts": CONTROL_CONTEXTS, "generation_contexts": CONTROL_CONTEXTS,
        }
        for identifier, (design, answer) in CONTROL_ANSWERS.items()
    }


def score_inputs(name, sample):
    return {"retrieved_contexts" if field.endswith("_contexts") else field: sample[field]
            for field in evaluation.METRIC_INPUTS[name]}


def agreement(pairs):
    output = {}
    for metric in evaluation.METRIC_INPUTS:
        rows = [row for row in pairs if row["metric"] == metric]
        differences = [row["secondary"]["value"] - row["primary"]["value"]
                       for row in rows if row["primary"]["status"] == row["secondary"]["status"] == "ok"]
        output[metric] = {
            "paired_valid_count": len(differences),
            "same_status_count": sum(row["primary"]["status"] == row["secondary"]["status"] for row in rows),
            "exact_within_1e_8": sum(abs(x) <= 1e-8 for x in differences),
            "within_0_10": sum(abs(x) <= 0.1 + 1e-8 for x in differences),
            "mean_absolute_difference": statistics.mean(map(abs, differences)) if differences else None,
            "mean_secondary_minus_primary": statistics.mean(differences) if differences else None,
        }
    return output


def score_fields(row):
    return {key: row.get(key) for key in ("status", "value", "reason")}


async def validate(records, benchmark, config, secondary, cache_only):
    raw = evaluation.read_latest(benchmark / "raw.jsonl", ("id", "operation"))
    primary = evaluation.read_latest(benchmark / "scores.jsonl", ("id", "metric"))
    by_id = {row["id"]: row for row in records}
    path = benchmark / "judge_validation_scores.jsonl"
    saved = evaluation.read_latest(path, ("id", "metric", "judge", "input_hash", "judge_hash"))
    models = {"primary": config["judge_model"], "secondary": secondary}
    metrics = {name: evaluation.build_metrics(evaluation.CachedJudge(config, model, cache_only))
               for name, model in models.items()}
    real, controlled = [], []
    control_data = controls()
    for identifier in (*REAL_IDS, *control_data):
        is_control = identifier in control_data
        if is_control:
            sample = control_data[identifier]
        else:
            sample = evaluation.metric_sample(
                by_id[identifier], raw[identifier, "retrieval"], raw[identifier, "generation"]
            )
        for name in evaluation.METRIC_INPUTS:
            inputs = score_inputs(name, sample)
            input_hash = evaluation.digest(inputs)
            pair = {"id": identifier, "metric": name}
            for judge in models:
                if not is_control and judge == "primary":
                    row = primary[identifier, name]
                    if row["input_hash"] != input_hash:
                        raise api.APIError("Stored primary score does not match the validation inputs.")
                else:
                    judge_hash = evaluation.digest([config["judge"], models[judge]])
                    key = (identifier, name, judge, input_hash, judge_hash)
                    row = saved.get(key)
                    if row is None or row["status"] == "failed":
                        status, value, reason = await evaluation.score_metric(name, metrics[judge][name], inputs)
                        row = {"id": identifier, "metric": name, "judge": judge, "input_hash": input_hash,
                               "judge_hash": judge_hash, "status": status, "value": value, "reason": reason}
                        evaluation.append_record(path, row)
                pair[judge] = score_fields(row)
            (controlled if is_control else real).append(pair)
        print(f"Checked {identifier}.", flush=True)
    return {"real_sample_ids": list(REAL_IDS), "real_samples": real, "agreement": agreement(real),
            "controlled_inputs": control_data, "controlled_scores": controlled}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cached-only", action="store_true")
    args = parser.parse_args()
    records = json.loads(evaluation.DATASET.read_text(encoding="utf-8"))
    config = api.load_config()
    secondary = api.setting("SECONDARY_JUDGE_MODEL")
    benchmark = evaluation.results_folder(records, config, config["judge_model"])
    with FileLock(benchmark.parent / "evaluation.lock", timeout=0):
        started = time.perf_counter()
        before = api.attempt_ledger()
        results = asyncio.run(validate(records, benchmark, config, secondary, args.cached_only))
        after = api.attempt_ledger()
        execution = {"cached_only": args.cached_only, "wall_seconds": time.perf_counter() - started,
                     "attempts": api.attempt_counts([r for r in after if not before or r[0] > before[-1][0]])}
        evaluation.append_record(benchmark / "judge_validation_executions.jsonl", execution)
        (benchmark / "judge_validation.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("Judge validation results saved.")
    return int(any(row[judge]["status"] == "failed"
                   for row in results["real_samples"] + results["controlled_scores"]
                   for judge in ("primary", "secondary")))


if __name__ == "__main__":
    raise SystemExit(main())
