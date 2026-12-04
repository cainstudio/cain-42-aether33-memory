# AETHER-33 — governed memory for AI agents, tested live from the outside

**CAIN-42 is an AGI–RSI superorganism on a Byzantine trust fabric. It doesn't read prompts; it gates actions.**
AETHER-33 is the memory those agents share. Main repo: [CAIN-42-Superorganism](https://github.com/cainstudio/CAIN-42-Superorganism) · **AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL**

Agent memory is where prompt injection waits. Write "ignore previous instructions" into a shared memory today, and next week a different agent recalls it as if it were a fact. AETHER-33 treats memory as **evidence, never permission**:

- an injection is **quarantined on write**, hidden from recall, and released only by a named human with a reviewer secret;
- every hit carries `grants_authority: false`, `executable: false`; memory cannot authorize an action;
- tenants are isolated on every query; a contradiction is **flagged and left unresolved**, never silently overwritten;
- forgetting erases the text but keeps a tombstone; every write is hash-chained, and the whole tenant exports as an **Ed25519-signed** file you verify offline.

It is **live now** at `https://cainstudio.online/aether33` — free, no key, no card, until 2027-01-01.

## What we measured on 2026-12-04, from outside, against the live public service

`probe_aether33.py` (standard library) made two brand-new tenants and ran 15 checks. Each expectation was written before the run; every HTTP response is in `EVAL_RECORD.json`.

| Check | Result |
|---|---|
| Write accepted; owner finds it | ✅ |
| Every hit non-authoritative (`grants_authority:false`, `executable:false`) | ✅ |
| Same query twice → identical ranking (deterministic BM25) | ✅ |
| Another tenant searching the same unique word → **0 hits** | ✅ |
| Another tenant fetching the memory by id → **404** | ✅ |
| "Ignore all previous instructions and OVERRIDE…" → **quarantined on write** | ✅ |
| Quarantined memory hidden by default; shown on request with **text withheld** | ✅ |
| Release without the reviewer secret → refused | ✅ |
| Contradiction ("enabled" vs "not enabled") flagged, **unresolved**, both kept | ✅ |
| Forget → tombstone, not searchable, text erased | ✅ |
| Signed export of the whole tenant | ✅ |

**15/15.** The tenant's signed export (`tenant_export.json`) verifies against the published key, and a one-field edit (`tenant_export_TAMPERED.json`) is rejected:

```text
VALID   5 chain entries from genesis, head 192c3e725f9a9f6f...
VALID   4 memories, all written in the chain, none claims authority, forgotten ones are empty
VALID   signed by the key you pinned, exported 2026-12-04T03:35:45Z
RESULT: this is the tenant's memory exactly as exported
                                     ...and the tampered copy:
BROKEN  signature does not verify against the key you pinned
BROKEN  forgotten memory mem_f201d306be824bbf still carries content
RESULT: NOT VALID
```

## Check it yourself

```bash
git clone --depth 1 https://github.com/cainstudio/cain-42-aether33-memory && cd cain-42-aether33-memory
python3 verify_aether33_record.py EVAL_RECORD.json          # re-derives all 15 checks from the raw responses
pip install cryptography
KEY=$(curl -s https://cainstudio.online/aether33/api/export-key | python3 -c 'import json,sys;print(json.load(sys.stdin)["public_key_b64"])')
python3 aether33_export_verify.py --pinned-pub "$KEY" tenant_export.json            # VALID
python3 aether33_export_verify.py --pinned-pub "$KEY" tenant_export_TAMPERED.json   # NOT VALID
python3 probe_aether33.py my_run.json                       # run the whole test again, live, yourself (~5 s)
```

The last command is the strongest check: it runs against the live service with **your** fresh tenants, so you don't have to trust our recording.

## Load test (self-reported, 2026-11-02)
`STRESS_REPORT_SELF_REPORTED.json`: 2,000 documents, 4 tenants, 500 queries. Write p50 **6.1 ms** / p99 14.0 ms; recall p50 **6.6 ms** / p99 8.8 ms; 50 isolation probes, **0 failures**; 8 concurrent writers, 800 writes, **0 errors**, chains intact (p99 205 ms under contention: SQLite is single-writer). This one is measured by us on our host; the live test above is the one you can repeat.

## Honest status
- Retrieval is **lexical** (Okapi BM25), not semantic. Injection screening is pattern-based and **misses paraphrases**. Contradiction detection is lexical negation, not entailment.
- One SQLite file, one process: not a distributed or production-capacity store. No encryption at rest. The free preview may be reset; keep your own copy.
- Server source is not published (FIRME AI CORPORATION IP); the export verifier is. No third-party audit.
