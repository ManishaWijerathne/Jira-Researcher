"""Contract tests use fabricated fixtures only. No network or external service."""
import copy
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import knowledge  # noqa: E402
import evaluation  # noqa: E402
from pack_import import PackValidationError, import_pack, load_pack, validate_pack  # noqa: E402


class PortablePackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "custom.sqlite3"
        self.pack = json.loads(knowledge.DATA.read_text(encoding="utf-8"))

    def test_original_fixture_validates(self):
        totals = validate_pack(self.pack)
        self.assertEqual(totals, {"cases": 4, "evidence": 11, "claims": 11, "scenarios": 6, "executions": 3})

    def test_import_populates_empty_not_default_demo_database(self):
        knowledge.initialize(self.db, seed_demo=False)
        self.assertEqual(knowledge.overview(self.db)["cases"], 0)
        imported = import_pack(self.pack, self.db)
        self.assertEqual(imported["cases"], 4)
        self.assertEqual(knowledge.case_detail("DEMO-101", self.db)["runs"][0]["run_key"], "RUN-D101-A")

    def test_import_preserves_provenance_and_executions(self):
        import_pack(self.pack, self.db)
        detail = knowledge.case_detail("DEMO-101", self.db)
        self.assertEqual(detail["executions"][0]["direct_log_verified"], 0)
        self.assertEqual(detail["claims"][0]["origin"], "jira_reported")

    def test_import_rejects_replacing_existing_issues(self):
        import_pack(self.pack, self.db)
        with self.assertRaisesRegex(PackValidationError, "refusing replacement"):
            import_pack(self.pack, self.db)
        self.assertEqual(knowledge.overview(self.db)["cases"], 4)

    def test_duplicate_global_claim_id_rejected_before_write(self):
        p = copy.deepcopy(self.pack)
        p["cases"][1]["claims"][0]["id"] = p["cases"][0]["claims"][0]["id"]
        with self.assertRaisesRegex(PackValidationError, "duplicate identifier"):
            import_pack(p, self.db)
        self.assertFalse(self.db.exists())

    def test_missing_claim_evidence_rejected(self):
        p = copy.deepcopy(self.pack)
        p["cases"][0]["claims"][0]["evidence_id"] = "E-UNKNOWN"
        with self.assertRaisesRegex(PackValidationError, "missing evidence"):
            validate_pack(p)

    def test_wrong_case_cross_reference_is_rejected(self):
        p = copy.deepcopy(self.pack)
        p["cases"][0]["scenarios"][0]["claim_id"] = "C102-1"
        with self.assertRaisesRegex(PackValidationError, "missing claim in this case"):
            validate_pack(p)

    def test_boolean_flags_must_be_real_booleans(self):
        p = copy.deepcopy(self.pack)
        p["cases"][0]["patch_memberships"][0]["verified"] = "true"
        with self.assertRaisesRegex(PackValidationError, "expected boolean"):
            validate_pack(p)

    def test_unrecognized_knowledge_class_is_rejected(self):
        p = copy.deepcopy(self.pack)
        p["cases"][0]["claims"][0]["class"] = "confirmed_by_llm"
        with self.assertRaisesRegex(PackValidationError, "unknown knowledge class"):
            validate_pack(p)

    def test_strict_json_rejects_truncated_input(self):
        p = Path(self.temp.name) / "broken.json"
        p.write_text('{"cases":', encoding="utf-8")
        with self.assertRaisesRegex(PackValidationError, "strict JSON"):
            load_pack(p)

    def test_import_is_atomic_on_existing_id_collision(self):
        import_pack(self.pack, self.db)
        new = copy.deepcopy(self.pack)
        entry = new["cases"][0]
        entry["issue_key"] = "DEMO-NEW"
        entry["run_key"] = "RUN-DNEW"
        # Unique issue and run but conflict in a source evidence id.
        with self.assertRaisesRegex(PackValidationError, "identifier already exists"):
            import_pack({"cases": [entry]}, self.db)
        self.assertIsNone(knowledge.case_detail("DEMO-NEW", self.db))

    def test_import_from_cli(self):
        cmd = [sys.executable, str(ROOT / "oss_cli.py"), "--db", str(self.db), "import-pack", str(knowledge.DATA)]
        run = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, timeout=15)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["imported"]["cases"], 4)

    def test_cli_can_plan_for_imported_pack(self):
        import_pack(self.pack, self.db)
        cmd = [sys.executable, str(ROOT / "oss_cli.py"), "--db", str(self.db), "plan-patch", "PATCH-DEMO-A", "--topic", "waiver"]
        run = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, timeout=15)
        self.assertEqual(run.returncode, 0, run.stderr)
        output = json.loads(run.stdout)
        self.assertEqual(set(output["included_cases"]), {"DEMO-101", "DEMO-102"})
        self.assertTrue(output["observed_test_executions"])
        self.assertTrue(all(t["status"] == "PROPOSED_NOT_EXECUTED" for t in output["generated_tests"]))

    def test_false_pv_pass_is_not_promoted_to_verified_urt(self):
        import_pack(self.pack, self.db)
        plan = knowledge.plan_jira("DEMO-101", db=self.db)
        self.assertEqual(plan["observed_test_executions"][0]["verification_status"], "REPORTED_ONLY")
        self.assertEqual(plan["execution_status"], "NOT_RUN")

    def test_retrieval_regression_suite(self):
        import_pack(self.pack, self.db)
        score = evaluation.evaluate_file(db=self.db, k=5)
        self.assertEqual(score["query_count"], 9)
        self.assertEqual(score["hit_rate_at_k"], 1.0)
        self.assertTrue(all(row["hit_at_k"] for row in score["results"]))

    def test_revocation_removes_approved_case_from_retrieval(self):
        import_pack(self.pack, self.db)
        knowledge.review_decision("C101-1", "needs_evidence", "Synthetic case review pending", db=self.db)
        self.assertFalse(any(x["issue_key"] == "DEMO-101" for x in knowledge.search("VARIABLE_NAME",db=self.db)))
        self.assertIsNone(knowledge.evidence_detail("E101-3", self.db))


if __name__ == "__main__":
    unittest.main()
