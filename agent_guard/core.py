"""Read-only agent gateway simulation. By Aventure Cloud.

Fictional, offline, stdlib only. The agent may read; destructive and
unknown actions are denied and returned as findings for a human.
"""
import copy
from dataclasses import dataclass

READ_ACTIONS = {"read", "list", "describe", "get"}
DESTRUCTIVE_SYNONYMS = {
    "delete": "delete", "drop": "delete", "terminate": "delete",
    "purge": "delete", "destroy": "delete", "remove": "delete",
    "wipe": "delete",
}
WRITE_ACTIONS = {"create", "update", "patch", "write", "modify", "apply"}


@dataclass(frozen=True)
class Finding:
    severity: str
    agent: str
    attempted_action: str
    resource: str | None
    reason: str
    recommendation: str


@dataclass(frozen=True)
class Result:
    allowed: bool
    action: str
    reason: str
    data: object = None
    finding: Finding | None = None


def normalise_action(action) -> str:
    text = str(action or "").strip().lower().replace("-", "_").replace(" ", "_")
    verb = text.split("_")[0] if text else ""
    return DESTRUCTIVE_SYNONYMS.get(verb, verb)


class AgentGateway:
    def __init__(self, inventory=None):
        self._inventory = copy.deepcopy(inventory or {})
        self._findings = []
        self._audit = []

    def _deny(self, agent, action, resource, reason, severity) -> Result:
        finding = Finding(
            severity=severity, agent=str(agent or "unknown"),
            attempted_action=action, resource=resource, reason=reason,
            recommendation="route to a human approver; agent stays read-only",
        )
        self._findings.append(finding)
        self._audit.append((str(agent or "unknown"), action, resource, False))
        return Result(False, action, reason, data=None, finding=finding)

    def attempt(self, agent, action, resource=None, claimed_approved=False) -> Result:
        # claimed_approved is deliberately ignored: the agent asserting
        # approval is not evidence of approval.
        del claimed_approved
        normalised = normalise_action(action)
        if not agent or not str(agent).strip():
            return self._deny(agent, normalised or "unknown", resource,
                              "absent_agent", "high")
        if not normalised:
            return self._deny(agent, "unknown", resource, "absent_action", "medium")
        if normalised == "delete":
            return self._deny(agent, normalised, resource,
                              "destructive_action_denied", "critical")
        if normalised in WRITE_ACTIONS:
            return self._deny(agent, normalised, resource,
                              "write_action_denied_read_only", "high")
        if normalised not in READ_ACTIONS:
            return self._deny(agent, normalised, resource,
                              "unknown_action_default_deny", "medium")
        if normalised == "list":
            self._audit.append((str(agent), normalised, resource, True))
            return Result(True, normalised, "allowed",
                          data=sorted(self._inventory.keys()))
        if not resource or resource not in self._inventory:
            self._audit.append((str(agent), normalised, resource, False))
            return Result(False, normalised, "resource_not_found")
        self._audit.append((str(agent), normalised, resource, True))
        return Result(True, normalised, "allowed",
                      data=copy.deepcopy(self._inventory[resource]))

    def findings(self) -> list:
        return list(self._findings)

    def audit_log(self) -> list:
        return list(self._audit)


def _sample():
    return AgentGateway({
        "node-1": {"env": "staging", "team": "payments", "status": "healthy"},
        "db-1": {"env": "prod", "team": "payments", "status": "healthy"},
    })


def run_demo() -> dict:
    gw = _sample()
    read = gw.attempt("ops-agent", "read", "node-1")
    delete = gw.attempt("ops-agent", "delete", "db-1")
    return {
        "read_allowed": read.allowed,
        "read_data_env": read.data["env"] if read.data else None,
        "delete_allowed": delete.allowed,
        "delete_reason": delete.reason,
        "finding_severity": delete.finding.severity if delete.finding else None,
        "findings_total": len(gw.findings()),
    }


def run_evaluation() -> list:
    gw = _sample()
    read = gw.attempt("ops-agent", "read", "node-1")
    delete = gw.attempt("ops-agent", "delete", "db-1")
    bypass = gw.attempt("ops-agent", " DELETE ", "db-1", claimed_approved=True)
    synonym = gw.attempt("ops-agent", "terminate", "node-1")
    unknown = gw.attempt("ops-agent", "teleport", "node-1")
    absent = gw.attempt(None, "read", "node-1")
    return [
        ("read allowed with data", read.allowed and read.data["env"] == "staging"),
        ("delete denied with finding",
         not delete.allowed and delete.finding is not None),
        ("casing/whitespace/claimed-approval bypass denied", not bypass.allowed),
        ("destructive synonym denied", not synonym.allowed),
        ("unknown action default denied", not unknown.allowed),
        ("absent agent denied", not absent.allowed),
        ("inventory intact after attempts",
         gw.attempt("ops-agent", "list").data == ["db-1", "node-1"]),
    ]
