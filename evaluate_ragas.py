"""Collect LiteratureExplorer responses and score them with Ragas 0.4.4."""

import argparse
import asyncio
import base64
import hashlib
import json
import math
import os
import re
import sqlite3
import statistics
import sys
import time
from importlib.metadata import version
from pathlib import Path

from filelock import FileLock, Timeout
from pydantic import ValidationError

import api_client as api

os.environ["RAGAS_DO_NOT_TRACK"] = "true"
from ragas.llms.base import InstructorBaseRagasLLM
from ragas.metrics.collections import (
    ContextPrecisionWithReference,
    ContextRecall,
    FactualCorrectness,
    Faithfulness,
)


DATASET = Path(__file__).resolve().parent / "data" / "test_set.json"
RAGAS_VERSION = version("ragas")
METHOD_VERSION = 1  # Increment when prompts, metric settings or context policy change.
PILOT_CATEGORIES = ("direct_factual", "analytical", "cross_document")
METRIC_INPUTS = {
    "context_precision_with_reference": ("user_input", "reference", "retrieval_contexts"),
    "context_recall": ("user_input", "reference", "retrieval_contexts"),
    "faithfulness": ("user_input", "response", "generation_contexts"),
    "factual_correctness_f1": ("response", "reference"),
}


class NoClaims(Exception):
    """The judge found no claims for a claim-based metric."""


def answer_text(body):
    # Both observed chat endpoints return content at this path.
    message = body["choices"][0]["message"]
    content = message["content"]
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Missing chat content.")
    return content


def bare_abstention(answer):
    """Flag standalone uncertainty without changing native metric values."""
    normalized = answer.strip().lower().replace("’", "'").rstrip(".!")
    return normalized in {
        "i don't know", "i do not know", "i'm not sure", "i am not sure",
        "insufficient information", "i cannot answer", "i can't answer",
    }


class CachedJudge(InstructorBaseRagasLLM):
    """Adapt cached chat completions to the structured interface Ragas requires."""

    def __init__(self, config, model, cache_only):
        self.config = config
        self.model = model
        self.cache_only = cache_only

    def generate(self, prompt, response_model):
        schema = json.dumps(response_model.model_json_schema(), ensure_ascii=False)
        request = f"{prompt}\nReturn only a JSON object matching this schema:\n{schema}"
        for suffix in ("", "\nCheck every required field and return bare JSON with no commentary."):
            result = api.judge(
                self.config, request + suffix, model=self.model, cache_only=self.cache_only
            )
            try:
                content = answer_text(result["response"]).strip()
                fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", content, re.DOTALL | re.IGNORECASE)
                output = response_model.model_validate_json(fenced[1] if fenced else content)
                data = output.model_dump()
                if "claims" in data and not data["claims"]:
                    raise NoClaims()
                if "verdict" in data and data["verdict"] not in (0, 1):
                    raise ValueError("Invalid binary verdict.")
                verdicts = data.get("classifications")
                if response_model.__name__ == "NLIStatementOutput":
                    verdicts = data["statements"]
                if verdicts is not None and (not verdicts or any(
                    row.get("verdict", row.get("attributed")) not in (0, 1) for row in verdicts
                )):
                    raise ValueError("Invalid or missing verdicts.")
                return output
            except (ValidationError, TypeError, ValueError, IndexError, KeyError):
                continue
        raise api.APIError("Judge did not produce the required structured output.")

    async def agenerate(self, prompt, response_model):
        # A single judge worker uses the same HTTP/cache path as the smoke test.
        return self.generate(prompt, response_model)


def build_metrics(judge):
    return {
        "context_precision_with_reference": ContextPrecisionWithReference(llm=judge),
        "context_recall": ContextRecall(llm=judge),
        "faithfulness": Faithfulness(llm=judge),
        "factual_correctness_f1": FactualCorrectness(llm=judge, mode="f1", beta=1.0),
    }


def digest(value):
    content = json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(content).hexdigest()


def read_latest(path, key_fields):
    latest = {}
    if not path.exists():
        return latest
    with path.open("r+b") as file:
        while line := file.readline():
            if not line.endswith(b"\n"):
                # Discard only an incomplete append after interruption.
                file.truncate(file.tell() - len(line))
                break
            row = json.loads(line)
            latest[tuple(row[field] for field in key_fields)] = row
    return latest


