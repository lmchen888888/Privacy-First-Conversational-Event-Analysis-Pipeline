#!/usr/bin/env python3
"""Interactive local review; displays context transiently and saves categories only."""

from __future__ import annotations

import argparse
import csv
import re
from datetime import timedelta
from pathlib import Path

from run_pipeline import (
    ANNOTATION_FIELDS,
    OUTCOMES,
    RESPONSE_TYPES,
    SEED,
    TARGET_N,
    TRIGGER_TYPES,
    build_sample,
    discover_input,
    exact_deduplicate,
    load_messages,
)

PII_PATTERNS = (
    (re.compile(r"https?://\S+"), "[URL]"),
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "[EMAIL]"),
    (re.compile(r"(?:\+?86[- ]?)?1[3-9]\d{9}"), "[PHONE]"),
    (re.compile(r"\bwxid_[A-Za-z0-9_-]+\b", re.I), "[ACCOUNT]"),
    (re.compile(r"@[^\s，。！？,.!?]{1,20}"), "[MENTION]"),
    (re.compile(r"\b\d{15,18}[0-9Xx]\b"), "[ID]"),
)


def redact(text: str, extra_terms: list[str]) -> str:
    result = text.replace("\r", " ").replace("\n", " ")
    for pattern, replacement in PII_PATTERNS:
        result = pattern.sub(replacement, result)
    for term in extra_terms:
        if term:
            result = result.replace(term, "[MASKED]")
    return result


def choose(prompt: str, values: tuple[str, ...], default: str = "") -> str:
    print(prompt)
    for index, value in enumerate(values, start=1):
        marker = " (current)" if value == default else ""
        print(f"  {index}. {value}{marker}")
    while True:
        answer = input("选择编号；直接回车保留当前值；q退出: ").strip()
        if answer.lower() == "q":
            raise KeyboardInterrupt
        if not answer and default:
            return default
        if answer.isdigit() and 1 <= int(answer) <= len(values):
            return values[int(answer) - 1]


def save_rows(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=ANNOTATION_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-csv", type=Path)
    parser.add_argument("--event-id")
    parser.add_argument("--mask-term", action="append", default=[])
    args = parser.parse_args()

    project_dir = Path(__file__).resolve().parents[1]
    input_csv = args.input_csv or discover_input(project_dir)
    raw, _ = load_messages(input_csv)
    messages, _ = exact_deduplicate(raw)
    sampled, _, speaker_map = build_sample(messages, TARGET_N, SEED, 60)
    sample_by_id = {item.event_id: item for item in sampled}

    sheet = project_dir / "privacy_research" / "outputs" / "annotation_sheet.csv"
    with sheet.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    row_by_id = {row["event_id"]: row for row in rows}
    selected = (
        [args.event_id]
        if args.event_id
        else [
            row["event_id"]
            for row in rows
            if row["trigger_type"] != "exclude_not_stress"
            and (
                not row["response_type"]
                or not row["outcome_30m"]
                or not row["outcome_60m"]
            )
        ]
    )

    try:
        for event_id in selected:
            sampled_event = sample_by_id.get(event_id)
            row = row_by_id.get(event_id)
            if sampled_event is None or row is None:
                raise ValueError(f"Unknown event ID: {event_id}")
            event = sampled_event.event
            start = event.timestamp - timedelta(minutes=5)
            end = event.timestamp + timedelta(minutes=60)
            context = [
                message
                for message in messages
                if start <= message.timestamp <= end
            ]

            print("\n" + "=" * 72)
            print(
                f"{event_id} | focal={sampled_event.focal_speaker_ab} | "
                f"bucket={row['date_bucket']}"
            )
            print(
                "以下内容只在本地终端瞬时显示；不会写入任何研究输出。"
                "自动遮蔽并不能识别所有第三方姓名，请勿截图或复制。"
            )
            for message in context:
                relative = int((message.timestamp - event.timestamp).total_seconds() // 60)
                speaker = speaker_map[message.sender]
                marker = " <TRIGGER>" if message.exact_key == event.exact_key else ""
                print(
                    f"T{relative:+d}m {speaker}{marker}: "
                    f"{redact(message.content, args.mask_term)}"
                )

            row["trigger_type"] = choose(
                "触发类型", TRIGGER_TYPES, row["trigger_type"]
            )
            if row["trigger_type"] != "exclude_not_stress":
                row["response_type"] = choose(
                    "主要回应类型", RESPONSE_TYPES, row["response_type"]
                )
                row["outcome_30m"] = choose(
                    "30分钟结果", OUTCOMES, row["outcome_30m"]
                )
                row["outcome_60m"] = choose(
                    "60分钟结果", OUTCOMES, row["outcome_60m"]
                )
            save_rows(sheet, rows)
    except KeyboardInterrupt:
        save_rows(sheet, rows)
        print("\n已保存当前进度。")


if __name__ == "__main__":
    main()
