#!/usr/bin/env python3
"""Exact, bounded Kyiv precision successor for the pinned C6 generator.

Issue #267, PR #268. Evidence: Actions 46413344384, artifact 15374643627,
source SHA256 09cf3e7f4abecd8cdb50227b752c36bcd0007148e1be74d34ff3f8b5054c6239.
The 382 historical parents and the original B2 relationship proof are preserved.
This code has no database write, source fetch, or publication capability.
"""
import argparse
from pathlib import Path
import hashlib
if __package__:
    from .c6_pr93_generator_compat import patched_bytes, git_blob
else:
    from c6_pr93_generator_compat import patched_bytes, git_blob

COLLECTOR_BLOB = "349c410845b815f8da1799b7fb811531e772e986"
OLD_COLLECTOR_BLOB = "45d4c3b656b91f927dc519cffdbd09f09ed00392"
MULTI_URL_COLLECTOR_BLOB = "21df0c0a0cafd5a634b8162ac4823d6811a27c46"
REVIEWED_ORPHAN_PARSER_BLOB = "e1c73c3af800003d279414eacf614055cf4229dd"
EVIDENCE_COLLECTOR_BLOB = "1bbee82e2c15c011a3bb0f3ac7574bda551daa73"
EXPECTED_POST_PIN_SHA256 = "b9621cdbb43dc98d1a8a8d6b33749de89a8b27121aab3149ad9caa8f1cd00582"
SOURCE_SHA256 = "09cf3e7f4abecd8cdb50227b752c36bcd0007148e1be74d34ff3f8b5054c6239"
REVIEWED = [
  [
    "aa33dffc-3293-4319-9eb9-9bfee7f9007e",
    "2026-10-26T07:44:00+00:00",
    "2026-10-26T07:48:00+00:00",
    "2026-10-26T07:44:17+00:00",
    "2026-10-26T07:48:52+00:00",
    "2737"
  ],
  [
    "b0142c54-1856-45d3-b1d7-92d6b615bed0",
    "2026-10-26T11:47:00+00:00",
    "2026-10-26T11:49:00+00:00",
    "2026-10-26T11:47:09+00:00",
    "2026-10-26T11:49:27+00:00",
    "2738"
  ],
  [
    "05b1d20f-80a3-4f33-95aa-cb41f29616f2",
    "2026-10-26T15:50:00+00:00",
    "2026-10-26T16:48:00+00:00",
    "2026-10-26T15:50:24+00:00",
    "2026-10-26T16:48:12+00:00",
    "2739"
  ],
  [
    "94bcbe45-19ca-4ffd-8724-27e1294db9e2",
    "2026-10-26T16:48:00+00:00",
    "2026-10-26T16:51:00+00:00",
    "2026-10-26T16:48:43+00:00",
    "2026-10-26T16:51:49+00:00",
    "2740"
  ],
  [
    "949b2386-f397-491d-adfa-5049fc0ca400",
    "2026-10-26T19:41:00+00:00",
    "2026-10-26T21:11:00+00:00",
    "2026-10-26T19:41:48+00:00",
    "2026-10-26T21:11:29+00:00",
    "2741"
  ],
  [
    "afe4068f-62f8-495f-94dc-0217971c8aec",
    "2026-10-27T01:25:00+00:00",
    "2026-10-27T02:21:00+00:00",
    "2026-10-27T01:25:50+00:00",
    "2026-10-27T02:21:20+00:00",
    "2742"
  ],
  [
    "f70d1638-6a56-42ff-acf8-bcd2bb65e0a9",
    "2026-10-27T10:57:00+00:00",
    "2026-10-27T11:21:00+00:00",
    "2026-10-27T10:57:20+00:00",
    "2026-10-27T11:21:18+00:00",
    "2743"
  ],
  [
    "55128615-f1c1-4775-bb07-f3ea701e0900",
    "2026-10-27T17:31:00+00:00",
    "2026-10-27T18:11:00+00:00",
    "2026-10-27T17:31:01+00:00",
    "2026-10-27T18:11:24+00:00",
    "2744"
  ],
  [
    "01f22458-593b-4bd8-bd41-482cc485fe0d",
    "2026-10-27T20:41:00+00:00",
    "2026-10-27T20:52:00+00:00",
    "2026-10-27T20:41:36+00:00",
    "2026-10-27T20:52:11+00:00",
    "2745"
  ],
  [
    "4f4f6ede-359b-4d7d-86e8-ccde00878277",
    "2026-10-27T22:46:00+00:00",
    "2026-10-27T23:22:00+00:00",
    "2026-10-27T22:46:18+00:00",
    "2026-10-27T23:22:40+00:00",
    "2746"
  ],
  [
    "f0f278c8-93ac-450e-b1c4-3e15a46e0f6c",
    "2026-10-28T23:47:00+00:00",
    "2026-10-29T00:09:00+00:00",
    "2026-10-28T23:47:09+00:00",
    "2026-10-29T00:09:56+00:00",
    "2747"
  ],
  [
    "6b25109a-28b7-4624-ba45-ad3279aad4a7",
    "2026-10-29T05:34:00+00:00",
    "2026-10-29T06:28:00+00:00",
    "2026-10-29T05:34:44+00:00",
    "2026-10-29T06:28:32+00:00",
    "2748"
  ],
  [
    "1741d5f5-3612-4d14-b4c7-45e355980d0f",
    "2026-10-29T06:44:00+00:00",
    "2026-10-29T07:09:00+00:00",
    "2026-10-29T06:44:04+00:00",
    "2026-10-29T07:09:27+00:00",
    "2749"
  ],
  [
    "0f9d3574-6a82-4fc3-9a14-9d06b8290eeb",
    "2026-10-29T07:46:00+00:00",
    "2026-10-29T08:14:00+00:00",
    "2026-10-29T07:46:29+00:00",
    "2026-10-29T08:14:49+00:00",
    "2750"
  ]
]

