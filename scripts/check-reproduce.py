#!/usr/bin/env python3
"""Offline guardrail tests. Use temporary files and fake engines only."""
from contextlib import redirect_stdout
from importlib.util import spec_from_file_location, module_from_spec
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import os
import runpy
import shutil

root = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('replay', root/'lab/reproduce/run.py')
r = module_from_spec(spec)
spec.loader.exec_module(r)


def refused(function, *args):
    try:
        function(*args)
    except r.Failure:
        return
    raise AssertionError('Guard accepted invalid input')


with TemporaryDirectory() as work:
    lab = Path(work)/'lab'
    here = lab/'reproduce'
    here.mkdir(parents=True)
    for name in r.FILES | {'reproduce/lock.json'}:
        shutil.copyfile(r.LAB/name, lab/name)
    r.LAB, r.HERE, r.OVERLAY = lab, here, here/'compose.lock.yaml'
    r.STATE, r.ENV = Path(work)/'private', Path(work)/'private/.env'
    lock = r.check_inputs()
    source = json.loads((root/'verification/mitre-expanded-summary.json').read_bytes())
    original = json.loads((root/'verification/environment.json').read_bytes())
    assert lock['platform'] == original['platform_version']
    assert all(source['sources']['ics']['source'][k] == v for k, v in lock['ics'].items())
    overlay = r.OVERLAY.read_text()
    for image in original['images']:
        assert image['digests'][0] in overlay
    assert 'opencti/connector-mitre@' + source['connector_image_digest'] in overlay
    for key in ('url', 'version', 'sha256', 'platform'):
        wrong = json.loads(json.dumps(lock))
        (wrong if key == 'platform' else wrong['ics'])[key] = 'invalid'
        (here/'lock.json').write_text(json.dumps(wrong))
        refused(r.check_inputs)
    (here/'lock.json').write_text(json.dumps(lock))
    (lab/'sample-bundle.json').write_text('{}')
    refused(r.check_inputs)
    with patch.dict(os.environ, {'DOCKER_HOST':'tcp://example.invalid', 'OPENCTI_ADMIN_TOKEN':'override',
                                 'COMPOSE_PROFILES':'ics', 'MINIO_ROOT_PASSWORD':'override'}, clear=True):
        refused(r.docker_cli)
        assert not {'OPENCTI_ADMIN_TOKEN','COMPOSE_PROFILES','MINIO_ROOT_PASSWORD'} & r.isolated_env().keys()
    with patch.object(r, 'run', return_value=b'existing-volume'):
        refused(r.credentials, [], 'verify')
        assert not r.ENV.exists()
    out = StringIO()
    with redirect_stdout(out), patch.object(r, 'run', return_value=b''):
        assert not r.credentials([], 'stop')
        assert r.credentials([], 'verify')
        saved = r.ENV.read_text()
        assert r.ENV.stat().st_mode & 0o777 == 0o600
        assert r.credentials([], 'verify') and saved == r.ENV.read_text()
        alt = r.STATE/'second.env'
        runpy.run_path(str(lab/'init-env.py'))['create'](alt)
    secondary = dict(s.split('=',1) for s in alt.read_text().splitlines())
    for line in saved.splitlines():
        name, value = line.split('=',1)
        if any(word in name for word in ('PASSWORD','TOKEN','KEY')):
            assert value not in out.getvalue() and value != secondary[name]
    for invalid in (saved.split('\n',1)[1], saved + saved, saved.replace('OPENCTI_ADMIN_TOKEN=', 'UNEXPECTED='),
                    saved.replace(r.VERSION, 'latest'), saved.replace('OPENCTI_HEALTH_KEY=', 'OPENCTI_HEALTH_KEY=\n')):
        r.ENV.write_text(invalid)
        refused(r.credentials, [], 'verify')
    r.ENV.write_text(saved)
    r.ENV.chmod(0o644)
    refused(r.credentials, [], 'up')
    r.ENV.unlink()
    r.ENV.symlink_to(alt)
    refused(r.credentials, [], 'up')
print('PASS release pins, tamper detection, local-only engine, shell isolation, key uniqueness, permissions and preservation')
