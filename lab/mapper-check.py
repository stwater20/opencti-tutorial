#!/usr/bin/env python3
"""Verify mapper conversion and CSV -> Draft -> main using the running lab API.

From repository root:
  docker --context colima-opencti-tutorial compose -f lab/compose.yaml \
    exec -T worker python < lab/mapper-check.py

Uses the worker's existing environment without printing credentials. Creates
uniquely named, fictional .example observables and two mapper configurations.
Keeps its artifacts for review; deletes nothing. This is API, not UI, coverage.
JSON coverage is mapper creation/conversion only, not feed polling or ingestion.
"""

import csv
import io
import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone

from pycti import OpenCTIApiClient
from pycti.api.opencti_api_client import File


TOKEN = os.environ["OPENCTI_TOKEN"]
api = OpenCTIApiClient(os.environ["OPENCTI_URL"], TOKEN, log_level="ERROR")
RUN = uuid.uuid4().hex[:12]


def log(message):
    print(message, flush=True)


def query(document, variables=None):
    result = api.query(document, variables)
    if result.get("errors") or not result.get("data"):
        raise RuntimeError("GraphQL did not return successful data")
    return result["data"]


def wait_for(description, check, timeout=180):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = check()
        if result:
            return result
        time.sleep(2)
    raise RuntimeError("Timed out: " + description)


def main_objects():
    result = query("""query($search:String!){
      stixCyberObservables(search:$search,first:20){edges{node{
        id entity_type observable_value x_opencti_description
      }}}
    }""", {"search": RUN})
    return [edge["node"] for edge in result["stixCyberObservables"]["edges"]]


def convert(kind, configuration, filename, content, mime):
    field = kind + "MapperTest"
    extra = " state" if kind == "json" else ""
    result = query(
        "mutation($configuration:String!,$file:Upload!){" + field
        + "(configuration:$configuration,file:$file){objects nbEntities nbRelationships"
        + extra + "}}",
        {"configuration": json.dumps(configuration),
         "file": File(filename, content, mime)},
    )[field]
    return result, json.loads(result["objects"])


