#!/usr/bin/env python3
"""Verify isolated CE manual Coverage and disabled Custom View configuration.

docker --context colima-opencti-tutorial compose -f lab/compose.yaml \
  exec -T worker python < lab/workspace-check.py

API-only: no UI rendering or real security assessment is asserted. Scores are
explicitly fictional fixtures. Creates unique objects, never enables enrichment,
never changes Task workflow, never enables a Custom View or makes it default.
"""
import base64
import copy
import json
import os
import time
import uuid
from datetime import datetime, timezone

from pycti import OpenCTIApiClient
from pycti.api.opencti_api_client import File

api = OpenCTIApiClient(os.environ['OPENCTI_URL'], os.environ['OPENCTI_TOKEN'], log_level='ERROR')
RUN = uuid.uuid4().hex[:12]


def log(message):
    print(message, flush=True)


def query(document, variables=None):
    result = api.query(document, variables)
    assert result.get('data') and not result.get('errors'), 'GraphQL did not succeed'
    return result['data']


def wait_for(check, label, timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = check()
        if result:
            return result
        time.sleep(2)
    raise RuntimeError('Timed out: ' + label)


def encode_manifest(value):
    return base64.b64encode(json.dumps(value, ensure_ascii=False).encode()).decode()


def decode_manifest(value):
    return json.loads(base64.b64decode(value))


def workflow_snapshot():
    return query('''query {
      entitySettingByType(targetType:"Task"){id target_type workflow_configuration workflow_id workflow_published_version_id}
      subType(id:"Task"){id workflowEnabled statuses{id order template{id name}}}
      workflowDefinition(entityType:"Task",allowDraft:true){id published initialState}
    }''')


def view_snapshot():
    data = query('''query{customViews(entityType:"Report",first:200){edges{node{
      id name enabled default manifest}} pageInfo{hasNextPage}}}''')['customViews']
    assert not data['pageInfo']['hasNextPage'], 'Need pagination before snapshotting all Report views'
    return {edge['node']['id']:edge['node'] for edge in data['edges']}


def manual_coverage(report, selected, control, unsupported_domain):
    fake_metrics = [{'coverage_name':'detection','coverage_score':60},
                    {'coverage_name':'prevention','coverage_score':20}]
    now = datetime.now(timezone.utc).isoformat()
    coverage = query('''mutation($input:SecurityCoverageAddInput!){securityCoverageAdd(input:$input){id name}}''',
      {'input':{'name':'SecTools Lab fictional manual coverage ' + RUN,
       'description':'FICTIONAL SCORE FIXTURE. Data-model exercise only; no endpoint test was run.',
       'objectCovered':report['id'],'auto_enrichment_disable':True,
       'coverage_information':fake_metrics,'coverage_last_result':now}})['securityCoverageAdd']
    fields = '''id name auto_enrichment_disable objectCovered{id}
      coverage_information{coverage_name coverage_score}
      results{id name resultOf{id} coverage_information{coverage_name coverage_score}}'''
    def read_coverage():
        return query('query($id:String!){securityCoverage(id:$id){'+fields+'}}',
                     {'id':coverage['id']})['securityCoverage']
    initial = wait_for(lambda: (r if len((r := read_coverage())['results']) == 1 else None),
                       'manual Coverage generated one result')
    assert initial['objectCovered']['id'] == report['id']
    assert initial['auto_enrichment_disable'] is True
    result = initial['results'][0]
    assert result['resultOf']['id'] == coverage['id']
    assert sorted(result['coverage_information'], key=lambda x:x['coverage_name']) == sorted(fake_metrics,key=lambda x:x['coverage_name'])
    log('PASS manual Coverage created one local result linked to the exact Report; auto enrichment disabled')
    log('ARTIFACT initial manual coverage ' + json.dumps(initial,ensure_ascii=False))

    relation = query('''mutation($input:StixCoreRelationshipAddInput!){stixCoreRelationshipAdd(input:$input){id}}''',
      {'input':{'fromId':result['id'],'toId':selected['id'],'relationship_type':'has-covered',
       'description':'Fictional coverage association; no actual detection or prevention assessment.',
       'coverage_information':fake_metrics}})['stixCoreRelationshipAdd']
    def result_relations():
        return query('''query($ids:[String]){stixCoreRelationships(fromId:$ids,relationship_type:"has-covered",first:20){
          edges{node{id from{... on BasicObject{id}} to{... on BasicObject{id}} coverage_information{coverage_name coverage_score}}}}}''',
          {'ids':[result['id']]})['stixCoreRelationships']['edges']
    edges = wait_for(lambda: result_relations() or None, 'result-to-attack-pattern has-covered relationship')
    assert len(edges) == 1 and edges[0]['node']['id'] == relation['id']
    assert edges[0]['node']['from']['id'] == result['id']
    assert edges[0]['node']['to']['id'] == selected['id'] != control['id']
    assert sorted(edges[0]['node']['coverage_information'],key=lambda x:x['coverage_name']) == sorted(fake_metrics,key=lambda x:x['coverage_name'])
    log('PASS has-covered relationship points from Result to selected Attack Pattern; unselected control absent; fictional scores retained')
    try:
        query('''mutation($input:StixCoreRelationshipAddInput!){stixCoreRelationshipAdd(input:$input){id}}''',
          {'input':{'fromId':result['id'],'toId':unsupported_domain['id'],'relationship_type':'has-covered',
                    'coverage_information':fake_metrics}})
    except ValueError as error:
        assert 'has-covered is not allowed between Security-Coverage-Result and Domain-Name' in str(error)
        log('PASS negative relation: direct Result has-covered Domain-Name rejected by this version')
    else:
        raise AssertionError('Unsupported direct Domain-Name has-covered relation unexpectedly accepted')
    assert {edge['node']['to']['id'] for edge in result_relations()} == {selected['id']}

    revised = [{'coverage_name':'detection','coverage_score':80},
               {'coverage_name':'prevention','coverage_score':40}]
    query('''mutation($id:ID!,$input:SecurityCoverageResultEditInput!){securityCoverageResultEdit(id:$id,input:$input){id}}''',
          {'id':result['id'],'input':{'coverage_information':revised,
           'description':'FICTIONAL revised score fixture; not an actual security assessment.'}})
    def revised_visible():
        data = read_coverage()
        metrics = sorted(data['coverage_information'] or [],key=lambda x:x['coverage_name'])
        return data if metrics == sorted(revised,key=lambda x:x['coverage_name']) else None
    final = wait_for(revised_visible, 'revised result reflected in parent coverage summary')
    assert final['results'][0]['id'] == result['id']
    assert final['auto_enrichment_disable'] is True
    log('PASS result edit persisted; parent summary reflects revised fictional 80/40 scores')
    log('ARTIFACT final manual coverage ' + json.dumps(final,ensure_ascii=False))
    log('ARTIFACT has-covered ' + relation['id'] + '; selected Attack Pattern ' + selected['id'] + '; control Attack Pattern ' + control['id'])
    log('LIMIT manual scores verify storage and association only; no OpenAEV, sensor, endpoint or real defense effectiveness test')


def custom_views(report):
    settings = query('query{customViewsSettings(entityType:"Report"){canEntityTypeHaveCustomViews}}')
    assert settings['customViewsSettings']['canEntityTypeHaveCustomViews']
    before = view_snapshot()
    widget_id = str(uuid.uuid4())
    manifest = {'config':{},'widgets':{widget_id:{'id':widget_id,'type':'number','perspective':'entities',
      'parameters':{'title':'SecTools Lab fixed-scope Report count ' + RUN},
      'dataSelection':[{'label':'','number':10,'sort_by':'created_at','sort_mode':'desc',
       'attribute':'entity_type','date_attribute':'created_at','perspective':'entities','isTo':True,
       'filters':{'mode':'and','filters':[{'key':['entity_type'],'values':['Report'],'operator':'eq','mode':'or'},
                  {'key':['name'],'values':[report['name']],'operator':'eq','mode':'or'}],'filterGroups':[]},
       'dynamicFrom':{'mode':'and','filters':[],'filterGroups':[]},
       'dynamicTo':{'mode':'and','filters':[],'filterGroups':[]}}],
      'layout':{'i':widget_id,'x':0,'y':0,'w':4,'h':2,'moved':False,'static':False}}}}
    fields = 'id name enabled default targetEntityType manifest toConfigurationExport'
    view = query('mutation($input:CustomViewAddInput!){customViewAdd(input:$input){'+fields+'}}',
       {'input':{'name':'SecTools Lab disabled view '+RUN,'targetEntityType':'Report',
        'enabled':False,'default':False,'description':'Disabled configuration round-trip only; no rendered UI claim.',
        'manifest':encode_manifest(manifest)}})['customViewAdd']
    assert not view['enabled'] and not view['default']
    assert decode_manifest(view['manifest']) == manifest
    exported = json.loads(view['toConfigurationExport'])
    assert exported['type'] == 'custom-view' and exported['configuration']['target_entity_type'] == 'Report'
    assert decode_manifest(exported['configuration']['manifest']) == manifest
    exported['configuration']['name'] = 'SecTools Lab imported disabled view ' + RUN
    imported = query('mutation($file:Upload!){customViewConfigurationImport(file:$file){'+fields+'}}',
       {'file':File('sectools-view-'+RUN+'.json',json.dumps(exported).encode(),'application/json')})['customViewConfigurationImport']
    assert imported['id'] != view['id'] and imported['targetEntityType'] == 'Report'
    assert not imported['enabled'] and not imported['default']
    assert decode_manifest(imported['manifest']) == manifest
    for identifier in [view['id'],imported['id']]:
        reread = query('query($id:ID!){customView(id:$id){'+fields+'}}',{'id':identifier})['customView']
        assert not reread['enabled'] and not reread['default']
        assert decode_manifest(reread['manifest']) == manifest
    after = view_snapshot()
    assert all(after.get(identifier)==original for identifier,original in before.items())
    log('PASS Custom View create/export/import/fresh readback: one Number widget preserved; both disabled and non-default; prior Report views unchanged')
    log('ARTIFACT custom views ' + json.dumps({'source':view['id'],'imported':imported['id'],'widget':widget_id,
                                            'enabled':False,'default':False}))

    # Actual platform restriction: Dashboard variables cannot be used here.
    rejected = copy.deepcopy(manifest)
    rejected['widgets'][widget_id]['dataSelection'][0]['filters']['filters'][1]['values'] = ['$var:'+str(uuid.uuid4())]
    try:
        query('mutation($id:ID!,$input:[EditInput!]!){customViewEdit(id:$id,input:$input){id}}',
              {'id':view['id'],'input':[{'key':'manifest','value':[encode_manifest(rejected)]}]})
    except ValueError as error:
        assert 'dashboard variables cannot be used in a custom view' in str(error).lower()
        log('PASS negative Custom View edit: Dashboard variable widget rejected by platform')
    else:
        raise AssertionError('Platform accepted unsupported Dashboard variable')
    unchanged = query('query($id:ID!){customView(id:$id){manifest enabled default}}',{'id':view['id']})['customView']
    assert decode_manifest(unchanged['manifest']) == manifest
    assert not unchanged['enabled'] and not unchanged['default']
    log('PASS rejected edit left saved manifest and disabled/non-default state intact')
    log('LIMIT Custom View enabled tabs, current-entity filters, preview and visual rendering were not tested')


def main():
    log('RUN ' + RUN + ' UTC ' + datetime.now(timezone.utc).isoformat())
    log('PASS API connected: OpenCTI ' + query('query{about{version}}')['about']['version'])
    task_before = workflow_snapshot()
    log('OBSERVE Task workflow (read-only): ' + json.dumps(task_before,ensure_ascii=False))
    report = api.report.create(name='SecTools Lab workspace coverage '+RUN,
       description='Fictional manual coverage fixture; scores are invented for storage testing.',
       published=datetime.now(timezone.utc).isoformat(),report_types=['threat-report'])
    report = query('query($id:String!){report(id:$id){id name}}', {'id':report['id']})['report']
    selected = api.attack_pattern.create(name='SecTools Lab fictional selected technique '+RUN,
        description='Fictional model fixture. Not an ATT&CK technique or an executed security test.')
    control = api.attack_pattern.create(name='SecTools Lab fictional unselected technique '+RUN,
        description='Fictional control fixture. No security test performed.')
    domain = api.stix_cyber_observable.create(observableData={'type':'domain-name','value':'coverage-type-check-'+RUN+'.example'})
    api.report.add_stix_object_or_stix_relationship(id=report['id'],stixObjectOrStixRelationshipId=selected['id'])
    manual_coverage(report,selected,control,domain)
    custom_views(report)
    assert workflow_snapshot() == task_before, 'Task workflow unexpectedly changed'
    log('PASS Task type settings, statuses and workflow definition unchanged')
    log('LIMIT Task workflow transitions were not tested; enabling them changes the whole Task type')
    log('PASS no enabled Custom View, default-tab change, enrichment request or external assessment created')


if __name__ == '__main__':
    main()