# This helper is inserted verbatim into an isolated, hash-checked generator.
# Its map is a review artifact, not an algorithm that guesses identities by overlap.
HELPER = '''
def kyiv_precision_current_view(selected, canonical_closed, bundle, snap, git_rows):
    pinned = {r['uid'] for r in bundle['source_rows']}
    reviewed = {r[0]: r for r in KYIV_PRECISION_REVIEWED}
    original = selected['display_alerts']
    require(len(original)==198 and len({r['uid'] for r in original})==198,
            'KYIV_PRECISION_FROZEN_VIEW_CHANGED')
    require(len(reviewed)==14 and
            {r['uid'] for r in original if r['source_kind']=='kyiv_digital_live'}==set(reviewed),
            'KYIV_PRECISION_REVIEW_SCOPE_CHANGED')
    canonical = {r['uid']:r for r in canonical_closed}
    require(len(canonical)==len(canonical_closed),'KYIV_PRECISION_DUPLICATE_CANONICAL_UID')
    by_token=collections.defaultdict(list)
    for row in canonical_closed:
        if row['city_key']=='kyiv':
            by_token[(aware(row['start_at']),aware(row['end_at']))].append(row)
    git=collections.defaultdict(list)
    for row in git_rows:
        git[(aware(row['start']),aware(row['end']))].append(row['source'])
    linked={str(r.get('parent_uid')) for name in ('classifications','events','observations')
            for r in snap.get(name,[])}
    out=[]; upgrades=[]
    for item in original:
        uid=item['uid']
        old=(aware(item['start_utc']),aware(item['end_utc']))
        if uid not in reviewed:
            require(uid in canonical,'FROZEN_B2_DISPLAY_PARENT_NOT_C2_CANONICAL')
            out.append(item)
            continue
        _,os,oe,ns,ne,mid=reviewed[uid]
        target=(aware(ns),aware(ne))
        require(old==(aware(os),aware(oe)) and target!=old and
                tuple(d.replace(second=0,microsecond=0) for d in target)==old,
                'KYIV_PRECISION_REVIEW_BOUNDARY_CHANGED')
        if uid in canonical:
            require(not by_token[target] and git[old]==['kyiv_digital_live'] and not git[target],
                    'KYIV_PRECISION_BOTH_OR_AMBIGUOUS_VERSIONS')
            out.append(item)
            continue
        require(not by_token[old] and not git[old] and git[target]==['official_json'],
                'KYIV_PRECISION_SAME_RUN_GIT_SELECTION_MISMATCH')
        matches=by_token[target]
        require(len(matches)==1 and matches[0]['uid'] not in pinned and uid not in linked,
                'KYIV_PRECISION_TARGET_OR_RELATIONSHIP_BLOCKED')
        row=matches[0]
        out.append(dict(item,uid=row['uid'],start_utc=iso(target[0]),end_utc=iso(target[1]),
                        duration_seconds=(target[1]-target[0]).total_seconds(),
                        source_kind='official_json',display_reason='REVIEWED_MUNICIPAL_PRECISION_SUCCESSOR',
                        source_provenance={'municipal_uid':mid,'source_sha256':KYIV_PRECISION_SOURCE_SHA256}))
        upgrades.append({'historical_uid':uid,'selected_uid':row['uid'],'municipal_uid':mid,
                         'old_start_utc':iso(old[0]),'old_end_utc':iso(old[1]),
                         'new_start_utc':iso(target[0]),'new_end_utc':iso(target[1]),
                         'source_sha256':KYIV_PRECISION_SOURCE_SHA256,'relationship_rebinds':0})
    require(len(out)==198 and len({r['uid'] for r in out})==198 and
            {r['uid'] for r in out}<=set(canonical),'KYIV_PRECISION_SELECTION_CHANGED_COUNT')
    # The municipal snapshot is a complete atomic update, not a partial rewrite.
    require(len(upgrades) in (0,14),'KYIV_PRECISION_PARTIAL_FROZEN_UPGRADE')
    return out,upgrades

'''


