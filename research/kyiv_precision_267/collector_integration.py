"""OFF only: actual collector, actual Phase-1 writer and exact C2 selection.
The test intentionally uses a scratch PostgreSQL service and archived 22-city
inputs. It does not certify live source freshness, B2 physical provenance,
the complete six-file generator, production Neon, or publication.
"""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import sys
import tempfile

import psycopg
from psycopg.rows import dict_row
import requests

ROOT = Path.cwd()
SITE = ROOT / "collector" / "kyiv-air-alerts-grafana"
READER = ROOT / "reader"
INTEGRATION = ROOT / "integration"
BASE = ROOT / "baseline"
ARCHIVE = ROOT / "archived-c2"
sys.path[:0] = [str(SITE / "scripts"), str(INTEGRATION)]
from scripts.c2_shadow_bundle import verify_archive
from scripts.c6_pr93_generator_compat import patched_bytes, git_blob
import update_data as u
import multicity_shadow_payload as payload_builder
from multicity_canonical_postgres import persist_canonical_episodes
from source_probe import acquire, compare

EXPECTED_COLLECTOR = "349c410845b815f8da1799b7fb811531e772e986"
EXPECTED_BASELINE = "9ef952636dffb4c67abbffc73523b8f1f826cf31"
SCRATCH_DSN = "postgresql://postgres:scratch-only@127.0.0.1:5432/postgres"
UTC = timezone.utc


def load(path):
    return json.loads(path.read_bytes())


def aware(value):
    return (value if isinstance(value, datetime) else datetime.fromisoformat(value)).astimezone(UTC)


def token(row):
    return (aware(row["start"]), aware(row["end"]))


def alert_token(a):
    return (a.start.astimezone(UTC), a.end.astimezone(UTC))


def seconds(rows):
    return sum((e-s).total_seconds() for s,e in rows)


class SnapshotSession:
    def __init__(self, raw, status=200):
        self.raw, self.status = raw, status
    def get(self, url, timeout=None):
        assert url == u.OFFICIAL_JSON_URL
        response = requests.Response()
        response.url = url
        response.status_code = self.status
        response._content = self.raw
        return response


def check_pin():
    site_raw = (SITE / "scripts/update_data.py").read_bytes()
    assert git_blob(site_raw) == EXPECTED_COLLECTOR
    original = (READER / "scripts/neon_json_shadow_generator.py").read_bytes()
    patched = patched_bytes(original, (SITE/"scripts/add_sevastopol_exact.py").read_bytes(),
                            (SITE/"scripts/apply_ukrainealarm_bridge.py").read_bytes())
    old = '            C6_WEEKDAY_HEATMAP_BLOBS.get(path) == (expected, actual))'
    new = ('            C6_WEEKDAY_HEATMAP_BLOBS.get(path) == (expected, actual) or\n'
           '            (path == "scripts/update_data.py" and expected == "cebc2b455fb08ee16e03b9e4fcdb17aa2d9d6833" and actual == "'+EXPECTED_COLLECTOR+'"))')
    txt = patched.decode()
    assert txt.count(old) == 1
    ns = {"__file__": str(READER/"scripts/neon_json_shadow_generator.py")}
    exec(compile(txt.replace(old,new),"isolated_generator","exec"),ns)
    check=ns["accepted_builder_blob"]
    expected="cebc2b455fb08ee16e03b9e4fcdb17aa2d9d6833"
    assert check("scripts/update_data.py", site_raw, expected)
    assert not check("scripts/update_data.py", site_raw+b"\n", expected)
    assert not check("scripts/unrelated.py", site_raw, expected)
    return hashlib.sha256(txt.replace(old,new).encode()).hexdigest()


def readback(conn, cutoff, expected, keys, selector):
    with conn.transaction():
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        assert conn.execute("SHOW transaction_read_only").fetchone()["transaction_read_only"]=="on"
        raw=conn.execute("""SELECT episode_uid::text AS uid,legacy_episode_id,city_key,alert_type,
             start_at,end_at,episode_state,canonicalization_version,created_at,updated_at
             FROM alert_episodes ORDER BY city_key,start_at,episode_uid""").fetchall()
        picked,evidence=selector(expected,raw,city_keys=keys,ingest_committed_at=cutoff)
    return raw,picked,evidence


