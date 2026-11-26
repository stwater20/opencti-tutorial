#!/usr/bin/env python3
"""Run inside the bundled worker: docker compose exec -T worker python < verify.py.
Creates only the named fictional SecTools Lab sample; safe to rerun in this lab.
Never prints credentials. Intended for this isolated lab, not a production tenant.
"""
import os
import json
from pycti import OpenCTIApiClient
api = OpenCTIApiClient(os.environ['OPENCTI_URL'], os.environ['OPENCTI_TOKEN'], log_level='ERROR')
version = api.query('query { about { version } me { name } }')['data']
assert version['about']['version'] == '7.261124.0', 'Unexpected platform version'
print('PASS authenticated GraphQL: OpenCTI ' + version['about']['version'])
identity = api.identity.create(name='SecTools Lab', type='Organization', description='Fictional training organization; not threat attribution.')
report = api.report.create(name='SecTools Lab — 釣魚事件建模練習', description='Fictional training case. login.example has unknown purpose. No real threat attribution.', published='2026-11-27T00:00:00Z', report_types=['threat-report'], createdBy=identity['id'], confidence=50)
actor = api.intrusion_set.create(name='Demo Intrusion Set', description='Fictional training activity cluster.', createdBy=identity['id'], confidence=50)
malware = api.malware.create(name='Demo Malware', description='Fictional training malware; no executable sample.', is_family=True, createdBy=identity['id'], confidence=50)
domain = api.stix_cyber_observable.create(observableData={'type':'domain-name','value':'login.example'}, createdBy=identity['id'])
relationship = api.stix_core_relationship.create(fromId=actor['id'], toId=malware['id'], relationship_type='uses', description='Fictional assumption for the SecTools Lab training case.', createdBy=identity['id'], confidence=50)
for obj in [actor, malware, domain, relationship]:
    api.report.add_stix_object_or_stix_relationship(id=report['id'], stixObjectOrStixRelationshipId=obj['id'])
readback = api.report.read(id=report['id'])
assert readback['name'] == 'SecTools Lab — 釣魚事件建模練習'
relation = api.stix_core_relationship.read(id=relationship['id'])
assert relation['from']['id'] == actor['id'] and relation['to']['id'] == malware['id']
print('PASS write/read: report + intrusion set + malware + domain + uses relationship')
print('PASS relationship direction: Demo Intrusion Set --uses--> Demo Malware')
again = api.report.create(name='SecTools Lab — 釣魚事件建模練習', published='2026-11-27T00:00:00Z', report_types=['threat-report'], createdBy=identity['id'])
assert again['id'] == report['id']
print('PASS rerun: report identity remains stable')
exported = api.stix2.get_stix_bundle_or_object_from_entity_id('Report', report['id'], mode='full')
assert exported['type'] == 'bundle'
objects = exported['objects']
assert any(o.get('type') == 'report' for o in objects)
assert any(o.get('type') == 'relationship' and o.get('relationship_type') == 'uses' for o in objects)
print('PASS STIX export: report and uses relationship present; objects=' + str(len(objects)))
connectors = [c['name'] for c in api.connector.list()]
assert 'SecTools Lab Import STIX' in connectors and 'SecTools Lab Export STIX' in connectors
print('PASS connector registration: import + export')
print('RESULT ' + json.dumps({'report_id':report['id'],'relationship_id':relationship['id'],'export_objects':len(objects)},ensure_ascii=False))
