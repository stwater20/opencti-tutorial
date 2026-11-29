#!/usr/bin/env python3
"""Scoped CE Form -> Draft -> approval and irreversible fictional-object merge.
Run: cd lab; docker compose exec -T worker python < intake-check.py
Creates unique teaching data only; disables its own Form in finally.
No global workflow/rule changes, existing knowledge updates, deletion or purge.
"""
import json
import os
import sys
import time
import traceback
import uuid
from datetime import datetime, timezone
import requests

BASE = os.environ['OPENCTI_URL'].rstrip('/')
assert BASE == 'http://opencti:8080', 'Only the isolated lab endpoint is supported'
RUN = uuid.uuid4().hex[:12]
NOW = datetime.now(timezone.utc).isoformat(timespec='seconds')
session = requests.Session()
session.headers.update({'Authorization': 'Bearer ' + os.environ['OPENCTI_TOKEN'],
                        'opencti-draft-id': ''})
FORM_ID = None


def log(s):
    print(s, flush=True)


def raw(document, variables=None):
    response = session.post(BASE + '/graphql', json={'query': document, 'variables': variables or {}}, timeout=60)
    response.raise_for_status()
    return response.json()


def query(document, variables=None):
    result = raw(document, variables)
    if result.get('errors'):
        codes = sorted({e.get('extensions', {}).get('code', 'UNKNOWN') for e in result['errors']})
        log('ERROR GraphQL codes: ' + ','.join(codes))
        raise RuntimeError('GraphQL request rejected')
    assert result.get('data') is not None, 'Missing GraphQL data'
    return result['data']


def wait_for(check, label, timeout=150):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        value = check()
        if value:
            return value
        time.sleep(2)
    raise RuntimeError('Timed out: ' + label)


def report_search(name):
    result = query('''query($f:FilterGroup!){reports(first:10,filters:$f){edges{node{id standard_id name description published}}}}''',
                   {'f': {'mode': 'and', 'filters': [{'key':['name'], 'values':[name], 'operator':'eq', 'mode':'or'}], 'filterGroups':[]}})
    return [e['node'] for e in result['reports']['edges']]


