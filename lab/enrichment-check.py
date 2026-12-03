#!/usr/bin/env python3
"""Real Google DNS enrichment checks, executed inside the pinned OpenCTI worker.

Start compose.enrichment.yaml first. Only the IANA example domains below may
be sent to Google; the negative control uses a new reserved .invalid name.
The script writes educational observables and requests manual enrichment.
It never turns on automatic enrichment or deletes any knowledge.
ENRICHMENT_DOMAIN selects example.com (default), example.net or example.org.
ENRICHMENT_CONNECTOR_USER optionally asserts the connector account UUID.
The live DNS observations are independent requests, not intercepted connector
responses. Comparison fails if their answer sets change during a run.
"""

from datetime import datetime, timezone
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import uuid

from pycti import OpenCTIApiClient

TOKEN = os.environ['OPENCTI_TOKEN']
api = OpenCTIApiClient(os.environ['OPENCTI_URL'], TOKEN, log_level='ERROR')
CONNECTOR = '54e6a981-f44e-4284-b052-2305b3e2bb48'
DOMAIN = os.environ.get('ENRICHMENT_DOMAIN', 'example.com')
assert DOMAIN in {'example.com', 'example.net', 'example.org'}, 'Use only the documented public example domains'
NEGATIVE = 'sectools-dns-' + uuid.uuid4().hex[:12] + '.invalid'
TYPES = {'NS': 2, 'A': 1, 'CNAME': 5, 'MX': 15, 'TXT': 16}
RESULT = {'started_at': datetime.now(timezone.utc).isoformat(), 'domain': DOMAIN,
          'negative_domain': NEGATIVE, 'connector_id': CONNECTOR,
          'source_comparison': 'Independent contemporaneous Google DNS requests; not captured connector responses'}


def log(value):
    print(str(value).replace(TOKEN, '[REDACTED]'), flush=True)


def emit(label, value):
    log(label + ' ' + json.dumps(value, ensure_ascii=False, sort_keys=True))


def q(document, variables=None):
    response = api.query(document, variables)
    assert response.get('data') and not response.get('errors'), 'GraphQL returned errors or no data'
    return response['data']


def registration():
    value = q('''query($id:String!){connector(id:$id){id name active auto connector_type
      connector_scope connector_trigger_filters connector_user{id name} works{id}}}''', {'id': CONNECTOR})['connector']
    assert value and value['active'], 'Start the optional Google DNS connector first'
    assert value['connector_type'] == 'INTERNAL_ENRICHMENT'
    assert value['connector_scope'] == ['Domain-Name'] and value['auto'] is False
    assert value['connector_trigger_filters'] in (None, '', '{}'), 'Remove this lab connector trigger filters before the manual test'
    expected_user = os.environ.get('ENRICHMENT_CONNECTOR_USER')
    if expected_user:
        assert value['connector_user']['id'] == expected_user, 'Connector is not using the expected account'
    offered = q('query {enrichmentConnectors(type:"Domain-Name"){id}}')['enrichmentConnectors']
    assert CONNECTOR in {c['id'] for c in offered}, 'Domain-Name enrichment not offered'
    other = q('query {enrichmentConnectors(type:"IPv4-Addr"){id}}')['enrichmentConnectors']
    assert CONNECTOR not in {c['id'] for c in other}, 'Unexpected IPv4 scope'
    emit('PASS manual registration and scope', {k: value[k] for k in value if k != 'works'})
    return value


def snapshot(domain):
    result = {}
    for name, code in TYPES.items():
        url = 'https://dns.google.com/resolve?' + urllib.parse.urlencode({'name': domain, 'type': name})
        with urllib.request.urlopen(url, timeout=30) as response:
            assert response.status == 200
            raw = response.read()
        body = json.loads(raw)
        assert body.get('Status') in (0, 3), 'DNS response is neither NOERROR nor NXDOMAIN'
        answers = [a for a in body.get('Answer', []) if a.get('type') == code]
        data = [a['data'] for a in answers]
        # Match the pinned official client transforms; keep null MX as empty.
        if name == 'MX':
            data = [re.sub(r'(\d+)\s', '', value).rstrip('.') for value in data]
        elif name != 'A':
            data = [value.rstrip('.') for value in data]
        result[name] = {'url': url, 'observed_at': datetime.now(timezone.utc).isoformat(),
                        'dns_status': body['Status'], 'sha256': hashlib.sha256(raw).hexdigest(),
                        'answers': answers, 'mapped_values': sorted(set(filter(None, data)))}
    return result


