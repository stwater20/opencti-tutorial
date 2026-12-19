#!/usr/bin/env python3
"""Rebuild a private, version-locked copy of the public handbook lab."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
PROJECT = 'sectools-opencti-replay-v1'
STATE = Path.home() / '.local' / 'share' / PROJECT
ENV = STATE / '.env'
OVERLAY = HERE / 'compose.lock.yaml'
FILES = {'compose.yaml', 'init-env.py', 'http-check.py', 'verify.py', 'connector-check.py', 'reproduce/run.py',
         'export-check.py', 'sample-bundle.json', 'mitre-expanded-check.py', 'reproduce/compose.lock.yaml'}
ICS = 'connector-mitre-ics'
VERSION = '7.261124.0'


class Failure(Exception):
    """Only fixed, non-sensitive diagnostics may be displayed."""


def require(condition, message):
    if not condition:
        raise Failure(message)


def check_inputs():
    lock = json.loads((HERE / 'lock.json').read_bytes())
    require(set(lock['files']) == FILES, 'Incomplete file list. Use a clean checkout of the release tag.')
    for name in sorted(FILES):
        actual = hashlib.sha256((LAB / name).read_bytes()).hexdigest()
        require(actual == lock['files'][name], 'Lock mismatch in lab/' + name + '. Restore the tagged file.')
    overlay = OVERLAY.read_text()
    refs = re.findall(r'^    image: (\S+)$', overlay, re.M)
    require(len(refs) == 9 and all(re.fullmatch(r'[^@]+@sha256:[a-f0-9]{64}', image) for image in refs),
            'Expected nine immutable image references.')
    require(lock['platform'] == VERSION, 'Platform version mismatch.')
    snapshot = lock['ics']
    urls = re.findall(r'^      MITRE_ICS_ATTACK_FILE_URL: (https://raw\.githubusercontent\.com/mitre-attack/\S+)$',
                      overlay, re.M)
    require(urls == [snapshot['url']] and snapshot['version'] == 'ATT&CK ICS 19.1'
            and re.fullmatch('[0-9a-f]{64}', snapshot['sha256'])
            and snapshot['sha256'] in (LAB / 'mitre-expanded-check.py').read_text(),
            'Unexpected ICS snapshot metadata.')
    print('PASS local input hashes, STIX fixture and nine image pins for ' + VERSION, flush=True)
    return lock


def isolated_env():
    # Compose gives inherited shell variables priority over --env-file.
    names = set(re.findall(r'\$\{(\w+)', (LAB / 'compose.yaml').read_text() + OVERLAY.read_text()))
    return {k: v for k, v in os.environ.items()
            if k not in names and not k.startswith(('COMPOSE_', 'OPENCTI_', 'SOURCE_LAB_'))}


def run(args, stage, timeout=90, data=None):
    # Do not echo stdout/stderr, traces, expanded YAML, API responses or environment values.
    try:
        proc = subprocess.run(args, input=data or b'', cwd=HERE, env=isolated_env(),
                              capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        raise Failure(stage + ' failed to start or exceeded its time limit.') from None
    require(proc.returncode == 0, stage + ' failed. See lab/reproduce/README.md for troubleshooting.')
    return proc.stdout


def docker_cli():
    context = os.environ.get('OPENCTI_DOCKER_CONTEXT') or os.environ.get('DOCKER_CONTEXT')
    host = os.environ.get('DOCKER_HOST') if not context else None
    if not host:
        context = context or run(['docker', 'context', 'show'], 'Read Docker context').decode().strip()
        host = run(['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}', context],
                   'Inspect Docker context').decode().strip()
    require(host.startswith('unix:///'), 'Select a local Docker Unix socket. Remote engines are disabled.')
    docker = ['docker', '--context', context] if context else ['docker', '--host', host]
    version = run(docker + ['compose', 'version', '--short'], 'Docker Compose').decode()
    parts = re.match(r'v?(\d+)\.(\d+)\.(\d+)', version)
    require(parts and tuple(map(int, parts.groups())) >= (2, 24, 4), 'Use Docker Compose 2.24.4 or later.')
    run(docker + ['info', '--format', '{{.ServerVersion}}'], 'Local Docker engine')
    return docker


def validate_env(path):
    expected = {'OPENCTI_VERSION', 'OPENCTI_ADMIN_EMAIL', 'OPENCTI_ADMIN_PASSWORD', 'OPENCTI_ADMIN_TOKEN',
                'OPENCTI_ENCRYPTION_KEY', 'OPENCTI_HEALTH_KEY', 'MINIO_ROOT_USER', 'MINIO_ROOT_PASSWORD',
                'RABBITMQ_USER', 'RABBITMQ_PASSWORD', 'IMPORT_CONNECTOR_ID', 'EXPORT_CONNECTOR_ID'}
    lines = [s for s in path.read_text().splitlines() if s.strip() and not s.startswith('#')]
    values = {}
    for line in lines:
        key, _, value = line.partition('=')
        require(key in expected and key not in values and re.fullmatch(r'[\w@.+/=-]+', value),
                'Missing, duplicate or malformed credential. Restore your original private file.')
        values[key] = value
    require(set(values) == expected and values['OPENCTI_VERSION'] == VERSION,
            'Incomplete or mismatched replay .env. Restore your original private file.')


def credentials(docker, action):
    require(not STATE.is_symlink() and not ENV.is_symlink(), 'Refusing a linked credential path.')
    if not ENV.exists():
        label = 'label=com.docker.compose.project=' + PROJECT
        volumes = run(docker + ['volume', 'ls', '-q', '--filter', label], 'Check existing volumes')
        containers = run(docker + ['ps', '-aq', '--filter', label], 'Check existing containers')
        require(not (volumes.strip() or containers.strip()),
                'Replay data exists without its .env. Restore the matching private file before restarting.')
        if action == 'stop':
            print('No replay project to stop.')
            return False
        STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        require(STATE.stat().st_uid == os.getuid() and not STATE.stat().st_mode & 0o077,
                'The private replay directory must belong to you with mode 0700.')
        runpy.run_path(str(LAB / 'init-env.py'))['create'](ENV)
    for path in (STATE, ENV):
        info = path.stat()
        require(info.st_uid == os.getuid() and not info.st_mode & 0o077,
                'Only the owner may access the replay directory and .env (0700 / 0600).')
    require(stat.S_ISREG(ENV.stat().st_mode) and ENV.stat().st_nlink == 1, 'Expected a private regular file.')
    if action != 'stop':
        validate_env(ENV)
    return True


def validate_compose(compose):
    config = json.loads(run(compose + ['--profile', 'ics', 'config', '--format', 'json'], 'Merge Compose lock'))
    services = config['services']
    refs = re.findall(r'^    image: (\S+)$', OVERLAY.read_text(), re.M)
    require(config['name'] == PROJECT and sorted(s['image'] for s in services.values()) == sorted(refs),
            'Unexpected Compose project or image resolution.')
    ports = [(name, p['host_ip'], str(p['published']), p['target'])
             for name, service in services.items() for p in service.get('ports', [])]
    require(ports == [('opencti', '127.0.0.1', '18081', 8080)], 'Unexpected published port.')
    require(all(v['name'].startswith(PROJECT + '_') for v in config['volumes'].values()),
            'Unexpected volume namespace.')
    print('PASS Compose lock, isolated volumes and loopback binding', flush=True)


def worker(compose, source, stage, options=(), timeout=250):
    command = compose + ['exec', '-T', *options, 'worker', 'python', '-']
    return run(command, stage, timeout, source)


def verify(compose):
    worker(compose, b"""