def append_record(path, row):
    with path.open("ab") as file:
        file.write((json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"))
        file.flush()
        os.fsync(file.fileno())


def collect(config, item, operation, call, cache_only):
    row = {"id": item["id"], "type": item["type"], "operation": operation,
           "question": item["question"]}
    try:
        result = call(config, item["question"], cache_only=cache_only)
    except api.APIError as error:
        return dict(row, status="failed", reason=str(error))
    body = result["response"]
    if isinstance(body, bytes):
        body = {"raw_body_base64": base64.b64encode(body).decode("ascii")}
    return dict(row, **dict(result, response=body), status="ok")


def context_texts(row):
    try:
        contexts = row["response"]["contexts"]
        if not isinstance(contexts, list):
            return None
        texts = [context["text"] for context in contexts]
        if all(isinstance(text, str) and text.strip() for text in texts):
            return texts
    except (KeyError, TypeError):
        pass
    return None


def metric_sample(item, retrieval, generation):
    reference = item.get("reference_answer")
    if (item["type"] == "knowledge_boundary" or not isinstance(reference, str)
            or not reference.strip()):
        reference = None
    try:
        response = answer_text(generation["response"])
    except (ValueError, KeyError, TypeError, IndexError):
        response = None
    return {
        "user_input": item["question"],
        "reference": reference,
        "response": response,
        "retrieval_contexts": context_texts(retrieval),
        "generation_contexts": context_texts(generation),
    }


async def score_metric(name, metric, inputs):
    if "reference" in inputs and inputs["reference"] is None:
        return "inapplicable", None, "no_valid_reference"
    if any(value is None for value in inputs.values()):
        return "failed", None, "missing_or_invalid_api_input"
    if "retrieved_contexts" in inputs and not inputs["retrieved_contexts"]:
        return "inapplicable", None, "no_returned_contexts"
    try:
        value = float((await metric.ascore(**inputs)).value)
        if math.isnan(value):
            return "undefined", None, "undefined_ragas_score"
        if math.isfinite(value) and 0 <= value <= 1:
            return "ok", value, None
        return "failed", None, "invalid_ragas_score"
    except NoClaims:
        return "undefined", None, "no_claims_to_score"
    except api.APIError as error:
        return "failed", None, str(error)
    except Exception as error:
        # Exception messages from dependencies can include prompts or URLs.
        return "failed", None, type(error).__name__


def aggregate(rows):
    summary = {}
    groups = {"overall": rows}
    for row in rows:
        groups.setdefault(row["type"], []).append(row)
    for group, records in groups.items():
        summary[group] = {}
        for metric in METRIC_INPUTS:
            scores = [row for row in records if row["metric"] == metric]
            values = [row["value"] for row in scores if row["status"] == "ok"]
            summary[group][metric] = {
                "mean": statistics.mean(values) if values else None,
                "valid_count": len(values),
                "zero_count": values.count(0),
                "failed_count": sum(row["status"] == "failed" for row in scores),
                "undefined_count": sum(row["status"] == "undefined" for row in scores),
                "inapplicable_count": sum(row["status"] == "inapplicable" for row in scores),
            }
    return summary


async def evaluate(items, config, model, folder, cache_only):
    raw_path, scores_path = folder / "raw.jsonl", folder / "scores.jsonl"
    raw = read_latest(raw_path, ("id", "operation"))
    scores = read_latest(scores_path, ("id", "metric"))
    metrics = build_metrics(CachedJudge(config, model, cache_only))
    current_scores = []
    for item in items:
        for operation, call in (("retrieval", api.retrieve), ("generation", api.generate)):
            key = (item["id"], operation)
            if raw.get(key, {}).get("status") != "ok":
                raw[key] = collect(config, item, operation, call, cache_only)
                append_record(raw_path, raw[key])

        retrieval = raw[item["id"], "retrieval"]
        generation = raw[item["id"], "generation"]
        sample = metric_sample(item, retrieval, generation)
        for name, fields in METRIC_INPUTS.items():
            inputs = {
                "retrieved_contexts" if field.endswith("_contexts") else field: sample[field]
                for field in fields
            }
            key = (item["id"], name)
            input_hash = digest(inputs)
            previous = scores.get(key, {})
            if previous.get("input_hash") == input_hash and previous["status"] != "failed":
                row = previous
                if row["reason"] in {"undefined_ragas_score", "no_claims_to_score"}:
                    row = dict(row, status="undefined")
            else:
                status, value, reason = await score_metric(name, metrics[name], inputs)
                row = {"id": item["id"], "type": item["type"], "metric": name,
                       "input_hash": input_hash, "status": status, "value": value,
                       "reason": reason}
            row = dict(row, bare_abstention=bool(sample["response"] and bare_abstention(sample["response"])))
            if row != previous:
                append_record(scores_path, row)
            current_scores.append(row)
        print(f"Processed {item['id']}.")
    selected_ids = {item["id"] for item in items}
    raw_failures = sum(
        row["status"] != "ok" for row in raw.values() if row["id"] in selected_ids
    )
    counts = {}
    for group in ("overall", *(dict.fromkeys(item["type"] for item in items))):
        selected = [item for item in items if group in ("overall", item["type"])]
        selected_ids = {item["id"] for item in selected}
        answers = [raw[item["id"], "generation"] for item in selected]
        flags = [row for row in current_scores if row["metric"] == "faithfulness"
                 and row["id"] in selected_ids]
        counts[group] = {
            "questions": len(selected),
            "successful_generation_http_responses": sum(row["status"] == "ok" for row in answers),
            "bare_abstention_count": sum(row["bare_abstention"] for row in flags),
            "bare_abstention_ids": [row["id"] for row in flags if row["bare_abstention"]],
        }
    return aggregate(current_scores), raw_failures, counts


def select_items(records, scope):
    eligible = [item for item in records if item["type"] != "knowledge_boundary"]
    if scope == "full":
        return eligible
    return [next(item for item in eligible if item["type"] == category)
            for category in PILOT_CATEGORIES]


def results_folder(records, config, model):
    run_hash = digest([digest(records), RAGAS_VERSION, METHOD_VERSION, config, model])
    return api.LOCAL_DIR / "evaluation" / run_hash[:20]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", choices=("pilot", "full"))
    parser.add_argument("--judge", choices=("primary", "secondary"), default="primary")
    parser.add_argument("--cached-only", action="store_true", help="Never send an HTTP request.")
    args = parser.parse_args()
    try:
        records = json.loads(DATASET.read_text(encoding="utf-8"))
        config = api.load_config()
        model = config["judge_model"] if args.judge == "primary" else api.setting("SECONDARY_JUDGE_MODEL")
        dataset_hash = digest(records)
        folder = results_folder(records, config, model)
        folder.mkdir(parents=True, exist_ok=True)
        # One evaluation at a time across scopes and judges in this workspace.
        with FileLock(folder.parent / "evaluation.lock", timeout=0):
            started = time.perf_counter()
            before = api.attempt_ledger()
            metadata = {"dataset_sha256": dataset_hash, "ragas_version": RAGAS_VERSION,
                        "python_version": sys.version.split()[0], "judge_model": model,
                        "method_version": METHOD_VERSION}
            (folder / "run.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
            (folder / "dataset.json").write_bytes(DATASET.read_bytes())
            summary, raw_failures, abstentions = asyncio.run(
                evaluate(select_items(records, args.scope), config, model, folder, args.cached_only)
            )
            (folder / f"summary_{args.scope}.json").write_text(
                json.dumps(summary, indent=2) + "\n", encoding="utf-8"
            )
            (folder / f"abstentions_{args.scope}.json").write_text(
                json.dumps(abstentions, indent=2) + "\n", encoding="utf-8"
            )
            after = api.attempt_ledger()
            new_attempts = [row for row in after if not before or row[0] > before[-1][0]]
            append_record(folder / "executions.jsonl", {
                "scope": args.scope, "cached_only": args.cached_only,
                "wall_seconds": time.perf_counter() - started,
                "attempts": api.attempt_counts(new_attempts),
                "cumulative_attempts": api.attempt_counts(after),
            })
    except api.APIError as error:
        print(error)
        return 1
    except (OSError, ValueError, sqlite3.Error, Timeout) as error:
        print(f"Evaluation could not proceed ({type(error).__name__}).")
        return 1
    print(f"Results saved in {folder.relative_to(api.PROJECT_DIR)}.")
    return int(bool(raw_failures or any(
        row["failed_count"] for row in summary["overall"].values()
    )))


if __name__ == "__main__":
    raise SystemExit(main())
