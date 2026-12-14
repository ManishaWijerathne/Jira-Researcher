"""Synthetic Jira engineering knowledge demo: local-only SQLite, zero external deps.

This module never contacts Jira, Perforce, Synopsys, a model, or any network service.
All evidence and patch manifests in the fixture are fictional.
"""
from __future__ import annotations

import json
import re
import sqlite3
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
DEFAULT_DB = BASE / '.local' / 'demo.sqlite3'
DATA = BASE / 'demo_data' / 'synthetic_cases.json'
SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (issue_key TEXT PRIMARY KEY, title TEXT NOT NULL, overview TEXT NOT NULL, article TEXT NOT NULL, edition INTEGER NOT NULL DEFAULT 1, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS runs (run_key TEXT PRIMARY KEY, issue_key TEXT NOT NULL, snapshot_sha TEXT NOT NULL, raw_json TEXT NOT NULL, FOREIGN KEY(issue_key) REFERENCES cases(issue_key));
CREATE TABLE IF NOT EXISTS evidence (evidence_id TEXT PRIMARY KEY, issue_key TEXT NOT NULL, source_type TEXT NOT NULL, origin TEXT NOT NULL, source_label TEXT NOT NULL, quote TEXT NOT NULL, evidence_level TEXT NOT NULL, FOREIGN KEY(issue_key) REFERENCES cases(issue_key));
CREATE TABLE IF NOT EXISTS claims (claim_id TEXT PRIMARY KEY, issue_key TEXT NOT NULL, topic TEXT NOT NULL, statement TEXT NOT NULL, knowledge_class TEXT NOT NULL, caveat TEXT NOT NULL, evidence_id TEXT NOT NULL, edition INTEGER NOT NULL DEFAULT 1, FOREIGN KEY(issue_key) REFERENCES cases(issue_key), FOREIGN KEY(evidence_id) REFERENCES evidence(evidence_id));
CREATE TABLE IF NOT EXISTS cards (card_id TEXT PRIMARY KEY, issue_key TEXT NOT NULL, topic TEXT NOT NULL, body TEXT NOT NULL, claim_id TEXT NOT NULL, FOREIGN KEY(issue_key) REFERENCES cases(issue_key), FOREIGN KEY(claim_id) REFERENCES claims(claim_id));
CREATE TABLE IF NOT EXISTS memberships (patch TEXT NOT NULL, issue_key TEXT NOT NULL, change_id TEXT NOT NULL, provenance TEXT NOT NULL, verified INTEGER NOT NULL, PRIMARY KEY (patch,issue_key,change_id));
CREATE TABLE IF NOT EXISTS test_executions (execution_id TEXT PRIMARY KEY, issue_key TEXT NOT NULL, test_id TEXT NOT NULL, build TEXT NOT NULL, outcome TEXT NOT NULL, provenance TEXT NOT NULL, direct_log_verified INTEGER NOT NULL, evidence_id TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS scenarios (scenario_id TEXT PRIMARY KEY, issue_key TEXT NOT NULL, title TEXT NOT NULL, condition TEXT NOT NULL, oracle TEXT NOT NULL, rationale TEXT NOT NULL, claim_id TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'proposal');
CREATE TABLE IF NOT EXISTS review_events (event_id INTEGER PRIMARY KEY AUTOINCREMENT, claim_id TEXT NOT NULL, verdict TEXT NOT NULL, note TEXT NOT NULL, proposed_statement TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_claims_issue ON claims(issue_key);
CREATE INDEX IF NOT EXISTS idx_cards_issue ON cards(issue_key);
CREATE INDEX IF NOT EXISTS idx_memberships_patch ON memberships(patch,verified);
"""

@contextmanager
def connect(db: str | Path = DEFAULT_DB):
    path = Path(db)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize(db: str | Path = DEFAULT_DB, *, reset: bool = False, seed_demo: bool = True) -> None:
    if reset and Path(db).exists():
        Path(db).unlink()
    with connect(db) as cx:
        cx.executescript(SCHEMA)
        if cx.execute('SELECT count(*) FROM cases').fetchone()[0] or not seed_demo:
            return
        sample = json.loads(DATA.read_text(encoding='utf-8'))
        for case in sample['cases']:
            cx.execute('INSERT INTO cases(issue_key,title,overview,article) VALUES (?,?,?,?)', (case['issue_key'],case['title'],case['overview'],case['article']))
            cx.execute('INSERT INTO runs VALUES (?,?,?,?)', (case['run_key'],case['issue_key'],case['snapshot_sha'],json.dumps(case['raw_report'],sort_keys=True)))
            for e in case['evidence']:
                cx.execute('INSERT INTO evidence VALUES (?,?,?,?,?,?,?)', (e['id'],case['issue_key'],e['type'],e['origin'],e['label'],e['quote'],e['evidence_level']))
            for c in case['claims']:
                cx.execute('INSERT INTO claims(claim_id,issue_key,topic,statement,knowledge_class,caveat,evidence_id) VALUES (?,?,?,?,?,?,?)', (c['id'],case['issue_key'],c['topic'],c['statement'],c['class'],c['caveat'],c['evidence_id']))
                cx.execute('INSERT INTO cards VALUES (?,?,?,?,?)', ('CARD-'+c['id'],case['issue_key'],c['topic'],c['statement'],c['id']))
            for item in case['patch_memberships']:
                cx.execute('INSERT INTO memberships VALUES (?,?,?,?,?)', (item['patch'],case['issue_key'],item['change'],item['source'],int(item['verified'])))
            for item in case['test_executions']:
                cx.execute('INSERT INTO test_executions VALUES (?,?,?,?,?,?,?,?)', (item['id'],case['issue_key'],item['test_id'],item['build'],item['outcome'],item['provenance'],int(item['direct_log_verified']),item['evidence_id']))
            for item in case['scenarios']:
                cx.execute('INSERT INTO scenarios(scenario_id,issue_key,title,condition,oracle,rationale,claim_id) VALUES (?,?,?,?,?,?,?)', (item['id'],case['issue_key'],item['title'],item['condition'],item['oracle'],item['rationale'],item['claim_id']))


def rows(cx: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    return [dict(r) for r in cx.execute(sql,params).fetchall()]


def overview(db: str | Path = DEFAULT_DB) -> dict[str,Any]:
    with connect(db) as cx:
        return {'cases': cx.execute('SELECT count(*) FROM cases').fetchone()[0], 'active_cases': cx.execute('SELECT count(*) FROM cases WHERE active=1').fetchone()[0], 'claims':cx.execute('SELECT count(*) FROM claims').fetchone()[0], 'evidence':cx.execute('SELECT count(*) FROM evidence').fetchone()[0], 'test_executions':cx.execute('SELECT count(*) FROM test_executions').fetchone()[0], 'patches':[x['patch'] for x in rows(cx,'SELECT DISTINCT patch FROM memberships ORDER BY patch')], 'label':'SYNTHETIC DEMO — no company data'}


def search(query: str = '', *, include_leads: bool = False, db: str | Path = DEFAULT_DB) -> list[dict[str, Any]]:
    """Small deterministic lexical/exact search; not vector RAG and not enterprise ACL."""
    tokens = re.findall(r'[\w.-]+',query.lower())[:12]
    with connect(db) as cx:
        allowed = ('verified_fact','confirmed_conclusion','test_suggestion','reviewed_hypothesis') if include_leads else ('verified_fact','confirmed_conclusion')
        data = rows(cx, """SELECT c.issue_key,c.title,c.overview,c.edition,k.card_id,k.topic,k.body,k.claim_id,f.knowledge_class,f.caveat,e.origin,e.source_label
              FROM cards k JOIN cases c ON c.issue_key=k.issue_key JOIN claims f ON k.claim_id=f.claim_id JOIN evidence e ON f.evidence_id=e.evidence_id
              WHERE c.active=1 AND f.edition=c.edition ORDER BY c.issue_key,k.card_id""")
    result = []
    for d in data:
        if d['knowledge_class'] not in allowed:
            continue
        haystack = ' '.join(str(d[k]) for k in ('issue_key','title','overview','topic','body','source_label')).lower()
        score = sum(3 if token in d['body'].lower() else 2 if token in d['topic'].lower() else 1 for token in tokens if token in haystack)
        if not tokens or score:
            d['score']=score
            result.append(d)
    return sorted(result,key=lambda x:(-x['score'],x['issue_key'],x['card_id']))[:40]


def cases(db: str | Path = DEFAULT_DB) -> list[dict[str, Any]]:
    with connect(db) as cx:
        return rows(cx,'SELECT issue_key,title,overview,edition,active FROM cases ORDER BY issue_key')


def case_detail(issue_key: str, db: str | Path = DEFAULT_DB) -> dict[str,Any] | None:
    with connect(db) as cx:
        item = cx.execute('SELECT * FROM cases WHERE issue_key=?',(issue_key,)).fetchone()
        if not item: return None
        result = dict(item)
        result['claims']=rows(cx,'''SELECT f.*,e.source_type,e.origin,e.source_label,e.quote,e.evidence_level FROM claims f JOIN evidence e ON f.evidence_id=e.evidence_id WHERE f.issue_key=? ORDER BY f.claim_id''',(issue_key,))
        result['executions']=rows(cx,'SELECT * FROM test_executions WHERE issue_key=? ORDER BY execution_id',(issue_key,))
        result['memberships']=rows(cx,'SELECT * FROM memberships WHERE issue_key=? ORDER BY patch',(issue_key,))
        result['scenarios']=rows(cx,'SELECT * FROM scenarios WHERE issue_key=? ORDER BY scenario_id',(issue_key,))
        result['runs']=rows(cx,'SELECT run_key,snapshot_sha FROM runs WHERE issue_key=?',(issue_key,))
        return result


def evidence_detail(evidence_id: str, db: str | Path = DEFAULT_DB) -> dict[str,Any] | None:
    with connect(db) as cx:
        item = cx.execute('''SELECT e.*,c.active FROM evidence e JOIN cases c USING(issue_key) WHERE evidence_id=?''',(evidence_id,)).fetchone()
        return dict(item) if item and item['active'] else None


def plan_patch(patch: str, topic: str = 'waiver', *, include_leads: bool = False, db: str | Path = DEFAULT_DB) -> dict[str, Any]:
    """Patch membership is an exact relation; similarity is only a subsequent filter."""
    with connect(db) as cx:
        members=rows(cx,'''SELECT m.*,c.title,c.overview,c.active FROM memberships m JOIN cases c USING(issue_key) WHERE patch=? ORDER BY m.issue_key''',(patch,))
    verified = [m for m in members if m['verified'] and m['active']]
    unverified = [m for m in members if not m['verified']]
    applicable = [m for m in verified if _topic_matches(m['issue_key'], topic, db)]
    return _compose_plan('patch',patch,applicable,unverified,include_leads,db,topic=topic)


def _topic_matches(issue_key: str, topic: str, db: str | Path) -> bool:
    if not topic.strip(): return True
    with connect(db) as cx:
        values=cx.execute('SELECT title,overview FROM cases WHERE issue_key=?',(issue_key,)).fetchone()
        card_text=' '.join(x['body'] for x in rows(cx,'SELECT body FROM cards WHERE issue_key=?',(issue_key,)))
    return all(word in (' '.join(values)+' '+card_text).lower() for word in re.findall(r'[\w.-]+',topic.lower()))


def plan_jira(issue_key: str, *, include_leads: bool = False, db: str | Path = DEFAULT_DB) -> dict[str, Any]:
    detail=case_detail(issue_key,db)
    if detail is None: raise ValueError('Unknown demo Jira. Only synthetic cases are supported.')
    if not detail['active']: raise ValueError('Case edition inactive; no knowledge-backed plan can be generated.')
    with connect(db) as cx:
        memberships=rows(cx,'SELECT patch,change_id,provenance,verified FROM memberships WHERE issue_key=?',(issue_key,))
    return _compose_plan('jira',issue_key,[{'issue_key':issue_key,'title':detail['title'],'provenance':'requested synthetic Jira','change_id':None}],memberships and [m for m in memberships if not m['verified']] or [],include_leads,db,topic='issue-scoped')


def _compose_plan(mode: str, target: str, items: list[dict], unverified: list[dict], include_leads: bool, db: str | Path, *, topic: str) -> dict[str,Any]:
    case_ids=[i['issue_key'] for i in items]
    scenarios=[]
    observed_executions=[]
    with connect(db) as cx:
        for key in case_ids:
            for run in rows(cx, '''SELECT x.execution_id,x.issue_key,x.test_id,x.build,x.outcome,x.provenance,x.direct_log_verified,x.evidence_id,e.origin AS source_origin
                FROM test_executions x JOIN evidence e ON e.evidence_id=x.evidence_id
                WHERE x.issue_key=? ORDER BY x.execution_id''',(key,)):
                run['verification_status']='DIRECT_LOG_CHECKED' if run['direct_log_verified'] else 'REPORTED_ONLY'
                observed_executions.append(run)
            for record in rows(cx,'''SELECT s.*, f.knowledge_class,f.statement,f.caveat,f.evidence_id,e.origin FROM scenarios s JOIN claims f USING(claim_id) JOIN evidence e ON e.evidence_id=f.evidence_id JOIN cases c ON c.issue_key=s.issue_key WHERE s.issue_key=? AND c.active=1 AND f.edition=c.edition ORDER BY s.scenario_id''',(key,)):
                if record['knowledge_class'] in ('reviewed_hypothesis','test_suggestion') and not include_leads:
                    continue
                scenarios.append(record)
    # Preserve case-specific trace links while deduplicating equivalent test objectives.
    grouped={}
    for s in scenarios:
        identity=(s['title'].lower().strip(),s['condition'].lower().strip())
        if identity not in grouped:
            grouped[identity]={'test_id':s['scenario_id'],'title':s['title'],'condition':s['condition'],'expected_oracle':s['oracle'],'status':'PROPOSED_NOT_EXECUTED','risk':s['rationale'],'trace':[]}
        grouped[identity]['trace'].append({'issue_key':s['issue_key'],'claim_id':s['claim_id'],'evidence_id':s['evidence_id'],'source_origin':s['origin'],'knowledge_class':s['knowledge_class'],'caveat':s['caveat']})
    return {'mode':mode,'target':target,'topic':topic,'included_cases':case_ids,'membership_evidence':[{'issue_key':i['issue_key'],'change_id':i.get('change_id'),'provenance':i.get('provenance')} for i in items], 'unverified_patch_links':unverified,'observed_test_executions':observed_executions,'generated_tests':list(grouped.values()),'coverage_note':'Scenario suggestions are not proof of historical coverage. PV/URT results must be checked separately.','execution_status':'NOT_RUN','generation_type':'deterministic planning-spec demo, no RTL/Tcl execution'}


def review_decision(claim_id: str, verdict: str, note: str, proposed_statement: str = '', db: str | Path = DEFAULT_DB) -> dict[str,Any]:
    """Append-only demo review event. Any review change revokes discoverability until re-activation."""
    if verdict not in ('approve','correct','reject','needs_evidence'): raise ValueError('Invalid review verdict')
    if verdict == 'correct' and not proposed_statement.strip(): raise ValueError('Correction statement required')
    if not note.strip(): raise ValueError('A reviewer note is required')
    with connect(db) as cx:
        claim=cx.execute('SELECT * FROM claims WHERE claim_id=?',(claim_id,)).fetchone()
        if claim is None: raise ValueError('Unknown claim')
        cx.execute('INSERT INTO review_events (claim_id,verdict,note,proposed_statement) VALUES(?,?,?,?)',(claim_id,verdict,note,proposed_statement or None))
        cx.execute('UPDATE cases SET active=0 WHERE issue_key=?',(claim['issue_key'],))
    return {'claim_id':claim_id,'verdict':verdict,'case':claim['issue_key'],'active':False,'message':'Saved append-only review draft. Edition deactivated. This demo does not auto-publish corrections.'}


def review_history(issue_key: str,db: str | Path = DEFAULT_DB)->list[dict[str,Any]]:
    with connect(db) as cx:
        return rows(cx,'''SELECT r.* FROM review_events r JOIN claims c USING(claim_id) WHERE c.issue_key=? ORDER BY r.event_id''',(issue_key,))
