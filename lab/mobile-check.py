#!/usr/bin/env python3
"""Read back the latest retained MITRE Mobile Work in the handbook worker.

Only GraphQL queries and a public HTTPS download. No reset, no writes, no raw
responses in logs. Run from the repository root as shown in chapter 26.
"""
import hashlib
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from urllib.request import urlopen

from pycti import OpenCTIApiClient

URL = 'https://raw.githubusercontent.com/mitre-attack/attack-stix-data/6c3719993d0401de199203ecc3f369544d9e091c/mobile-attack/mobile-attack-19.1.json'
DIGEST = '423cbceb604770c8997845151fe7cc4813de01033b8cc50c84dd3bd0d96d8322'
CONNECTOR = '3a5d4c18-a47f-485c-896d-dfeea2ae1533'
RELATION = 'relationship--09ad7d9f-d618-46c2-a9f3-e4a943245a72'
AUTHOR = 'The MITRE Corporation'


class CheckError(Exception):
    pass


def check(condition, message):
    if not condition:
        raise CheckError(message)


def source_data():
    with urlopen(URL, timeout=120) as response:
        data = response.read()
    check(hashlib.sha256(data).hexdigest() == DIGEST, 'Pinned Mobile 19.1 SHA-256 mismatch')
    objects = json.loads(data)['objects']
    by_id = {obj['id']: obj for obj in objects}
    patterns = [obj for obj in objects if obj['type'] == 'attack-pattern' and not obj.get('revoked')]
    retired = sum(bool(obj.get('x_mitre_deprecated')) for obj in patterns)
    check((len(objects), len(patterns), retired) == (2635, 137, 13), 'Unexpected Mobile source counts')
    print('PASS ATT&CK Mobile 19.1 SHA-256', DIGEST)
    print(f'STIX objects {len(objects)} | non-revoked patterns {len(patterns)} | deprecated {retired} | active {len(patterns)-retired}')
    return by_id, patterns


def query(api, document, variables=None):
    result = api.query(document, variables)
    check(result.get('data') and not result.get('errors'), 'GraphQL error or empty response')
    return result['data']


def wait_for_work(api):
    start = time.monotonic()
    last = None
    while time.monotonic() - start < 1800:
        result = query(api, """query($id:String!){about{version} connector(id:$id){works{
          status timestamp errors{message} tracking{import_expected_number import_processed_number}
        }}}""", {'id': CONNECTOR})
        check(result['about']['version'] == '7.261124.0', 'Expected OpenCTI 7.261124.0. Check Compose image tags.')
        works = (result['connector'] or {}).get('works') or []
        if works:
            work = max(works, key=lambda w: w['timestamp'])
            required_time = os.environ.get('MOBILE_WORK_STARTED')
            check(not required_time or work['timestamp'] == required_time,
                  'Latest Work timestamp differs. Check the retained Work before claiming a fresh import.')
            numbers = work.get('tracking') or {}
            total = numbers.get('import_expected_number')
            done = numbers.get('import_processed_number')
            errors = len(work.get('errors') or [])
            state = (work['timestamp'], work['status'], done, total, errors)
            if last != state:
                print('OpenCTI', result['about']['version'], '| latest Mobile Work started', work['timestamp'])
                print(f"status {work['status']} processed {done}/{total} errors {errors}", flush=True)
                last = state
            check(not errors, 'Inspect the first error in this Work')
            if work['status'] == 'complete':
                check(done == total == 2050, 'Pinned Work count mismatch. Check the URL, worker and connector version.')
                return
        else:
            check(time.monotonic() - start < 90, 'No retained Mobile Work. Check connector registration and logs.')
        time.sleep(5)
    raise CheckError('Work timeout. Check the worker and queue before retrying.')


def reference_matches(row, source):
    ref = next(r for r in source['external_references'] if r['source_name'] == 'mitre-attack')
    return any(item['node']['external_id'] == ref['external_id'] and item['node']['url'] == ref['url']
               for item in row['externalReferences']['edges'])


