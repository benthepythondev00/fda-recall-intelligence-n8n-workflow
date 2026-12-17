#!/usr/bin/env python3
"""Run the FDA Recall Intelligence Apify Actor and save normalized recall rows plus a digest.

Standard library only. Used by the GitHub Action and usable as a CLI.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone

DEFAULT_ENDPOINT = (
    "https://api.apify.com/v2/acts/"
    "benthepythondev~fda-recall-intelligence/run-sync-get-dataset-items"
)
ACTOR_URL = "https://apify.com/benthepythondev/fda-recall-intelligence"
PRODUCT_TYPES = ("all", "drug", "device", "food")
CLASS_CANONICAL = {
    "class i": "Class I",
    "class ii": "Class II",
    "class iii": "Class III",
    "not yet classified": "Not Yet Classified",
}
MAX_LIST_ITEMS = 10
MAX_ITEM_LENGTH = 100
CSV_FIELDS = (
    "product_type",
    "product_description",
    "classification",
    "status",
    "recalling_firm",
    "city",
    "state",
    "country",
    "postal_code",
    "reason_for_recall",
    "recall_number",
    "recall_initiation_date",
    "recall_date",
    "report_date",
    "termination_date",
    "distribution_pattern",
    "product_quantity",
    "event_id",
    "voluntary_mandated",
    "initial_firm_notification",
    "code_info",
    "center_classification_date",
    "more_code_info",
    "brand_name",
    "generic_name",
    "manufacturer_name",
    "intelligence_score",
    "source",
    "recall_key",
)


def env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise SystemExit(f"{name} must be an integer, got {raw!r}") from exc


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def clean(value: object) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def parse_product_type(value: object) -> str:
    product_type = str(value or "all").strip().lower()
    if product_type not in PRODUCT_TYPES:
        raise ValueError(f"product_type must be one of {', '.join(PRODUCT_TYPES)}")
    return product_type


def parse_list(value: object, *, canonical: bool = False) -> list[str]:
    if isinstance(value, (list, tuple)):
        items = [str(item) for item in value]
    else:
        items = re.split(r"[\r\n,]+", str(value or ""))
    out: list[str] = []
    for item in items:
        word = clean(item)
        if not word:
            continue
        if canonical:
            word = CLASS_CANONICAL.get(word.lower(), word)
        if len(word) > MAX_ITEM_LENGTH:
            raise ValueError(f"list value exceeds {MAX_ITEM_LENGTH} characters: {word[:40]!r}")
        if word not in out:
            out.append(word)
    if len(out) > MAX_LIST_ITEMS:
        raise ValueError(f"at most {MAX_LIST_ITEMS} values are accepted")
    return out


def parse_min_score(value: object) -> int:
    if value is None or str(value).strip() == "":
        return 0
    try:
        number = int(str(value).strip())
    except ValueError as exc:
        raise ValueError("min_intelligence_score must be an integer from 0 to 100") from exc
    if not 0 <= number <= 100:
        raise ValueError("min_intelligence_score must be between 0 and 100")
    return number


def parse_today(value: object) -> date:
    if value is None or str(value).strip() == "":
        return datetime.now(timezone.utc).date()
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError as exc:
        raise ValueError("today must be YYYY-MM-DD") from exc


def iso_to_compact(value: object) -> str:
    raw = str(value or "").strip()
    try:
        return date.fromisoformat(raw).strftime("%Y%m%d")
    except ValueError:
        return raw.replace("-", "")


def compact_to_iso(value: object) -> str:
    raw = str(value or "").strip()
    if re.fullmatch(r"\d{8}", raw):
        return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"
    return raw


def build_input(
    *,
    product_type: object = "all",
    classification: object = "",
    keywords: object = "",
    firm_name: object = "",
    lookback_days: int = 30,
    max_results: int = 25,
    include_intelligence_score: bool = True,
    today: object = None,
) -> dict:
    ptype = parse_product_type(product_type)
    classes = parse_list(classification, canonical=True)
    words = parse_list(keywords)
    firm = clean(firm_name)
    if len(firm) > 200:
        raise ValueError("firm_name must be 200 characters or fewer")
    try:
        lookback = int(lookback_days)
    except (TypeError, ValueError) as exc:
        raise ValueError("lookback_days must be an integer from 0 to 3650") from exc
    if not 0 <= lookback <= 3650:
        raise ValueError("lookback_days must be between 0 and 3650 (0 disables the date filter)")
    try:
        limit = int(max_results)
    except (TypeError, ValueError) as exc:
        raise ValueError("max_results must be an integer between 1 and 1000") from exc
    if not 1 <= limit <= 1000:
        raise ValueError("max_results must be between 1 and 1000")
    payload: dict = {
        "productType": ptype,
        "classification": classes,
        "keywords": words,
        "firmName": firm,
    }
    if lookback > 0:
        end = parse_today(today)
        start = end - timedelta(days=lookback)
        payload["dateFrom"] = start.isoformat()
        payload["dateTo"] = end.isoformat()
    payload["maxResults"] = limit
    payload["includeIntelligenceScore"] = bool(include_intelligence_score)
    return payload


def normalize_row(row: dict) -> dict | None:
    if not isinstance(row, dict) or row.get("status") == "no_results":
        return None
    if not (clean(row.get("recall_number")) or clean(row.get("event_id")) or clean(row.get("product_description"))):
        return None
    recall_number = clean(row.get("recall_number"))
    product_type = clean(row.get("product_type")) or "unknown"
    recall_key = recall_number or (
        f"{clean(row.get('event_id'))}:{product_type}:{clean(row.get('recall_initiation_date'))}:"
        f"{clean(row.get('product_description'))[:80]}"
    )
    normalized = {
        "product_type": product_type,
        "product_description": text(row.get("product_description")),
        "classification": clean(row.get("classification")),
        "status": clean(row.get("status")),
        "recalling_firm": clean(row.get("recalling_firm")),
        "city": clean(row.get("city")),
        "state": clean(row.get("state")),
        "country": clean(row.get("country")),
        "postal_code": clean(row.get("postal_code")),
        "reason_for_recall": text(row.get("reason_for_recall")),
        "recall_number": recall_number,
        "recall_initiation_date": clean(row.get("recall_initiation_date")),
        "recall_date": compact_to_iso(row.get("recall_initiation_date")),
        "report_date": clean(row.get("report_date")),
        "termination_date": clean(row.get("termination_date")),
        "distribution_pattern": text(row.get("distribution_pattern")),
        "product_quantity": text(row.get("product_quantity")),
        "event_id": clean(row.get("event_id")),
        "voluntary_mandated": clean(row.get("voluntary_mandated")),
        "initial_firm_notification": clean(row.get("initial_firm_notification")),
        "code_info": text(row.get("code_info")),
        "center_classification_date": clean(row.get("center_classification_date")),
        "more_code_info": text(row.get("more_code_info")),
        "brand_name": clean(row.get("brand_name")),
        "generic_name": clean(row.get("generic_name")),
        "manufacturer_name": clean(row.get("manufacturer_name")),
        "intelligence_score": row.get("intelligence_score"),
        "source": "fda-recall-intelligence",
        "recall_key": recall_key,
    }
    return normalized


def _date_in_window(value: str, date_from: str, date_to: str) -> bool:
    compact = iso_to_compact(value)
    if not re.fullmatch(r"\d{8}", compact):
        return False
    if date_from and compact < iso_to_compact(date_from):
        return False
    if date_to and compact > iso_to_compact(date_to):
        return False
    return True


def _matches(
    item: dict,
    *,
    classes: list[str],
    min_score: int,
    date_from: str,
    date_to: str,
) -> bool:
    if classes:
        row_class = str(item.get("classification") or "").strip().lower()
        if row_class not in {cls.lower() for cls in classes}:
            return False
    if date_from or date_to:
        if not _date_in_window(str(item.get("recall_initiation_date") or ""), date_from, date_to):
            return False
    if min_score > 0:
        try:
            score = float(item.get("intelligence_score"))
        except (TypeError, ValueError):
            return False
        if score < min_score:
            return False
    return True


def _sort_key(item: dict) -> tuple:
    try:
        score = float(item.get("intelligence_score"))
    except (TypeError, ValueError):
        score = -1.0
    compact = str(item.get("recall_initiation_date") or "")
    date_rank = -int(compact) if re.fullmatch(r"\d{8}", compact) else 0
    return (-score, date_rank, str(item.get("recall_number") or ""))


def parse_rows(
    response: object,
    *,
    classification: object = "",
    min_intelligence_score: object = 0,
    date_from: object = "",
    date_to: object = "",
) -> list[dict]:
    """Accept the dataset JSON array, a single item, or a wrapped data object."""
    rows: object = response
    if isinstance(response, dict) and isinstance(response.get("data"), list):
        rows = response["data"]
    if isinstance(rows, dict):
        rows = [rows]
    if not isinstance(rows, list):
        return []
    classes = parse_list(classification, canonical=True)
    min_score = parse_min_score(min_intelligence_score)
    start = clean(date_from)
    end = clean(date_to)
    recalls: list[dict] = []
    seen: set[str] = set()
    for row in rows:
        item = normalize_row(row)
        if not item or item["recall_key"] in seen:
            continue
        if not _matches(item, classes=classes, min_score=min_score, date_from=start, date_to=end):
            continue
        seen.add(item["recall_key"])
        recalls.append(item)
    recalls.sort(key=_sort_key)
    return recalls


def apply_seen(
    recalls: list[dict],
    state: dict,
    *,
    dedupe_days: int = 30,
    only_new: bool = True,
    now: float | None = None,
) -> tuple[list[dict], dict]:
    if not only_new:
        return recalls, state
    stamp = time.time() if now is None else now
    cutoff = stamp - dedupe_days * 24 * 60 * 60
    pruned = {
        key: value
        for key, value in (state or {}).items()
        if isinstance(value, (int, float)) and value >= cutoff
    }
    fresh = [item for item in recalls if item.get("recall_key") not in pruned]
    for item in fresh:
        pruned[item["recall_key"]] = stamp
    return fresh, pruned


def _score_label(value: object) -> str:
    if value is None or str(value).strip() == "":
        return ""
    return f"score {value}"


def format_digest(recalls: list[dict]) -> str:
    if not recalls:
        return "FDA recalls: 0 new recalls"
    blocks: list[str] = []
    for index, item in enumerate(recalls, start=1):
        head_parts = [
            item.get("classification") or "Unclassified",
            _score_label(item.get("intelligence_score")),
        ]
        head = " | ".join(part for part in head_parts if part)
        firm = item.get("recalling_firm") or "Unknown firm"
        recall_number = item.get("recall_number") or item.get("event_id") or "no recall number"
        block = f"{index}. [{head}] {firm} | {recall_number}"
        if item.get("product_type"):
            block += f"\nType: {item['product_type']}"
        if item.get("product_description"):
            block += f"\nProduct: {item['product_description']}"
        if item.get("reason_for_recall"):
            block += f"\nReason: {item['reason_for_recall']}"
        meta = [
            item.get("status") or "",
            f"initiated {item.get('recall_date')}" if item.get("recall_date") else "",
            f"reported {compact_to_iso(item.get('report_date'))}" if item.get("report_date") else "",
        ]
        meta_line = " | ".join(part for part in meta if part)
        if meta_line:
            block += f"\n{meta_line}"
        if item.get("distribution_pattern"):
            block += f"\nDistribution: {item['distribution_pattern']}"
        blocks.append(block)
    count = len(recalls)
    plural = "recall" if count == 1 else "recalls"
    return f"FDA recalls: {count} new {plural}\n\n" + "\n\n".join(blocks) + f"\n\nPowered by {ACTOR_URL}"


def request_rows(endpoint: str, payload: dict, token: str, *, probe: bool = False, timeout: int = 300) -> object:
    url = f"{endpoint}?timeout={timeout}&format=json&clean=true"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "User-Agent": "fda-recall-intelligence-n8n-workflow/1.0",
    }
    if probe:
        headers["X-IE-Probe"] = "1"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout + 30) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify Actor request failed with HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apify Actor request failed: {exc.reason}") from exc
    try:
        return json.loads(body) if body.strip() else []
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Apify Actor returned non-JSON output: {body[:200]}") from exc


def write_github_output(path: str, outputs: dict[str, str]) -> None:
    with open(path, "a", encoding="utf-8") as handle:
        for key, value in outputs.items():
            if "\n" in value:
                handle.write(f"{key}<<FDA_RECALL_EOF\n{value}\nFDA_RECALL_EOF\n")
            else:
                handle.write(f"{key}={value}\n")


def _load_state(path: pathlib.Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the FDA Recall Intelligence Actor and save normalized recall rows.")
    parser.add_argument("--token", default=os.environ.get("APIFY_TOKEN") or os.environ.get("FDA_RECALL_APIFY_TOKEN"))
    parser.add_argument("--product-type", default=os.environ.get("FDA_RECALL_PRODUCT_TYPE", "all"))
    parser.add_argument("--classification", default=os.environ.get("FDA_RECALL_CLASSIFICATION", ""))
    parser.add_argument("--keywords", default=os.environ.get("FDA_RECALL_KEYWORDS", ""))
    parser.add_argument("--firm-name", default=os.environ.get("FDA_RECALL_FIRM_NAME", ""))
    parser.add_argument("--lookback-days", type=int, default=env_int("FDA_RECALL_LOOKBACK_DAYS", 30))
    parser.add_argument("--max-results", type=int, default=env_int("FDA_RECALL_MAX_RESULTS", 25))
    parser.add_argument(
        "--exclude-intelligence-score",
        action="store_true",
        default=not env_bool("FDA_RECALL_INCLUDE_INTELLIGENCE_SCORE", True),
    )
    parser.add_argument("--min-intelligence-score", default=os.environ.get("FDA_RECALL_MIN_INTELLIGENCE_SCORE", "0"))
    parser.add_argument(
        "--only-new",
        action="store_true",
        default=env_bool("FDA_RECALL_ONLY_NEW", False),
        help="Drop recall keys already recorded in --state-path within --dedupe-days",
    )
    parser.add_argument("--state-path", default=os.environ.get("FDA_RECALL_STATE_PATH", "fda-recalls-seen.json"))
    parser.add_argument("--dedupe-days", type=int, default=env_int("FDA_RECALL_DEDUPE_DAYS", 30))
    parser.add_argument("--output", default=os.environ.get("FDA_RECALL_OUTPUT_PATH", "fda-recalls.json"))
    parser.add_argument("--csv-output", default=os.environ.get("FDA_RECALL_CSV_PATH", "fda-recalls.csv"))
    parser.add_argument("--today", default="")
    parser.add_argument("--github-output", default="")
    parser.add_argument("--endpoint", default=os.environ.get("FDA_RECALL_ENDPOINT", DEFAULT_ENDPOINT))
    parser.add_argument("--timeout", type=int, default=env_int("FDA_RECALL_TIMEOUT", 300))
    parser.add_argument("--probe", action="store_true", help="Add the X-IE-Probe header for live QA checks")
    parser.add_argument("--dry-run", action="store_true", help="Print the Actor input and filters without a request")
    args = parser.parse_args(argv)

    include_score = not args.exclude_intelligence_score
    try:
        payload = build_input(
            product_type=args.product_type,
            classification=args.classification,
            keywords=args.keywords,
            firm_name=args.firm_name,
            lookback_days=args.lookback_days,
            max_results=args.max_results,
            include_intelligence_score=include_score,
            today=args.today or None,
        )
        min_score = parse_min_score(args.min_intelligence_score)
        if min_score > 0 and not include_score:
            raise ValueError("min_intelligence_score requires include_intelligence_score (omit --exclude-intelligence-score)")
        if args.dedupe_days < 1:
            raise ValueError("dedupe_days must be at least 1")
    except ValueError as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        print(
            json.dumps(
                {
                    "endpoint": args.endpoint,
                    "input": payload,
                    "filters": {
                        "classification": payload.get("classification") or [],
                        "minIntelligenceScore": min_score,
                        "onlyNew": bool(args.only_new),
                        "dedupeDays": args.dedupe_days,
                    },
                },
                indent=2,
            )
        )
        return 0

    if not args.token:
        print("Set APIFY_TOKEN or pass --token", file=sys.stderr)
        return 2

    try:
        response = request_rows(args.endpoint, payload, args.token, probe=args.probe, timeout=args.timeout)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    recalls = parse_rows(
        response,
        classification=payload.get("classification") or [],
        min_intelligence_score=min_score,
        date_from=payload.get("dateFrom", ""),
        date_to=payload.get("dateTo", ""),
    )
    state_path = pathlib.Path(args.state_path)
    new_state = None
    if args.only_new:
        state = _load_state(state_path)
        recalls, new_state = apply_seen(recalls, state, dedupe_days=args.dedupe_days, only_new=True)

    digest = format_digest(recalls)
    output_path = pathlib.Path(args.output)
    if output_path.parent and not output_path.parent.exists():
        output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(recalls, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    csv_path = pathlib.Path(args.csv_output)
    if csv_path.parent and not csv_path.parent.exists():
        csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in recalls:
            writer.writerow(row)

    if new_state is not None:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(new_state, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(digest)
    print(f"\nSaved {len(recalls)} recall rows to {output_path} and {csv_path}")
    if args.github_output:
        write_github_output(
            args.github_output,
            {
                "count": str(len(recalls)),
                "digest": digest,
                "output_path": str(output_path),
                "csv_path": str(csv_path),
            },
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
