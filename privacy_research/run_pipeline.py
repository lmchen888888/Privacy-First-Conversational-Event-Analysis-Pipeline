#!/usr/bin/env python3
"""Local-only, privacy-minimising observational chat research pipeline.

The source CSV is read but never modified. No message text, names, exact
timestamps, source paths, or source-row identifiers are written to outputs.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import re
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable, Sequence

SEED = 20260726
TARGET_N = 80
CODING_PROVENANCE = "AI-assisted preliminary coding"
FIELDNAMES = ("t", "s", "type", "c")
ANNOTATION_FIELDS = (
    "event_id",
    "focal_speaker_ab",
    "date_bucket",
    "trigger_type",
    "response_type",
    "outcome_30m",
    "outcome_60m",
    "coding_provenance",
)
LEGACY_ANNOTATION_FIELDS = ANNOTATION_FIELDS[:-1]
TRIGGER_TYPES = (
    "academic_pressure",
    "career_future_pressure",
    "general_future_uncertainty",
    "exclude_not_stress",
)
RESPONSE_TYPES = (
    "validation",
    "follow_up",
    "advice",
    "shift",
    "no_timely_response",
    "uncertain_insufficient_context",
)
OUTCOMES = (
    "continue_or_repair",
    "escalation",
    "exit",
    "uncertain_insufficient_context",
)

ACADEMIC_TERMS = re.compile(
    r"作业|论文|课题|学习|考试|复习|成绩|挂科|答辩|导师|课程|实验|毕业|学业|"
    r"考研|保研|申请|留学|学校|上课|读书|写不完|做不完|学不下去|毕不了业"
)
CAREER_TERMS = re.compile(
    r"工作|求职|面试|实习|就业|职业|考公|考编|offer|入职|辞职|招聘|找不到工作"
)
FUTURE_TERMS = re.compile(
    r"未来|以后|前途|出路|规划|方向|选择|迷茫|不知道以后|怎么办"
)
PRESSURE_TERMS = re.compile(
    r"压力|焦虑|担心|担忧|害怕|怕|累|崩溃|烦|难受|好难|不行|来不及|"
    r"失败|撑不住|迷茫|卷|赶|完蛋|绝望|不想学|不想写|不想做|没希望"
)
STRONG_STRESS = re.compile(
    r"考不上|挂科|毕不了业|找不到工作|没学上|没出路|学不下去|写不完|"
    r"做不完|来不及|撑不住|不知道以后怎么办"
)


@dataclass(frozen=True)
class Message:
    source_order: int
    timestamp_raw: str
    timestamp: datetime
    sender: str
    message_type: str
    content: str

    @property
    def exact_key(self) -> tuple[str, str, str, str]:
        return (self.timestamp_raw, self.sender, self.message_type, self.content)


@dataclass(frozen=True)
class Event:
    anchor_index: int
    focal_sender: str
    timestamp: datetime
    trigger_type: str
    exact_key: tuple[str, str, str, str]


@dataclass(frozen=True)
class SampledEvent:
    event_id: str
    event: Event
    focal_speaker_ab: str


def discover_input(project_dir: Path) -> Path:
    matches = sorted(project_dir.glob("*/数据/messages_clean.csv"))
    if len(matches) != 1:
        raise RuntimeError(
            "Expected exactly one local messages_clean.csv; pass --input-csv explicitly."
        )
    return matches[0]


def parse_timestamp(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")


def load_messages(path: Path) -> tuple[list[Message], dict[str, int]]:
    messages: list[Message] = []
    invalid_timestamp = 0
    malformed_rows = 0
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != FIELDNAMES:
            raise ValueError(f"Unexpected source schema; required columns: {FIELDNAMES}")
        for i, row in enumerate(reader):
            if any(row.get(field) is None for field in FIELDNAMES):
                malformed_rows += 1
                continue
            try:
                timestamp = parse_timestamp(row["t"])
            except ValueError:
                invalid_timestamp += 1
                continue
            messages.append(
                Message(
                    source_order=i,
                    timestamp_raw=row["t"],
                    timestamp=timestamp,
                    sender=row["s"],
                    message_type=row["type"],
                    content=row["c"],
                )
            )
    return messages, {
        "source_rows": len(messages) + invalid_timestamp + malformed_rows,
        "valid_rows": len(messages),
        "invalid_timestamp_rows": invalid_timestamp,
        "malformed_rows": malformed_rows,
    }


def exact_deduplicate(messages: Sequence[Message]) -> tuple[list[Message], dict[str, int]]:
    """Retain the first row for exact equality across all four source fields."""
    seen: set[tuple[str, str, str, str]] = set()
    deduplicated: list[Message] = []
    multiplicities: Counter[tuple[str, str, str, str]] = Counter()
    for message in messages:
        multiplicities[message.exact_key] += 1
        if message.exact_key not in seen:
            seen.add(message.exact_key)
            deduplicated.append(message)
    duplicate_groups = sum(value > 1 for value in multiplicities.values())
    duplicate_excess = sum(value - 1 for value in multiplicities.values() if value > 1)
    return deduplicated, {
        "unique_rows": len(deduplicated),
        "duplicate_groups": duplicate_groups,
        "duplicate_excess_rows_removed": duplicate_excess,
        "maximum_multiplicity": max(multiplicities.values(), default=0),
    }


def audit_source_docx(project_dir: Path) -> dict[str, int | str]:
    files = sorted(project_dir.glob("*聊天记录原始数据/*.docx"))
    if not files:
        return {
            "status": "not_found",
            "files_checked": 0,
            "binary_duplicate_excess": 0,
            "document_xml_duplicate_excess": 0,
        }

    binary_counts: Counter[str] = Counter()
    xml_counts: Counter[str] = Counter()
    unreadable = 0
    for path in files:
        try:
            binary_counts[hashlib.sha256(path.read_bytes()).hexdigest()] += 1
            with zipfile.ZipFile(path) as archive:
                document_xml = archive.read("word/document.xml")
            xml_counts[hashlib.sha256(document_xml).hexdigest()] += 1
        except (OSError, KeyError, zipfile.BadZipFile):
            unreadable += 1
    return {
        "status": "checked",
        "files_checked": len(files),
        "unreadable_files": unreadable,
        "binary_duplicate_groups": sum(v > 1 for v in binary_counts.values()),
        "binary_duplicate_excess": sum(v - 1 for v in binary_counts.values() if v > 1),
        "document_xml_duplicate_groups": sum(v > 1 for v in xml_counts.values()),
        "document_xml_duplicate_excess": sum(
            v - 1 for v in xml_counts.values() if v > 1
        ),
    }


def classify_trigger(content: str) -> str | None:
    if not content:
        return None
    pressure = bool(PRESSURE_TERMS.search(content) or STRONG_STRESS.search(content))
    if not pressure:
        return None
    if ACADEMIC_TERMS.search(content):
        return "academic_pressure"
    if CAREER_TERMS.search(content):
        return "career_future_pressure"
    if FUTURE_TERMS.search(content):
        return "general_future_uncertainty"
    return None


def extract_events(
    messages: Sequence[Message], episode_gap_minutes: int = 60
) -> tuple[list[Event], int]:
    ordered = sorted(enumerate(messages), key=lambda item: (item[1].timestamp, item[1].source_order))
    raw_hits: list[Event] = []
    for source_index, message in ordered:
        trigger_type = classify_trigger(message.content)
        if trigger_type:
            raw_hits.append(
                Event(
                    anchor_index=source_index,
                    focal_sender=message.sender,
                    timestamp=message.timestamp,
                    trigger_type=trigger_type,
                    exact_key=message.exact_key,
                )
            )

    episode_gap = timedelta(minutes=episode_gap_minutes)
    events: list[Event] = []
    last_by_sender: dict[str, datetime] = {}
    for event in raw_hits:
        previous = last_by_sender.get(event.focal_sender)
        if previous is None or event.timestamp - previous > episode_gap:
            events.append(event)
        last_by_sender[event.focal_sender] = event.timestamp
    return events, len(raw_hits)


def pseudonym_map(messages: Sequence[Message], seed: int) -> dict[str, str]:
    senders = sorted({message.sender for message in messages})
    if len(senders) != 2:
        raise ValueError(f"Expected two participants, observed {len(senders)}.")
    ranked = sorted(
        senders,
        key=lambda sender: hashlib.sha256(f"{seed}|{sender}".encode("utf-8")).hexdigest(),
    )
    return {ranked[0]: "A", ranked[1]: "B"}


def quarter_bucket(timestamp: datetime) -> str:
    return f"{timestamp.year}-Q{((timestamp.month - 1) // 3) + 1}"


def _stable_int(seed: int, text: str) -> int:
    digest = hashlib.sha256(f"{seed}|{text}".encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def stratified_sample(
    events: Sequence[Event],
    speaker_map: dict[str, str],
    target_n: int = TARGET_N,
    seed: int = SEED,
) -> list[Event]:
    if target_n <= 0:
        return []
    target_n = min(target_n, len(events))
    strata: dict[tuple[str, str, str], list[Event]] = defaultdict(list)
    for event in events:
        key = (
            speaker_map[event.focal_sender],
            quarter_bucket(event.timestamp),
            event.trigger_type,
        )
        strata[key].append(event)

    keys = sorted(strata)
    quotas = {key: 0 for key in keys}
    if target_n >= len(keys):
        for key in keys:
            quotas[key] = 1
    else:
        selected_keys = sorted(
            keys, key=lambda key: _stable_int(seed, repr(key))
        )[:target_n]
        for key in selected_keys:
            quotas[key] = 1

    remaining = target_n - sum(quotas.values())
    while remaining:
        eligible = [key for key in keys if quotas[key] < len(strata[key])]
        if not eligible:
            break
        key = max(
            eligible,
            key=lambda item: (
                len(strata[item]) / (quotas[item] + 1),
                -_stable_int(seed, repr(item)),
            ),
        )
        quotas[key] += 1
        remaining -= 1

    sampled: list[Event] = []
    for key in keys:
        rng = random.Random(_stable_int(seed, repr(key)))
        population = sorted(
            strata[key], key=lambda event: (event.timestamp, event.anchor_index)
        )
        sampled.extend(rng.sample(population, quotas[key]))
    rng = random.Random(seed)
    rng.shuffle(sampled)
    return sampled


def build_sample(
    messages: Sequence[Message],
    target_n: int = TARGET_N,
    seed: int = SEED,
    episode_gap_minutes: int = 60,
) -> tuple[list[SampledEvent], dict[str, int], dict[str, str]]:
    speaker_map = pseudonym_map(messages, seed)
    events, raw_hits = extract_events(messages, episode_gap_minutes)
    sample = stratified_sample(events, speaker_map, target_n, seed)
    sampled_events = [
        SampledEvent(
            event_id=f"E{position:03d}",
            event=event,
            focal_speaker_ab=speaker_map[event.focal_sender],
        )
        for position, event in enumerate(sample, start=1)
    ]
    return sampled_events, {"candidate_hits": raw_hits, "eligible_events": len(events)}, speaker_map


def first_counterpart_reply_within(
    messages: Sequence[Message], event: Event, minutes: int
) -> Message | None:
    end = event.timestamp + timedelta(minutes=minutes)
    for message in sorted(messages, key=lambda item: (item.timestamp, item.source_order)):
        if message.timestamp <= event.timestamp:
            continue
        if message.timestamp > end:
            break
        if message.sender != event.focal_sender:
            return message
    return None


def read_existing_labels(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = tuple(reader.fieldnames or ())
        if fieldnames not in (ANNOTATION_FIELDS, LEGACY_ANNOTATION_FIELDS):
            raise ValueError("Existing annotation sheet has an unexpected schema.")
        rows = {row["event_id"]: row for row in reader}
        for row in rows.values():
            if row.get("response_type") == "unclear":
                row["response_type"] = "uncertain_insufficient_context"
            for field in ("outcome_30m", "outcome_60m"):
                if row.get(field) == "unclear":
                    row[field] = "uncertain_insufficient_context"
        return rows


def write_annotation_sheet(
    path: Path, sampled: Sequence[SampledEvent], messages: Sequence[Message]
) -> None:
    existing = read_existing_labels(path)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=ANNOTATION_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        for sampled_event in sampled:
            prior = existing.get(sampled_event.event_id, {})
            trigger_type = prior.get(
                "trigger_type", sampled_event.event.trigger_type
            )
            response_type = (
                prior.get("response_type", "")
                if trigger_type != "exclude_not_stress"
                else ""
            )
            if (
                trigger_type != "exclude_not_stress"
                and not response_type
                and first_counterpart_reply_within(
                    messages, sampled_event.event, 30
                )
                is None
            ):
                response_type = "no_timely_response"
            row = {
                "event_id": sampled_event.event_id,
                "focal_speaker_ab": sampled_event.focal_speaker_ab,
                "date_bucket": quarter_bucket(sampled_event.event.timestamp),
                "trigger_type": trigger_type,
                "response_type": response_type,
                "outcome_30m": (
                    prior.get("outcome_30m", "")
                    if trigger_type != "exclude_not_stress"
                    else ""
                ),
                "outcome_60m": (
                    prior.get("outcome_60m", "")
                    if trigger_type != "exclude_not_stress"
                    else ""
                ),
                "coding_provenance": CODING_PROVENANCE,
            }
            writer.writerow(row)


def wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if total == 0:
        return math.nan, math.nan
    p = successes / total
    denominator = 1 + (z * z / total)
    centre = (p + z * z / (2 * total)) / denominator
    margin = (
        z
        * math.sqrt((p * (1 - p) / total) + (z * z / (4 * total * total)))
        / denominator
    )
    return centre - margin, centre + margin


def validate_annotations(rows: Sequence[dict[str, str]]) -> list[str]:
    problems: list[str] = []
    for row in rows:
        event_id = row.get("event_id", "?")
        if row.get("trigger_type") not in TRIGGER_TYPES:
            problems.append(f"{event_id}: invalid or missing trigger_type")
        if row.get("trigger_type") == "exclude_not_stress":
            continue
        if row.get("response_type") not in RESPONSE_TYPES:
            problems.append(f"{event_id}: invalid or missing response_type")
        if row.get("outcome_30m") not in OUTCOMES:
            problems.append(f"{event_id}: invalid or missing outcome_30m")
        if row.get("outcome_60m") not in OUTCOMES:
            problems.append(f"{event_id}: invalid or missing outcome_60m")
        if row.get("coding_provenance") != CODING_PROVENANCE:
            problems.append(f"{event_id}: invalid or missing coding_provenance")
    return problems


def write_result_tables(output_dir: Path, annotation_path: Path) -> dict[str, int | str]:
    with annotation_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    problems = validate_annotations(rows)
    included = [row for row in rows if row.get("trigger_type") != "exclude_not_stress"]
    status: dict[str, int | str] = {
        "annotation_rows": len(rows),
        "included_rows": len(included),
        "validation_problems": len(problems),
        "coding_provenance": CODING_PROVENANCE,
        "status": (
            "complete_ai_assisted_preliminary_coding"
            if not problems
            else "pending_ai_assisted_preliminary_coding"
        ),
    }

    report_lines = [
        "# 回应方式与短期结果",
        "",
        "本报告仅描述同一会话内的共现关系，不作因果解释。",
        f"编码来源：**{CODING_PROVENANCE}**；未经人工双人编码或独立验证。",
        "",
    ]
    if not problems:
        trigger_counts = Counter(row["trigger_type"] for row in rows)
        report_lines.extend(
            [
                "## 样本处置",
                "",
                f"关键词规则召回 {len(rows)} 个抽样候选；AI 辅助初步编码保留 "
                f"{len(included)} 个、排除 {trigger_counts['exclude_not_stress']} 个。",
                "",
                f"保留事件包括 academic_pressure={trigger_counts['academic_pressure']}、"
                f"career_future_pressure={trigger_counts['career_future_pressure']}、"
                f"general_future_uncertainty={trigger_counts['general_future_uncertainty']}。",
                "",
            ]
        )
    for window in ("30m", "60m"):
        csv_path = output_dir / f"results_by_{window}.csv"
        fieldnames = (
            "response_type",
            "outcome",
            "count",
            "response_type_total",
            "proportion",
            "wilson_95_low",
            "wilson_95_high",
            "coding_provenance",
        )
        output_rows: list[dict[str, str | int]] = []
        if not problems:
            totals = Counter(row["response_type"] for row in included)
            counts = Counter(
                (row["response_type"], row[f"outcome_{window}"]) for row in included
            )
            for response_type in RESPONSE_TYPES:
                total = totals[response_type]
                if not total:
                    continue
                for outcome in OUTCOMES:
                    count = counts[(response_type, outcome)]
                    low, high = wilson_interval(count, total)
                    output_rows.append(
                        {
                            "response_type": response_type,
                            "outcome": outcome,
                            "count": count,
                            "response_type_total": total,
                            "proportion": f"{count / total:.6f}",
                            "wilson_95_low": f"{low:.6f}",
                            "wilson_95_high": f"{high:.6f}",
                            "coding_provenance": CODING_PROVENANCE,
                        }
                    )
        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle, fieldnames=fieldnames, lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(output_rows)
        report_lines.extend([f"## {window} 窗口", ""])
        if problems:
            report_lines.append(
                "待完成 AI-assisted preliminary coding；为避免把缺失选择性误当作结果，"
                "本窗口暂不计算计数、比例或区间。"
            )
        else:
            report_lines.extend(
                [
                    "| 回应类型 | 结果 | 计数 | 类型内比例 | Wilson 95%区间 |",
                    "|---|---|---:|---:|---:|",
                ]
            )
            for row in output_rows:
                report_lines.append(
                    f"| {row['response_type']} | {row['outcome']} | {row['count']} | "
                    f"{float(row['proportion']):.1%} | "
                    f"[{float(row['wilson_95_low']):.1%}, "
                    f"{float(row['wilson_95_high']):.1%}] |"
                )
        report_lines.append("")
    if not problems:
        totals = Counter(row["response_type"] for row in included)
        counts_30 = Counter(
            (row["response_type"], row["outcome_30m"]) for row in included
        )
        counts_60 = Counter(
            (row["response_type"], row["outcome_60m"]) for row in included
        )
        report_lines.extend(
            [
                "## 描述性读法",
                "",
                f"在当前 {len(included)} 个保留事件中，建议回应后 30 分钟内出现"
                f"继续/修复 {counts_30[('advice', 'continue_or_repair')]}/"
                f"{totals['advice']}，追问回应为 "
                f"{counts_30[('follow_up', 'continue_or_repair')]}/"
                f"{totals['follow_up']}。转移回应为 "
                f"{counts_30[('shift', 'continue_or_repair')]}/"
                f"{totals['shift']}（30 分钟）和 "
                f"{counts_60[('shift', 'continue_or_repair')]}/"
                f"{totals['shift']}（60 分钟）。",
                "",
                f"无及时回应的 {totals['no_timely_response']} 个事件在 30 分钟窗口"
                f"全部编码为退出；这一结果部分来自类别定义本身，不能视为独立发现。"
                f"到 60 分钟时，其中 "
                f"{counts_60[('no_timely_response', 'continue_or_repair')]} 个出现"
                f"后续继续/修复。",
                "",
                "各回应类型分母仅为 3–9 个，Wilson 区间很宽；这些模式只用于"
                "探索性描述与后续人工复核优先级，不能排序回应优劣或作预测。",
                "",
            ]
        )
    if problems:
        report_lines.extend(
            [
                "## 当前门禁",
                "",
                f"共有 {len(problems)} 个缺失或非法字段。完整性门禁通过前不发布关联性结果。",
                "",
            ]
        )
    (output_dir / "results.md").write_text("\n".join(report_lines), encoding="utf-8")
    return status


def write_sample_disposition(output_dir: Path, annotation_path: Path) -> None:
    with annotation_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    counts = Counter(row["trigger_type"] for row in rows)
    fieldnames = ("trigger_type", "count", "proportion", "coding_provenance")
    with (output_dir / "sample_disposition.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(
            handle, fieldnames=fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        for trigger_type in TRIGGER_TYPES:
            count = counts[trigger_type]
            writer.writerow(
                {
                    "trigger_type": trigger_type,
                    "count": count,
                    "proportion": f"{count / len(rows):.6f}" if rows else "nan",
                    "coding_provenance": CODING_PROVENANCE,
                }
            )


def write_sensitivity(
    output_dir: Path,
    raw_messages: Sequence[Message],
    deduplicated: Sequence[Message],
    speaker_map: dict[str, str],
    target_n: int,
    seed: int,
) -> None:
    rows: list[dict[str, int | str]] = []
    for variant, messages, gap in (
        ("raw_no_dedup_gap60", raw_messages, 60),
        ("exact_dedup_gap30", deduplicated, 30),
        ("exact_dedup_gap60_primary", deduplicated, 60),
        ("exact_dedup_gap90", deduplicated, 90),
    ):
        events, hits = extract_events(messages, gap)
        sampled = stratified_sample(events, speaker_map, target_n, seed)
        rows.append(
            {
                "variant": variant,
                "message_rows": len(messages),
                "candidate_message_hits": hits,
                "eligible_pressure_episodes": len(events),
                "sampled_events": len(sampled),
                "coding_provenance": CODING_PROVENANCE,
            }
        )
    with (output_dir / "dedup_sensitivity.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(
            handle, fieldnames=rows[0].keys(), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def output_privacy_scan(
    output_dir: Path, source_messages: Sequence[Message]
) -> dict[str, int | str]:
    forbidden = re.compile(
        r"wxid_|https?://|(?:\+?86[- ]?)?1[3-9]\d{9}|"
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
    )
    matches = 0
    files_checked = 0
    persisted_text_parts: list[str] = []
    for path in output_dir.rglob("*"):
        if not path.is_file() or path.suffix not in {".csv", ".json", ".md"}:
            continue
        files_checked += 1
        text = path.read_text(encoding="utf-8")
        persisted_text_parts.append(text)
        matches += len(forbidden.findall(text))
    persisted_text = "\n".join(persisted_text_parts)
    sender_matches = sum(
        1
        for sender in {message.sender for message in source_messages}
        if sender and sender in persisted_text
    )
    source_content_matches = sum(
        1
        for content in {
            message.content.strip()
            for message in source_messages
            if len(message.content.strip()) >= 12
        }
        if content in persisted_text
    )
    total_matches = matches + sender_matches + source_content_matches
    return {
        "files_checked": files_checked,
        "forbidden_pattern_matches": matches,
        "source_sender_exact_matches": sender_matches,
        "source_content_exact_matches_min_12_chars": source_content_matches,
        "status": "pass" if total_matches == 0 else "review_required",
    }


def dataset_fingerprint(messages: Sequence[Message]) -> str:
    """Return a one-way whole-dataset fingerprint without persisting row identifiers."""
    digest = hashlib.sha256()
    for message in messages:
        for value in message.exact_key:
            encoded = value.encode("utf-8")
            digest.update(len(encoded).to_bytes(8, "big"))
            digest.update(encoded)
    return f"sha256:{digest.hexdigest()}"


def guard_existing_annotations(
    output_dir: Path,
    annotation_path: Path,
    source_fingerprint: str,
    target_n: int,
    seed: int,
) -> None:
    """Prevent event-id labels from being silently reused for a different sample."""
    if not annotation_path.exists():
        return
    existing = read_existing_labels(annotation_path)
    has_coding = any(
        row.get("outcome_30m")
        or row.get("outcome_60m")
        or row.get("trigger_type") == "exclude_not_stress"
        or row.get("response_type") not in ("", "no_timely_response")
        for row in existing.values()
    )
    if not has_coding:
        return
    audit_path = output_dir / "dedup_audit.json"
    if not audit_path.exists():
        raise RuntimeError(
            "Existing annotations lack a dataset/sample manifest; archive or reset "
            "the annotation sheet before changing inputs."
        )
    prior = json.loads(audit_path.read_text(encoding="utf-8"))
    expected = (
        prior.get("source_dataset_fingerprint"),
        prior.get("event_extraction", {}).get("sample_target"),
        prior.get("event_extraction", {}).get("random_seed"),
    )
    observed = (source_fingerprint, target_n, seed)
    if expected != observed:
        raise RuntimeError(
            "Refusing to reuse event-id annotations for a changed dataset, target "
            "size, or random seed."
        )


def run(project_dir: Path, input_csv: Path, target_n: int, seed: int) -> dict[str, object]:
    output_dir = project_dir / "privacy_research" / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    raw_messages, load_audit = load_messages(input_csv)
    deduplicated, duplicate_audit = exact_deduplicate(raw_messages)
    source_fingerprint = dataset_fingerprint(deduplicated)
    sampled, event_audit, speaker_map = build_sample(deduplicated, target_n, seed, 60)

    annotation_path = output_dir / "annotation_sheet.csv"
    guard_existing_annotations(
        output_dir,
        annotation_path,
        source_fingerprint,
        target_n,
        seed,
    )
    write_annotation_sheet(annotation_path, sampled, deduplicated)
    write_sensitivity(
        output_dir, raw_messages, deduplicated, speaker_map, target_n, seed
    )
    result_status = write_result_tables(output_dir, annotation_path)
    write_sample_disposition(output_dir, annotation_path)

    audit: dict[str, object] = {
        "pipeline_version": "1.1.0",
        "local_only": True,
        "source_path_persisted": False,
        "source_dataset_fingerprint": source_fingerprint,
        "coding_provenance": CODING_PROVENANCE,
        "deduplication_rule": (
            "Exact equality of timestamp, sender, message type, and content as "
            "parsed from CSV; no whitespace, punctuation, or Unicode normalisation; "
            "retain first row in stable source order."
        ),
        "load": load_audit,
        "message_level_exact_duplicates": duplicate_audit,
        "source_docx_file_level": audit_source_docx(project_dir),
        "event_extraction": {
            **event_audit,
            "episode_gap_minutes": 60,
            "sample_target": target_n,
            "sample_realised": len(sampled),
            "stratification": "participant A/B × calendar quarter × trigger type",
            "random_seed": seed,
        },
        "annotation": result_status,
    }
    (output_dir / "dedup_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    audit["output_privacy_scan"] = output_privacy_scan(output_dir, raw_messages)
    (output_dir / "dedup_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return audit


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-csv", type=Path)
    parser.add_argument("--target-n", type=int, default=TARGET_N)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    project_dir = Path(__file__).resolve().parents[1]
    input_csv = args.input_csv or discover_input(project_dir)
    audit = run(project_dir, input_csv, args.target_n, args.seed)
    print(
        json.dumps(
            {
                "status": audit["annotation"]["status"],
                "source_rows": audit["load"]["source_rows"],
                "deduplicated_rows": audit["message_level_exact_duplicates"][
                    "unique_rows"
                ],
                "sampled_events": audit["event_extraction"]["sample_realised"],
                "privacy_scan": audit["output_privacy_scan"]["status"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
