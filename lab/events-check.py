#!/usr/bin/env python3
"""Observed Data / Sighting API checks on unique fictional lab data.

Run: docker --context colima-opencti-tutorial compose -f lab/compose.yaml \
       exec -T worker python < lab/events-check.py
No external requests, global settings, rules, schedules or deletion. Every
upsert uses the same explicit STIX ID and equal confidence. Retains all samples.
"""
import json
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pycti import OpenCTIApiClient

TOKEN = os.environ['OPENCTI_TOKEN']
api = OpenCTIApiClient(os.environ['OPENCTI_URL'], TOKEN, log_level='ERROR')
RUN = uuid.uuid4().hex[:12]
ARTIFACTS = {'run': RUN}
FAILURES = []
OBS_FIELDS = '''id standard_id name first_observed last_observed number_observed number_seen max_distinct_count
  objects(first:20){edges{node{... on DomainName{id observable_value}}}}'''
SIGHT_FIELDS = '''id standard_id first_seen last_seen attribute_count x_opencti_negative fromId toId fromType toType
  from{... on DomainName{id observable_value}} to{... on Organization{id name}}'''


def log(message):
    print(str(message).replace(TOKEN, '[REDACTED]'), flush=True)


def q(document, variables=None):
    result = api.query(document, variables)
    if result.get('errors') or not result.get('data'):
        raise RuntimeError('GraphQL errors or missing data')
    return result['data']


def case(name, action):
    log('CASE ' + name)
    try:
        action()
    except Exception as error:
        message = type(error).__name__ + ': ' + str(error).replace(TOKEN, '[REDACTED]')
        FAILURES.append({'case': name, 'error': message})
        log('FAIL ' + name + ' ' + message)


def same_time(actual, expected):
    return datetime.fromisoformat(actual.replace('Z', '+00:00')) == datetime.fromisoformat(expected.replace('Z', '+00:00'))


def add_observed(payload):
    created = q('mutation($input:ObservedDataAddInput!){observedDataAdd(input:$input){id}}', {'input': payload})['observedDataAdd']
    return q('query($id:String!){observedData(id:$id){' + OBS_FIELDS + '}}', {'id': created['id']})['observedData']


def add_sighting(payload):
    created = q('mutation($input:StixSightingRelationshipAddInput!){stixSightingRelationshipAdd(input:$input){id}}', {'input': payload})['stixSightingRelationshipAdd']
    return q('query($id:String!){stixSightingRelationship(id:$id){' + SIGHT_FIELDS + '}}', {'id': created['id']})['stixSightingRelationship']


def observations(domain, control, organization, start, end, extended):
    payload = {'stix_id': 'observed-data--' + str(uuid.uuid4()), 'objects': [domain['id']],
               'first_observed': start, 'last_observed': end, 'number_observed': 3,
               'max_distinct_count': 2, 'confidence': 50, 'createdBy': organization['id']}
    try:
        add_observed({**payload, 'stix_id': 'observed-data--' + str(uuid.uuid4()), 'first_observed': end, 'last_observed': start})
    except ValueError as error:
        assert 'last_observed less than first_observed' in str(error), 'Unexpected error, not reversed observation dates'
        log('PASS Observed Data reversed-time negative: specifically rejected last_observed before first_observed')
    else:
        raise AssertionError('Reversed observation interval unexpectedly accepted')
    snapshots = []
    for stage, fields in [('initial', {}), ('same-window replay', {}),
                          ('extended window', {'last_observed': extended, 'number_observed': 2, 'number_seen': 3, 'max_distinct_count': 5})]:
        obj = add_observed({**payload, **fields})
        snapshots.append(obj)
        log('SNAPSHOT Observed Data ' + stage + ' ' + json.dumps(obj))
    ARTIFACTS['observed_data_snapshots'] = snapshots
    a, b, c = snapshots
    assert len({x['id'] for x in snapshots}) == 1, 'Explicit STIX ID did not upsert the same Observed Data'
    assert [(x['number_observed'], x['number_seen'], x['max_distinct_count']) for x in snapshots] == [(3, 1, 2), (3, 2, 2), (5, 5, 5)], 'Unexpected observed counters'
    assert all(same_time(x['first_observed'], start) for x in snapshots)
    assert same_time(a['last_observed'], end) and same_time(b['last_observed'], end) and same_time(c['last_observed'], extended)
    assert all({e['node']['id'] for e in x['objects']['edges']} == {domain['id']} for x in snapshots)
    assert control['id'] not in {e['node']['id'] for e in c['objects']['edges']}
    log('PASS Observed Data same ID; counters observed/seen/distinct: 3/1/2 -> 3/2/2 -> 5/5/5; UTC window and exact object membership verified')


