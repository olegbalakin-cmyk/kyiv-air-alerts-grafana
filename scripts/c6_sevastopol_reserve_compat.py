"""Install exact additive reserve receipt verification into the pinned reader."""
from pathlib import Path
import argparse
import hashlib

PIN="ec47472e8a51a43b604357bab8286fe4bb7de62b"
ANCHOR='        continuous = contract.verify(row, city=key, source_key=source, run_identity=run, read_at=read_at)'
EXTRA='''
        if "sevastopol_reserve" in row or "sevastopol_reserve_sha256" in row:
            require(key == "sevastopol" and continuous and "sevastopol_reserve" in row,
                    "RESERVE_EXTENSION_WITHOUT_PRIMARY_CONTINUITY")
            import add_sevastopol_exact as primary
            from scripts.sevastopol_reserve_integration import verify_extension
            verify_extension(primary,row,payload["cities"][key]["episodes"],read_at=read_at)'''
def patch(raw):
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
    if blob!=PIN: raise ValueError("RESERVE_PINNED_READER_DRIFT")
    src=raw.decode()
    if src.count(ANCHOR)!=1: raise ValueError("RESERVE_PINNED_READER_ANCHOR")
    result=src.replace(ANCHOR,ANCHOR+EXTRA)
    compile(result,"c6_history_freshness.py","exec")
    return result.encode()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--reader",required=True,type=Path)
    a=p.parse_args()
    target=a.reader/"scripts"
    freshness=target/"c6_history_freshness.py"
    patched=patch(freshness.read_bytes())
    for name in ("sevastopol_reserve.py","sevastopol_reserve_integration.py"):
        dest=target/name
        if dest.exists(): raise ValueError("RESERVE_READER_HELPER_ALREADY_EXISTS")
        dest.write_bytes(Path(__file__).with_name(name).read_bytes())
    freshness.write_bytes(patched)
    print("RESERVE_PINNED_READER_ADDITIVE_VERIFY_PASS")
if __name__=="__main__": main()
