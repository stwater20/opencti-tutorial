#!/usr/bin/env python3
"""Check real official ICS/CAPEC imports; run inside the pinned worker.

SOURCE_LAB_ACTION: baseline (default), rerun, reset, failure, recovery, checkpoint, unchanged,
or case. SOURCE_LAB_LABEL: all (default), ics, capec. Only reset and case mutate
OpenCTI: reset is restricted to these two new lab connectors; case creates one
clearly named educational report referencing existing source objects.
Baseline/checkpoint files live in worker /tmp, contain IDs only, and disappear
if the worker is recreated. They are not credentials or a backup.
"""
import collections
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pycti import OpenCTIApiClient

TOKEN = os.environ['OPENCTI_TOKEN']
api = OpenCTIApiClient(os.environ['OPENCTI_URL'], TOKEN, log_level='ERROR')
ACTION = os.environ.get('SOURCE_LAB_ACTION', 'baseline')
LABEL = os.environ.get('SOURCE_LAB_LABEL', 'all')
BASE = Path('/tmp/sectools-expanded-source-baseline.json')
CHECKPOINT = Path('/tmp/sectools-expanded-source-checkpoint.json')
INTERVAL_CHECKPOINT = Path('/tmp/sectools-expanded-source-interval.json')
SOURCES = {
    'ics': {
        'id': '76a96260-973f-4a2f-bc16-1d3f8727c7e8', 'version': 'ATT&CK ICS 19.1',
        'url': 'https://raw.githubusercontent.com/mitre-attack/attack-stix-data/6c3719993d0401de199203ecc3f369544d9e091c/ics-attack/ics-attack-19.1.json',
        'sha256': 'a91f659d6d03095e84089630b098edb2ed9d5cd5b1ea41369b27846cd32f2a43',
        'external_sources': ('mitre-attack', 'mitre-ics-attack'), 'expected': 109, 'queue_expected': 987,
        'sample': 'attack-pattern--097924ce-a9a9-4039-8591-e0deedfb8722',
        'relation': 'relationship--50b3247a-ea71-455e-b299-f00666c05146',
    },
    'capec': {
        'id': '39d2cf16-8725-4b38-870b-5b631fd2b8ab', 'version': 'CAPEC 3.9, STIX 2.1',
        'url': 'https://raw.githubusercontent.com/mitre/cti/e79c7c53d13c08cc21ba3ad77d4f8f49bf64ff07/capec/2.1/stix-capec.json',
        'sha256': 'ee6244f48259c1963d0507535e1843d67ba08fe58b4dfe351c1b74f9e376fa69',
        'external_sources': ('capec',), 'expected': 559, 'queue_expected': 2610,
        'sample': 'attack-pattern--7b423196-9de6-400f-91de-a1f26b3f19f1',
    },
}
RESULT = {}


def log(message):
    print(str(message).replace(TOKEN, '[REDACTED]'), flush=True)


def emit(label, value):
    log(label + ' ' + json.dumps(value, ensure_ascii=False, sort_keys=True))


def q(document, variables=None):
    response = api.query(document, variables)
    assert response.get('data') and not response.get('errors'), 'GraphQL returned errors/no data'
    return response['data']


def connector(label):
    return q('''query($id:String!){connector(id:$id){id name connector_state
      works{id timestamp status completed_time tracking{import_expected_number import_processed_number} errors{message}}}}''',
      {'id': SOURCES[label]['id']})['connector']


def latest(value):
    assert value and value.get('works'), 'No registered connector work; start the isolated overlay first'
    return max(value['works'], key=lambda work: work['timestamp'])