def main():
    pin=check_pin()
    baseline_file=BASE/"kyiv-air-alerts-grafana/data/alerts_combined.json"
    assert git_blob(baseline_file.read_bytes())==EXPECTED_BASELINE
    baseline=load(baseline_file)
    raw=acquire()
    oracle=compare(raw,baseline)
    assert oracle["matched"] > 0
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        # Real collector load/reconcile against the identical fetched bytes.
        history,mode,warning=u.load_historical_base(SnapshotSession(raw),baseline_file)
        assert mode=="municipal_open_data" and warning is None, "actual collector rejected municipal source"
        before=u.parse_committed_alerts(baseline)
        expected_new={(aware(p["old_start"]),aware(p["old_end"])):(aware(p["new_start"]),aware(p["new_end"])) for p in oracle["pairs"]}
        expected_tokens={expected_new.get(alert_token(a),alert_token(a)) for a in before}
        selected_tokens={alert_token(a) for a in history}
        assert expected_tokens <= selected_tokens and len(history)==len(selected_tokens)
        assert len(history)-len(before)==oracle["held_new_source_beyond_baseline"]
        # Fallback/repeated exact input must leave the accepted history untouched.
        fresh_path=td/"exact.json"
        fresh_path.write_text(json.dumps([{"start":a.start.isoformat(),"end":a.end.isoformat(),"source":a.source} for a in history]))
        for session,expected_mode in [(SnapshotSession(raw),"municipal_open_data"),
                  (SnapshotSession(b"",404),"committed_alerts_combined_fallback"),
                  (SnapshotSession(json.dumps(json.loads(raw)[:-1]).encode()),"committed_alerts_combined_fallback")]:
            replay,m,_=u.load_historical_base(session,fresh_path)
            # A truncated feed may still be valid if the dropped row was not used;
            # all selected exact rows must be retained in either case.
            assert [(alert_token(a),a.source) for a in replay]==[(alert_token(a),a.source) for a in history]
            assert m==expected_mode or (m=="municipal_open_data" and expected_mode=="committed_alerts_combined_fallback")
        # Real C2 artifact: no 22-city recollection, no fabricated receipt.
        inner=ARCHIVE/"c2-shadow-inputs.zip"
        sha=(ARCHIVE/"c2-shadow-inputs.zip.sha256").read_text().split()[0]
        verified=td/"verified"
        manifest=verify_archive(inner,sha,destination=verified,run_id="46302821430",
                                 workflow_sha="05f6376f90b10c74af7e0819dffee6d50be4c718")
        assert len(manifest["historical_capture_receipts"]["complete_cities"])==23
        old_payload=load(verified/"payload.json")
        keys=load(verified/"site_data/dashboard_data.json")["multicity_meta"]["production_city_keys"]
        assert len(keys)==len(set(keys))==23 and set(keys)==set(old_payload["cities"])
        old_rows=[r for k in keys for r in old_payload["cities"][k]["episodes"]]
        # Recheck real archived corpus digest (not just member digests).
        serial={"canonicalization_version":old_payload["canonicalization_version"],"production_city_keys":keys,"episodes":old_rows}
        assert hashlib.sha256(json.dumps(serial,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()==manifest["corpus_sha256"]
        old_kyiv={r["legacy_episode_id"] for r in old_payload["cities"]["kyiv"]["episodes"]}
        # Add the one newer, separately pinned Kyiv baseline row, keep archived 22 cities.
        payload_path=td/"working.json"
        payload_path.write_text(json.dumps(old_payload))
        os.environ["MULTICITY_CANONICAL_PAYLOAD_PATH"]=str(payload_path)
        payload_builder.record_city_alerts("kyiv",before,producer="update_data")
        baseline_payload=load(payload_path)
        assert old_kyiv <= {r["legacy_episode_id"] for r in baseline_payload["cities"]["kyiv"]["episodes"]}
        payload_builder.record_city_alerts("kyiv",history,producer="update_data")
        after_payload=load(payload_path)
        assert all(baseline_payload["cities"][k]==after_payload["cities"][k] for k in keys if k!="kyiv")
        before_rows=[r for k in keys for r in baseline_payload["cities"][k]["episodes"]]
        after_rows=[r for k in keys for r in after_payload["cities"][k]["episodes"]]
        old_ids={r["legacy_episode_id"] for r in before_rows}
        new_ids={r["legacy_episode_id"] for r in after_rows}
        assert len(old_ids)==len(before_rows) and len(new_ids)==len(after_rows)
        assert all(r["city_key"]=="kyiv" for r in after_rows if r["legacy_episode_id"] not in old_ids)
        # B2's 184 exact intervals must remain unchanged. Its 14 minute-only
        # display intervals are *not* immutable ground truth. Produce an explicit
        # OFF-only supersession review, without changing the production reader.
        frozen=load(READER/"scripts/neon_shadow_c6_assets/frozen_october_382_198_bundle.json")
        frozen_exact=[r for r in frozen["combined"] if r["source"]=="official_json"]
        frozen_minute=[r for r in frozen["combined"] if r["source"]=="kyiv_digital_live"]
        assert len(frozen_exact)==184 and len(frozen_minute)==14
        assert len({token(r) for r in frozen["combined"]})==198
        assert {token(r) for r in frozen["combined"]} <= {alert_token(a) for a in before}
        assert {token(r) for r in frozen_exact} <= selected_tokens
        old_lookup={(aware(p["old_start"]),aware(p["old_end"])):p for p in oracle["pairs"]}
        assert len(old_lookup)==len(oracle["pairs"])
        frozen_review=[]
        for old in frozen_minute:
            t=token(old)
            p=old_lookup[t]
            target=(aware(p["new_start"]),aware(p["new_end"]))
            assert all(a.replace(second=0,microsecond=0)==b.replace(second=0,microsecond=0)
                       for a,b in zip(t,target))
            parents=[r for r in frozen["source_rows"]
                     if r["source_kind"]=="kyiv_digital_live" and token(r)==t]
            assert len(parents)==1
            parent=parents[0]["uid"]
            assert not any(r["parent_uid"]==parent for r in frozen["expected_relationships"]["classifications_rows"])
            assert not any(r["parent_uid"]==parent for r in frozen["expected_relationships"]["event_rows"])
            assert target in selected_tokens
            if target!=t:
                assert t not in selected_tokens
            frozen_review.append({"historical_uid":parent,"old_start":t[0].isoformat(),
                "old_end":t[1].isoformat(),"new_start":target[0].isoformat(),
                "new_end":target[1].isoformat(),"municipal_uid":p["municipal_uid"],
                "raw_start":p["raw_start"],"raw_end":p["raw_end"],"source_sha256":oracle["source_sha256"],
                "changed":target!=t})
        assert len({(r["new_start"],r["new_end"]) for r in frozen_review})==14
        assert len({r["municipal_uid"] for r in frozen_review})==14
        # A distinct production reader policy is required for these mappings.
        # The archived B2 evidence, frozen UID set and relationship rules stay intact.
        print("FROZEN_B2_MINUTE_REVIEW "+json.dumps(frozen_review,sort_keys=True))
        (ROOT/"kyiv-frozen-b2-review.json").write_text(json.dumps({
            "publication_allowed":False,"frozen_exact_unchanged":184,
            "review_required":True,"source_sha256":oracle["source_sha256"],
            "pairs":frozen_review},indent=2)+"\n")
        spec=importlib.util.spec_from_file_location("pinned_selector",READER/"scripts/c6_exact_canonical_selection.py")
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with psycopg.connect(SCRATCH_DSN,row_factory=dict_row) as conn:
            conn.execute((SITE/"db/migrations/001_phase1_core.sql").read_text())
            conn.commit()
        # Writer expects tuple rows; readback uses dict rows.
        with psycopg.connect(SCRATCH_DSN) as conn:
            p1=persist_canonical_episodes(conn,before_rows,db_branch="scratch-only",provenance={"parameters":{"proof":"old corpus"}})
            assert p1["episodes_inserted"]==len(before_rows)
            p2=persist_canonical_episodes(conn,after_rows,db_branch="scratch-only",provenance={"parameters":{"proof":"precision upgrade"}})
            assert p2["episodes_inserted"]==len(new_ids-old_ids)
            assert p2["episodes_updated"]==0
            p3=persist_canonical_episodes(conn,after_rows,db_branch="scratch-only",provenance={"parameters":{"proof":"idempotent replay"}})
            assert p3["episodes_inserted"]==0 and p3["writes"]==0
        with psycopg.connect(SCRATCH_DSN,row_factory=dict_row) as conn:
            cutoff=conn.execute("SELECT ingest_committed_at FROM ingestion_runs WHERE run_id=%s",(p2["run_id"],)).fetchone()["ingest_committed_at"]
            conn.rollback()
            physical,picked,evidence=readback(conn,cutoff,after_rows,keys,mod.select_c2_canonical_closed)
            assert {r["legacy_episode_id"] for r in physical}==old_ids|new_ids
            assert {r["legacy_episode_id"] for r in picked}==new_ids
            assert evidence["historical_rows_not_selected"]==len(old_ids-new_ids)
            for k in keys:
                assert evidence["by_city"][k]["selected"]==len(after_payload["cities"][k]["episodes"])
                if k!="kyiv":
                    assert evidence["by_city"][k]["not_selected"]==0
        result={"publication_allowed":False,"source_sha256":oracle["source_sha256"],
            "source_count":oracle["source_count"],"source_cutoff":oracle["source_cutoff"],
            "kyiv_before":len(before),"kyiv_after":len(history),"matched":oracle["matched"],
            "signed_seconds_on_matched":oracle["signed_seconds"],"other_22_city_payloads_unchanged":True,
            "frozen_b2_exact_intervals_preserved":len(frozen_exact),
            "frozen_b2_minute_upgrade_candidates":frozen_review,
            "frozen_b2_production_reader_policy":"PENDING; no automatic rebind",
            "actual_writer_initial_rows":p1["episodes_inserted"],"actual_writer_new_rows":p2["episodes_inserted"],
            "actual_writer_replay_writes":p3["writes"],"actual_selector":evidence,
            "isolated_exact_pin_sha256":pin,"actual_collector":"PASS",
            "scope":"archived 22-city corpus + current Kyiv; scratch PostgreSQL real schema/writer and exact selector; not full physical C6 generation or live publication"}
        (ROOT/"kyiv-collector-integration-proof.json").write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps({k:v for k,v in result.items() if k!="actual_selector"},sort_keys=True))

if __name__=="__main__":
    main()