def form_draft():
    global FORM_ID
    fields = []
    for name, kind, required in [('name','text',True), ('published','datetime',True), ('description','textarea',False)]:
        fields.append({'id': str(uuid.uuid4()), 'name':name, 'label':name,
                       'type':kind, 'required':required, 'width':'full',
                       'attributeMapping':{'entity':'main_entity','attributeName':name}})
    schema = {'version':'1.0','mainEntityType':'Report','fields':fields,
              'isDraftByDefault':True,'allowDraftOverride':False,
              'draftDefaults':{'name':{'isEditable':False,'isRequired':True,
                                     'defaultValue':'SecTools Lab intake draft ' + RUN}}}
    form = query('''mutation($i:FormAddInput!){formAdd(input:$i){id name active form_schema}}''',
                 {'i':{'name':'SecTools Lab intake ' + RUN,'description':'Fictional isolated intake exercise',
                       'active':True,'form_schema':json.dumps(schema)}})['formAdd']
    FORM_ID = form['id']
    assert form['active'] and json.loads(form['form_schema']) == schema
    log('ARTIFACT form ' + json.dumps({'id':FORM_ID,'name':form['name']}))
    mutation = '''mutation($i:FormSubmissionInput!,$draft:Boolean!){formSubmit(input:$i,isDraft:$draft){success entityId bundleId message}}'''
    snapshot_query = '''query($s:String!){reports(search:$s,first:10){edges{node{id}}} draftWorkspaces(search:$s,first:10){edges{node{id}}}}'''
    before_bad = query(snapshot_query, {'s':RUN})
    bad = raw(mutation, {'i':{'formId':FORM_ID,'values':json.dumps({'published':NOW})},'draft':True})
    assert any('Required field "name" is missing' in e.get('message','') for e in bad.get('errors',[])), 'Missing-name rejection was not specific'
    assert query(snapshot_query, {'s':RUN}) == before_bad, 'Rejected submission changed matching Reports or Drafts'
    log('PASS missing Report name rejected explicitly; matching main Reports and Drafts unchanged')
    name = 'SecTools Lab Form Report ' + RUN
    description = 'Fictional source intake: login.example; purpose unknown; verify original records.'
    assert not report_search(name), 'Unique report already exists'
    submitted = query(mutation, {'i':{'formId':FORM_ID,'values':json.dumps({'name':name,'published':NOW,'description':description})},'draft':True})['formSubmit']
    assert submitted['success'] and submitted['entityId']
    draft_id = submitted['entityId']
    log('ARTIFACT submission ' + json.dumps(submitted))

    def ready():
        draft = query('''query($id:String!){draftWorkspace(id:$id){id name draft_status processingCount objectsCount{totalCount} works(first:10){id status errors{message}}}}''', {'id':draft_id})['draftWorkspace']
        assert draft, 'Submission did not identify a Draft'
        assert not any(w.get('errors') for w in draft['works'] or []), 'Draft import work reported errors'
        if draft['processingCount'] == 0 and draft['objectsCount']['totalCount'] == 1:
            return draft
        return None
    draft = wait_for(ready, 'Form worker import into draft')
    entities = query('''query($id:String!){draftWorkspaceEntities(draftId:$id,first:10){edges{node{id standard_id entity_type ... on Report{name description published}}}}}''', {'id':draft_id})['draftWorkspaceEntities']['edges']
    assert len(entities)==1 and entities[0]['node']['entity_type']=='Report'
    entity = entities[0]['node']
    assert entity['name']==name and entity['description']==description
    assert not report_search(name), 'Main knowledge changed before approval'
    log('PASS draft isolation: exact Report name/description present in draft; main search empty')
    log('ARTIFACT draft ' + json.dumps(draft))
    log('OBSERVED Form draft may expose no works; readiness verified by processingCount=0 and exact entity read-back')
    work = query('''mutation($id:ID!){draftWorkspaceValidate(id:$id){id status}}''', {'id':draft_id})['draftWorkspaceValidate']
    log('ARTIFACT approval_work ' + json.dumps(work))

    def approved():
        state = query('query($id:ID!){work(id:$id){id status errors{message}}}', {'id':work['id']})['work']
        assert not state.get('errors'), 'Approval work reported errors'
        found = report_search(name)
        return found if state['status']=='complete' and len(found)==1 else None
    report = wait_for(approved, 'Approval and main Report read-back')[0]
    assert report['standard_id']==entity['standard_id'] and report['description']==description
    assert datetime.fromisoformat(report['published'].replace('Z','+00:00')) == datetime.fromisoformat(NOW)
    status = query('query($id:String!){draftWorkspace(id:$id){draft_status}}', {'id':draft_id})['draftWorkspace']['draft_status']
    assert status=='validated'
    log('PASS approval: work complete without errors; draft validated; same STIX standard_id and exact fields in main')
    log('ARTIFACT draft_report ' + json.dumps(entity))
    log('ARTIFACT published_report ' + json.dumps(report))