def await_work(label):
    deadline = time.monotonic() + int(os.environ.get('SOURCE_LAB_TIMEOUT', '1800'))
    last_notice = 0
    while time.monotonic() < deadline:
        work = latest(connector(label))
        if time.monotonic() - last_notice > 30 or work['status'] == 'complete':
            emit('WORK ' + label, work)
            last_notice = time.monotonic()
        if work['status'] == 'complete':
            assert not work['errors'], 'Work has import errors'
            counts = work['tracking']
            assert counts['import_expected_number'] == SOURCES[label]['queue_expected'], 'Pinned source count mismatch: complete/equal counters alone do not prove import success'
            assert counts['import_expected_number'] == counts['import_processed_number'], 'Incomplete queue/worker processing'
            return work
        time.sleep(5)
    raise RuntimeError('Import timeout; inspect connector, queue and worker. Checker does not import missing data.')


def fetch(label):
    source = SOURCES[label]
    raw = urllib.request.urlopen(source['url'], timeout=120).read()
    assert hashlib.sha256(raw).hexdigest() == source['sha256'], 'Pinned source hash differs'
    objects = json.loads(raw)['objects']
    revoked = {o['id'] for o in objects if o.get('revoked', False) or o.get('x_capec_status') == 'Deprecated'}
    kept = [o for o in objects if o['id'] not in revoked and not (o['type'] == 'relationship' and (o['source_ref'] in revoked or o['target_ref'] in revoked))]
    patterns = {o['id']: o for o in kept if o['type'] == 'attack-pattern'}
    assert len(patterns) == source['expected']
    emit('SOURCE ' + label, {'version': source['version'], 'url': source['url'], 'sha256': source['sha256'],
        'raw_objects': len(objects), 'after_connector_revoked_filter': len(kept),
        'types_after_filter': dict(collections.Counter(o['type'] for o in kept)), 'expected_attack_patterns': len(patterns)})
    return kept, patterns


def patterns_by_author(author_id):
    filters = {'mode': 'and', 'filters': [{'key': ['createdBy'], 'values': [author_id], 'operator': 'eq', 'mode': 'or'}], 'filterGroups': []}
    cursor, rows = None, []
    for _ in range(100):
        page = q('''query($filters:FilterGroup,$after:ID){attackPatterns(first:100,after:$after,filters:$filters){
          edges{node{id standard_id x_opencti_stix_ids name x_mitre_id revoked
            externalReferences(first:100){edges{node{source_name external_id url}}}}}
          pageInfo{hasNextPage endCursor}}}''', {'filters': filters, 'after': cursor})['attackPatterns']
        rows.extend(e['node'] for e in page['edges'])
        if not page['pageInfo']['hasNextPage']:
            return rows
        assert cursor != page['pageInfo']['endCursor'], 'Pagination did not advance'
        cursor = page['pageInfo']['endCursor']
    raise AssertionError('Pagination limit reached; completeness not established')


def sample(label):
    return q('''query($id:String!){attackPattern(id:$id){id name x_mitre_id revoked createdBy{id name}
      objectMarking{id standard_id definition_type definition} killChainPhases{kill_chain_name phase_name x_opencti_order}
      externalReferences(first:100){edges{node{source_name external_id url}}}}}''', {'id': SOURCES[label]['sample']})['attackPattern']


def source_relation(source):
    result = q('''query($id:String!){stixCoreRelationship(id:$id){id relationship_type is_inferred description
      createdBy{id name} from{... on Malware{id name}} to{... on AttackPattern{id name x_mitre_id}}
      externalReferences(first:100){edges{node{source_name url}}}}}''', {'id': source['id']})['stixCoreRelationship']
    assert result and result['relationship_type'] == source['relationship_type'] and not result['is_inferred']
    assert result['description'] == source['description'] and result['createdBy']['name'] == 'The MITRE Corporation'
    expected = {(r['source_name'], r['url']) for r in source.get('external_references', []) if r.get('url')}
    actual = {(r['node']['source_name'], r['node']['url']) for r in result['externalReferences']['edges']}
    assert expected <= actual, 'Missing original relationship citations'
    assert result['from']['name'] == 'Stuxnet' and result['to']['x_mitre_id'] == 'T0836'
    emit('PASS direct source relationship', {key: result[key] for key in ('id', 'relationship_type', 'is_inferred', 'createdBy', 'from', 'to')})
    emit('RELATION provenance', {'source_stix_id': source['id'], 'description_matches': True, 'references': sorted(expected)})
    return result