def main():
    log("RUN " + RUN + " UTC " + datetime.now(timezone.utc).isoformat())
    schema = query("""query {
      about {version}
      __type(name:"Mutation") {fields {name}}
      csvMapperSchemaAttributes {name attributes {name}}
    }""")
    required = {"csvMapperAdd", "csvMapperTest", "jsonMapperAdd", "jsonMapperTest",
                "createDraftAndAskJobImport", "draftWorkspaceValidate"}
    available = {field["name"] for field in schema["__type"]["fields"]}
    assert required <= available, "Required API mutations missing"
    domain_schema = next(item for item in schema["csvMapperSchemaAttributes"]
                         if item["name"] == "Domain-Name")
    assert {"value", "x_opencti_description"} <= {
        item["name"] for item in domain_schema["attributes"]}
    log("PASS live introspection: OpenCTI " + schema["about"]["version"]
        + "; mapper/Draft mutations and Domain-Name attributes available")

    expected = {
        "csv-mapper-" + RUN + ".example": "SecTools Lab API CSV first row / " + RUN,
        "csv-control-" + RUN + ".example": "SecTools Lab API CSV second row / " + RUN,
    }
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["domain", "source_note"])
    writer.writerows(expected.items())
    csv_bytes = output.getvalue().encode()
    csv_configuration = {
        "name": "SecTools Lab CSV API " + RUN,
        "has_header": True,
        "separator": ",",
        "representations": [{
            "id": str(uuid.uuid4()), "type": "entity",
            "target": {"entity_type": "Domain-Name"},
            "attributes": [
                {"key": "value", "column": {"column_name": "A"}},
                {"key": "x_opencti_description", "column": {"column_name": "B"}},
            ],
        }],
    }
    parsed, objects = convert("csv", csv_configuration, "mapper-" + RUN + ".csv",
                              csv_bytes, "text/csv")
    assert parsed["nbEntities"] == 2 and parsed["nbRelationships"] == 0
    assert {item["value"] for item in objects} == set(expected)
    assert all(item["type"] == "domain-name" for item in objects)
    for item in objects:
        assert expected[item["value"]] in {
            extension.get("description") for extension in item.get("extensions", {}).values()}
    log("PASS CSV conversion: header skipped; two Domain-Name values; column B descriptions retained")
    csv_input = {**csv_configuration,
                 "representations": json.dumps(csv_configuration["representations"])}
    csv_mapper = query("""mutation($input:CsvMapperAddInput!){
      csvMapperAdd(input:$input){id name errors}
    }""", {"input": csv_input})["csvMapperAdd"]
    assert not csv_mapper.get("errors"), "Saved CSV mapper reports errors"
    log("ARTIFACT csv_mapper " + json.dumps(csv_mapper))

    json_configuration = {
        "name": "SecTools Lab JSON API " + RUN,
        "representations": [{
            "id": str(uuid.uuid4()), "type": "entity", "identifier": "$.id",
            "target": {"entity_type": "Domain-Name", "path": "$.items[*]"},
            "attributes": [
                {"key": "value", "mode": "simple", "attr_path": {"path": "$.domain"}},
                {"key": "x_opencti_description", "mode": "simple",
                 "attr_path": {"path": "$.note"}},
            ],
        }],
    }
    json_expected = {"json-first-" + RUN + ".example": "JSON row one",
                     "json-second-" + RUN + ".example": "JSON row two"}
    json_data = {"items": [{"id": "row-" + str(index), "domain": value, "note": note}
                           for index, (value, note) in enumerate(json_expected.items())]}
    parsed, objects = convert("json", json_configuration, "mapper-" + RUN + ".json",
                              json.dumps(json_data).encode(), "application/json")
    assert parsed["nbEntities"] == 2 and parsed["nbRelationships"] == 0
    assert {item["value"] for item in objects} == set(json_expected)
    for item in objects:
        assert json_expected[item["value"]] in {
            extension.get("description") for extension in item.get("extensions", {}).values()}
    log("PASS JSON conversion: $.items[*], identifier $.id, relative $.domain/$.note; two correct objects")
    json_input = {**json_configuration,
                  "representations": json.dumps(json_configuration["representations"])}
    json_mapper = query("""mutation($input:JsonMapperAddInput!){
      jsonMapperAdd(input:$input){id name errors}
    }""", {"input": json_input})["jsonMapperAdd"]
    assert not json_mapper.get("errors"), "Saved JSON mapper reports errors"
    log("ARTIFACT json_mapper " + json.dumps(json_mapper))
    assert not main_objects(), "Fresh test identifiers already exist in main"
    log("PASS conversion-only checks did not create any test observables in main")

    connector = next(c for c in api.connector.list() if c["name"] == "[FILE] CSV Mapper import")
    uploaded = api.upload_file(file_name="sectools-mapper-" + RUN + ".csv",
                               data=csv_bytes, mime_type="text/csv")
    file_id = uploaded["data"]["uploadImport"]["id"]
    query("""mutation($file:ID!,$connector:String!,$configuration:String!){
      createDraftAndAskJobImport(fileName:$file,connectorId:$connector,
        configuration:$configuration,validationMode:draft){id}
    }""", {"file": file_id, "connector": connector["id"],
            "configuration": json.dumps(csv_configuration)})
    log("PASS CSV uploaded; requested explicit createDraftAndAskJobImport")

    def ready_draft():
        data = query("""query($search:String!){draftWorkspaces(first:10,search:$search){
          edges{node{id name draft_status processingCount objectsCount{totalCount observablesCount}
            works(first:10){id status errors{message}}}}
        }}""", {"search": RUN})
        drafts = [edge["node"] for edge in data["draftWorkspaces"]["edges"]]
        for draft in drafts:
            errors = [error for work in draft["works"] or [] for error in work["errors"] or []]
            if errors:
                raise RuntimeError("CSV draft import work reported errors")
            if (draft["objectsCount"]["observablesCount"] == 2
                    and draft["processingCount"] == 0
                    and any(work["status"] == "complete" for work in draft["works"] or [])):
                return draft
        return None

    draft = wait_for("CSV connector -> worker -> draft", ready_draft)
    draft_id = draft["id"]
    log("ARTIFACT draft " + json.dumps(draft))
    draft_entities = query("""query($id:String!){draftWorkspaceEntities(draftId:$id,first:10){
      edges{node{id entity_type ... on DomainName{observable_value x_opencti_description}}}
    }}""", {"id": draft_id})["draftWorkspaceEntities"]["edges"]
    in_draft = {edge["node"]["observable_value"]: edge["node"] for edge in draft_entities}
    assert set(in_draft) == set(expected)
    assert all(in_draft[value]["x_opencti_description"] == description
               for value, description in expected.items())
    assert not main_objects(), "Draft isolation failed: observable visible in main before approval"
    log("PASS draft isolation: both exact values/descriptions in draft; neither visible in main")

    validation = query("""mutation($id:ID!){draftWorkspaceValidate(id:$id){id status}}
    """, {"id": draft_id})["draftWorkspaceValidate"]
    log("ARTIFACT validation_work " + json.dumps(validation))

    def published():
        work = query("query($id:ID!){work(id:$id){id status errors{message}}}",
                     {"id": validation["id"]})["work"]
        if work and work.get("errors"):
            raise RuntimeError("Draft validation work reported errors")
        found = {item["observable_value"]: item for item in main_objects()}
        if work and work["status"] == "complete" and set(found) == set(expected):
            return found
        return None

    found = wait_for("draft validation -> main", published)
    assert all(found[value]["x_opencti_description"] == description
               for value, description in expected.items())
    status = query("query($id:String!){draftWorkspace(id:$id){draft_status}}",
                   {"id": draft_id})["draftWorkspace"]
    assert status["draft_status"] == "validated"
    log("PASS approved draft: validation work complete without errors; status validated")
    log("PASS main read-back: two exact Domain-Name values and descriptions; JSON test objects remain absent")
    log("RESULT " + json.dumps({"run_id": RUN, "version": schema["about"]["version"],
                               "csv_mapper_id": csv_mapper["id"], "json_mapper_id": json_mapper["id"],
                               "draft_id": draft_id, "file_id": file_id,
                               "observables": list(found.values())}))
    log("LIMITS API-only; no browser file picker; no JSON feed HTTP/pagination; no EE features; no data deleted")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log("FAIL " + type(exc).__name__ + ": " + str(exc).replace(TOKEN, "[REDACTED]"))
        sys.exit(1)
