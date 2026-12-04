"""Send one small request to each configured endpoint."""

import argparse

from api_client import APIError, generate, judge, load_config, retrieve


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--use-cache", action="store_true", help="Allow saved responses.")
    args = parser.parse_args()
    try:
        config = load_config()
    except APIError as error:
        print(error)
        return 1

    failed = False
    for label, call, prompt in (
        ("Retrieval", retrieve, "What is WOLF?"),
        ("Generation", generate, "What is WOLF?"),
        ("Judge", judge, "Reply with the word ready."),
    ):
        try:
            response = call(config, prompt, use_cache=args.use_cache)
        except APIError as error:
            print(error)
            failed = True
            continue
        source = "cached" if response["cached"] else "live"
        print(f"{label} returned HTTP {response['status_code']} "
              f"in {response['duration_seconds']:.3f}s ({source}).")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
