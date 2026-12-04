"""Check the evaluation dataset's structure without calling any services."""

import argparse
import json
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit


DEFAULT_DATASET = Path(__file__).resolve().parents[1] / "data" / "test_set.json"
EXPECTED_COUNTS = {
    "direct_factual": 8,
    "analytical": 8,
    "cross_document": 8,
    "knowledge_boundary": 6,
}
TEXT_FIELDS = ("id", "type", "question", "reference_answer", "expected_behavior")
BOUNDARY_STATUSES = ("unanswerable_within_named_evidence", "suspected_out_of_scope")


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def question_key(question):
    normalized = unicodedata.normalize("NFKC", question).casefold()
    return " ".join("".join(
        character if character.isalnum() else " " for character in normalized
    ).split())


def reference_titles(sources, label, errors):
    titles = set()
    if not isinstance(sources, list) or not sources:
        errors.append(f"{label}: source_documents must contain at least one reference.")
        return titles
    for index, source in enumerate(sources, 1):
        if not isinstance(source, dict) or not all(
            has_text(source.get(field)) for field in ("title", "url", "evidence_location")
        ):
            errors.append(f"{label}: reference {index} needs a title, URL, and evidence location.")
            continue
        try:
            url = urlsplit(source["url"])
            valid_url = url.scheme in {"http", "https"} and bool(url.hostname)
        except ValueError:
            valid_url = False
        if not valid_url:
            errors.append(f"{label}: reference {index} needs a valid HTTP(S) URL.")
        titles.add(question_key(source["title"]))
    return titles


def validate(records):
    counts = Counter()
    errors = []
    seen_ids = set()
    seen_questions = set()
    if not isinstance(records, list):
        return counts, ["The dataset must be a JSON array."]

    for index, record in enumerate(records, 1):
        label = f"Record {index}"
        if not isinstance(record, dict):
            errors.append(f"{label}: expected an object.")
            continue
        for field in TEXT_FIELDS:
            if not has_text(record.get(field)):
                errors.append(f"{label}: missing or blank {field}.")
        identifier = record.get("id")
        if has_text(identifier):
            identifier = identifier.strip().casefold()
            if identifier in seen_ids:
                errors.append(f"{label}: duplicate ID.")
            seen_ids.add(identifier)

        question = record.get("question")
        if has_text(question):
            key = question_key(question)
            if key in seen_questions:
                errors.append(f"{label}: duplicate question.")
            seen_questions.add(key)

        category = record.get("type")
        if isinstance(category, str) and category in EXPECTED_COUNTS:
            counts[category] += 1
        else:
            errors.append(f"{label}: unknown category.")
        titles = reference_titles(record.get("source_documents"), label, errors)
        if category == "cross_document" and len(titles) < 2:
            errors.append(f"{label}: cross-document questions need two distinct papers.")
        if category == "knowledge_boundary":
            if record.get("boundary_status") not in BOUNDARY_STATUSES:
                errors.append(f"{label}: missing or unknown boundary_status.")
        elif "boundary_status" in record:
            errors.append(f"{label}: boundary_status is only for knowledge-boundary questions.")

    for category, expected in EXPECTED_COUNTS.items():
        if counts[category] != expected:
            errors.append(f"{category}: expected {expected}, found {counts[category]}.")
    return counts, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, nargs="?", default=DEFAULT_DATASET)
    args = parser.parse_args()
    try:
        records = json.loads(args.dataset.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"Cannot read dataset: {error}")
        return 1

    counts, errors = validate(records)
    for category in EXPECTED_COUNTS:
        print(f"{category}: {counts[category]}")
    for error in errors:
        print(error)
    if not errors:
        print(f"Dataset validation passed for {sum(counts.values())} questions.")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