def sightings(domain, false_domain, control, organization, start, end, extended):
    payload = {'stix_id': 'sighting--' + str(uuid.uuid4()), 'fromId': domain['id'], 'toId': organization['id'],
               'first_seen': start, 'last_seen': end, 'attribute_count': 3, 'confidence': 50,
               'x_opencti_negative': False, 'description': 'Fictional qualification exercise only / ' + RUN}
    snapshots = []
    for stage, fields in [('initial', {}), ('same-window replay', {}), ('extended window', {'last_seen': extended, 'attribute_count': 2})]:
        obj = add_sighting({**payload, **fields})
        snapshots.append(obj)
        log('SNAPSHOT Sighting ' + stage + ' ' + json.dumps(obj))
    ARTIFACTS['sighting_snapshots'] = snapshots
    assert len({x['id'] for x in snapshots}) == 1, 'Explicit STIX ID did not upsert the same Sighting'
    assert [x['attribute_count'] for x in snapshots] == [3, 3, 5], 'Unexpected Sighting counts'
    assert all(x['fromId'] == domain['id'] and x['toId'] == organization['id'] and x['x_opencti_negative'] is False for x in snapshots)
    assert all(same_time(x['first_seen'], start) for x in snapshots)
    assert all(same_time(x['last_seen'], end) for x in snapshots[:2]) and same_time(snapshots[-1]['last_seen'], extended)
    negative = add_sighting({**payload, 'stix_id': 'sighting--' + str(uuid.uuid4()), 'fromId': false_domain['id'], 'attribute_count': 1,
                            'x_opencti_negative': True, 'description': 'Fictional false-positive qualification sample / ' + RUN})
    ARTIFACTS['false_positive_sighting'] = negative
    assert negative['x_opencti_negative'] is True and negative['attribute_count'] == 1
    assert negative['fromId'] == false_domain['id'] and negative['toId'] == organization['id']
    unchanged = q('query($from:StixRef){stixSightingRelationships(fromId:$from,first:10){edges{node{id}}}}', {'from': control['id']})['stixSightingRelationships']['edges']
    assert unchanged == [], 'Unselected control unexpectedly has a Sighting'
    reverse = q('query($from:StixRef,$to:StixRef){stixSightingRelationships(fromId:$from,toId:$to,first:10){edges{node{id}}}}',
                {'from': organization['id'], 'to': domain['id']})['stixSightingRelationships']['edges']
    assert reverse == [], 'Unexpected reverse Sighting'
    log('PASS Sighting same ID; count 3 -> 3 -> 5; direction Observable -> Organization; true/false-positive flags read back; unselected and reverse controls empty')


def main():
    log('RUN ' + RUN + ' UTC ' + datetime.now(timezone.utc).isoformat())
    ARTIFACTS['version'] = q('query{about{version}}')['about']['version']
    log('SCOPE CE ' + ARTIFACTS['version'] + '; API create/read; same explicit STIX ID per series, same confidence=50; fictional data only')
    now = datetime.now(timezone.utc).replace(microsecond=0)
    start, end, extended = [(now - timedelta(hours=h)).isoformat().replace('+00:00', 'Z') for h in [2, 1, 0]]
    ARTIFACTS['window'] = {'first': start, 'initial_last': end, 'extended_last': extended}
    domains = []
    for kind in ['observed', 'false-positive', 'unselected']:
        value = 'events-' + kind + '-' + RUN + '.example'
        obj = api.stix_cyber_observable.create(simple_observable_id=None,
                observableData={'type': 'domain-name', 'value': value},
                x_opencti_description='Fictional Observed Data / Sighting exercise; no real network activity.')
        read = q('query($id:String!){stixCyberObservable(id:$id){id observable_value}}', {'id': obj['id']})['stixCyberObservable']
        assert read['observable_value'] == value
        domains.append(read)
    organization = api.identity.create(type='Organization', name='SecTools Lab Event Sensor ' + RUN,
        description='Fictional receiving organization for event modeling; not a real victim.')
    ARTIFACTS['domains'] = domains
    ARTIFACTS['organization_id'] = organization['id']
    case('Observed Data counters/time/membership', lambda: observations(domains[0], domains[2], organization, start, end, extended))
    case('Sighting count/direction/qualification', lambda: sightings(domains[0], domains[1], domains[2], organization, start, end, extended))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        FAILURES.append({'case': 'setup', 'error': str(error).replace(TOKEN, '[REDACTED]')})
        log('FAIL setup ' + str(error))
    finally:
        log('RESULT ' + json.dumps(ARTIFACTS, ensure_ascii=False))
        log('FAILURES ' + json.dumps(FAILURES, ensure_ascii=False))
        log('CLEANUP no schedules, settings or rules changed; unique fictional samples retained; no deletion required')
        log('LIMIT API only; no real detection, maliciousness verdict, SIEM connector, auto-inference, lower-confidence upsert, or different-ID deduplication claim')
    sys.exit(1 if FAILURES else 0)
