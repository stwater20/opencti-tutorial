#!/usr/bin/env python3
"""Exercise the official FIRST EPSS enrichment connector, not a direct score writer.

Run inside the existing lab worker, after CISA and compose.epss.yaml:
 docker --context colima-opencti-tutorial compose -f lab/compose.yaml \
   exec -T worker python < lab/epss-check.py

The checker requests two manual enrichments of an existing KEV CVE, then creates
one clearly labelled synthetic CVE to test an empty FIRST result. Existing
scores are never cleared or invented. The connector sends data to the Worker.
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pycti import OpenCTIApiClient, Vulnerability

TOKEN = os.environ['OPENCTI_TOKEN']
URL = os.environ['OPENCTI_URL']
if URL != 'http://opencti:8080':
    raise SystemExit('This writing experiment must run inside the isolated lab worker at http://opencti:8080')
api = OpenCTIApiClient(URL, TOKEN, log_level='ERROR')
CONNECTOR = '2eaa6492-cf22-4244-a7fc-c08045c26eb5'
CVE = os.environ.get('EPSS_CVE', 'CVE-2021-44228')
NEGATIVE = 'CVE-2099-9999999'
SOURCE = 'https://api.first.org/data/v1/epss'
RESULT = {'started_utc': datetime.now(timezone.utc).isoformat(), 'runs': []}
FIELDS = '''id standard_id name description x_opencti_cisa_kev
 x_opencti_epss_score x_opencti_epss_percentile createdBy{id name}
 objectMarking{id definition} externalReferences(first:100){edges{node{source_name url}}}'''
WORK_FIELDS = '''id name timestamp status event_source_id completed_time completed_number
 messages{message} errors{message} tracking{import_expected_number import_processed_number}'''


def log(value):
    print(str(value).replace(TOKEN, '[REDACTED]'), flush=True)


def q(document, variables=None):
    result = api.query(document, variables)
    assert not result.get('errors') and result.get('data'), 'GraphQL failed'
    return result['data']


def read(identifier):
    return q('query($id:String!){vulnerability(id:$id){' + FIELDS + '}}', {'id': identifier})['vulnerability']


def source(cve):
    url = SOURCE + '?' + urllib.parse.urlencode({'cve': cve})
    with urllib.request.urlopen(url, timeout=30) as response:
        raw = response.read(1024 * 1024 + 1)
    assert len(raw) <= 1024 * 1024, 'Unexpected source size'
    body = json.loads(raw)
    assert body['status'] == 'OK' and body['status-code'] == 200
    assert int(body['total']) == len(body['data']), 'Unexpected source pagination'
    for row in body['data']:
        assert row['cve'] == cve and re.fullmatch(r'\d{4}-\d{2}-\d{2}', row['date'])
        assert 0 <= float(row['epss']) <= 1 and 0 <= float(row['percentile']) <= 1
    return {'url': url, 'downloaded_utc': datetime.now(timezone.utc).isoformat(),
            'sha256': hashlib.sha256(raw).hexdigest(), 'response': body}


def connector():
    return q('query($id:String!){connector(id:$id){id name connector_type connector_scope auto auto_update connector_trigger_filters connector_user{id name user_service_account} works{' + WORK_FIELDS + '}}}', {'id': CONNECTOR})['connector']


def enrich(entity, phase, expect_information=True):
    before = connector()
    prior = {w['id'] for w in before['works']}
    requested_at = datetime.now(timezone.utc).isoformat()
    work_id = q('mutation($id:ID!,$connector:ID!){stixCoreObjectEdit(id:$id){askEnrichment(connectorId:$connector){id}}}',
                {'id': entity['id'], 'connector': CONNECTOR})['stixCoreObjectEdit']['askEnrichment']['id']
    assert work_id and work_id not in prior, 'This request did not create a new Work'
    log('REQUEST ' + json.dumps({'phase': phase, 'entity_id': entity['id'], 'work_id': work_id}))
    record = {'phase': phase, 'requested_utc': requested_at, 'entity_id': entity['id'], 'work_id': work_id}
    RESULT['runs'].append(record)
    deadline = time.monotonic() + 240
    while time.monotonic() < deadline:
        work = next((w for w in connector()['works'] if w['id'] == work_id), None)
        if work:
            record['work'] = work
            assert not work['errors'], 'Requested Work contains errors'
            if work['status'] == 'complete':
                assert work['event_source_id'] == entity['standard_id'], 'Work belongs to a different source entity'
                assert work['tracking']['import_expected_number'] == work['tracking']['import_processed_number'], 'Worker counts differ'
                if expect_information:
                    assert work['tracking']['import_expected_number'] > 1, 'Expected enrichment objects, not an empty-work sentinel'
                    assert any('CVE found and knowledge added' in item['message'] for item in work['messages']), 'Expected source-hit diagnostic absent'
                log('WORK ' + json.dumps(record))
                return work
        time.sleep(2)
    raise AssertionError('Requested Work did not complete within 240 seconds; do not substitute an older Work')


def compare(entity, expected, original):
    assert entity and entity['id'] == original['id'] and entity['standard_id'] == original['standard_id']
    assert entity['name'] == CVE and entity['x_opencti_cisa_kev'] is True
    assert entity['description'] == original['description'], 'Enrichment changed the existing CISA description'
    assert {m['id'] for m in entity['objectMarking']} == {m['id'] for m in original['objectMarking']}, 'Existing markings changed'
    assert entity['createdBy'] == original['createdBy'], 'Existing source author changed'
    assert entity['x_opencti_epss_score'] == float(expected['epss']), 'Score differs from the dated source'
    assert entity['x_opencti_epss_percentile'] == float(expected['percentile']), 'Percentile differs from the dated source'


def main():
    assert re.fullmatch(r'CVE-\d{4}-\d{4,7}', CVE) and CVE != NEGATIVE
    log('VERIFY UTC ' + RESULT['started_utc'])
    log('SCOPE official FIRST EPSS manual enrichment; existing local lab admin; no automatic triggers; one real CVE and one synthetic missing-data control')
    c = connector()
    assert c, 'Start compose.epss.yaml first'
    RESULT['connector'] = {k: v for k, v in c.items() if k != 'works'}
    checker_user = q('query{me{id name}}')['me']
    RESULT['checker_user'] = checker_user
    assert c['connector_user']['id'] == checker_user['id'] and c['connector_user']['user_service_account'] is False, 'This evidence profile expects the existing lab account; a separate service-account exercise needs separate evidence'
    assert c['connector_type'] == 'INTERNAL_ENRICHMENT' and c['auto'] is False
    assert c['auto_update'] is False and not c['connector_trigger_filters'], 'Remove only this lab connector\'s automatic triggers before the manual exercise'
    assert 'vulnerability' in [s.lower() for s in c['connector_scope']]
    original = read(Vulnerability.generate_id(CVE))
    assert original and original['name'] == CVE and original['x_opencti_cisa_kev'] is True, 'Run the CISA import first; the checker does not invent a real CVE'
    RESULT['before'] = original
    baseline = source(CVE)
    assert len(baseline['response']['data']) == 1, 'No current EPSS record; choose another known CVE deliberately'
    RESULT['source_before'] = baseline
    expected = baseline['response']['data'][0]
    log('SOURCE ' + json.dumps(baseline))
    enrich(original, 'first-manual')
    after = read(original['id'])
    compare(after, expected, original)
    RESULT['after_first'] = after
    log('PASS first fresh Work and read-back: dated FIRST score/percentile match; existing internal/STIX IDs, KEV, description and markings preserved')
    enrich(after, 'same-day-repeat')
    repeated = read(original['id'])
    compare(repeated, expected, original)
    RESULT['after_repeat'] = repeated
    closing = source(CVE)
    RESULT['source_after'] = closing
    assert baseline['response']['data'] == closing['response']['data'], 'FIRST daily source changed during this run; rerun the bounded check using one date'
    log('PASS second distinct Work: same CVE IDs and score/percentile; FIRST records and date unchanged across the run')

    missing = source(NEGATIVE)
    RESULT['missing_source'] = missing
    assert missing['response']['data'] == [], 'Negative control unexpectedly has a public score; do not overwrite it'
    existing = read(Vulnerability.generate_id(NEGATIVE))
    description = 'SYNTHETIC SecTools EPSS missing-data control. Not an assigned CVE or a real vulnerability. Kept only to verify that an empty source response does not become a zero score.'
    if existing:
        assert existing['description'] == description, 'Refusing to reuse an unrelated negative-control entity'
        negative = existing
    else:
        author = api.identity.create(name='SecTools Lab', type='Organization', identity_class='organization')
        label = api.label.create(value='sectools-synthetic-epss-control', color='#536984')
        negative = api.vulnerability.create(name=NEGATIVE, description=description, createdBy=author['id'], objectLabel=[label['id']], confidence=0)
        negative = read(negative['id'])
    assert negative['x_opencti_epss_score'] is None and negative['x_opencti_epss_percentile'] is None
    RESULT['negative_before'] = negative
    missing_work = enrich(negative, 'missing-source-control', expect_information=False)
    negative_after = read(negative['id'])
    assert negative_after['id'] == negative['id']
    assert negative_after['x_opencti_epss_score'] is None and negative_after['x_opencti_epss_percentile'] is None
    RESULT['negative_after'] = negative_after
    assert any('No information found' in item['message'] for item in missing_work['messages']), 'Expected empty-source diagnostic absent'
    log('PASS synthetic empty-source control: Work completed with No information found; EPSS fields remain null, not zero or a safety verdict')
    log('LIMIT source date/API version are retained here; this connector does not map the FIRST date/model version or add a dated external reference to the CVE')
    log('LIMIT manual same-day lab only; no daily refresh, long-term scheduler, all CVEs, least-privilege or full failure-mode validation')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        log('FAIL ' + type(error).__name__ + ': ' + str(error))
        log('RESULT ' + json.dumps(RESULT, ensure_ascii=False))
        sys.exit(1)
    log('FAILURES []')
    log('RESULT ' + json.dumps(RESULT, ensure_ascii=False))
