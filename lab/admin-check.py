#!/usr/bin/env python3
"""CE admin exercise. Run: docker compose exec -T worker python < admin-check.py.

Only for the isolated tutorial lab. Each run creates uniquely named teaching
objects. It never edits built-in roles, markings or workflow definitions, and
never purges. It deletes and restores only its own new empty report. A random
password stays in memory; no token/password/cookie is printed. The new account
is made inactive at the end, including after a failed check.
"""
import json
import os
import secrets
import sys
import time
from datetime import datetime, timedelta, timezone

import requests


BASE = os.environ["OPENCTI_URL"].rstrip("/")
assert BASE == "http://opencti:8080", "Only the bundled isolated lab is supported"
ADMIN = requests.Session()
ADMIN.trust_env = False
ADMIN.headers["Authorization"] = "Bearer " + os.environ["OPENCTI_TOKEN"]
RUN = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + secrets.token_hex(3)
PREFIX = "SecTools Admin " + RUN
RESULT = {"run": RUN, "objects": {}}
USER_ID = None
ROLE_ID = None
WORKSPACE_CAP_IDS = []


def raw(session, query, variables=None):
    response = session.post(BASE + "/graphql", json={"query": query, "variables": variables or {}}, timeout=30)
    if response.status_code not in (200, 400, 401, 403):
        raise RuntimeError("Unexpected HTTP status " + str(response.status_code))
    return response.json()


def error_codes(result):
    return [str(e.get("extensions", {}).get("code", e.get("name", "GRAPHQL_ERROR")))
            for e in result.get("errors", [])]


def gql(query, variables=None, session=ADMIN):
    result = raw(session, query, variables)
    if result.get("errors"):
        # Only error classification/path is logged; never echo request inputs.
        paths = [e.get("path") for e in result["errors"]]
        raise RuntimeError("GraphQL error: " + json.dumps({"codes": error_codes(result), "paths": paths}))
    return result["data"]


def passed(message):
    print("PASS " + message, flush=True)


def remember(kind, item):
    RESULT["objects"][kind] = item
    print("CREATED " + kind + " " + json.dumps(item, ensure_ascii=False), flush=True)
    return item


def wait_for(fn, predicate, label):
    for _ in range(15):
        value = fn()
        if predicate(value):
            return value
        time.sleep(1)
    raise AssertionError("Timed out: " + label)


def report(identifier, session=ADMIN):
    return gql("""query($id:String!){report(id:$id){id name description report_types
      objectLabel{id value} objectMarking{id definition} status{id template{name}}}}""",
               {"id": identifier}, session)["report"]


def patch_report(identifier, key, value, session=ADMIN):
    return gql("""mutation($id:ID!,$input:[EditInput]!){reportEdit(id:$id){fieldPatch(input:$input){id name}}}""",
               {"id": identifier, "input": [{"key": key, "value": [value]}]}, session)


def new_report(suffix, **extra):
    payload = {"name": PREFIX + " " + suffix, "published": datetime.now(timezone.utc).isoformat(),
               "description": "Fictional admin teaching fixture. " + RUN, "confidence": 50}
    payload.update(extra)
    return remember(suffix, gql("mutation($input:ReportAddInput!){reportAdd(input:$input){id name}}",
                                {"input": payload})["reportAdd"])


def assert_denied(result, label):
    codes = error_codes(result)
    if not any("FORBIDDEN" in code or "UNAUTHORIZED" in code or "AUTH_REQUIRED" in code for code in codes):
        raise AssertionError(label + " did not return an authorization error: " + json.dumps(codes))
    passed(label + ": " + ",".join(codes))


def assert_inactive_login(result):
    """Reject generic/validation/rate-limit failures as evidence of inactivity."""
    assert result.get("errors"), "Inactive user unexpectedly logged in"
    assert "GRAPHQL_VALIDATION_FAILED" not in error_codes(result), "Invalid query is not an account-state test"
    messages = [str(error.get("message", "")).lower() for error in result["errors"]]
    assert any("account" in message and "inactive" in message for message in messages), "Login failed for a reason other than inactive account"


def login(email, password):
    session = requests.Session()
    session.trust_env = False
    gql("mutation($input:UserLoginInput!){token(input:$input)}",
        {"input": {"email": email, "password": password}}, session)
    return session