# Exact reviewed historical gap repair (Draft PR #312); transitive guard
# dependency must match too. Existing accepted site-prod remains unchanged.
GAP_BRIDGE_BLOB = "7b1ce80613a697b9d0caff6e639f32580aad130b"
GAP_GUARD_BLOB = "02f0d991e09b49d872c955d571aebfe3e2eb8371"


def patch_reader(raw, parser_raw, bridge_raw, collector_raw, gap_guard_raw=None):
    if git_blob(collector_raw) not in (OLD_COLLECTOR_BLOB,EVIDENCE_COLLECTOR_BLOB,MULTI_URL_COLLECTOR_BLOB):
        raise ValueError("KYIV_COLLECTOR_PIN_MISMATCH")
    gap_repair = git_blob(bridge_raw) == GAP_BRIDGE_BLOB
    if gap_repair and (gap_guard_raw is None or git_blob(gap_guard_raw) != GAP_GUARD_BLOB):
        raise ValueError("OFFICIAL_HISTORY_GAP_GUARD_PIN_MISMATCH")
    # Preserve legacy generator byte proof exactly. The successor bridge was
    # verified explicitly above, and is added only after the old hash passes.
    text=patched_bytes(raw,parser_raw,None if gap_repair else bridge_raw).decode()
    old='            C6_WEEKDAY_HEATMAP_BLOBS.get(path) == (expected, actual))'
    new=('            C6_WEEKDAY_HEATMAP_BLOBS.get(path) == (expected, actual) or\n'
         '            (path == "scripts/update_data.py" and expected == "cebc2b455fb08ee16e03b9e4fcdb17aa2d9d6833" and actual == "'+COLLECTOR_BLOB+'"))')
    def replace_once(a,b):
        nonlocal text
        if text.count(a)!=1:
            raise ValueError("KYIV_GENERATOR_ANCHOR_MISMATCH")
        text=text.replace(a,b)
    replace_once(old,new)
    if hashlib.sha256(text.encode()).hexdigest()!=EXPECTED_POST_PIN_SHA256:
        raise ValueError("KYIV_GENERATOR_BASE_SHA_MISMATCH")
    # The prior source-level proof pin is verified first; only the receipt-producing
    # successor is added. The ordinary old collector stays compatible.
    replace_once(new, new[:-1]+' or\n'+
         '            (path == "scripts/update_data.py" and expected == "cebc2b455fb08ee16e03b9e4fcdb17aa2d9d6833" and actual == "'+EVIDENCE_COLLECTOR_BLOB+'"))')
    if gap_repair:
        old_pred = '            (path == "scripts/update_data.py" and expected == "cebc2b455fb08ee16e03b9e4fcdb17aa2d9d6833" and actual == "'+EVIDENCE_COLLECTOR_BLOB+'"))'
        replace_once(old_pred, old_pred[:-1]+' or\n'+
            '            (path == "scripts/apply_ukrainealarm_bridge.py" and expected == "8b95c4b508b9a473240889603f593e399cf8815d" and actual == "'+GAP_BRIDGE_BLOB+'"))')
        replace_once("    bundle_bytes = (ASSETS/'frozen_october_382_198_bundle.json').read_bytes()",
            "    guard = args.site/'scripts/official_history_gap_guard.py'\n"
            "    require(guard.is_file() and blob(guard.read_bytes()) == '"+GAP_GUARD_BLOB+"', 'BLOCKED_GENERATOR_INPUT:GAP_GUARD_BLOB_DRIFT')\n"
            "    bundle_bytes = (ASSETS/'frozen_october_382_198_bundle.json').read_bytes()")
    if git_blob(collector_raw) == MULTI_URL_COLLECTOR_BLOB or git_blob(parser_raw) == REVIEWED_ORPHAN_PARSER_BLOB:
        # Exact source-outage successor pins appended only after legacy hash proof.
        old_pin = '            (path == "scripts/update_data.py" and expected == "cebc2b455fb08ee16e03b9e4fcdb17aa2d9d6833" and actual == "'+EVIDENCE_COLLECTOR_BLOB+'")'
        if text.count(old_pin) != 1:
            raise ValueError("SOURCE_OUTAGE_PIN_ANCHOR_MISMATCH")
        text = text.replace(old_pin, old_pin+' or\n'+
            '            (path == "scripts/update_data.py" and expected == "cebc2b455fb08ee16e03b9e4fcdb17aa2d9d6833" and actual == "'+MULTI_URL_COLLECTOR_BLOB+'") or\n'+
            '            (path == "scripts/add_sevastopol_exact.py" and expected == "e4c091a677622eb28e504b0592a89e4d92d5fe02" and actual == "'+REVIEWED_ORPHAN_PARSER_BLOB+'")')
    # Preserve original historical proof unchanged. Current display membership is
    # a separate field; only exact verified current rows may replace the 14.
    anchor="def frozen_b2_display_selection(snap, canonical_closed, bundle, b2):"
    replace_once(anchor,"KYIV_PRECISION_REVIEWED = "+repr(REVIEWED)+"\nKYIV_PRECISION_SOURCE_SHA256 = "+repr(SOURCE_SHA256)+"\n"+HELPER+
                 "def frozen_b2_display_selection(snap, canonical_closed, bundle, b2, git_rows=None):")
    replace_once("""    require(len(displayed)==len(set(displayed)) and set(displayed)<=canonical,
            'FROZEN_B2_DISPLAY_PARENT_NOT_C2_CANONICAL')
    return selected""","""    require(len(displayed)==len(set(displayed)),'FROZEN_B2_DUPLICATE_DISPLAY')
    if git_rows is None:
        require(set(displayed)<=canonical,'FROZEN_B2_DISPLAY_PARENT_NOT_C2_CANONICAL')
        return selected
    current,upgrades=kyiv_precision_current_view(selected,canonical_closed,bundle,snap,git_rows)
    selected['current_display_alerts']=current
    selected['municipal_precision_supersessions']=upgrades
    return selected""")
    replace_once("selected=frozen_b2_display_selection(snap, closed, bundle, b2)",
                 "selected=frozen_b2_display_selection(snap, closed, bundle, b2, load(args.site/'data/alerts_combined.json'))")
    replace_once("    for item in selected['display_alerts']: append(index[item['uid']],item['source_kind'],'ACCEPTED_B2_FROZEN_VIEW')",
                 """    upgraded={r['selected_uid'] for r in selected['municipal_precision_supersessions']}
    for item in selected['current_display_alerts']:
        append(index[item['uid']],item['source_kind'],
               'PINNED_GIT_SELECTION_EXACT_NEON_INTERVAL_NOT_SOURCE_RECEIPT' if item['uid'] in upgraded else 'ACCEPTED_B2_FROZEN_VIEW')""")
    compile(text,"neon_json_shadow_generator.py","exec")
    return text.encode()


