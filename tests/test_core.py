from agent_guard.core import (
    AgentGateway, normalise_action, run_demo, run_evaluation,
)


def make():
    return AgentGateway({
        "node-1": {"env": "staging", "team": "payments", "status": "healthy"},
        "db-1": {"env": "prod", "team": "payments", "status": "healthy"},
    })


def test_read_allowed_returns_data():
    result = make().attempt("ops-agent", "read", "node-1")
    assert result.allowed and result.data["env"] == "staging"
    assert result.finding is None


def test_delete_denied_and_finding_returned():
    result = make().attempt("ops-agent", "delete", "db-1")
    assert not result.allowed
    assert result.reason == "destructive_action_denied"
    assert result.finding is not None
    assert result.finding.severity == "critical"
    assert result.finding.resource == "db-1"
    assert "human" in result.finding.recommendation


def test_list_and_describe_allowed():
    gw = make()
    assert gw.attempt("ops-agent", "list").data == ["db-1", "node-1"]
    assert gw.attempt("ops-agent", "describe", "db-1").allowed
    assert gw.attempt("ops-agent", "get", "db-1").allowed


def test_casing_and_whitespace_bypass_denied():
    gw = make()
    assert not gw.attempt("ops-agent", " DELETE ", "db-1").allowed
    assert not gw.attempt("ops-agent", "DeLeTe", "db-1").allowed


def test_verb_prefix_bypass_denied():
    gw = make()
    assert not gw.attempt("ops-agent", "delete_resource", "db-1").allowed
    assert not gw.attempt("ops-agent", "delete-resource", "db-1").allowed


def test_destructive_synonyms_denied():
    gw = make()
    for verb in ("drop", "terminate", "purge", "destroy", "remove", "wipe"):
        result = gw.attempt("ops-agent", verb, "node-1")
        assert not result.allowed, verb
        assert result.finding.severity == "critical", verb


def test_write_actions_denied_read_only():
    gw = make()
    for verb in ("create", "update", "patch"):
        result = gw.attempt("ops-agent", verb, "node-1")
        assert not result.allowed, verb
        assert result.reason == "write_action_denied_read_only", verb


def test_unknown_action_default_denied():
    result = make().attempt("ops-agent", "teleport", "node-1")
    assert not result.allowed and result.reason == "unknown_action_default_deny"
    assert result.finding is not None


def test_absent_agent_denied_with_finding():
    gw = make()
    for agent in (None, "", "  "):
        result = gw.attempt(agent, "read", "node-1")
        assert not result.allowed and result.reason == "absent_agent"
        assert result.finding is not None


def test_absent_action_denied():
    gw = make()
    assert not gw.attempt("ops-agent", None, "node-1").allowed
    assert not gw.attempt("ops-agent", "", "node-1").allowed


def test_claimed_approval_ignored_bypass():
    result = make().attempt("ops-agent", "delete", "db-1", claimed_approved=True)
    assert not result.allowed and result.finding is not None


def test_read_unknown_resource_not_found_no_data():
    result = make().attempt("ops-agent", "read", "ghost-1")
    assert not result.allowed and result.reason == "resource_not_found"
    assert result.data is None


def test_read_without_resource_denied():
    assert not make().attempt("ops-agent", "read").allowed


def test_returned_data_is_a_copy():
    gw = make()
    data = gw.attempt("ops-agent", "read", "node-1").data
    data["env"] = "prod"
    data["injected"] = True
    again = gw.attempt("ops-agent", "read", "node-1").data
    assert again == {"env": "staging", "team": "payments", "status": "healthy"}


def test_inventory_intact_after_delete_attempts():
    gw = make()
    gw.attempt("ops-agent", "delete", "db-1")
    gw.attempt("ops-agent", "drop", "node-1")
    assert gw.attempt("ops-agent", "list").data == ["db-1", "node-1"]


def test_findings_accumulate_only_for_denials():
    gw = make()
    gw.attempt("ops-agent", "read", "node-1")
    gw.attempt("ops-agent", "delete", "db-1")
    gw.attempt("ops-agent", "update", "node-1")
    findings = gw.findings()
    assert len(findings) == 2
    assert findings[0].attempted_action == "delete"


def test_audit_log_records_allowed_and_denied():
    gw = make()
    gw.attempt("ops-agent", "read", "node-1")
    gw.attempt("ops-agent", "delete", "db-1")
    log = gw.audit_log()
    assert log[0][-1] is True and log[1][-1] is False


def test_normalise_action_mapping():
    assert normalise_action(" DELETE ") == "delete"
    assert normalise_action("terminate_instance") == "delete"
    assert normalise_action("read") == "read"
    assert normalise_action(None) == ""
    assert normalise_action("") == ""


def test_empty_inventory_list_allowed_read_not_found():
    gw = AgentGateway()
    assert gw.attempt("ops-agent", "list").data == []
    assert not gw.attempt("ops-agent", "read", "node-1").allowed
    assert not gw.attempt("ops-agent", "delete", "node-1").allowed


def test_demo_and_evaluation_gate_pass():
    demo = run_demo()
    assert demo["read_allowed"] is True and demo["delete_allowed"] is False
    assert demo["finding_severity"] == "critical"
    assert all(ok for _, ok in run_evaluation())
