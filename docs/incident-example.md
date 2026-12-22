# Practice incident | Correct status, incorrect total

**Environment:** Disposable local Python lab. No real orders, payments or users. The checker used a temporary loopback port; normally you will see 8080. The samples below come from the same test session. The dashboard's requests have their own IDs.

## Timeline (UTC)

- Start: normal quote passed. An intentionally invalid price then made readiness fail.
- Replacing the invalid file with the `drift` drill restored HTTP 200 but changed the unit price to INR 250. The release check still blocked.
- `ChaiOpsPriceDrift` reached firing state. Removing the override returned the quoted total to INR 50. The alert cleared.

## Evidence from the checker

```text
# ChaiOps release check: HOLD

- UTC: 2026-12-22T19:00:10+00:00
- Target: 127.0.0.1:56382
- /live: 200
- /ready: 200
- /quote?cups=2: 200
- Expected: INR 50 | Actual: INR 500
- Quote request ID: 7d07dee64e4e
- Finding: Quote contract failed. Check the approved price and recent changes.
```

Find that same ID in the server's structured log:

```json
{"time": "2026-12-22T19:00:10+00:00", "id": "7d07dee64e4e", "path": "/quote", "status": 200, "handler_ms": 0.37}
```

A 200 in a log establishes HTTP success, not business correctness. The report pairs the ID with the two amounts. The log's `handler_ms` times the handler, not the full client round trip.

## Recovery

```text
# ChaiOps release check: PASS

- UTC: 2026-12-22T19:00:31+00:00
- Target: 127.0.0.1:56382
- /live: 200
- /ready: 200
- /quote?cups=2: 200
- Expected: INR 50 | Actual: INR 50
- Quote request ID: dbadaac2dd69
- Finding: All three checks passed.
```

**Root cause:** the override contained a valid integer at the wrong business value. The allowed numeric range is deliberately broader than the approved menu price.

**Prevention:** maintain a separately reviewed contract, keep the release check mandatory, and add expected prices for more quantities or products. Do not change the expected result only to clear a failing build.
