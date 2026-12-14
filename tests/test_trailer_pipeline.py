"""Модульные тесты процедурной реализации модуля автоматизации
производства игровых трейлеров (этап 5 учебной практики).
"""

import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "python"))

from datetime import date

from trailer_pipeline_procedural import (
    analyze_trailer_schedule,
    build_platform_profiles,
    classify_risk,
    prioritize_orders,
    validate_artifact,
)


class TestTrailerPipeline(unittest.TestCase):
    """Набор модульных тестов для алгоритмов 1–3."""

    def setUp(self) -> None:
        self.profiles = build_platform_profiles()
        self.valid_steam = {
            "artifact_id": "ART-001",
            "platform": "Steam",
            "width": 1920,
            "height": 1080,
            "fps": 60,
            "bitrate_kbps": 10000,
            "video_codec": "H.264",
            "audio_codec": "AAC",
            "lufs": -14.5,
            "true_peak_db": -1.2,
            "duration_sec": 90,
        }

    def test_valid_steam_artifact_passes(self) -> None:
        res = validate_artifact(self.valid_steam, self.profiles)
        self.assertTrue(res["passed"])
        self.assertEqual(res["errors"], [])

    def test_unknown_platform_returns_error(self) -> None:
        art = dict(self.valid_steam, platform="Rutube")
        res = validate_artifact(art, self.profiles)
        self.assertFalse(res["passed"])
        self.assertIn("Неизвестный профиль площадки: Rutube", res["errors"])

    def test_low_resolution_and_fps_detected(self) -> None:
        art = dict(self.valid_steam, width=1280, height=720, fps=25)
        res = validate_artifact(art, self.profiles)
        self.assertFalse(res["passed"])
        self.assertEqual(len(res["errors"]), 2)

    def test_low_bitrate_and_wrong_codecs_detected(self) -> None:
        art = dict(
            self.valid_steam,
            bitrate_kbps=3000,
            video_codec="MPEG-2",
            audio_codec="MP3",
        )
        res = validate_artifact(art, self.profiles)
        self.assertFalse(res["passed"])
        self.assertEqual(len(res["errors"]), 3)

    def test_duration_exceeds_social_limit(self) -> None:
        art = dict(
            self.valid_steam,
            platform="Social_9x16",
            width=1080,
            height=1920,
            duration_sec=35,
        )
        res = validate_artifact(art, self.profiles)
        self.assertFalse(res["passed"])
        self.assertTrue(any("Длительность" in e for e in res["errors"]))

    def test_audio_lufs_and_true_peak_boundaries(self) -> None:
        ok_art = dict(self.valid_steam, lufs=-16.0, true_peak_db=-1.0)
        self.assertTrue(validate_artifact(ok_art, self.profiles)["passed"])

        bad_art = dict(self.valid_steam, lufs=-13.9, true_peak_db=-0.9)
        res = validate_artifact(bad_art, self.profiles)
        self.assertFalse(res["passed"])
        self.assertEqual(len(res["errors"]), 2)

    def test_classify_risk_all_levels(self) -> None:
        self.assertEqual(classify_risk(1, 15, 0), "HIGH")
        self.assertEqual(classify_risk(0, 2, 0), "HIGH")
        self.assertEqual(classify_risk(0, 7, 1), "MEDIUM")
        self.assertEqual(classify_risk(0, 20, 4), "MEDIUM")
        self.assertEqual(classify_risk(0, 14, 2), "LOW")

    def test_schedule_analysis_with_overdue_gate(self) -> None:
        order = {
            "trailer_id": "TR-10",
            "title": "Test Game",
            "deadline_date": date(2026, 10, 25),
            "budget_rub": 400000,
        }
        gates = [
            {"planned_date": date(2026, 10, 5), "revision_count": 1, "decision_status": "APPROVED"},
            {"planned_date": date(2026, 10, 12), "revision_count": 2, "decision_status": "IN_PROGRESS"},
        ]
        summary = analyze_trailer_schedule(order, gates, date(2026, 10, 20))
        self.assertEqual(summary["progress_pct"], 50.0)
        self.assertEqual(summary["overdue_gates"], 1)
        self.assertEqual(summary["total_revisions"], 3)
        self.assertEqual(summary["risk"], "HIGH")

    def test_schedule_analysis_empty_gates(self) -> None:
        order = {
            "trailer_id": "TR-EMPTY",
            "title": "New Draft",
            "deadline_date": date(2026, 11, 20),
            "budget_rub": 150000,
        }
        summary = analyze_trailer_schedule(order, [], date(2026, 10, 20))
        self.assertEqual(summary["progress_pct"], 0.0)
        self.assertEqual(summary["overdue_gates"], 0)
        self.assertEqual(summary["risk"], "LOW")

    def test_prioritize_orders_sorting_tiebreakers(self) -> None:
        items = [
            {"trailer_id": "A", "risk": "LOW", "days_left": 10, "budget_rub": 900000},
            {"trailer_id": "B", "risk": "HIGH", "days_left": 5, "budget_rub": 300000},
            {"trailer_id": "C", "risk": "HIGH", "days_left": 5, "budget_rub": 700000},
            {"trailer_id": "D", "risk": "MEDIUM", "days_left": 4, "budget_rub": 500000},
        ]
        ordered = prioritize_orders(items)
        self.assertEqual([x["trailer_id"] for x in ordered], ["C", "B", "D", "A"])

    def test_prioritize_orders_min_risk_filter(self) -> None:
        items = [
            {"trailer_id": "A", "risk": "LOW", "days_left": 10, "budget_rub": 100000},
            {"trailer_id": "B", "risk": "MEDIUM", "days_left": 6, "budget_rub": 200000},
            {"trailer_id": "C", "risk": "HIGH", "days_left": 2, "budget_rub": 300000},
        ]
        filtered = prioritize_orders(items, min_risk="MEDIUM")
        self.assertEqual([x["trailer_id"] for x in filtered], ["C", "B"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
