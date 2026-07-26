#!/usr/bin/env python3
"""Apply the frozen AI-assisted preliminary coding to the anonymous event sheet.

This file intentionally stores only event IDs and categorical labels. It contains
no message text, names, accounts, timestamps, source rows, or identifying details.
"""

from __future__ import annotations

import csv
import tempfile
from pathlib import Path

from run_pipeline import (
    ANNOTATION_FIELDS,
    CODING_PROVENANCE,
    SEED,
    TARGET_N,
    dataset_fingerprint,
    discover_input,
    exact_deduplicate,
    guard_existing_annotations,
    load_messages,
)


EXCLUDED = ("exclude_not_stress", "", "", "")

# Values are: trigger_type, response_type, outcome_30m, outcome_60m.
PRELIMINARY_LABELS: dict[str, tuple[str, str, str, str]] = {
    "E001": EXCLUDED,
    "E002": EXCLUDED,
    "E003": EXCLUDED,
    "E004": EXCLUDED,
    "E005": EXCLUDED,
    "E006": EXCLUDED,
    "E007": EXCLUDED,
    "E008": EXCLUDED,
    "E009": EXCLUDED,
    "E010": ("academic_pressure", "no_timely_response", "exit", "continue_or_repair"),
    "E011": ("academic_pressure", "shift", "continue_or_repair", "continue_or_repair"),
    "E012": ("academic_pressure", "follow_up", "continue_or_repair", "continue_or_repair"),
    "E013": ("academic_pressure", "advice", "continue_or_repair", "continue_or_repair"),
    "E014": ("career_future_pressure", "shift", "exit", "exit"),
    "E015": ("academic_pressure", "no_timely_response", "exit", "exit"),
    "E016": EXCLUDED,
    "E017": EXCLUDED,
    "E018": ("academic_pressure", "shift", "continue_or_repair", "continue_or_repair"),
    "E019": EXCLUDED,
    "E020": EXCLUDED,
    "E021": ("academic_pressure", "shift", "continue_or_repair", "continue_or_repair"),
    "E022": ("career_future_pressure", "advice", "continue_or_repair", "continue_or_repair"),
    "E023": EXCLUDED,
    "E024": EXCLUDED,
    "E025": EXCLUDED,
    "E026": EXCLUDED,
    "E027": EXCLUDED,
    "E028": EXCLUDED,
    "E029": ("academic_pressure", "advice", "continue_or_repair", "continue_or_repair"),
    "E030": EXCLUDED,
    "E031": EXCLUDED,
    "E032": EXCLUDED,
    "E033": EXCLUDED,
    "E034": EXCLUDED,
    "E035": ("academic_pressure", "validation", "continue_or_repair", "continue_or_repair"),
    "E036": ("academic_pressure", "shift", "escalation", "escalation"),
    "E037": (
        "academic_pressure",
        "uncertain_insufficient_context",
        "exit",
        "exit",
    ),
    "E038": EXCLUDED,
    "E039": ("academic_pressure", "advice", "continue_or_repair", "continue_or_repair"),
    "E040": EXCLUDED,
    "E041": ("academic_pressure", "no_timely_response", "exit", "exit"),
    "E042": ("general_future_uncertainty", "validation", "exit", "exit"),
    "E043": EXCLUDED,
    "E044": ("academic_pressure", "advice", "continue_or_repair", "continue_or_repair"),
    "E045": EXCLUDED,
    "E046": ("academic_pressure", "follow_up", "continue_or_repair", "continue_or_repair"),
    "E047": EXCLUDED,
    "E048": EXCLUDED,
    "E049": EXCLUDED,
    "E050": ("academic_pressure", "validation", "continue_or_repair", "continue_or_repair"),
    "E051": ("academic_pressure", "advice", "continue_or_repair", "continue_or_repair"),
    "E052": EXCLUDED,
    "E053": EXCLUDED,
    "E054": EXCLUDED,
    "E055": EXCLUDED,
    "E056": EXCLUDED,
    "E057": (
        "academic_pressure",
        "uncertain_insufficient_context",
        "continue_or_repair",
        "continue_or_repair",
    ),
    "E058": ("academic_pressure", "shift", "continue_or_repair", "exit"),
    "E059": EXCLUDED,
    "E060": ("academic_pressure", "no_timely_response", "exit", "exit"),
    "E061": ("academic_pressure", "shift", "continue_or_repair", "continue_or_repair"),
    "E062": EXCLUDED,
    "E063": ("academic_pressure", "no_timely_response", "exit", "exit"),
    "E064": EXCLUDED,
    "E065": EXCLUDED,
    "E066": EXCLUDED,
    "E067": EXCLUDED,
    "E068": ("career_future_pressure", "follow_up", "continue_or_repair", "continue_or_repair"),
    "E069": EXCLUDED,
    "E070": EXCLUDED,
    "E071": EXCLUDED,
    "E072": ("academic_pressure", "shift", "continue_or_repair", "continue_or_repair"),
    "E073": EXCLUDED,
    "E074": EXCLUDED,
    "E075": EXCLUDED,
    "E076": ("academic_pressure", "follow_up", "continue_or_repair", "continue_or_repair"),
    "E077": (
        "academic_pressure",
        "uncertain_insufficient_context",
        "continue_or_repair",
        "continue_or_repair",
    ),
    "E078": ("academic_pressure", "shift", "continue_or_repair", "continue_or_repair"),
    "E079": ("academic_pressure", "advice", "continue_or_repair", "continue_or_repair"),
    "E080": EXCLUDED,
}


def apply_labels(path: Path) -> None:
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    observed_ids = {row["event_id"] for row in rows}
    expected_ids = set(PRELIMINARY_LABELS)
    if observed_ids != expected_ids:
        missing = sorted(expected_ids - observed_ids)
        unexpected = sorted(observed_ids - expected_ids)
        raise RuntimeError(
            f"Annotation sample mismatch; missing={missing}, unexpected={unexpected}"
        )

    for row in rows:
        trigger, response, outcome_30m, outcome_60m = PRELIMINARY_LABELS[
            row["event_id"]
        ]
        row.update(
            {
                "trigger_type": trigger,
                "response_type": response,
                "outcome_30m": outcome_30m,
                "outcome_60m": outcome_60m,
                "coding_provenance": CODING_PROVENANCE,
            }
        )

    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        newline="",
        dir=path.parent,
        prefix=".annotation_sheet.",
        suffix=".csv",
        delete=False,
    ) as handle:
        writer = csv.DictWriter(
            handle, fieldnames=ANNOTATION_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
        temporary_path = Path(handle.name)
    temporary_path.replace(path)


def main() -> None:
    project_dir = Path(__file__).resolve().parents[1]
    output_dir = project_dir / "privacy_research" / "outputs"
    path = output_dir / "annotation_sheet.csv"
    raw_messages, _ = load_messages(discover_input(project_dir))
    deduplicated, _ = exact_deduplicate(raw_messages)
    guard_existing_annotations(
        output_dir,
        path,
        dataset_fingerprint(deduplicated),
        TARGET_N,
        SEED,
    )
    apply_labels(path)
    included = sum(value != EXCLUDED for value in PRELIMINARY_LABELS.values())
    print(
        f"Applied {CODING_PROVENANCE} to {len(PRELIMINARY_LABELS)} events; "
        f"included={included}, excluded={len(PRELIMINARY_LABELS) - included}."
    )


if __name__ == "__main__":
    main()
