#!/usr/bin/env python3
"""Tests for the demonstration vault: that seed.py produces a vault the core
validator passes and the core evaluator reads into an honest board, that it does
so deterministically, and that the name-leak guard actually catches a leak.

Standard library only (unittest). Run from the repo root:

    python3 -m unittest discover -s demo/tests -p "test_*.py" -v
"""

import json
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "demo"))
sys.path.insert(0, str(REPO_ROOT / "core"))

import seed  # noqa: E402
import check_name_leak  # noqa: E402
import validate as core_validate  # noqa: E402
import evaluate as core_evaluate  # noqa: E402
from check_examples import validate as schema_validate  # noqa: E402


def _generate(tmp, asof=seed.ASOF):
    """Generate the vault into `tmp` as of `asof`. Tests never write demo/generated/."""
    return seed.generate(asof=asof, out_dir=Path(tmp) / "generated")


def _at_noon(day):
    return datetime(day.year, day.month, day.day, 12, tzinfo=timezone.utc)


class SeedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.vault, cls.rows = _generate(cls._tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_core_validator_passes(self):
        cfg = core_validate.load_config(self.vault)
        problems, ran, _skipped = core_validate.validate_vault(self.vault, cfg)
        self.assertEqual(problems, [], "generated vault must pass core/validate.py")
        # The checks that keep a public vault honest must actually be running.
        for name in ("schema", "approved_source", "visibility", "privacy"):
            self.assertIn(name, ran)

    def test_board_has_a_red_and_an_amber(self):
        states = {row["state"] for row in self.rows}
        self.assertIn("red", states, "the board must show at least one red")
        self.assertIn("amber", states, "the board must show at least one amber")
        # And never fake green: a satisfied row carries the record and a time.
        for row in self.rows:
            if row["state"] == "green":
                self.assertIsNotNone(row["satisfied_by"])
                self.assertIsNotNone(row["published_at"])

    def test_standing_matches_the_schema(self):
        schema = json.loads(
            (REPO_ROOT / "core" / "schema" / "standing.schema.json").read_text())
        self.assertEqual(schema_validate(schema, self.rows, schema), [])

    def test_committed_tree_is_reproduced(self):
        # `python3 demo/seed.py` with no arguments must reproduce the committed
        # tree from the committed as-of, whatever day the test runs.
        self.assertEqual(_tree_digest(seed.vault_path()), _tree_digest(self.vault),
                         "demo/generated/ is stale; run python3 demo/seed.py")

    def test_committed_standing_is_reproduced(self):
        committed = json.loads((seed.vault_path() / "standing.json").read_text())
        fresh = core_evaluate.evaluate(seed.vault_path(), now=seed.ASOF,
                                       warn_days=seed.WARN_DAYS)
        self.assertEqual(committed, fresh)

    def test_generation_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            again, _rows = _generate(tmp)
            self.assertEqual(_tree_digest(self.vault), _tree_digest(again),
                             "regenerating with the same seed must be byte-identical")

    def test_nothing_is_published_after_the_asof(self):
        # The seed and the evaluation share one instant, so no receipt may be
        # stamped after the instant the board is evaluated at.
        for path in (self.vault / "receipts").glob("*.json"):
            published = core_evaluate.parse_datetime(json.loads(path.read_text())["published_at"])
            self.assertLessEqual(published, seed.ASOF, path.name)


class _Recorder:
    """Stands in for the seed's Vault: keeps what the seed adds, writes nothing."""

    def __init__(self):
        self.added = []
        self.extras = {}

    def add(self, kind, fm, published_at, **kwargs):
        self.added.append((kind, fm, published_at))
        self.extras[fm["id"]] = kwargs.get("extra")


def _report_ids(asof):
    vault = _Recorder()
    seed.build_filings_and_reports(vault, asof)
    return sorted(fm["id"] for kind, fm, _ in vault.added if kind == "report")


class AnnualReportYearsTest(unittest.TestCase):
    def test_newest_report_is_current_at_the_committed_asof(self):
        # The committed as-of, not the wall clock: this is the board the
        # committed standing.json shows.
        with tempfile.TemporaryDirectory() as tmp:
            _vault, rows = _generate(tmp)
        row = next(r for r in rows if r["id"] == "ma-corp-annual-report")
        self.assertEqual(row["state"], "green", row)
        _first, *_rest, newest = seed.annual_report_years(seed.ASOF.date())
        self.assertEqual(row["satisfied_by"], f"{newest}-11-01-annual-report")

    def test_boundary_at_1_november(self):
        older = ["2024-11-01-annual-report", "2025-11-01-annual-report"]
        cases = {
            date(2026, 10, 31): older,
            date(2026, 11, 1): older + ["2026-11-01-annual-report"],
            date(2026, 11, 29): older + ["2026-11-01-annual-report"],
            date(2027, 10, 31): older + ["2026-11-01-annual-report"],
            date(2027, 11, 1): older + ["2026-11-01-annual-report",
                                        "2027-11-01-annual-report"],
        }
        for asof, expected in cases.items():
            with self.subTest(asof=asof.isoformat()):
                self.assertEqual(_report_ids(asof), expected)

    def test_board_either_side_of_1_november(self):
        # Pinned dates: the day before, last year's report is the newest and its
        # successor falls due inside the warning window (amber, not red); on the
        # day, this year's report is there and the row is green.
        for asof, expected in ((date(2026, 10, 31), ("amber", "2025-11-01-annual-report")),
                               (date(2026, 11, 1), ("green", "2026-11-01-annual-report"))):
            with self.subTest(asof=asof.isoformat()), tempfile.TemporaryDirectory() as tmp:
                _vault, rows = _generate(tmp, _at_noon(asof))
                row = next(r for r in rows if r["id"] == "ma-corp-annual-report")
                self.assertEqual((row["state"], row["satisfied_by"]), expected)

    def test_history_only_grows(self):
        # Invariant 3: moving the as-of forward never drops a report.
        previous = set()
        for asof in (date(2025, 11, 1), date(2026, 10, 31), date(2026, 11, 29),
                     date(2027, 11, 1), date(2030, 1, 1)):
            with self.subTest(asof=asof.isoformat()):
                ids = set(_report_ids(asof))
                self.assertLessEqual(previous, ids)
                self.assertIn("2024-11-01-annual-report", ids)
                previous = ids

    def test_newest_report_is_never_future_dated_or_a_year_stale(self):
        for asof in (date(2026, 1, 1), date(2026, 10, 31), date(2026, 11, 1),
                     date(2026, 12, 31), date(2028, 2, 29)):
            with self.subTest(asof=asof.isoformat()):
                newest = seed.annual_report_years(asof)[-1]
                self.assertLessEqual(date(newest, 11, 1), asof)
                self.assertGreater(date(newest + 1, 11, 1), asof)

    def test_fiscal_year_end_follows_the_report_year(self):
        vault = _Recorder()
        seed.build_filings_and_reports(vault, date(2026, 11, 29))
        self.assertEqual(
            {k: v["fy_end"] for k, v in vault.extras.items() if k.endswith("annual-report")},
            {"2024-11-01-annual-report": "June 30, 2024",
             "2025-11-01-annual-report": "June 30, 2025",
             "2026-11-01-annual-report": "June 30, 2026"})


class ReceiptStabilityTest(unittest.TestCase):
    def test_a_later_asof_only_adds_receipts(self):
        # Existing receipts are never rewritten (invariant 3): every receipt at
        # the committed as-of is byte-identical a year later, beside new ones.
        later = _at_noon(seed.ASOF.date().replace(year=seed.ASOF.year + 1))
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            now_vault, _ = _generate(a)
            later_vault, _ = _generate(b, later)
            now = {p.name: p.read_bytes() for p in (now_vault / "receipts").iterdir()}
            then = {p.name: p.read_bytes() for p in (later_vault / "receipts").iterdir()}
        self.assertLessEqual(set(now), set(then))
        for name, data in now.items():
            self.assertEqual(data, then[name], name)
        self.assertGreater(len(then), len(now))


class NameLeakTest(unittest.TestCase):
    def test_catches_a_planted_leak(self):
        needles = check_name_leak.read_identity()
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "minutes.md").write_text(
                "The board met; see " + ", ".join(v for _, v in needles) + ".\n")
            hits = check_name_leak.scan(tmp, needles)
        fields = {field for _, _, field, _ in hits}
        for field, _ in needles:
            self.assertIn(field, fields)
        self.assertIn("short_name_slug", fields)

    def test_selftest_exits_zero(self):
        self.assertEqual(check_name_leak.selftest(), 0)

    def test_repository_has_no_live_leak(self):
        needles = check_name_leak.read_identity()
        hits = check_name_leak.scan(
            REPO_ROOT, needles,
            excluded_dirs=[check_name_leak.GENERATED, *check_name_leak.DOC_DIRS],
            excluded_files=[check_name_leak.ORG_YAML, *check_name_leak.DOC_FILES])
        self.assertEqual(hits, [], f"identity leaked outside its home: {hits}")


def _tree_digest(root):
    import hashlib
    h = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        h.update(path.relative_to(root).as_posix().encode())
        h.update(b"\0")
        h.update(path.read_bytes())
    return h.hexdigest()


if __name__ == "__main__":
    unittest.main()