import os,time
from pycti import OpenCTIApiClient
api = OpenCTIApiClient(os.environ['OPENCTI_URL'], os.environ['OPENCTI_TOKEN'], log_level='ERROR')
for _ in range(60):
    if {'SecTools Lab Import STIX','SecTools Lab Export STIX'} <= {c['name'] for c in api.connector.list()}:
        break
    time.sleep(2)
else:
    raise SystemExit(1)
""", 'Wait for both STIX connectors', timeout=150)
    worker(compose, (LAB / 'verify.py').read_bytes(), 'Seed and query the fictional case')
    print('PASS chapter 05 report, objects, uses direction and stable report ID', flush=True)
    run(compose + ['cp', str(LAB / 'sample-bundle.json'), 'worker:/tmp/sectools-sample.json'], 'Copy fixture')
    worker(compose, (LAB / 'connector-check.py').read_bytes(), 'Fresh STIX import')
    print('PASS chapter 23 fresh import and reserved domain lookup', flush=True)
    result = worker(compose, (LAB / 'export-check.py').read_bytes(), 'Fresh STIX export')
    summary = json.loads(next(line[7:] for line in result.splitlines() if line.startswith(b'RESULT ')))
    require(summary['objects'] == 6, 'Unexpected object count in the fictional report export.')
    print('PASS chapter 23 separate export downloaded, 6 objects including report and uses', flush=True)


def verify_ics(compose, lock):
    source = lock['ics']
    with urlopen(source['url'], timeout=120) as response:
        require(hashlib.sha256(response.read()).hexdigest() == source['sha256'], 'ICS snapshot hash mismatch.')
    print('PASS ICS 19.1 source hash. Starting the one-shot connector.', flush=True)
    run(compose + ['up', '-d', '--no-deps', ICS], 'Start ICS connector', 600)
    run(compose + ['wait', ICS], 'Wait for ICS connector', 1200)
    print('CHECK validating the ICS import queue and source relationships. This can take several minutes.', flush=True)
    result = worker(compose, (LAB / 'mitre-expanded-check.py').read_bytes(), 'Verify ICS source and readback',
                    ['-e', 'SOURCE_LAB_LABEL=ics', '-e', 'SOURCE_LAB_ACTION=baseline'], 2100)
    require(b'PASS direct source relationship' in result and b'RESULT PASS' in result,
            'Missing source relationship evidence.')
    print('PASS chapter 24 readback: 987/987 processed, 109 ICS techniques and Stuxnet --uses--> T0836', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', default='verify', choices=['check','up','verify','ics','stop'])
    action = parser.parse_args().action
    lock = check_inputs()
    if action == 'check':
        return
    require(__debug__ and sys.version_info >= (3, 9), 'Use Python 3.9+ without -O.')
    docker = docker_cli()
    if not credentials(docker, action):
        return
    compose = docker + ['compose', '-p', PROJECT, '--env-file', str(ENV),
                        '-f', str(LAB / 'compose.yaml'), '-f', str(OVERLAY)]
    validate_compose(compose)
    if action == 'stop':
        run(compose + ['--profile', 'ics', 'stop'], 'Stop replay containers', 240)
        print('STOPPED replay project. Credentials and named volumes retained.')
        return
    print('START eight core services. Initial image downloads and startup may take several minutes.', flush=True)
    run(compose + ['up', '-d', '--wait', '--wait-timeout', '600'], 'Start eight core services', 1800)
    try:
        runpy.run_path(str(LAB / 'http-check.py'))['check'](ENV, 18081)
    except Exception:
        raise Failure('Local login/version check failed. Keep the original replay credentials.') from None
    if action == 'verify':
        verify(compose)
    if action == 'ics':
        verify_ics(compose, lock)
    print('READY http://localhost:18081 | credentials remain in the private replay directory.')


if __name__ == '__main__':
    try:
        main()
    except Failure as exc:
        sys.exit('ERROR: ' + str(exc))
    except Exception as exc:
        sys.exit('ERROR: ' + type(exc).__name__ + '. Details suppressed to protect credentials. See the README.')