def merge_fixture():
    primary_description = 'Fictional merge exercise. Secondary note deliberately copied before merge: verify source.'
    objects = []
    for suffix in ['A','B','control']:
        item = query('''mutation($i:MalwareAddInput!){malwareAdd(input:$i){id name description aliases}}''',
            {'i':{'name':'SecTools Lab Merge ' + suffix + ' ' + RUN,'is_family':False,
                  'description':primary_description if suffix=='A' else 'Fictional exercise only; verify source.',
                  'aliases':['sectools-merge-alias-' + suffix + '-' + RUN]}})['malwareAdd']
        objects.append(item)
    a,b,control = objects
    assert len({x['id'] for x in objects})==3
    relation = query('''mutation($i:StixCoreRelationshipAddInput!){stixCoreRelationshipAdd(input:$i){id relationship_type fromId toId}}''',
                     {'i':{'fromId':b['id'],'toId':control['id'],'relationship_type':'related-to',
                           'description':'Fictional merge transfer check ' + RUN}})['stixCoreRelationshipAdd']
    report = query('''mutation($i:ReportAddInput!){reportAdd(input:$i){id name objects(first:10){edges{node{... on BasicObject{id}}}}}}''',
                   {'i':{'name':'SecTools Lab Merge container ' + RUN,'published':NOW,
                         'description':'Only fictional merge fixtures','objects':[b['id']]}})['reportAdd']
    assert relation['fromId']==b['id'] and relation['toId']==control['id']
    assert {e['node']['id'] for e in report['objects']['edges']}=={b['id']}
    log('ARTIFACT merge_before ' + json.dumps({'objects':objects,'relationship':relation,'report':report}))
    # Irreversible: both IDs above were created in this invocation; never accept caller-supplied IDs.
    merged = query('''mutation($id:ID!,$others:[String]!){stixEdit(id:$id){merge(stixObjectsIds:$others){id ... on Malware{name description aliases}}}}''',
                   {'id':a['id'],'others':[b['id']]})['stixEdit']['merge']
    assert merged['id']==a['id'] and merged['name']==a['name'] and merged['description']==primary_description
    assert b['name'] in merged['aliases'] and b['aliases'][0] in merged['aliases']

    def transferred():
        current = query('''query($r:String!,$p:String!,$c:String!,$b:String!){stixCoreRelationship(id:$r){id fromId toId} report(id:$p){id objects(first:10){edges{node{... on BasicObject{id}}}}} malware(id:$c){id name description aliases} secondary:malware(id:$b){id}}''',
                        {'r':relation['id'],'p':report['id'],'c':control['id'],'b':b['id']})
        edge=current['stixCoreRelationship']
        ids={e['node']['id'] for e in current['report']['objects']['edges']}
        return current if edge and edge['fromId']==a['id'] and edge['toId']==control['id'] and ids=={a['id']} else None
    after = wait_for(transferred,'Merge relationship and container transfer')
    assert after['malware']==control, 'Unmerged control changed'
    assert after['secondary'] is None or after['secondary']['id']==a['id'], 'Secondary remains separate'
    log('PASS merge: primary ID/name/description retained; secondary name and alias preserved')
    log('PASS merge: original relationship now points from primary; Report references primary; control unchanged')
    log('ARTIFACT merge_after ' + json.dumps({'primary':merged,'readback':after}))


def main():
    log('RUN ' + RUN + ' UTC ' + NOW)
    version = query('query{about{version}}')['about']['version']
    assert version=='7.261124.0', 'Pinned lab version required'
    log('PASS isolated endpoint and pinned version ' + version)
    form_draft()
    merge_fixture()
    log('LIMIT API-only: no UI clicks, restricted submitter RBAC, additional form entities, global workflows or production data tested')
    log('RESULT PASS Form -> Draft -> approval and two fictional objects merged; evidence objects retained')


if __name__=='__main__':
    exit_code=0
    try:
        main()
    except Exception as error:
        # Exception text may contain HTTP/request details; never print credentials or raw responses.
        log('FAIL RUN ' + RUN + ' ' + type(error).__name__ + ' at script line ' + str(traceback.extract_tb(error.__traceback__)[-1].lineno))
        exit_code=1
    finally:
        if FORM_ID:
            try:
                form=query('''mutation($id:ID!){formFieldPatch(id:$id,input:[{key:"active",value:["false"]}]){id active}}''', {'id':FORM_ID})['formFieldPatch']
                assert form['active'] is False
                log('CLEANUP RUN ' + RUN + ' own Form inactive; no knowledge objects removed')
            except Exception:
                log('FAIL cleanup: administrator must deactivate own Form ID ' + FORM_ID)
                exit_code=1
    sys.exit(exit_code)
