#!/usr/bin/env python3
"""CE API check: dashboard configuration round-trip and local anonymous sharing.

docker --context colima-opencti-tutorial compose -f lab/compose.yaml \
  exec -T worker python < lab/dashboard-check.py

Creates only uniquely named fictional Reports and workspaces in the loopback lab.
Never prints credentials. Anonymous HTTP uses a fresh session without cookies or
Authorization. Its own public dashboard is always disabled in finally and checked.
No Internet-facing hosting, real intelligence, or user/group settings are changed.
"""
import base64
import copy
import json
import os
import time
import uuid
from datetime import datetime, timezone

import requests
from pycti import OpenCTIApiClient
from pycti.api.opencti_api_client import File

BASE = os.environ['OPENCTI_URL'].rstrip('/')
api = OpenCTIApiClient(BASE, os.environ['OPENCTI_TOKEN'], log_level='ERROR')
anon = requests.Session()
anon.trust_env = False
RUN = uuid.uuid4().hex[:12]
PREFIX = 'SecTools Public ' + RUN
PUBLIC_ID = None
URI = 'sectools-lab-' + RUN


def log(text):
    print(text, flush=True)


def query(document, variables=None):
    result = api.query(document, variables)
    assert result.get('data') and not result.get('errors'), 'Authenticated GraphQL failed'
    return result['data']


def anonymous(document, variables=None):
    assert 'Authorization' not in anon.headers and not anon.cookies
    response = anon.post(BASE + '/graphql', json={'query':document,'variables':variables or {}}, timeout=30)
    assert response.status_code in (200,400,401,403), 'Unexpected anonymous HTTP status'
    return response.json()


