import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import knowledge

class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=Path(self.tmp.name)/'local.sqlite3'
        knowledge.initialize(self.db)
    def tearDown(self):self.tmp.cleanup()
    def test_seed_counts(self):
        m=knowledge.overview(self.db)
        self.assertEqual(m['cases'],4)
        self.assertEqual(m['active_cases'],4)
        self.assertEqual(m['patches'],['PATCH-DEMO-A','PATCH-DEMO-B'])
    def test_case_keeps_snapshot_identity(self):
        c=knowledge.case_detail('DEMO-101',self.db)
        self.assertEqual(c['runs'][0]['run_key'],'RUN-D101-A')
        self.assertEqual(c['runs'][0]['snapshot_sha'],'sha256:synthetic-101')
    def test_unknown_case_is_absent(self):self.assertIsNone(knowledge.case_detail('NO-SUCH',self.db))
    def test_search_exact_term(self):
        hits=knowledge.search('VARIABLE_NAME',db=self.db)
        self.assertTrue(any(x['issue_key']=='DEMO-101' for x in hits))
    def test_hypothesis_excluded_by_default(self):
        a=knowledge.search('delimiter',db=self.db)
        self.assertFalse(any(x['claim_id']=='C101-3' for x in a))
    def test_hypothesis_opt_in_only(self):
        a=knowledge.search('delimiter',include_leads=True,db=self.db)
        self.assertTrue(any(x['claim_id']=='C101-3' for x in a))
    def test_patch_manifest_separate_from_similarity(self):
        p=knowledge.plan_patch('PATCH-DEMO-A',db=self.db)
        self.assertEqual(set(p['included_cases']),{'DEMO-101','DEMO-102'})
        self.assertNotIn('DEMO-104',p['included_cases'])
        self.assertNotIn('DEMO-103',p['included_cases'])
    def test_unknown_patch_is_empty(self):
        self.assertEqual(knowledge.plan_patch('NO-PATCH',db=self.db)['included_cases'],[])
    def test_unverified_patch_membership_not_included(self):
        p=knowledge.plan_patch('PATCH-DEMO-B',db=self.db)
        self.assertIn('DEMO-101',[x['issue_key'] for x in p['unverified_patch_links']])
        self.assertNotIn('DEMO-101',p['included_cases'])
    def test_generated_spec_is_never_executed(self):
        p=knowledge.plan_jira('DEMO-102',db=self.db)
        self.assertTrue(p['generated_tests'])
        self.assertTrue(all(x['status']=='PROPOSED_NOT_EXECUTED' for x in p['generated_tests']))
        self.assertEqual(p['execution_status'],'NOT_RUN')
    def test_test_trace_includes_evidence(self):
        p=knowledge.plan_jira('DEMO-102',db=self.db)
        self.assertTrue(all(t['trace'][0]['evidence_id'] for t in p['generated_tests']))
    def test_reported_pv_not_direct_verified(self):
        c=knowledge.case_detail('DEMO-101',self.db)
        self.assertEqual(c['executions'][0]['provenance'],'jira_reported')
        self.assertEqual(c['executions'][0]['direct_log_verified'],0)
    def test_verified_urt_keeps_build_attempts_separate(self):
        runs=knowledge.case_detail('DEMO-102',self.db)['executions']
        self.assertEqual(len(runs),2)
        self.assertEqual({x['outcome'] for x in runs},{'PASS','FAIL'})
    def test_revision_gate_on_review_event(self):
        knowledge.review_decision('C101-1','needs_evidence','Check source against revised report',db=self.db)
        self.assertFalse(knowledge.case_detail('DEMO-101',self.db)['active'])
        self.assertFalse(any(x['issue_key']=='DEMO-101' for x in knowledge.search('waiver',db=self.db)))
        self.assertIsNone(knowledge.evidence_detail('E101-1',self.db))
    def test_review_is_append_only(self):
        knowledge.review_decision('C101-1','approve','Approved for synthetic demo only',db=self.db)
        knowledge.review_decision('C101-1','correct','Need original WDF','Revised statement',db=self.db)
        self.assertEqual(len(knowledge.review_history('DEMO-101',self.db)),2)
    def test_correction_requires_text(self):
        with self.assertRaises(ValueError):knowledge.review_decision('C101-1','correct','note','',self.db)
    def test_reject_without_note_fails(self):
        with self.assertRaises(ValueError):knowledge.review_decision('C101-1','reject','',db=self.db)
    def test_reset_restores_synthetic_baseline(self):
        knowledge.review_decision('C101-1','reject','needs review',db=self.db)
        knowledge.initialize(self.db,reset=True)
        self.assertTrue(knowledge.case_detail('DEMO-101',self.db)['active'])
    def test_foreign_keys(self):
        with knowledge.connect(self.db) as conn:
            self.assertEqual(conn.execute('PRAGMA foreign_keys').fetchone()[0],1)
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO cards VALUES ('bad','missing','topic','body','C101-1')")

if __name__=='__main__':unittest.main()