def verify(label):
    kept, expected = fetch(label)
    work = await_work(label)
    author_source = next(o for o in kept if o['type'] == 'identity')
    author = q('query($id:String!){identity(id:$id){id name}}', {'id': author_source['id']})['identity']
    assert author and author['name'] == 'The MITRE Corporation'
    actual = patterns_by_author(author['id'])
    by_source = collections.defaultdict(list)
    for row in actual:
        for stix_id in set([row['standard_id']] + (row['x_opencti_stix_ids'] or [])):
            by_source[stix_id].append(row)
    matched = {}
    for source_id, obj in expected.items():
        matches = by_source[source_id]
        assert len(matches) == 1, 'Missing/duplicated source STIX id: ' + source_id
        row = matches[0]
        # OpenCTI normalizes leading/trailing whitespace (CAPEC-552 has a trailing space).
        assert row['name'] == obj['name'].strip() and not row['revoked'], 'Source name/revoked mismatch: ' + json.dumps({'source_id': source_id, 'expected_name': obj['name'], 'actual_name': row['name'], 'revoked': row['revoked']})
        ref = next(r for r in obj['external_references'] if r['source_name'] in SOURCES[label]['external_sources'])
        # External references may be shared cross-framework citations, not identities.
        # Deduplication is proved by source STIX IDs and the full internal UUID set.
        assert any(r['node']['external_id'] == ref['external_id'] and r['node']['url'] == ref['url'] for r in row['externalReferences']['edges']), 'Source reference mismatch'
        matched[source_id] = row['id']
    read = sample(label)
    assert read and read['createdBy']['id'] == author['id']
    source_markings = next(o for o in kept if o['id'] == SOURCES[label]['sample'])['object_marking_refs']
    for marking_id in source_markings:
        original = next(o for o in kept if o['id'] == marking_id)
        assert any(m['definition'] == original['definition']['statement'] for m in read['objectMarking']), 'Source copyright/license statement not retained'
    if label == 'ics':
        assert any(p['kill_chain_name'] == 'mitre-ics-attack-v19' and p['phase_name'] == 'impair-process-control' for p in read['killChainPhases'])
        source_relation(next(o for o in kept if o['id'] == SOURCES[label]['relation']))
    else:
        assert any(r['node']['source_name'] == 'ATTACK' and r['node']['external_id'] == 'T1110' for r in read['externalReferences']['edges'])
    result = {'work_id': work['id'], 'work_expected': work['tracking']['import_expected_number'],
              'matched_attack_patterns': len(matched), 'unique_internal_ids': len(set(matched.values())),
              'source_ids_to_internal_ids': matched, 'sample_id': read['id']}
    assert result['unique_internal_ids'] == len(expected), 'Two distinct source patterns unexpectedly merged'
    emit('PASS source readback ' + label, {k: v for k, v in result.items() if k != 'source_ids_to_internal_ids'})
    emit('SAMPLE ' + label, {'id': read['id'], 'name': read['name'], 'x_mitre_id': read['x_mitre_id'],
        'statement_marking_retained': True, 'external_references': [r['node'] for r in read['externalReferences']['edges'] if r['node']['source_name'] in ('mitre-attack', 'capec', 'ATTACK')]})
    return result


