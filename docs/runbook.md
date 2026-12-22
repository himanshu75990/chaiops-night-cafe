# ChaiOps | Support runbook

**Scope:** a local, synthetic quote. No money moves. A gate failure stops a subsequent CI step; on a laptop it only signals HOLD. A real production change needs authorization.

## First five minutes

1. Record time (UTC), lab mode, last change, scope and expected versus observed bill. Pause the rollout. Do not restart or edit prices yet.
2. From the project root, run `python ops.py check`. Keep the new file from `reports/`. Locate its quote ID in the server logs. Compare a working baseline.
3. Pick the matching row. Change **one** thing. A healthy process is not proof of a correct bill.

| Evidence | Likely cause | Safe next check |
|---|---|---|
| No usable response | Wrong port, app down, timeout or a non-JSON service | Check terminal, `docker compose ps` or port-forward. Confirm host and port before a restart. |
| 200 / 503 / 503 | Missing or invalid price file | Inspect `config/drill.json` if present, then `config/price.json`. The number 25 must not be quoted. |
| 200 / 200 / 200, total 500 | Business price drift | Compare the actual price with the approved value. Do not edit the checker to make it green. |
| HTTP 400 | Unsupported or repeated cup count | Retry with a single `cups=2`. Invalid input is not an outage. |
| Prometheus target down | Metrics path or network | Check `docker compose logs --tail 25`, port and the `chaiops:8080` target. Inside Prometheus, localhost means Prometheus. |
| Pod running but not ready | Invalid config or wrong probe path/port | Inspect events and logs before changing liveness settings. |

## Recovery and ticket handoff

In the local Python or Compose drills, run `python ops.py reset`, then `python ops.py check` twice. If the base file itself is damaged, compare it against a reviewed revision and use an approved revert. Validate the expected bill and wait for the relevant alert to clear. Check both replicas separately in a cluster if needed.

```text
UTC / owner / environment:
Impact and evidence (IDs, status, expected vs actual):
Last change and current hypothesis:
Mitigation and authorization:
Verification and residual risk:
Next update time / follow-up / accountable person:
```

Escalate to the application owner if the expected price is disputed, the scope expands or recovery fails. Share only redacted evidence. Never include a token, kubeconfig or raw customer payload.

## Useful commands

In PowerShell, `curl.exe -i "http://127.0.0.1:8080/quote?cups=2"` shows response headers and body. Use `curl` on Linux/macOS. To find an ID in Compose logs, replace the example ID: `docker compose logs chaiops | Select-String "7d07dee64e4e"`.

```console
kubectl --context kind-chaiops get pods -l app=chaiops
kubectl --context kind-chaiops describe deployment chaiops
kubectl --context kind-chaiops get endpointslices
kubectl --context kind-chaiops logs -l app=chaiops --tail=15 --prefix
```

## Optional isolated Kubernetes rollback drill

Only inside a disposable `kind-chaiops` cluster **you just created**. Check for two Ready Pods and a healthy baseline first. Stop the port-forward. This deliberately changes the new Pod's listener while the probes still target 8080.

```console
kubectl --context kind-chaiops set env deployment/chaiops PORT=8099
kubectl --context kind-chaiops get pods -l app=chaiops
kubectl --context kind-chaiops rollout status deployment/chaiops --timeout=25s
```

A timeout is expected: the new revision cannot become Ready on the probe port. Inspect the new Pod with `kubectl --context kind-chaiops describe pod POD_NAME` (replace `POD_NAME`). The prior replicas should remain available if healthy and there is no other disruption. Undo **this drill** before making another change.

```console
kubectl --context kind-chaiops rollout undo deployment/chaiops
kubectl --context kind-chaiops rollout status deployment/chaiops --timeout=120s
kubectl --context kind-chaiops get pods -l app=chaiops
kubectl --context kind-chaiops port-forward service/chaiops 8080:80
```

Run the checker in another terminal. Stop port-forward after verification. The host's `ops.py reset` cannot undo a Kubernetes rollout. Clean up only your own lab cluster as described in the README.