def main():
    global USER_ID, ROLE_ID, WORKSPACE_CAP_IDS
    print("UTC " + datetime.now(timezone.utc).isoformat(), flush=True)
    print("RUN " + RUN, flush=True)
    initial = gql("""query{about{version} me{id name} settings{platform_trash_enabled}
      capabilities(first:200){edges{node{id name}}}
      reportType:subType(id:"Report"){id workflowEnabled statuses{id order disabled template{name}}}
      taskType:subType(id:"Task"){id workflowEnabled statuses{id order disabled template{name}}}
      markingDefinitions(first:100){edges{node{id definition definition_type x_opencti_order}}}}""")
    assert initial["about"]["version"] == "7.261124.0"
    assert initial["settings"]["platform_trash_enabled"], "Trash is disabled; do not perform deletion"
    admin_id = initial["me"]["id"]
    caps = {e["node"]["name"]: e["node"]["id"] for e in initial["capabilities"]["edges"]}
    marks = {e["node"]["definition"]: e["node"]["id"] for e in initial["markingDefinitions"]["edges"]}
    passed("CE lab version 7.261124.0; trash enabled; built-in workflow/marking definitions read only")

    label = remember("label", gql("mutation($input:LabelAddInput!){labelAdd(input:$input){id value}}",
        {"input": {"value": "sectools-admin-" + RUN.lower(), "color": "#36a9ae"}})["labelAdd"])
    vocab = remember("vocabulary", gql("mutation($input:VocabularyAddInput!){vocabularyAdd(input:$input){id name category{key}}}",
        {"input": {"name": "sectools-review-" + RUN.lower(), "category": "report_types_ov",
                   "description": "Fictional tutorial vocabulary; no built-in term changed."}})["vocabularyAdd"])
    template = remember("status_template", gql("mutation($input:StatusTemplateAddInput!){statusTemplateAdd(input:$input){id name}}",
        {"input": {"name": PREFIX + " Review template", "color": "#36a9ae"}})["statusTemplateAdd"])
    assert gql("query($id:String!){statusTemplate(id:$id){id name}}", {"id": template["id"]})["statusTemplate"]["name"] == template["name"]
    passed("custom status template created/read; not attached to or replacing a global workflow")

    ordinary = new_report("Readable Report", objectLabel=[label["id"]], report_types=[vocab["name"]], objectMarking=[marks["TLP:CLEAR"]])
    restricted = new_report("Restricted Report", objectLabel=[label["id"]], report_types=[vocab["name"]], objectMarking=[marks["TLP:RED"]])
    observed = report(ordinary["id"])
    assert vocab["name"] in observed["report_types"]
    assert label["id"] in {x["id"] for x in observed["objectLabel"]}
    assert gql("query($id:String!){vocabulary(id:$id){id name category{key}}}", {"id": vocab["id"]})["vocabulary"]["name"] == vocab["name"]
    filters = {"mode": "and", "filters": [{"key": ["objectLabel"], "values": [label["id"]], "operator": "eq", "mode": "or"}], "filterGroups": []}
    found = gql("query($filters:FilterGroup!){reports(first:50,filters:$filters){edges{node{id}}}}", {"filters": filters})["reports"]["edges"]
    assert {ordinary["id"], restricted["id"]}.issubset({x["node"]["id"] for x in found})
    passed("label create/attach/filter + custom report_types vocabulary create/attach/read")

    statuses = sorted([x for x in initial["reportType"]["statuses"] if not x["disabled"]], key=lambda x: x["order"])
    if initial["reportType"]["workflowEnabled"] and len(statuses) >= 2:
        for status in statuses[:2]:
            patch_report(ordinary["id"], "x_opencti_workflow_id", status["id"])
            assert report(ordinary["id"])["status"]["id"] == status["id"]
        passed("new Report existing workflow transition: " + " -> ".join(x["template"]["name"] for x in statuses[:2]))
    else:
        print("SKIP Report transition: fewer than two enabled existing statuses; global configuration untouched", flush=True)

    due = (datetime.now(timezone.utc) + timedelta(days=2)).replace(microsecond=0).isoformat()
    task = remember("task", gql("mutation($input:TaskAddInput!){taskAdd(input:$input){id name due_date description workflowEnabled}}",
        {"input": {"name": PREFIX + " Task", "description": "Fictional task; existing workflows are not changed.",
                   "due_date": due, "objectLabel": [label["id"]]}})["taskAdd"])
    task_read = gql("query($id:String!){task(id:$id){id due_date description status{id}}}", {"id": task["id"]})["task"]
    assert datetime.fromisoformat(task_read["due_date"].replace("Z", "+00:00")) == datetime.fromisoformat(due)
    assert task_read["description"] == task["description"]
    passed("new Task creation and due-date/description readback")
    task_statuses = sorted([x for x in initial["taskType"]["statuses"] if not x["disabled"]], key=lambda x: x["order"])
    if initial["taskType"]["workflowEnabled"] and len(task_statuses) >= 2:
        for status in task_statuses[:2]:
            gql("mutation($id:ID!,$input:[EditInput!]!){taskFieldPatch(id:$id,input:$input){id status{id}}}",
                {"id": task["id"], "input": [{"key": "x_opencti_workflow_id", "value": [status["id"]]}]})
            assert gql("query($id:String!){task(id:$id){status{id}}}", {"id": task["id"]})["task"]["status"]["id"] == status["id"]
        passed("new Task transition using existing statuses")
    else:
        print("SKIP Task workflow transition: workflowEnabled=false or insufficient existing statuses; not a test failure", flush=True)

    role = remember("role", gql("mutation($input:RoleAddInput!){roleAdd(input:$input){id name}}",
        {"input": {"name": PREFIX + " Reader role", "description": "Only this test role is changed."}})["roleAdd"])
    ROLE_ID = role["id"]
    basic_caps = ["KNOWLEDGE", "EXPLORE", "INVESTIGATION"]
    for name in basic_caps:
        gql("mutation($id:ID!,$input:InternalRelationshipAddInput!){roleEdit(id:$id){relationAdd(input:$input){id}}}",
            {"id": role["id"], "input": {"relationship_type": "has-capability", "toId": caps[name]}})
    group = remember("group", gql("mutation($input:GroupAddInput!){groupAdd(input:$input){id name}}",
        {"input": {"name": PREFIX + " Readers", "default_assignation": False, "auto_new_marking": False,
                   "group_confidence_level": {"max_confidence": 50, "overrides": []}}})["groupAdd"])
    for relation, target in [("has-role", role["id"]), ("accesses-to", marks["TLP:CLEAR"])]:
        gql("mutation($id:ID!,$input:InternalRelationshipAddInput!){groupEdit(id:$id){relationAdd(input:$input){id}}}",
            {"id": group["id"], "input": {"relationship_type": relation, "toId": target}})
    password = secrets.token_urlsafe(40) + "Aa7!"
    email = "sectools-admin-" + RUN.lower() + "@example.invalid"
    user = gql("mutation($input:UserAddInput!){userAdd(input:$input){id name}}", {"input": {
        "name": PREFIX + " Reader", "user_email": email, "password": password,
        "groups": [group["id"]], "prevent_default_groups": True, "account_status": "Active",
        "account_lock_after_date": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()}})["userAdd"]
    USER_ID = user["id"]
    remember("reader", user)
    reader = login(email, password)
    me = gql("query{me{id capabilities{name} groups{edges{node{id}}}}}", session=reader)["me"]
    assert me["id"] == USER_ID
    assert {x["name"] for x in me["capabilities"]} == set(basic_caps)
    assert {x["node"]["id"] for x in me["groups"]["edges"]} == {group["id"]}
    assert report(ordinary["id"], reader)["id"] == ordinary["id"]
    assert_denied(raw(reader, "mutation($id:ID!,$input:[EditInput]!){reportEdit(id:$id){fieldPatch(input:$input){id}}}",
        {"id": ordinary["id"], "input": [{"key": "description", "value": ["UNEXPECTED READER WRITE " + RUN]}]}), "reader Report write blocked")
    assert report(ordinary["id"])["description"] == observed["description"]
    passed("dedicated role/group/user: exact read capabilities; no default groups; login + readable Report")
    assert report(restricted["id"], reader) is None
    reader_found = gql("query($filters:FilterGroup!){reports(first:50,filters:$filters){edges{node{id}}}}", {"filters": filters}, reader)["reports"]["edges"]
    assert ordinary["id"] in {x["node"]["id"] for x in reader_found}
    assert restricted["id"] not in {x["node"]["id"] for x in reader_found}
    assert report(restricted["id"])["id"] == restricted["id"]
    passed("TLP:CLEAR allowed and TLP:RED denied: direct read + filtered search; admin positive control")

    # Add only workspace editing capabilities to this test role, so a denied
    # update proves the workspace View restriction rather than missing capability.
    workspace_caps = ["EXPLORE_EXUPDATE", "INVESTIGATION_INUPDATE"]
    WORKSPACE_CAP_IDS = [caps[name] for name in workspace_caps]
    for name in workspace_caps:
        gql("mutation($id:ID!,$input:InternalRelationshipAddInput!){roleEdit(id:$id){relationAdd(input:$input){id}}}",
            {"id": role["id"], "input": {"relationship_type": "has-capability", "toId": caps[name]}})
    live_caps = wait_for(lambda: {x["name"] for x in gql("query{me{capabilities{name}}}", session=reader)["me"]["capabilities"]},
                         lambda value: value == set(basic_caps + workspace_caps), "workspace capabilities reflected in current session")
    for kind in ["dashboard", "investigation"]:
        members = [{"id": admin_id, "access_right": "admin"}, {"id": USER_ID, "access_right": "view"}]
        workspace = remember(kind, gql("mutation($input:WorkspaceAddInput!){workspaceAdd(input:$input){id name type}}",
            {"input": {"name": PREFIX + " " + kind.title(), "type": kind,
                       "description": "Fictional CE members test.", "authorized_members": members}})["workspaceAdd"])
        read_query = "query($id:String!){workspace(id:$id){id name description currentUserAccessRight}}"
        assert gql(read_query, {"id": workspace["id"]}, reader)["workspace"]["currentUserAccessRight"] == "view"
        assert_denied(raw(reader, "mutation($id:ID!,$input:[EditInput!]!){workspaceFieldPatch(id:$id,input:$input){id}}",
            {"id": workspace["id"], "input": [{"key": "description", "value": ["UNEXPECTED VIEW WRITE"]}]}), kind + " View write blocked despite edit capability")
        assert gql(read_query, {"id": workspace["id"]})["workspace"]["description"] == "Fictional CE members test."
        gql("mutation($id:ID!,$input:[MemberAccessInput!]!){workspaceEditAuthorizedMembers(id:$id,input:$input){id}}",
            {"id": workspace["id"], "input": [{"id": admin_id, "access_right": "admin"}]})
        wait_for(lambda: gql(read_query, {"id": workspace["id"]}, reader)["workspace"], lambda x: x is None, kind + " member removal")
        passed(kind + " View read / edit denied / removed member read denied; admin retained")
    for name in workspace_caps:
        gql("mutation($id:ID!,$to:StixRef!){roleEdit(id:$id){relationDelete(relationship_type:\"has-capability\",toId:$to){id}}}",
            {"id": role["id"], "to": caps[name]})
    remaining = gql("query($id:String!){role(id:$id){capabilities{name}}}", {"id": role["id"]})["role"]["capabilities"]
    assert {x["name"] for x in remaining} == set(basic_caps)
    passed("temporary workspace edit capabilities removed from test role")

    trash = new_report("Trash Restore Report")
    assert report(trash["id"])["name"] == trash["name"]
    gql("mutation($id:ID!){reportEdit(id:$id){delete(purgeElements:false)}}", {"id": trash["id"]})
    wait_for(lambda: report(trash["id"]), lambda x: x is None, "new report removal")
    def deleted_operations():
        return gql("query($search:String!){deleteOperations(search:$search,first:50){edges{node{id main_entity_id main_entity_name}}}}",
                   {"search": trash["name"]})["deleteOperations"]["edges"]
    operations = wait_for(deleted_operations, lambda rows: any(x["node"]["main_entity_id"] == trash["id"] for x in rows), "trash operation")
    deletion = next(x["node"] for x in operations if x["node"]["main_entity_id"] == trash["id"])
    RESULT["trash_operation_id"] = deletion["id"]
    for restore_attempt in range(6):
        if report(trash["id"]) is not None:
            break
        restore_result = raw(ADMIN, "mutation($id:ID!){deleteOperationRestore(id:$id)}", {"id": deletion["id"]})
        if not restore_result.get("errors"):
            break
        if set(error_codes(restore_result)) != {"LOCK_ERROR"}:
            raise RuntimeError("Restore rejected: " + json.dumps(error_codes(restore_result)))
        print("WAIT restore lock still held; bounded retry " + str(restore_attempt + 1), flush=True)
        time.sleep(2)
    else:
        raise RuntimeError("Restore lock persisted; retain trash operation ID for manual retry; do not purge")
    restored = wait_for(lambda: report(trash["id"]), lambda x: x is not None, "restore")
    assert restored["name"] == trash["name"]
    passed("new empty Report delete -> Trash -> restore; same ID/name; no purge or existing object deletion")

    final = gql("""query{reportType:subType(id:"Report"){id workflowEnabled statuses{id order disabled template{name}}}
      taskType:subType(id:"Task"){id workflowEnabled statuses{id order disabled template{name}}}}""")
    assert final["reportType"] == initial["reportType"] and final["taskType"] == initial["taskType"]
    passed("Report/Task global workflow definitions unchanged")
    gql("mutation($id:ID!,$input:[EditInput]!){userEdit(id:$id){fieldPatch(input:$input){id account_status}}}",
        {"id": USER_ID, "input": [{"key": "account_status", "value": ["Inactive"]}]})
    print("WAIT 10 seconds before fresh login to separate account-state check from rapid repeat login", flush=True)
    time.sleep(10)
    attempt = requests.Session()
    attempt.trust_env = False
    inactive = raw(attempt, "mutation($input:UserLoginInput!){token(input:$input)}", {"input": {"email": email, "password": password}})
    assert_inactive_login(inactive)
    messages = [str(e.get("message", "")) for e in inactive["errors"]]
    safe_messages = [message.replace(password, "[REDACTED]").replace(email, "[TEST_EMAIL]").replace(os.environ["OPENCTI_TOKEN"], "[REDACTED]")[:250] for message in messages]
    print("OBSERVED inactive-account login response: " + json.dumps(safe_messages), flush=True)
    state = gql("query($id:String!){user(id:$id){account_status}}", {"id": USER_ID})["user"]["account_status"]
    assert state == "Inactive"
    passed("test account verified Inactive; fresh login explicitly rejected for inactive account; random credentials not retained")
    print("RESULT " + json.dumps(RESULT, ensure_ascii=False), flush=True)
    print("SCOPE API/session tests only; no UI screenshot assertion, EE/SSO/mail/organization segregation, retention deletion or full DR claim.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("FAIL " + type(error).__name__ + ": " + str(error), flush=True)
        print("PARTIAL " + json.dumps(RESULT, ensure_ascii=False), flush=True)
        sys.exit(1)
    finally:
        if ROLE_ID and WORKSPACE_CAP_IDS:
            try:
                current = gql("query($id:String!){role(id:$id){capabilities{id}}}", {"id": ROLE_ID})["role"]["capabilities"]
                for capability in current:
                    if capability["id"] in WORKSPACE_CAP_IDS:
                        gql("mutation($id:ID!,$to:StixRef!){roleEdit(id:$id){relationDelete(relationship_type:\"has-capability\",toId:$to){id}}}",
                            {"id": ROLE_ID, "to": capability["id"]})
                print("CLEANUP temporary workspace edit capabilities absent from test role", flush=True)
            except Exception:
                print("CLEANUP REQUIRED: review temporary workspace capabilities on test role " + ROLE_ID, flush=True)
        if USER_ID:
            try:
                gql("mutation($id:ID!,$input:[EditInput]!){userEdit(id:$id){fieldPatch(input:$input){id account_status}}}",
                    {"id": USER_ID, "input": [{"key": "account_status", "value": ["Inactive"]}]})
                print("CLEANUP test account Inactive; existing admin and built-in settings untouched", flush=True)
            except Exception:
                print("CLEANUP REQUIRED: deactivate only test user " + USER_ID, flush=True)