def make_case():
    kept, _ = fetch('ics')
    relation = source_relation(next(o for o in kept if o['id'] == SOURCES['ics']['relation']))
    read_sample = sample('ics')
    assert read_sample['id'] == relation['to']['id'] and read_sample['objectMarking'], 'Source statement missing'
    identity = api.identity.create(name='SecTools Lab', type='Organization', description='Educational laboratory identity; not threat attribution.')
    references = [
        api.external_reference.create(source_name='MITRE ICS ATT&CK 19.1 fixed STIX snapshot',
            url=SOURCES['ics']['url'], external_id='ICS-ATT&CK-19.1',
            description='SHA-256: ' + SOURCES['ics']['sha256']),
        api.external_reference.create(source_name='MITRE ATT&CK T0836',
            url='https://attack.mitre.org/techniques/T0836', external_id='T0836'),
    ]
    description = ('這是公開來源的教學分析，不是 SecTools 或任何組織遭受攻擊的事件通報。\n\n'
        '分析問題：MITRE 如何描述 Stuxnet 對工控程序參數的影響？此報告引用官方 ICS ATT&CK 19.1 的 Stuxnet、'
        'Modify Parameter（T0836）以及既有 uses 關係，不另造受害者、時間線或攻擊歸因。\n\n'
        '證據：uses 關係的描述及來源引用逐項與固定 STIX 快照核對。可從關係頁開啟原始研究，'
        '再檢查本地是否有控制器參數變更、工程站操作與變更審批紀錄；此實驗沒有取得或驗證那些內部遙測。\n\n'
        '處置建議：由設備與安全負責人評估參數基準、允許的變更流程、工程站存取權限及異常變更告警。'
        '不可把技術分類本身當作本地感染或封鎖特定主機的證據。\n\n'
        '來源版本：ICS ATT&CK 19.1；SHA-256 ' + SOURCES['ics']['sha256'] + '\n' + SOURCES['ics']['url'] + '\n\n'
        '原始情資與 MITRE 授權標記保留在引用物件上；此教學報告由 SecTools Lab 撰寫，並非 MITRE 出版物。')
    report = api.report.create(name='SecTools Lab — Stuxnet 與工控參數變更：公開來源分析練習',
        description=description, published='2026-12-02T00:00:00Z', report_types=['threat-report'],
        createdBy=identity['id'], confidence=50, externalReferences=[ref['id'] for ref in references], update=True)
    expected = {relation['id'], relation['from']['id'], relation['to']['id']}
    for entity_id in sorted(expected):
        api.report.add_stix_object_or_stix_relationship(id=report['id'], stixObjectOrStixRelationshipId=entity_id)
    read = q('''query($id:String!){report(id:$id){id name description createdBy{id name}
      externalReferences(first:20){edges{node{id source_name external_id url description}}}
      objects(first:100){edges{node{... on BasicObject{id} ... on BasicRelationship{id}}}}}}''', {'id': report['id']})['report']
    actual = {edge['node']['id'] for edge in read['objects']['edges']}
    assert expected == actual and read['description'] == description and read['createdBy']['id'] == identity['id']
    read_refs = [edge['node'] for edge in read['externalReferences']['edges']]
    assert {ref['id'] for ref in references} <= {ref['id'] for ref in read_refs}, 'Report references missing'
    assert any(ref['url'] == SOURCES['ics']['url'] and SOURCES['ics']['sha256'] in (ref['description'] or '') for ref in read_refs), 'Snapshot URL/hash missing from report external references'
    emit('PASS teaching report', {'id': read['id'], 'name': read['name'], 'objects': sorted(actual), 'description_matches': True,
        'external_reference_ids': sorted(ref['id'] for ref in references), 'source_statement_retained': True,
        'url': 'http://localhost:18080/dashboard/analyses/reports/' + read['id']})


