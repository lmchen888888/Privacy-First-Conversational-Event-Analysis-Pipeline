import csv
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from privacy_research.run_pipeline import (
    ANNOTATION_FIELDS,
    CODING_PROVENANCE,
    Message,
    exact_deduplicate,
    pseudonym_map,
    stratified_sample,
    extract_events,
    wilson_interval,
    write_annotation_sheet,
    write_result_tables,
)


def message(order, timestamp, sender, content):
    return Message(
        source_order=order,
        timestamp_raw=timestamp,
        timestamp=datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S"),
        sender=sender,
        message_type="text",
        content=content,
    )


class PipelineTests(unittest.TestCase):
    def test_exact_duplicate_only(self):
        first = message(0, "2025-01-01 10:00:00", "x", "考试压力很大")
        duplicate = message(1, "2025-01-01 10:00:00", "x", "考试压力很大")
        genuine_repeat = message(2, "2025-01-01 10:01:00", "x", "考试压力很大")
        result, audit = exact_deduplicate([first, duplicate, genuine_repeat])
        self.assertEqual(len(result), 2)
        self.assertEqual(audit["duplicate_excess_rows_removed"], 1)

    def test_episode_collapse_and_deterministic_sample(self):
        rows = [
            message(0, "2025-01-01 10:00:00", "x", "考试压力很大"),
            message(1, "2025-01-01 10:10:00", "x", "论文写不完"),
            message(2, "2025-01-01 12:00:00", "x", "论文写不完"),
            message(3, "2025-01-02 12:00:00", "y", "未来很迷茫"),
        ]
        events, hits = extract_events(rows, 60)
        self.assertEqual(hits, 4)
        self.assertEqual(len(events), 3)
        mapping = pseudonym_map(rows, 7)
        self.assertEqual(
            stratified_sample(events, mapping, 3, 7),
            stratified_sample(events, mapping, 3, 7),
        )

    def test_wilson_known_bounds(self):
        low, high = wilson_interval(5, 10)
        self.assertAlmostEqual(low, 0.2366, places=3)
        self.assertAlmostEqual(high, 0.7634, places=3)

    def test_annotation_output_has_minimal_schema(self):
        rows = [
            message(0, "2025-01-01 10:00:00", "x", "考试压力很大"),
            message(1, "2025-01-01 10:01:00", "y", "能说说吗"),
        ]
        mapping = pseudonym_map(rows, 7)
        events, _ = extract_events(rows)
        from privacy_research.run_pipeline import SampledEvent

        sampled = [SampledEvent("E001", events[0], mapping["x"])]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sheet.csv"
            write_annotation_sheet(path, sampled, rows)
            with path.open(encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                self.assertEqual(tuple(reader.fieldnames), ANNOTATION_FIELDS)
                output = next(reader)
            self.assertNotIn("content", output)
            self.assertNotIn("timestamp", output)
            self.assertNotIn("sender", output)
            self.assertEqual(output["coding_provenance"], CODING_PROVENANCE)

    def test_excluded_event_does_not_retain_automatic_response(self):
        rows = [
            message(0, "2025-01-01 10:00:00", "x", "考试压力很大"),
        ]
        mapping = pseudonym_map(
            rows + [message(1, "2025-01-02 10:00:00", "y", "普通消息")],
            7,
        )
        events, _ = extract_events(rows)
        from privacy_research.run_pipeline import SampledEvent

        sampled = [SampledEvent("E001", events[0], mapping["x"])]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sheet.csv"
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=ANNOTATION_FIELDS)
                writer.writeheader()
                writer.writerow(
                    {
                        "event_id": "E001",
                        "focal_speaker_ab": mapping["x"],
                        "date_bucket": "2025-Q1",
                        "trigger_type": "exclude_not_stress",
                        "response_type": "no_timely_response",
                        "outcome_30m": "",
                        "outcome_60m": "",
                        "coding_provenance": CODING_PROVENANCE,
                    }
                )
            write_annotation_sheet(path, sampled, rows)
            with path.open(encoding="utf-8", newline="") as handle:
                output = next(csv.DictReader(handle))
            self.assertEqual(output["trigger_type"], "exclude_not_stress")
            self.assertEqual(output["response_type"], "")

    def test_results_are_withheld_until_annotations_are_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp)
            sheet = output_dir / "annotation.csv"
            with sheet.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=ANNOTATION_FIELDS)
                writer.writeheader()
                writer.writerow(
                    {
                        "event_id": "E001",
                        "focal_speaker_ab": "A",
                        "date_bucket": "2025-Q1",
                        "trigger_type": "academic_pressure",
                        "response_type": "",
                        "outcome_30m": "",
                        "outcome_60m": "",
                        "coding_provenance": CODING_PROVENANCE,
                    }
                )
            status = write_result_tables(output_dir, sheet)
            self.assertEqual(
                status["status"], "pending_ai_assisted_preliminary_coding"
            )
            self.assertEqual(
                len((output_dir / "results_by_30m.csv").read_text().splitlines()), 1
            )

    def test_complete_annotations_generate_wilson_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp)
            sheet = output_dir / "annotation.csv"
            with sheet.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=ANNOTATION_FIELDS)
                writer.writeheader()
                for event_id, outcome in (("E001", "continue_or_repair"), ("E002", "exit")):
                    writer.writerow(
                        {
                            "event_id": event_id,
                            "focal_speaker_ab": "A",
                            "date_bucket": "2025-Q1",
                            "trigger_type": "academic_pressure",
                            "response_type": "validation",
                            "outcome_30m": outcome,
                            "outcome_60m": outcome,
                            "coding_provenance": CODING_PROVENANCE,
                        }
                    )
            status = write_result_tables(output_dir, sheet)
            self.assertEqual(
                status["status"], "complete_ai_assisted_preliminary_coding"
            )
            with (output_dir / "results_by_30m.csv").open(
                encoding="utf-8", newline=""
            ) as handle:
                rows = list(csv.DictReader(handle))
            continuing = next(
                row for row in rows if row["outcome"] == "continue_or_repair"
            )
            self.assertEqual(continuing["count"], "1")
            self.assertEqual(continuing["proportion"], "0.500000")
            self.assertEqual(
                continuing["coding_provenance"], CODING_PROVENANCE
            )


if __name__ == "__main__":
    unittest.main()
