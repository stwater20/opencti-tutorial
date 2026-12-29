#!/usr/bin/env python3
"""Exercise the Mobile readback offline with synthetic STIX and a read-only API stub."""
from contextlib import redirect_stdout
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'lab'
LOCK = json.loads((LAB / 'reproduce/lock.json').read_bytes())
RUN, RECHECK = [(ROOT / 'verification' / name).read_text() for name in ('mobile.txt', 'mobile-recheck.txt')]
STARTED = re.search(r'latest Mobile Work started (\S+)', RUN).group(1)
spec = spec_from_file_location('mobile', LAB / 'mobile-check.py')
mobile = module_from_spec(spec)
with patch.dict(sys.modules, pycti=SimpleNamespace(OpenCTIApiClient=None)), patch.object(sys, 'dont_write_bytecode', True):
    spec.loader.exec_module(mobile)


def entity(key, name, external_id, kind='attack-pattern'):
    ref = {'source_name': 'mitre-attack', 'external_id': external_id, 'url': 'https://example.invalid/' + external_id}
    obj = {'type': kind, 'id': key, 'name': name, 'external_references': [ref], 'created_by_ref': 'author'}
    row = {'id': 'local-' + key, 'name': name, 'revoked': False, 'createdBy': {'name': mobile.AUTHOR},
           'x_mitre_id': external_id, 'externalReferences': {'edges': [{'node': ref.copy()}]}}
    return obj, row