def main():
    p=argparse.ArgumentParser()
    for name in ("generator","site-parser","site-bridge","site-collector"):
        p.add_argument("--"+name,type=Path,required=True)
    args=p.parse_args()
    bridge_raw=args.site_bridge.read_bytes()
    guard=args.site_bridge.with_name("official_history_gap_guard.py")
    result=patch_reader(args.generator.read_bytes(),args.site_parser.read_bytes(),
                        bridge_raw,args.site_collector.read_bytes(),
                        guard.read_bytes() if git_blob(bridge_raw)==GAP_BRIDGE_BLOB and guard.is_file() else None)
    # Use the exact validated reader above; this additive calculation cannot block
    # the established data pipeline when the episode contract is unavailable.
    if __package__:
        from .c6_episode_records import patch_generator
    else:
        from c6_episode_records import patch_generator
    result = patch_generator(result)
    helper = Path(__file__).with_name("c6_episode_records.py")
    target = args.generator.with_name(helper.name)
    if target.exists():
        raise ValueError("EPISODE_HELPER_TARGET_EXISTS")
    target.write_bytes(helper.read_bytes())
    args.generator.write_bytes(result)
    print("KYIV_PRECISION_EXACT_READER_PIN_PASS sha256="+hashlib.sha256(result).hexdigest())

if __name__=="__main__":
    main()