def compare_patterns(api, objects, patterns):
    identities = {}
    # OpenCTI limits each query to two attackPattern calls. Creator-only
    # pagination would drop T1521.002, whose source has no created_by_ref.
    for start in range(0, len(patterns), 2):
        batch = patterns[start:start + 2]
        variables = {f'p{i}': pattern['id'] for i, pattern in enumerate(batch)}
        args = ','.join('$' + key + ':String!' for key in variables)
        fields = ''.join(key + ':attackPattern(id:$' + key + '''){
          id name revoked createdBy{name} externalReferences(first:100){edges{node{external_id url}}}
        }''' for key in variables)
        rows = query(api, 'query(' + args + '){' + fields + '}', variables)
        for key, pattern in zip(variables, batch):
            row = rows[key]
            message = 'Source mismatch for STIX ID ' + pattern['id']
            check(row and not row['revoked'] and row['name'] == pattern['name'].strip(), message)
            creator = objects[pattern['created_by_ref']]['name'] if 'created_by_ref' in pattern else None
            check((row.get('createdBy') or {}).get('name') == creator and reference_matches(row, pattern), message)
            if not creator:
                external = pattern['external_references'][0]['external_id']
                print('MATCH', external, '| created_by_ref absent in source, createdBy null in OpenCTI')
            identities[pattern['id']] = row['id']
    check(len(set(identities.values())) == len(patterns), 'Multiple techniques merged into one ID')
    print(f'PASS {len(identities)}/{len(patterns)} distinct patterns | STIX ID, name, author, external ID and URL')
    return identities


def compare_relation(api, objects, identities):
    source = objects[RELATION]
    left, right = objects[source['source_ref']], objects[source['target_ref']]
    result = query(api, """query($id:String!, $left:String!){
      courseOfAction(id:$left){id}
      stixCoreRelationship(id:$id){relationship_type description is_inferred createdBy{name}
        from{... on CourseOfAction{id name externalReferences(first:100){edges{node{external_id url}}}}}
        to{... on AttackPattern{id name x_mitre_id}}}
    }""", {'id': RELATION, 'left': left['id']})
    row = result['stixCoreRelationship']
    check(row and row['is_inferred'] is False and row['relationship_type'] == source['relationship_type'] == 'mitigates',
          'Expected a direct mitigates relationship')
    check(row['description'] == source['description'] and row['createdBy']['name'] == AUTHOR,
          'Relationship description or author differs')
    check(row['from']['id'] == result['courseOfAction']['id'] and row['from']['name'] == left['name']
          and reference_matches(row['from'], left), 'M1011 source or external reference mismatch')
    check(row['to']['id'] == identities[right['id']] and row['to']['x_mitre_id'] == 'T1660',
          'T1660 target or direction mismatch')
    print(f"PASS M1011 {row['from']['name']} -> {row['relationship_type']} -> T1660 {row['to']['name']}")
    print('PASS direct relationship | source description and MITRE author match')


def main():
    logging.disable(logging.CRITICAL)
    url = os.environ.get('OPENCTI_URL')
    check(url == 'http://opencti:8080', 'Run inside the isolated handbook worker')
    api = OpenCTIApiClient(url, os.environ['OPENCTI_TOKEN'], log_level='ERROR')
    print('Read at', datetime.now(timezone.utc).isoformat(timespec='seconds'))
    print('Scope: latest retained Work. A successful check alone does not prove a new import.')
    wait_for_work(api)
    objects, patterns = source_data()
    compare_relation(api, objects, compare_patterns(api, objects, patterns))


if __name__ == '__main__':
    try:
        main()
    except CheckError as error:
        sys.exit('FAIL ' + str(error))
    except Exception as error:
        sys.exit('FAIL ' + type(error).__name__ + ' (details withheld). Check the platform, permissions and source connectivity.')