def wait_for(check, reason, timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = check()
        if result:
            return result
        time.sleep(2)
    raise RuntimeError('Timed out: ' + reason)


def encode(value):
    return base64.b64encode(json.dumps(value,ensure_ascii=False).encode()).decode()


def decode(value):
    return json.loads(base64.b64decode(value))


def report(name, marking):
    result = api.report.create(name=name,description='Fictional dashboard sharing exercise; no real intelligence.',
        published=datetime.now(timezone.utc).isoformat(),report_types=['threat-report'],objectMarking=[marking])
    return query('query($id:String!){report(id:$id){id name objectMarking{id}}}',{'id':result['id']})['report']


def selection(prefix):
    return {'label':'','number':10,'sort_by':'created_at','sort_mode':'desc','attribute':'entity_type',
      'date_attribute':'created_at','perspective':'entities','isTo':True,
      'filters':{'mode':'and','filters':[
        {'key':['entity_type'],'values':['Report'],'operator':'eq','mode':'or'},
        {'key':['name'],'values':[prefix],'operator':'starts_with','mode':'or'}],'filterGroups':[]},
      'dynamicFrom':{'mode':'and','filters':[],'filterGroups':[]},
      'dynamicTo':{'mode':'and','filters':[],'filterGroups':[]},
      'columns':[{'attribute':'name','label':'Name'},{'attribute':'objectMarking'}]}


def public_data(list_id, number_id):
    return anonymous('''query($uri:String!,$list:String!,$number:String!){
      publicStixCoreObjects(uriKey:$uri,widgetId:$list){edges{node{id ... on Report{name}}}}
      publicStixCoreObjectsNumber(uriKey:$uri,widgetId:$number){count total}
    }''',{'uri':URI,'list':list_id,'number':number_id})


def assert_public(result, ids):
    assert not result.get('errors'), 'Public widget query returned errors'
    data = result['data']
    rows = data['publicStixCoreObjects']['edges']
    assert {edge['node']['id'] for edge in rows} == set(ids), 'Public widget selection/marking mismatch'
    assert data['publicStixCoreObjectsNumber']['total'] == len(ids), 'Number total and List disagree'
    return rows


def main():
    global PUBLIC_ID
    log('RUN ' + RUN + ' UTC ' + datetime.now(timezone.utc).isoformat())
    initial = query('query{about{version} me{id} markingDefinitions(first:100){edges{node{id definition}}}}')
    log('PASS API connected: OpenCTI ' + initial['about']['version'])
    markings = {e['node']['definition']:e['node']['id'] for e in initial['markingDefinitions']['edges']}
    clear = report(PREFIX + ' clear visible',markings['TLP:CLEAR'])
    red = report(PREFIX + ' red restricted',markings['TLP:RED'])
    outside = report('SecTools Outside '+RUN,markings['TLP:CLEAR'])
    selected = query('''query($filters:FilterGroup!){reports(first:20,filters:$filters){edges{node{id}}}}''',
                     {'filters':selection(PREFIX)['filters']})['reports']['edges']
    assert {e['node']['id'] for e in selected} == {clear['id'],red['id']}
    log('PASS admin positive control sees two scoped Reports; third outside-name control excluded')

    workspace = query('''mutation($input:WorkspaceAddInput!){workspaceAdd(input:$input){id}}''',
      {'input':{'name':'SecTools Lab dashboard source '+RUN,'type':'dashboard',
       'description':'Fictional local-only dashboard export/import and sharing test.'}})['workspaceAdd']
    list_id, number_id = str(uuid.uuid4()),str(uuid.uuid4())
    manifest = {'config':{},'widgets':{}}
    for index,(identifier,kind) in enumerate([(list_id,'list'),(number_id,'number')]):
        manifest['widgets'][identifier] = {'id':identifier,'type':kind,'perspective':'entities',
          'parameters':{'title':'Fictional '+kind+' '+RUN},'dataSelection':[selection(PREFIX)],
          'layout':{'i':identifier,'x':0,'y':index*4,'w':12 if kind=='list' else 4,'h':4 if kind=='list' else 2,
                    'moved':False,'static':False}}
    query('''mutation($id:ID!,$input:[EditInput!]!){workspaceFieldPatch(id:$id,input:$input){id}}''',
          {'id':workspace['id'],'input':[{'key':'manifest','value':[encode(manifest)]}]})
    fields = 'id name type manifest authorizedMembers{member_id access_right} toConfigurationExport'
    saved = query('query($id:String!){workspace(id:$id){'+fields+'}}',{'id':workspace['id']})['workspace']
    exported = json.loads(saved['toConfigurationExport'])
    assert exported['type']=='dashboard' and exported['openCTI_version']==initial['about']['version']
    assert decode(exported['configuration']['manifest']) == manifest
    exported['configuration']['name'] = 'SecTools Lab dashboard imported '+RUN
    imported_id = query('mutation($file:Upload!){workspaceConfigurationImport(file:$file)}',
       {'file':File('dashboard-'+RUN+'.json',json.dumps(exported).encode(),'application/json')})['workspaceConfigurationImport']
    imported = query('query($id:String!){workspace(id:$id){'+fields+'}}',{'id':imported_id})['workspace']
    assert imported_id != workspace['id'] and imported['type']=='dashboard'
    assert decode(imported['manifest']) == manifest
    assert imported['authorizedMembers'] == [{'member_id':initial['me']['id'],'access_right':'admin'}]
    log('PASS Dashboard configuration export/import/fresh readback: List and Number layouts/filters retained; distinct ID; importer-only admin')
    log('ARTIFACT dashboards '+json.dumps({'source':workspace['id'],'imported':imported_id,'list_widget':list_id,'number_widget':number_id}))

    bad = copy.deepcopy(exported)
    bad['type'] = 'widget'
    try:
        query('mutation($file:Upload!){workspaceConfigurationImport(file:$file)}',
           {'file':File('wrong-type-'+RUN+'.json',json.dumps(bad).encode(),'application/json')})
    except ValueError as error:
        assert 'FUNCTIONAL_ERROR' in str(error)
        assert 'Invalid type. Please import OpenCTI dashboard-type only' in str(error)
        assert "'reason': 'widget'" in str(error)
        log('PASS negative import: widget-type file rejected by dashboard importer')
    else:
        raise AssertionError('Wrong configuration type accepted')

    pub = query('''mutation($input:PublicDashboardAddInput!){publicDashboardAdd(input:$input){id enabled uri_key}}''',
      {'input':{'name':'SecTools Lab public fixture '+RUN,'uri_key':URI,'dashboard_id':imported_id,
       'description':'Fictional lab-only snapshot; disabled automatically after validation.',
       'enabled':True,'allowed_markings_ids':[markings['TLP:CLEAR']]}})['publicDashboardAdd']
    PUBLIC_ID = pub['id']
    log('ARTIFACT public dashboard '+json.dumps(pub))
    def readable():
        r = public_data(list_id,number_id)
        return r if not r.get('errors') and r.get('data',{}).get('publicStixCoreObjects') else None
    data = wait_for(readable,'public widget available')
    rows = assert_public(data,[clear['id']])
    log('PASS anonymous enabled widgets: one CLEAR row and Number=1; scoped RED and outside-name controls absent')
    log('ARTIFACT anonymous rows '+json.dumps(rows,ensure_ascii=False))

    meta_query = 'query($uri:String!){publicDashboardByUriKey(uri_key:$uri){id name enabled public_manifest}}'
    meta = anonymous(meta_query,{'uri':URI})
    assert not meta.get('errors') and meta['data']['publicDashboardByUriKey']['enabled']
    public_manifest = meta['data']['publicDashboardByUriKey']['public_manifest']
    decoded_public = decode(public_manifest)
    assert all('filters' not in w['dataSelection'][0] for w in decoded_public['widgets'].values())
    for field,document,variables in [
        ('workspace','query($id:String!){workspace(id:$id){id name manifest}}',{'id':imported_id}),
        ('report','query($id:String!){report(id:$id){id name}}',{'id':clear['id']}),
    ]:
        denied = anonymous(document,variables)
        assert denied.get('errors') and not (denied.get('data') or {}).get(field)
        assert all(e.get('extensions',{}).get('code')=='AUTH_REQUIRED' for e in denied['errors'])
        assert all(e.get('message')=='You must be logged in to do this.' for e in denied['errors'])
        log('PASS anonymous cannot read private '+field+' API even when knowing its ID')

    changed = copy.deepcopy(manifest)
    for widget in changed['widgets'].values():
        widget['parameters']['title']='PRIVATE CONFIG CHANGED '+RUN
        widget['dataSelection'][0]['filters']['filters'][1]['values']=['No matching private filter '+RUN]
    query('mutation($id:ID!,$input:[EditInput!]!){workspaceFieldPatch(id:$id,input:$input){id}}',
          {'id':imported_id,'input':[{'key':'manifest','value':[encode(changed)]}]})
    actual = query('query($id:String!){workspace(id:$id){manifest}}',{'id':imported_id})['workspace']
    assert decode(actual['manifest']) == changed
    assert anonymous(meta_query,{'uri':URI})['data']['publicDashboardByUriKey']['public_manifest'] == public_manifest
    assert_public(public_data(list_id,number_id),[clear['id']])
    log('PASS changing private dashboard title/filter does not alter already published manifest/filter')

    later = report(PREFIX+' clear added after publication',markings['TLP:CLEAR'])
    def live_two():
        r = public_data(list_id,number_id)
        if r.get('errors'):
            return None
        count = r['data']['publicStixCoreObjectsNumber']['total']
        return r if count==2 else None
    updated = wait_for(live_two,'matching new knowledge visible through frozen public filter')
    assert_public(updated,[clear['id'],later['id']])
    log('PASS adding matching CLEAR knowledge changes public List/Number to 2: snapshot freezes configuration, not all underlying data')
    log('ARTIFACT reports '+json.dumps({'clear':clear['id'],'red':red['id'],'outside':outside['id'],'later_clear':later['id']}))
    log('LIMIT same-instance API round-trip only; no cross-version migration, UI rendering or internet exposure tested')


def cleanup():
    if not PUBLIC_ID:
        return
    disabled = query('mutation($id:ID!,$input:[EditInput!]!){publicDashboardFieldPatch(id:$id,input:$input){id enabled}}',
      {'id':PUBLIC_ID,'input':[{'key':'enabled','value':[False]}]})['publicDashboardFieldPatch']
    assert disabled['enabled'] is False
    read = query('query($id:String!){publicDashboard(id:$id){id enabled}}',{'id':PUBLIC_ID})['publicDashboard']
    assert read['enabled'] is False
    # The URI metadata may remain available; widget content must stop being served.
    manifest = query('query($id:String!){publicDashboard(id:$id){public_manifest}}',{'id':PUBLIC_ID})['publicDashboard']['public_manifest']
    ids = {w['type']:identifier for identifier,w in decode(manifest)['widgets'].items()}
    def denied():
        result = public_data(ids['list'],ids['number'])
        data = result.get('data') or {}
        return result if result.get('errors') and not data.get('publicStixCoreObjects') and not data.get('publicStixCoreObjectsNumber') else None
    result = wait_for(denied,'disabled public widgets deny anonymous reads')
    assert all(e.get('extensions',{}).get('code')=='UNSUPPORTED_ERROR' for e in result['errors'])
    log('PASS cleanup: own public dashboard disabled and fresh admin readback false; anonymous List/Number return no data')
    log('ARTIFACT disabled public error codes '+json.dumps([e.get('extensions',{}).get('code') for e in result['errors']]))


if __name__ == '__main__':
    try:
        main()
    finally:
        cleanup()