def expected_records(dns):
    expected = set()
    for name, response in dns.items():
        for value in response['mapped_values']:
            target = 'IPv4-Addr' if name == 'A' else 'Text' if name == 'TXT' else 'Domain-Name'
            relation = 'related-to' if name == 'TXT' else 'resolves-to'
            description = {'NS': 'name-server', 'A': '', 'CNAME': 'cname', 'MX': 'mx', 'TXT': 'TXT'}[name]
            if target != 'Domain-Name' or value != DOMAIN:
                expected.add((relation, target, value, description))
    return expected


def create_domain(domain):
    # Domain observables deduplicate by value. Reuse the existing public domain
    # without changing its description or author if another exercise created it.
    found = api.stix_cyber_observable.list(filters={'mode': 'and', 'filters': [
        {'key': ['entity_type'], 'values': ['Domain-Name'], 'operator': 'eq'},
        {'key': ['value'], 'values': [domain], 'operator': 'eq'}], 'filterGroups': []})
    assert len(found) <= 1, 'Ambiguous observable value'
    if found:
        return found[0]
    return api.stix_cyber_observable.create(simple_observable_key='Domain-Name.value',
        simple_observable_value=domain, createIndicator=False,
        simple_observable_description='SecTools DNS enrichment exercise: public/reserved example name. This is not an IOC or a verdict about maliciousness.')


def relations(identifier):
    rows, cursor = [], None
    for _ in range(30):
        page = q('''query($id:[String],$after:ID){stixCoreRelationships(first:100,after:$after,fromId:$id){
          edges{node{id standard_id relationship_type description confidence createdBy{id name}
            objectMarking{definition standard_id} externalReferences(first:10){edges{node{source_name url}}}
            from{... on StixCyberObservable{id entity_type observable_value}}
            to{... on StixCyberObservable{id entity_type observable_value objectMarking{definition standard_id}}}}}
          pageInfo{hasNextPage endCursor}}}''', {'id': [identifier], 'after': cursor})['stixCoreRelationships']
        rows.extend(e['node'] for e in page['edges'])
        if not page['pageInfo']['hasNextPage']:
            return rows
        assert cursor != page['pageInfo']['endCursor'], 'Relation pagination did not advance'
        cursor = page['pageInfo']['endCursor']
    raise AssertionError('Relation pagination safety limit reached')


def request(identifier, label):
    before = {w['id'] for w in registration()['works']}
    work_id = api.stix_cyber_observable.ask_for_enrichment(id=identifier, connector_id=CONNECTOR)
    assert work_id and work_id not in before, 'No new work returned for this request'
    emit('REQUEST ' + label, {'observable_id': identifier, 'work_id': work_id})
    deadline, last_notice = time.monotonic() + 360, 0
    while time.monotonic() < deadline:
        work = q('''query($id:ID!){work(id:$id){id status timestamp event_source_id completed_time
          eventSource{... on StixCyberObservable{id observable_value}}
          connector{id} tracking{import_expected_number import_processed_number} errors{message}}}''', {'id': work_id})['work']
        assert work and work['id'] == work_id and work['connector']['id'] == CONNECTOR
        # event_source_id is a STIX standard ID, while eventSource.id is internal.
        assert work['eventSource'] and work['eventSource'].get('id') == identifier, 'Work is not associated with the requested entity'
        if work['status'] == 'complete':
            assert not work['errors'], 'Connector/worker reported errors'
            tracking = work['tracking']
            assert tracking['import_expected_number'] == tracking['import_processed_number'], 'Work counters differ'
            emit('WORK ' + label, work)
            return work
        if time.monotonic() - last_notice > 30:
            log('WAIT ' + label + ': ' + work['status'])
            last_notice = time.monotonic()
        time.sleep(3)
    raise AssertionError('Enrichment timed out: inspect connector, Google DNS reachability and worker; never accept historical work as this request')


