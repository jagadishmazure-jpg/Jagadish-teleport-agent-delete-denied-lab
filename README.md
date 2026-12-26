# Teleport Agent Delete-Denied Lab

By Aventure Cloud.

> **Fictional, offline simulation.** Every user, host, credential, and
> resource here is invented. This lab simulates one idea inspired by
> identity-based infrastructure access (the problem space Teleport works
> in). It is **not** Teleport, does not use Teleport code or APIs, does not
> connect to any real system, and is **not production software**. Nothing
> is deployed.

## Recruiter summary

An AI agent with infrastructure access should be able to look, not destroy: reads return data, deletes are refused and returned as a security finding for a human. This lab simulates that read-only agent gateway, including casing and synonym bypass attempts (DROP, terminate, purge, delete_resource) that must still be denied.

Proof from a real local run: **20 tests pass**, the demo exits 0, and the
evaluation gate prints `EVALUATION GATE: PASS`. These are regression
checks on synthetic scenarios, not real-world performance or security
claims.

## How it works

1. `AgentGateway.attempt` normalises the requested action (case, whitespace, verb prefix, destructive synonyms).
2. Read/list/describe return copies of fictional inventory data; every write or unknown action is denied by default.
3. Each denial produces a `Finding` (severity, attempted action, resource, recommendation) and an audit-log entry.

## Security gates tested (bypass / reject / absent)

- Delete denied and a finding returned; read allowed and data returned.
- Bypass spellings denied: ' DELETE ', 'Delete_Resource', drop/terminate/purge/destroy/remove.
- Unknown action denied by default; absent agent and absent action denied with findings.
- Claimed approval flag from the agent is ignored.
- Write actions (create/update/patch) denied as read-only policy, lower severity than delete.
- Returned read data is a copy; mutating it cannot corrupt the inventory.

Every gate is tested three ways where it applies: the allowed path, a
rejected path, an absent/missing input path, and a bypass attempt (for
example tampering, casing tricks, self-approval, or a claimed approval
flag that the code deliberately ignores).

## How to run

Offline, Python standard library only, no network, no deployment:

```bash
python3 -m pytest -q                 # 20 tests
python3 scripts/demo.py              # end-to-end fictional scenario
python3 scripts/evaluation_gate.py   # prints EVALUATION GATE: PASS
```

Requires Python 3.11+ and pytest for the tests. The lab code itself has
zero third-party dependencies.

## Honest limits

- Simulation, not production: in-memory state only, no persistence, no
  network, no real cryptography, no real identity provider.
- A verb blocklist is a teaching model; a real gateway enforces identity-based roles at the resource, so the agent never holds delete permission in the first place.
- A green test suite here proves the simulated rules behave as written;
  it does not prove any real deployment is secure.

## Built vs planned

| Item | Status |
| --- | --- |
| Simulated core logic with fail-closed gates | Built |
| 20 tests (allowed / reject / absent / bypass) | Built |
| Demo script and evaluation gate script | Built |
| Real Teleport / IdP / cloud integration | Planned, not built |
| Persistence, networking, production hardening | Planned, not built |
