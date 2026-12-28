"""Regression checks for the historical audit using temporary fixtures."""
import json
import tempfile
import unittest
from pathlib import Path

from audit import check_summary, compare_csv, digest, write_csv
from compare_runs import PILOT_RUNS, pilot_summary, records


class ArchiveValidation(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_csv_schema_and_keys(self):
        path = self.root / "images.csv"
        rows = [{"id": "a", "value": 3}]
        for payload in ("id\na\n", "id,value,value\na,3,3\n", "id,value\na,3\na,3\n",
                        "id,value\na\n", "id,value\na,3,4\n"):
            with self.subTest(payload=payload):
                path.write_text(payload)
                with self.assertRaises(ValueError):
                    compare_csv(path, rows, ["id"])
        path.write_text("id,value\na,3\n")
        compare_csv(path, rows, ["id"])
        with self.assertRaisesRegex(ValueError, "duplicate source"):
            compare_csv(path, rows * 2, ["id"])
        path.write_text("id\n")
        with self.assertRaisesRegex(ValueError, "columns"):
            compare_csv(path, [], ["id"], fields=rows[0].keys())

    def test_dataset_roster(self):
        path = self.root / "summary.csv"
        for names in (["A"], ["A", "A", "B"], ["A", "C"]):
            write_csv(path, [{"dataset": name} for name in names])
            with self.assertRaisesRegex(ValueError, "dataset"):
                check_summary(path, {"A": 1, "B": 1}, {})

    def test_pending_wal(self):
        path = self.root / "reference.db"
        path.touch()
        (self.root / "reference.db-wal").write_bytes(b"pending")
        with self.assertRaisesRegex(ValueError, "pending WAL"):
            records(path)

    def test_resumed_pilot_and_incomplete_history(self):
        manifest = self.root / "manifests/pilot.jsonl"
        manifest.parent.mkdir()
        jobs = [{"member": str(i), "digest": str(i)} for i in range(22)]
        manifest.write_text("".join(json.dumps(job) + "\n" for job in jobs))
        config = {"hashes": {"manifests/pilot.jsonl": digest(manifest)}}
        rows = [dict(job, rep=0, status="ok") for job in jobs]
        sessions = [dict(new=n, completed=total, failures=0, elapsed_s=seconds)
                    for n, total, seconds in [(10, 10, 1), (12, 22, 2), (0, 22, 9)]]
        results = self.root / "results"
        for name in PILOT_RUNS:
            path = results / name
            path.mkdir(parents=True)
            (path / "config.json").write_text(json.dumps(config))
            write_csv(path / "results.csv", rows)
            (path / "sessions.jsonl").write_text("".join(json.dumps(s) + "\n" for s in sessions))
        pilots = pilot_summary(results)
        self.assertEqual(len(pilots), 5)
        self.assertTrue(all(p["elapsed_s"] == 3 and p["new_images"] == 22 for p in pilots))
        (path / "sessions.jsonl").write_text(json.dumps(sessions[0]))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            pilot_summary(results)
        write_csv(path / "results.csv", rows[:-1])
        with self.assertRaisesRegex(ValueError, "unmatched"):
            pilot_summary(results)


if __name__ == "__main__":
    unittest.main()
