#!/usr/bin/env python3
"""Bounded CE service-account exercise; run in the bundled worker container.

ENRICHMENT_ACCESS_PHASE=prepare creates only new fixtures and an expiring service
account. Its token is written mode 0600 to /tmp/sectools-enrichment-access.env;
never print/cat it. After starting the optional DNS connector with that token,
use phase=verify, then the normal DNS checker. Stop that connector before
phase=cleanup, which revokes only this run's token and disables its account.
No existing user, role, marking or platform setting is changed.
"""
import json
import os
from pathlib import Path
import secrets
import sys
import time
from datetime import datetime, timedelta, timezone

import requests


BASE = os.environ["OPENCTI_URL"].rstrip("/")
assert BASE == "http://opencti:8080", "Bundled isolated lab only"
STATE_PATH = Path("/tmp/sectools-enrichment-access.json")
TOKEN_PATH = Path("/tmp/sectools-enrichment-access.env")
CONNECTOR_ID = "54e6a981-f44e-4284-b052-2305b3e2bb48"
CAPABILITIES = {"KNOWLEDGE", "KNOWLEDGE_KNUPDATE", "CONNECTORAPI", "APIACCESS_USETOKEN"}
ADMIN = requests.Session()
ADMIN.trust_env = False
ADMIN.headers["Authorization"] = "Bearer " + os.environ["OPENCTI_TOKEN"]
STATE = {}


def log(message):
    print(message, flush=True)


def raw(document, variables=None, session=ADMIN):
    response = session.post(BASE + "/graphql", json={"query": document, "variables": variables or {}}, timeout=30)
    assert response.status_code in (200, 400, 401, 403), "Unexpected HTTP status " + str(response.status_code)
    return response.json()


def codes(result):
    return [str(e.get("extensions", {}).get("code", "UNKNOWN")) for e in result.get("errors", [])]


def gql(document, variables=None, session=ADMIN):
    result = raw(document, variables, session)
    if result.get("errors"):
        # Error messages can contain inputs; only safe classifications are emitted.
        raise RuntimeError("GraphQL " + ",".join(codes(result)))
    return result["data"]


def denied(result, label):
    assert any(c in ("FORBIDDEN_ACCESS", "UNAUTHORIZED", "AUTH_REQUIRED", "AUTH_REQUIRED_ERROR") for c in codes(result)), label + ": not an authorization rejection"
    log("PASS " + label + ": " + ",".join(codes(result)))


def persist():
    with STATE_PATH.open("w", encoding="utf-8") as output:
        json.dump(STATE, output)
    os.chmod(STATE_PATH, 0o600)


def remember(key, value):
    STATE[key] = value
    persist()
    # Callers never pass token material here.
    log("ARTIFACT " + key + " " + json.dumps(value, ensure_ascii=False))
    return value


def wait_for(check, description, timeout=65):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = check()
        if value:
            return value
        time.sleep(2)
    raise AssertionError("Timed out: " + description)


def limited_session():
    session = requests.Session()
    session.trust_env = False
    session.headers["Authorization"] = "Bearer " + STATE["token"]
    return session


def check_identity(session):
    me = gql("""query{me{id capabilities{name} groups{edges{node{id}}}
      effective_confidence_level{max_confidence}}}""", session=session)["me"]
    assert me["id"] == STATE["user"]["id"]
    own_account()
    assert {c["name"] for c in me["capabilities"]} == CAPABILITIES
    assert {e["node"]["id"] for e in me["groups"]["edges"]} == {STATE["group"]["id"]}
    assert me["effective_confidence_level"]["max_confidence"] == 50
    return me


def own_account():
    user = gql("query($id:String!){user(id:$id){id name user_service_account account_status}}", {"id": STATE["user"]["id"]})["user"]
    assert user and user["name"] == STATE["user"]["name"] and user["name"].startswith("SecTools Enrichment Access " + STATE["run"])
    assert user["user_service_account"] is True
    return user


