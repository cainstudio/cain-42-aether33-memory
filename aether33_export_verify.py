#!/usr/bin/env python3
"""Verify an AETHER-33 tenant export yourself. Imports nothing from CAIN; needs only `cryptography`.

    pip install cryptography
    KEY=$(curl -s https://cainstudio.online/aether33/api/export-key | python3 -c 'import json,sys;print(json.load(sys.stdin)["public_key_b64"])')
    python3 aether33_export_verify.py export.json --pinned-pub "$KEY" [--expected-head <hex>]

Checks, in order:
  1. the object is an AETHER-33 export (schema), not another CAIN-signed object;
  2. the Ed25519 signature over the canonical body, against the key YOU pinned (never the key inside the file);
  3. the write chain from genesis: every entry links to the previous one and its entry_hash recomputes;
     the head in the export is the last entry (and equals --expected-head, if you recorded one earlier: that also
     catches entries removed from the end);
  4. every memory in the export was written in the chain, and each forgotten one carries no text, tags, source or
     text hash; no memory claims authority (grants_authority false, executable false).
Exit 0 only when everything holds.
"""
import argparse
import base64
import hashlib
import json
import sys

SCHEMA = "cain42.aether33.export.v1"
GENESIS = "0" * 64


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def entry_hash(prev, payload_sha, owner, memory_id, action, at):
    return hashlib.sha256("|".join((prev, payload_sha, owner, memory_id, action, "%.6f" % at)).encode()).hexdigest()


def verify(d, pinned_b64, expected_head=None):
    problems = []
    if not isinstance(d, dict) or d.get("schema") != SCHEMA:
        return ["not an AETHER-33 export (schema %r)" % (d.get("schema") if isinstance(d, dict) else None)]
    body = {k: v for k, v in d.items() if k not in ("signature_b64", "public_key_b64")}
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        Ed25519PublicKey.from_public_bytes(base64.b64decode(pinned_b64)).verify(base64.b64decode(d["signature_b64"]), canon(body))
    except Exception:  # noqa: BLE001
        problems.append("signature does not verify against the key you pinned")
    owner = d.get("tenant")
    chain = d.get("chain") or {}
    prev, written = GENESIS, set()
    for i, e in enumerate(chain.get("entries") or []):
        if e.get("prev_hash") != prev:
            problems.append("chain entry %d does not link to the previous entry" % (i + 1))
        try:
            h = entry_hash(prev, e["payload_sha256"], owner, e["memory_id"], e["action"], float(e["at"]))
        except (KeyError, TypeError, ValueError):
            problems.append("chain entry %d is malformed" % (i + 1))
            break
        if h != e.get("entry_hash"):
            problems.append("chain entry %d does not match its hash (edited)" % (i + 1))
        if e.get("action") == "write":
            written.add(e.get("memory_id"))
        prev = e.get("entry_hash")
    if chain.get("head") != prev:
        problems.append("the export's head is not the last chain entry")
    if expected_head and prev != expected_head:
        problems.append("chain head differs from the head you recorded (entries removed or replaced)")
    for m in d.get("memories") or []:
        mid = m.get("memory_id")
        if mid not in written:
            problems.append("memory %s is not written anywhere in the chain" % mid)
        if m.get("grants_authority") is not False or m.get("executable") is not False:
            problems.append("memory %s claims authority" % mid)
        if m.get("status") == "deleted" and (m.get("text") or m.get("tags") or m.get("source") or m.get("text_sha256")):
            problems.append("forgotten memory %s still carries content" % mid)
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("--pinned-pub", required=True, help="the issuer's Ed25519 public key (base64), fetched by you")
    ap.add_argument("--expected-head", help="a chain head you recorded earlier")
    a = ap.parse_args()
    d = json.load(open(a.export, encoding="utf-8"))
    problems = verify(d, a.pinned_pub, a.expected_head)
    if problems:
        for p in problems:
            print("BROKEN  " + p)
        print("RESULT: NOT VALID")
        sys.exit(1)
    n = len(d.get("memories") or [])
    print("VALID   %d chain entries from genesis, head %s..." % (len((d.get("chain") or {}).get("entries") or []), d["chain"]["head"][:16]))
    print("VALID   %d memories, all written in the chain, none claims authority, forgotten ones are empty" % n)
    print("VALID   signed by the key you pinned, exported %s" % d.get("exported_at"))
    print("RESULT: this is the tenant's memory exactly as exported")


if __name__ == "__main__":
    main()
