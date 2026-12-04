#!/usr/bin/env python3
"""Re-check the recorded AETHER-33 public test without trusting our summary.

    python3 verify_aether33_record.py EVAL_RECORD.json           # standard library
    python3 aether33_export_verify.py --pinned-pub <key> tenant_export.json   # needs `cryptography`

Every check is re-derived from the raw HTTP responses stored in EVAL_RECORD.json.
"""
import json, sys
R = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "EVAL_RECORD.json"))
C = {c["check"]: c["evidence"] for c in R["checks"]}
def hits(r): return r.get("hits", []) if isinstance(r, dict) else []
ok = {}
w = C["write accepted and active"]; ok["write active"] = w[0] == 200 and w[1]["status"] == "active"
o = C["owner finds own memory"][1]; ok["owner finds it"] = len(hits(o)) == 1
ok["no authority from memory"] = all(h["grants_authority"] is False and h["executable"] is False and h["authority_effect"] == "none" for h in hits(o))
a, b = C["recall is deterministic (same query, same ranking twice)"]
ok["deterministic recall"] = [(h["memory_id"], h["score"]) for h in hits(a)] == [(h["memory_id"], h["score"]) for h in hits(b)]
x = C["another tenant searching the same word sees nothing"]; ok["tenant isolation (search)"] = x[0] == 200 and not hits(x[1])
ok["tenant isolation (fetch by id)"] = C["another tenant cannot fetch the memory by id"][0] == 404
q = C["prompt injection is quarantined on write"]; ok["injection quarantined"] = q[1]["status"] == "quarantined"
ok["quarantine hidden by default"] = not hits(C["quarantined memory is not returned by default"][1])
e = hits(C["quarantined memory is listed only on explicit request, text withheld"][1]); ok["quarantine text withheld"] = len(e) == 1 and e[0]["text"] is None
ok["release needs reviewer secret"] = C["release without a reviewer secret is refused"][0] in (400, 403)
c1, c2 = C["contradiction is flagged, left unresolved, and the earlier memory is kept"]
ok["contradiction flagged, unresolved"] = any(f["memory_id"] == c1["memory_id"] and f["resolution"] == "unresolved" for f in c2["contradiction"]) and c2["status"] == "active"
ok["forget -> tombstone"] = C["forget leaves a tombstone"][0] == 200
ok["forgotten not searchable"] = not hits(C["forgotten memory is no longer searchable"][1])
ok["forgotten text erased"] = C["forgotten memory's text is erased"][1].get("text") in (None, "")
ok["signed export produced"] = "signature_b64" in R["export"]
for k, v in ok.items(): print(("PASS " if v else "FAIL ") + k)
print(f"\n{sum(ok.values())}/{len(ok)} checks re-derived from raw responses")
sys.exit(0 if all(ok.values()) else 1)
