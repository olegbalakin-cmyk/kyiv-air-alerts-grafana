#!/usr/bin/env python3
"""Pin-checked successor for C6 exact no-op receipts; never writes to Neon."""
import argparse
import hashlib
from pathlib import Path

SOURCE_SHA256 = "25f4634874c0a631b096cef30a445bc1da643b0275ca9a57cb3b66c9cc6e3b77"

HELPER = '''
def resolve_c2_retry_anchor(receipt, runs, expected_branch, read_at):
    """Reuse a real committed same-branch, same-corpus cutoff, not a new timestamp."""
    require(receipt.get("persistence_status") == "already_persisted" and
            receipt.get("run_id") is None and receipt.get("episodes_inserted") == 0 and
            receipt.get("episodes_updated") == 0 and receipt.get("writes") == 0 and
            receipt.get("episodes_existing") == receipt.get("canonical_episode_count"),
            "C2_RETRY_RECEIPT_INVALID")
    candidates = []
    for row in runs:
        if (row.get("db_branch") != expected_branch or
                row.get("status") != "succeeded" or
                (row.get("parameters") or {}).get("corpus_sha256") != receipt["corpus_sha256"]):
            continue
        if row.get("ingest_committed_at") is None:
            continue
        cutoff = utc(row["ingest_committed_at"])
        require(cutoff <= utc(read_at), "C2_RETRY_COMMIT_AFTER_SNAPSHOT")
        try:
            run_uuid = str(UUID(str(row["run_id"])))
        except (ValueError, KeyError, TypeError):
            raise ShadowBlocked("C2_RETRY_COMMIT_ID_INVALID") from None
        candidates.append((cutoff, run_uuid, row))
    require(bool(candidates), "C2_RETRY_CORPUS_RUN_NOT_IN_SNAPSHOT")
    return max(candidates, key=lambda item: (item[0], item[1]))[2]

'''

OLD = '''                require(any(row.get("db_branch") == expected_branch and
                            row.get("status") == "succeeded" and
                            (row.get("parameters") or {}).get("corpus_sha256") == receipt["corpus_sha256"]
                            for row in snap["runs"]), "C2_RETRY_CORPUS_RUN_NOT_IN_SNAPSHOT")'''
NEW = '''                run = resolve_c2_retry_anchor(
                    receipt, snap["runs"], expected_branch, snap["meta"]["read_at"])'''

def patch_reader(raw):
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("C6_RETRY_READER_PIN_MISMATCH")
    text = raw.decode("utf-8")
    def replace_once(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError("C6_RETRY_READER_ANCHOR_MISMATCH")
        text = text.replace(old, new)
    replace_once("\ndef verified_inputs(", "\n" + HELPER + "\ndef verified_inputs(")
    replace_once(OLD, NEW)
    replace_once('committed_at = run.get("ingest_committed_at") if receipt.get("run_id") else None',
                 'committed_at = run.get("ingest_committed_at")')
    replace_once('            write(work / "canonical_selection.json", selection_evidence)',
                 '''            if receipt.get("run_id") is None:
                selection_evidence["c2_retry_anchor"] = {
                    "run_id": str(run["run_id"]),
                    "ingest_committed_at": utc(committed_at),
                    "corpus_sha256": receipt["corpus_sha256"],
                    "db_branch": expected_branch,
                }
            write(work / "canonical_selection.json", selection_evidence)''')
    return text.encode("utf-8")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reader", type=Path, required=True)
    args = parser.parse_args()
    args.reader.write_bytes(patch_reader(args.reader.read_bytes()))

if __name__ == "__main__":
    main()