def match_records(identifier, expected):
    rows = relations(identifier)
    mapping = {}
    for record in sorted(expected):
        relation, target_type, value, description = record
        matched = [r for r in rows if r['relationship_type'] == relation and r['description'] in ([None, ''] if not description else [description])
                   and r['to'].get('entity_type') == target_type and r['to'].get('observable_value') == value]
        assert len(matched) == 1, 'Missing/duplicate expected DNS relation: ' + repr(record)
        row = matched[0]
        assert row['from']['id'] == identifier
        assert any(m['standard_id'] == 'marking-definition--613f2e26-407d-48c7-9eca-b8e91df99dc9' for m in row['objectMarking']), 'Expected WHITE/CLEAR marking missing from relationship'
        assert any(m['standard_id'] == 'marking-definition--613f2e26-407d-48c7-9eca-b8e91df99dc9' for m in row['to']['objectMarking']), 'Expected WHITE/CLEAR marking missing from target'
        mapping['|'.join(record)] = {'relationship_id': row['id'], 'target_id': row['to']['id'],
            'confidence': row['confidence'], 'markings': row['objectMarking'],
            'createdBy': row['createdBy'], 'externalReferences': row['externalReferences']['edges']}
    emit('PASS DNS relation readback', {'observable_id': identifier, 'matched_records': len(mapping), 'records': mapping})
    return mapping


def main():
    RESULT['connector'] = {k: v for k, v in registration().items() if k != 'works'}
    positive = create_domain(DOMAIN)
    RESULT['observable_id'] = positive['id']
    first_dns = snapshot(DOMAIN)
    expected = expected_records(first_dns)
    assert first_dns['A']['mapped_values'] and first_dns['NS']['mapped_values'], 'Public example domain must provide A and NS answers for positive control'
    RESULT['source_before'] = first_dns
    RESULT['first_work'] = request(positive['id'], 'positive')
    # In this bounded fixture every distinct non-self DNS record produces one
    # target + one relationship. Reject partial output even if old edges exist.
    expected_count = 2 * len(expected)
    assert RESULT['first_work']['tracking']['import_processed_number'] == expected_count, 'Positive Work count does not match this DNS snapshot; historical objects are not proof of this import'
    first = match_records(positive['id'], expected)
    first_ids = {r['id'] for r in relations(positive['id'])}
    second_dns = snapshot(DOMAIN)
    assert expected_records(second_dns) == expected, 'Live DNS changed during verification; save both snapshots and investigate before retrying'
    RESULT['source_before_replay'] = second_dns
    RESULT['replay_work'] = request(positive['id'], 'replay')
    assert RESULT['replay_work']['tracking']['import_processed_number'] == expected_count, 'Replay Work count does not match the same DNS answer set'
    second = match_records(positive['id'], expected)
    for key in first:
        assert first[key]['relationship_id'] == second[key]['relationship_id'] and first[key]['target_id'] == second[key]['target_id'], 'Expected DNS record ID changed during replay'
    assert {r['id'] for r in relations(positive['id'])} == first_ids, 'Outgoing relation ID set changed during replay; inspect other writers or changed DNS answers'
    after_dns = snapshot(DOMAIN)
    RESULT['source_after_replay'] = after_dns
    assert expected_records(after_dns) == expected, 'Independent DNS answer set changed after replay; fixed-answer replay is not established'
    RESULT['records'] = second
    emit('PASS same-answer replay', {'matched_records': len(second), 'new_work': RESULT['replay_work']['id'],
                                    'same_relationship_and_target_ids': True, 'unchanged_all_outgoing_relation_ids': True,
                                    'independent_answer_sets_before_between_after_agree': True})
    negative = create_domain(NEGATIVE)
    assert not relations(negative['id']), 'New negative control already has outgoing relationships'
    negative_dns = snapshot(NEGATIVE)
    assert all(r['dns_status'] == 3 and not r['mapped_values'] for r in negative_dns.values()), 'Negative control did not return NXDOMAIN for every record type'
    RESULT['negative_source'] = negative_dns
    RESULT['negative_observable_id'] = negative['id']
    RESULT['negative_work'] = request(negative['id'], 'NXDOMAIN')
    assert not relations(negative['id']), 'NXDOMAIN unexpectedly created outgoing relationships'
    log('PASS NXDOMAIN no-answer control: all five independent DNS statuses are 3; fresh Work completed; no outgoing enrichment relationships. This is not a safe/malicious verdict.')
    RESULT['finished_at'] = datetime.now(timezone.utc).isoformat()
    emit('SUMMARY', RESULT)
    log('PASS complete bounded DNS enrichment exercise; AUTO remains false; no knowledge deleted')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        emit('INCOMPLETE', RESULT)
        log('FAIL ' + type(error).__name__ + ': ' + str(error))
        sys.exit(1)
