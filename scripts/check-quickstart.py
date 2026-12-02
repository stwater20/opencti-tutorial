#!/usr/bin/env python3
"""Exercise quick-start failure paths with an isolated fake Docker executable."""
from pathlib import Path
import os, shutil, subprocess, tempfile, json

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='opencti-quickstart-') as folder:
    temp=Path(folder); lab=temp/'lab'; lab.mkdir(); binary=temp/'bin'; binary.mkdir()
    for name in ['start.sh','stop.sh','init-env.py','compose.yaml']:
        shutil.copyfile(ROOT/'lab'/name,lab/name)
    (lab/'http-check.py').write_text("print('PASS isolated HTTP-check stub')\n")
    docker=binary/'docker'
    docker.write_text('''#!/usr/bin/env python3
import os,sys,json
args=sys.argv[1:]
with open(os.environ['MOCK_CALLS'],'a') as f:f.write(json.dumps(args)+'\\n')
context=args[1] if args[:1]==['--context'] else os.environ.get('DOCKER_CONTEXT','')
if args[:1]==['--context']:args=args[2:]
mode=os.environ.get('MOCK_MODE','ok')
if args[:3]==['compose','up','--help']:
 if mode=='broken-help':sys.exit(1)
 print('--wait --wait-timeout' if mode!='old-compose' else 'old help');sys.exit(0)
if args[:2]==['context','inspect']:
 print('ssh://remote.example' if mode=='remote' or context=='remote-context' else 'unix:///tmp/mock-docker.sock');sys.exit(0)
if args==['info']:sys.exit(1 if mode=='daemon-down' else 0)
if 'config' in args:sys.exit(1 if mode=='bad-config' else 0)
if 'up' in args:sys.exit(17 if mode=='startup-fails' else 0)
sys.exit(0)
''')
    docker.chmod(0o755)
    calls=temp/'calls.jsonl'
    env={**os.environ,'PATH':str(binary)+os.pathsep+os.environ['PATH'],'MOCK_CALLS':str(calls)}
    for name in ['DOCKER_HOST','DOCKER_CONTEXT','OPENCTI_DOCKER_CONTEXT','OPENCTI_WAIT_SECONDS']:
        env.pop(name,None)
    def run(mode='ok',extra=None,script='start.sh'):
        calls.write_text('')
        process=subprocess.run(['bash',str(lab/script)],env={**env,'MOCK_MODE':mode,**(extra or {})},capture_output=True,text=True)
        return process, [json.loads(line) for line in calls.read_text().splitlines()]
    for mode in ['old-compose','broken-help','remote','daemon-down']:
        p,cmds=run(mode);assert p.returncode==2,(mode,p.stdout,p.stderr)
        assert not (lab/'.env').exists(),mode
        assert not any('up' in c and '--help' not in c for c in cmds),mode
    for invalid_wait in ['0','3601','-1','oops','99999999999999999999999999999999']:
        p,cmds=run(extra={'OPENCTI_WAIT_SECONDS':invalid_wait});assert p.returncode==2 and not cmds
    p,cmds=run(extra={'DOCKER_HOST':'ssh://remote.example'});assert p.returncode==2 and not cmds
    p,cmds=run();assert p.returncode==0,(p.stdout,p.stderr)
    original=(lab/'.env').read_bytes()
    assert (lab/'.env').stat().st_mode & 0o777 == 0o600
    values=[line.split('=',1)[1] for line in original.decode().splitlines() if any(k in line.split('=',1)[0] for k in ['PASSWORD','TOKEN','KEY'])]
    assert all(value not in p.stdout+p.stderr for value in values)
    p,cmds=run(extra={'OPENCTI_DOCKER_CONTEXT':'colima-opencti-tutorial','OPENCTI_WAIT_SECONDS':'45'})
    assert p.returncode==0 and (lab/'.env').read_bytes()==original
    assert all(c[:2]==['--context','colima-opencti-tutorial'] for c in cmds)
    assert any('--wait-timeout' in c and '45' in c for c in cmds)
    # Docker gives context variables priority over DOCKER_HOST. Validate and use
    # the same effective endpoint, including when a local lab override is set.
    for script in ['start.sh','stop.sh']:
        p,cmds=run(extra={'DOCKER_CONTEXT':'remote-context','DOCKER_HOST':'unix:///tmp/local.sock'},script=script)
        assert p.returncode==2 and not any(c[-1:] == ['stop'] or ('up' in c and '--help' not in c) for c in cmds)
        p,cmds=run(extra={'DOCKER_CONTEXT':'local-context','DOCKER_HOST':'ssh://remote.example'},script=script)
        assert p.returncode==0 and all(c[:2]==['--context','local-context'] for c in cmds)
        p,cmds=run(extra={'OPENCTI_DOCKER_CONTEXT':'lab-context','DOCKER_CONTEXT':'remote-context','DOCKER_HOST':'ssh://remote.example'},script=script)
        assert p.returncode==0 and all(c[:2]==['--context','lab-context'] for c in cmds)
        assert (lab/'.env').read_bytes()==original
    for mode in ['bad-config','startup-fails']:
        p,cmds=run(mode);assert p.returncode!=0
        assert (lab/'.env').read_bytes()==original
        assert not any('down' in c or '--remove-orphans' in c for c in cmds)
        assert all(value not in p.stdout+p.stderr for value in values)
        assert 'Existing configuration and volumes were kept' in p.stderr
    p,cmds=run(script='stop.sh');assert p.returncode==0
    assert any(c[-1]=='stop' for c in cmds)
    assert not any('down' in c or '-v' in c for c in cmds)
    assert (lab/'.env').read_bytes()==original
print('PASS quick-start mocks: daemon/version/context/config/startup failures, bounded wait, secret non-disclosure, credential preservation and volume-safe stop')
print('LIMIT: mocked Docker and HTTP check; real-engine verification is recorded separately.')