def main():
    log('VERIFY UTC ' + datetime.now(timezone.utc).isoformat() + ' action=' + ACTION + ' label=' + LABEL)
    assert ACTION in ('baseline', 'rerun', 'reset', 'failure', 'recovery', 'checkpoint', 'unchanged', 'case'), 'Unknown action'
    assert LABEL in ('all', 'ics', 'capec'), 'Only the two isolated source lab connectors are allowed'
    labels = list(SOURCES) if LABEL == 'all' else [LABEL]
    if ACTION == 'case':
        make_case()
        return
    if ACTION == 'checkpoint':
        captured = {label: {'work_id': latest(connector(label))['id']} for label in labels}
        INTERVAL_CHECKPOINT.write_text(json.dumps(captured))
        emit('CHECKPOINT readonly work IDs; connector states unchanged', captured)
        return
    if ACTION == 'reset':
        checkpoint = json.loads(CHECKPOINT.read_text()) if CHECKPOINT.exists() else {}
        for label in labels:
            before = latest(connector(label))
            checkpoint[label] = before['id']
            result = q('mutation($id:ID!){resetStateConnector(id:$id){id connector_state}}', {'id': SOURCES[label]['id']})['resetStateConnector']
            emit('RESET isolated connector state only', {'label': label, 'previous_work_id': before['id'], 'connector': result})
        CHECKPOINT.write_text(json.dumps(checkpoint))
        return
    if ACTION in ('failure', 'unchanged'):
        checkpoint_file = CHECKPOINT if ACTION == 'failure' else (INTERVAL_CHECKPOINT if INTERVAL_CHECKPOINT.exists() else BASE)
        checkpoint = json.loads(checkpoint_file.read_text())
        for label in labels:
            value = connector(label)
            work = latest(value)
            if ACTION == 'failure':
                # Container exit and work completion are separate asynchronous events.
                deadline = time.monotonic() + int(os.environ.get('SOURCE_LAB_TIMEOUT', '1800'))
                while work['id'] == checkpoint[label] or work['status'] != 'complete':
                    assert time.monotonic() < deadline, 'No fresh completed failure work before timeout'
                    time.sleep(2)
                    value = connector(label)
                    work = latest(value)
                assert work['id'] != checkpoint[label], 'No new failure work; interval may have skipped the test'
                # This pinned platform starts empty work with sentinel counters 1/1.
                # HTTP 404 therefore looks complete, error-free and nonzero in the UI.
                assert work['status'] == 'complete' and not work['errors']
                assert work['tracking']['import_expected_number'] == 1 and work['tracking']['import_processed_number'] == 1
                assert value['connector_state'], 'Expected connector last_run to advance even with zero fetched data'
                emit('CONFIRMED fetch-failure false success', {'label': label, 'work': work, 'state_advanced': True, 'counter_is_not_downloaded_objects': True})
                try:
                    await_work(label)
                except AssertionError as error:
                    assert 'Pinned source count mismatch' in str(error)
                    log('PASS negative control: normal success validator rejects this HTTP-failed work')
                else:
                    raise AssertionError('Success validator incorrectly accepted the failed source fetch')
                log('LIMIT Pair with new connector HTTP 404 logs. Complete/exit 0/equal 1/1 counters do NOT prove source health.')
            else:
                assert work['id'] == checkpoint[label]['work_id'], 'Unexpected fresh work despite interval state'
                emit('PASS interval state skip', {'label': label, 'work_id_unchanged': work['id']})
        return
    current = {}
    old = json.loads(BASE.read_text()) if ACTION != 'baseline' else {}
    checkpoints = json.loads(CHECKPOINT.read_text()) if ACTION in ('rerun', 'recovery') else {}
    for label in labels:
        current[label] = verify(label)
        if ACTION != 'baseline':
            assert current[label]['work_id'] != checkpoints[label], 'Verification matched old work, not rerun/recovery'
            assert current[label]['source_ids_to_internal_ids'] == old[label]['source_ids_to_internal_ids'], 'Import changed source-to-object identity set'
            emit('PASS same-batch identity stability', {'label': label, 'fresh_work': current[label]['work_id'], 'unchanged_objects': current[label]['matched_attack_patterns']})
    if ACTION == 'baseline':
        stored = json.loads(BASE.read_text()) if BASE.exists() else {}
        stored.update(current)
        BASE.write_text(json.dumps(stored))
    log('LIMIT Counts cover all non-revoked source attack patterns, not every STIX/custom object type. CAPEC ATTACK references are citations, not generated causal relationships. Fixed snapshots do not prove a future upstream update works.')


if __name__ == '__main__':
    try:
        main()
        log('RESULT PASS')
    except Exception as error:
        log('RESULT FAIL ' + type(error).__name__ + ': ' + str(error))
        sys.exit(1)