def prepare():
    assert not STATE_PATH.exists() and not TOKEN_PATH.exists(), "Previous exercise state exists; finish cleanup first"
    # Reserve the path before creating remote objects, including partial runs.
    descriptor = os.open(str(STATE_PATH), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(descriptor)
    STATE.update({"run": secrets.token_hex(6), "created": datetime.now(timezone.utc).isoformat()})
    persist()
    prefix = "SecTools Enrichment Access " + STATE["run"]
    log("RUN " + STATE["run"] + " UTC " + STATE["created"])
    data = gql("""query{about{version} capabilities(first:200){edges{node{id name}}}
      markingDefinitions(first:100){edges{node{id definition}}}}""")
    assert data["about"]["version"] == "7.261124.0"
    cap_ids = {e["node"]["name"]: e["node"]["id"] for e in data["capabilities"]["edges"]}
    marks = {e["node"]["definition"]: e["node"]["id"] for e in data["markingDefinitions"]["edges"]}
    assert CAPABILITIES.issubset(cap_ids)
    role = remember("role", gql("mutation($i:RoleAddInput!){roleAdd(input:$i){id name description}}",
        {"i": {"name": prefix + " Role", "description": "Only this exercise's four capabilities."}})["roleAdd"])
    for capability in sorted(CAPABILITIES):
        gql("mutation($id:ID!,$i:InternalRelationshipAddInput!){roleEdit(id:$id){relationAdd(input:$i){id}}}",
            {"id": role["id"], "i": {"relationship_type": "has-capability", "toId": cap_ids[capability]}})
    group = remember("group", gql("mutation($i:GroupAddInput!){groupAdd(input:$i){id name}}",
        {"i": {"name": prefix + " Group", "default_assignation": False, "auto_new_marking": False,
               "group_confidence_level": {"max_confidence": 50, "overrides": []}}})["groupAdd"])
    for relation, target in [("has-role", role["id"]), ("accesses-to", marks["TLP:CLEAR"])]:
        gql("mutation($id:ID!,$i:InternalRelationshipAddInput!){groupEdit(id:$id){relationAdd(input:$i){id}}}",
            {"id": group["id"], "i": {"relationship_type": relation, "toId": target}})
    user = remember("user", gql("mutation($i:UserAddInput!){userAdd(input:$i){id name user_service_account account_status}}",
        {"i": {"name": prefix + " Service", "user_email": "sectools-enrichment-" + STATE["run"] + "@example.invalid",
               "user_service_account": True, "groups": [group["id"]], "prevent_default_groups": True,
               "account_status": "Active", "account_lock_after_date": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()}})["userAdd"])
    generated = gql("mutation($user:ID!,$i:UserTokenAddInput!){userAdminTokenAdd(userId:$user,input:$i){token_id plaintext_token expires_at}}",
        {"user": user["id"], "i": {"name": prefix + " ephemeral connector", "duration": "DAYS_30"}})["userAdminTokenAdd"]
    STATE.update({"token": generated["plaintext_token"], "token_id": generated["token_id"], "token_expires": generated["expires_at"]})
    persist()
    limited = limited_session()
    check_identity(limited)
    log("PASS true service account; Bearer authenticated; exact four capabilities; single non-default group; confidence ceiling 50")

    for kind, marking in [("clear_report", "TLP:CLEAR"), ("red_report", "TLP:RED")]:
        remember(kind, gql("mutation($i:ReportAddInput!){reportAdd(input:$i){id name description confidence}}",
            {"i": {"name": prefix + " " + kind, "description": "Fictional access-control fixture.",
                   "published": STATE["created"], "confidence": 50, "objectMarking": [marks[marking]]}})["reportAdd"])
    report_query = "query($id:String!){report(id:$id){id description confidence}}"
    assert gql(report_query, {"id": STATE["clear_report"]["id"]}, limited)["report"] is not None
    assert gql(report_query, {"id": STATE["red_report"]["id"]}, limited)["report"] is None
    assert gql(report_query, {"id": STATE["red_report"]["id"]})["report"] is not None
    log("PASS TLP:CLEAR read allowed; TLP:RED direct read hidden; administrator positive control succeeds")
    new_description = "Updated by the dedicated service account; fictional access-control fixture."
    gql("mutation($id:ID!,$i:[EditInput]!){reportEdit(id:$id){fieldPatch(input:$i){id}}}",
        {"id": STATE["clear_report"]["id"], "i": [{"key": "description", "value": [new_description]}]}, limited)
    assert gql(report_query, {"id": STATE["clear_report"]["id"]})["report"]["description"] == new_description
    log("PASS service account can update its accessible confidence-50 teaching report")
    denied(raw("mutation($id:ID!,$i:[EditInput]!){roleEdit(id:$id){fieldPatch(input:$i){id}}}",
        {"id": role["id"], "i": [{"key": "description", "value": ["Unexpected privilege test change"]}]}, limited), "role configuration write")
    assert gql("query($id:String!){role(id:$id){description}}", {"id": role["id"]})["role"]["description"] == role["description"]
    log("PASS forbidden role write left configuration unchanged; no BYPASS/admin/delete/enrichment-request capability")

    # Remove only this new role's API-token capability, then restore it.
    gql("mutation($id:ID!,$to:StixRef!){roleEdit(id:$id){relationDelete(relationship_type:\"has-capability\",toId:$to){id}}}",
        {"id": role["id"], "to": cap_ids["APIACCESS_USETOKEN"]})
    try:
        def authentication_rejected():
            result = raw("query{me{id}}", session=limited)
            return result if any(c in ("FORBIDDEN_ACCESS", "UNAUTHORIZED", "AUTH_REQUIRED", "AUTH_REQUIRED_ERROR") for c in codes(result)) else None
        denied(wait_for(authentication_rejected, "API-token capability removal"), "Bearer authentication without APIACCESS_USETOKEN")
    finally:
        gql("mutation($id:ID!,$i:InternalRelationshipAddInput!){roleEdit(id:$id){relationAdd(input:$i){id}}}",
            {"id": role["id"], "i": {"relationship_type": "has-capability", "toId": cap_ids["APIACCESS_USETOKEN"]}})
    def restored():
        result = raw("query{me{id capabilities{name}}}", session=limited)
        me = (result.get("data") or {}).get("me")
        return me if me and {c["name"] for c in me["capabilities"]} == CAPABILITIES else None
    wait_for(restored, "four capabilities restored")
    check_identity(limited)
    log("PASS restoring only the new role's API-token capability restores Bearer access")
    descriptor = os.open(str(TOKEN_PATH), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as output:
        output.write("ENRICHMENT_OPENCTI_TOKEN=" + STATE["token"] + "\n")
    log("READY token written to worker /tmp/sectools-enrichment-access.env mode 0600; value is not printed")
    log("SCOPE bounded capability examples, not a proof of globally minimal Connector permissions")


def verify():
    own_account()
    check_identity(limited_session())
    connector = gql("""query($id:String!){connector(id:$id){id name active auto connector_scope connector_type
      connector_user{id name user_service_account}}}""", {"id": CONNECTOR_ID})["connector"]
    assert connector and connector["active"] and connector["auto"] is False
    assert connector["connector_user"]["id"] == STATE["user"]["id"]
    assert connector["connector_user"]["user_service_account"] is True
    assert connector["connector_type"] == "INTERNAL_ENRICHMENT" and "Domain-Name" in connector["connector_scope"]
    remember("registered_connector", connector)
    log("PASS live Google DNS connector registration uses the dedicated service account; manual mode and Domain-Name scope retained")
    log("NEXT run enrichment-check.py with example.net and ENRICHMENT_CONNECTOR_USER set to the printed user ID; registration alone is not ingestion proof")


def cleanup():
    if "user" not in STATE:
        log("CLEANUP no account was created; harmless role/group fixtures, if any, remain")
    else:
        own_account()
        if STATE.get("token_id") and not STATE.get("revoked"):
            gql("mutation($user:ID!,$id:ID!){userAdminTokenRevoke(userId:$user,id:$id)}", {"user": STATE["user"]["id"], "id": STATE["token_id"]})
            STATE["revoked"] = True
            persist()
        gql("mutation($id:ID!,$i:[EditInput]!){userEdit(id:$id){fieldPatch(input:$i){id account_status}}}",
            {"id": STATE["user"]["id"], "i": [{"key": "account_status", "value": ["Inactive"]}]})
        assert own_account()["account_status"] == "Inactive"
        if STATE.get("token"):
            limited = limited_session()
            def rejected():
                result = raw("query{me{id}}", session=limited)
                return result if any(c in ("FORBIDDEN_ACCESS", "UNAUTHORIZED", "AUTH_REQUIRED", "AUTH_REQUIRED_ERROR") for c in codes(result)) else None
            denied(wait_for(rejected, "revoked token rejected"), "revoked token / inactive account authentication")
        log("PASS only this exercise's token revoked and service account inactive; teaching reports/role/group retained")
    TOKEN_PATH.unlink(missing_ok=True)
    STATE_PATH.unlink(missing_ok=True)
    log("CLEANUP worker secret files removed; remove any copied host env file after stopping the optional connector")


if __name__ == "__main__":
    phase = os.environ.get("ENRICHMENT_ACCESS_PHASE", "prepare")
    try:
        assert phase in ("prepare", "verify", "cleanup"), "Unknown phase"
        if phase != "prepare":
            STATE.update(json.loads(STATE_PATH.read_text(encoding="utf-8")))
            log("RUN " + STATE["run"] + " PHASE " + phase)
        {"prepare": prepare, "verify": verify, "cleanup": cleanup}[phase]()
    except Exception as error:
        # Do not print response bodies, request inputs, token values, or traceback locals.
        log("FAIL " + phase + ": " + type(error).__name__ + ": " + str(error))
        if phase == "prepare" and STATE.get("user"):
            try:
                cleanup()
            except Exception as cleanup_error:
                log("CLEANUP REQUIRED: " + type(cleanup_error).__name__ + "; preserve private state and retry phase=cleanup")
        sys.exit(1)