class MobileReadback(unittest.TestCase):
    def setUp(self):
        self.version = LOCK['platform']
        self.work = {'status': 'complete', 'timestamp': STARTED, 'errors': [],
                     'tracking': {'import_expected_number': 2050, 'import_processed_number': 2050}}
        left, self.action = entity('action', 'User Guidance', 'M1011', 'course-of-action')
        right, self.technique = entity('technique', 'Phishing', 'T1660')
        link = {'id': mobile.RELATION, 'type': 'relationship', 'relationship_type': 'mitigates',
                'source_ref': left['id'], 'target_ref': right['id'], 'description': 'Fixture'}
        self.relation = {'relationship_type': 'mitigates', 'from': self.action, 'to': self.technique,
                         'is_inferred': False, 'createdBy': {'name': mobile.AUTHOR}, 'description': 'Fixture'}
        objects = [left, right, link, {'type': 'identity', 'id': 'author', 'name': mobile.AUTHOR}]
        self.rows = {right['id']: self.technique}
        for i in range(136):
            obj, row = entity(str(i), 'Fixture', 'T1521.002' if i == 0 else f'fixture-{i}')
            if i == 0:
                del obj['created_by_ref']
                row['createdBy'] = None
            obj['x_mitre_deprecated'] = 1 <= i <= 13
            objects.append(obj)
            self.rows[obj['id']] = row
        objects.extend({'id': f'retired-{i}', 'type': 'attack-pattern', 'revoked': True}
                       for i in range(2635 - len(objects)))
        self.payload = json.dumps({'objects': objects}).encode()
        self.digest = sha256(self.payload).hexdigest()

    def query(self, document, variables):
        self.assertTrue(document.startswith('query'))
        if 'connector(' in document:
            self.assertEqual(variables, {'id': mobile.CONNECTOR})
            older = dict(self.work, timestamp='2025-01-01T00:00:00.000Z')
            return {'data': {'about': {'version': self.version}, 'connector': {'works': [older, self.work]}}}
        if 'attackPattern(' in document:
            self.assertLessEqual(len(variables), 2)
            return {'data': {alias: self.rows[key] for alias, key in variables.items()}}
        self.assertEqual(variables, {'id': mobile.RELATION, 'left': 'action'})
        return {'data': {'courseOfAction': self.action, 'stixCoreRelationship': self.relation}}

    def readback(self):
        env = {'OPENCTI_URL': 'http://opencti:8080', 'OPENCTI_TOKEN': 'offline', 'MOBILE_WORK_STARTED': STARTED}
        with patch.dict(os.environ, env, clear=True), patch.object(mobile, 'OpenCTIApiClient', return_value=self), \
             patch.object(mobile, 'urlopen', return_value=BytesIO(self.payload)) as download, \
             patch.object(mobile, 'DIGEST', self.digest), patch.object(mobile.logging, 'disable'), \
             patch.object(mobile.time, 'sleep', side_effect=AssertionError('Unexpected retry')), \
             redirect_stdout(StringIO()) as output:
            mobile.main()
            download.assert_called_once_with(mobile.URL, timeout=120)
            return output.getvalue()

    def test_pins_and_recorded_results(self):
        compose = (LAB / 'compose.mitre-mobile.yaml').read_text()
        self.assertEqual(mobile.URL, LOCK['ics']['url'].replace('ics-attack', 'mobile-attack'))
        self.assertRegex(mobile.URL, r'/[0-9a-f]{40}/mobile-attack/mobile-attack-19\.1\.json$')
        self.assertIn('MITRE_MOBILE_ATTACK_FILE_URL: ' + mobile.URL, compose)
        self.assertIn('CONNECTOR_ID: ' + mobile.CONNECTOR, compose)
        self.assertIn('image: opencti/connector-mitre:${OPENCTI_VERSION:', compose)
        self.assertIn(f"'OPENCTI_VERSION': '{self.version}'", (LAB / 'init-env.py').read_text())
        # The source bytes are synthetic. Check the real digest in both records separately.
        self.assertRegex(mobile.DIGEST, r'^[0-9a-f]{64}$')
        _, scope, result = self.readback().split('\n', 2)
        self.assertIn('SHA-256 ' + self.digest, result)
        self.assertIn('status progress processed 484/2050 errors 0', RUN)
        for record in (RUN, RECHECK):
            self.assertIn('SHA-256 ' + mobile.DIGEST, record)
            start = record.index('OpenCTI ' + self.version)
            self.assertEqual(record[start:].strip(), result.replace(self.digest, mobile.DIGEST).strip())
        self.assertIn(scope, RECHECK)

    def test_reject_other_version(self):
        self.version = 'other'
        with self.assertRaisesRegex(mobile.CheckError, 'Expected OpenCTI'):
            self.readback()

    def test_reject_stale_work(self):
        self.work['timestamp'] = '2025-11-01T00:00:00.000Z'
        with self.assertRaisesRegex(mobile.CheckError, 'timestamp differs'):
            self.readback()

    def test_reject_empty_work(self):
        self.work['tracking'] = dict.fromkeys(self.work['tracking'], 0)
        with self.assertRaisesRegex(mobile.CheckError, 'count mismatch'):
            self.readback()

    def test_reject_work_errors(self):
        self.work['errors'] = [{'message': 'fixture'}]
        with self.assertRaisesRegex(mobile.CheckError, 'first error'):
            self.readback()

    def test_reject_partial_graphql_response(self):
        with patch.object(self, 'query', return_value={'data': {'about': {}}, 'errors': [{'message': 'fixture'}]}), \
             self.assertRaisesRegex(mobile.CheckError, 'GraphQL error'):
            self.readback()

    def test_reject_changed_source(self):
        self.payload += b' '
        with self.assertRaisesRegex(mobile.CheckError, 'SHA-256 mismatch'):
            self.readback()

    def test_reject_merged_techniques(self):
        self.rows['0']['id'] = self.technique['id']
        with self.assertRaisesRegex(mobile.CheckError, 'merged'):
            self.readback()

    def test_reject_changed_reference(self):
        self.technique['externalReferences']['edges'][0]['node']['url'] = 'https://example.invalid/changed'
        with self.assertRaisesRegex(mobile.CheckError, 'Source mismatch'):
            self.readback()

    def test_reject_reversed_relation(self):
        self.relation.update({'from': self.technique, 'to': self.action})
        with self.assertRaisesRegex(mobile.CheckError, 'M1011 source'):
            self.readback()

    def test_reject_inference(self):
        self.relation['is_inferred'] = True
        with self.assertRaisesRegex(mobile.CheckError, 'direct mitigates'):
            self.readback()


if __name__ == '__main__':
    unittest.main()
