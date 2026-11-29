#!/usr/bin/env python3
"""CE restricted Form Intake exercise. cd lab; docker compose exec -T worker python < form-access-check.py
Creates unique fixtures/account/group/role/form. Never alters existing knowledge or global workflows.
Random password stays in memory. Finally disables its own account and Form.
"""
import json
import os
import secrets
import sys
import time
import traceback
import uuid
from datetime import datetime, timedelta, timezone
import requests

BASE=os.environ['OPENCTI_URL'].rstrip('/')
assert BASE=='http://opencti:8080', 'Isolated lab only'
RUN=uuid.uuid4().hex[:12]
PREFIX='SecTools Form Access '+RUN
ADMIN=requests.Session()
ADMIN.trust_env=False
ADMIN.headers.update({'Authorization':'Bearer '+os.environ['OPENCTI_TOKEN'],'opencti-draft-id':''})
USER_ID=None
FORM_ID=None
CONNECTOR_ID=None
RESULT={'run':RUN}


def log(message):
    print(message,flush=True)


def raw(document,variables=None,session=ADMIN):
    response=session.post(BASE+'/graphql',json={'query':document,'variables':variables or {}},timeout=45)
    assert response.status_code in (200,400,401,403), 'Unexpected HTTP status'
    return response.json()


def codes(result):
    return [e.get('extensions',{}).get('code','UNKNOWN') for e in result.get('errors',[])]


def query(document,variables=None,session=ADMIN):
    result=raw(document,variables,session)
    if result.get('errors'):
        log('ERROR GraphQL '+json.dumps({'codes':codes(result),'paths':[e.get('path') for e in result['errors']]}))
        raise RuntimeError('GraphQL request failed')
    return result['data']


def denied(result,label):
    assert any(x in ('FORBIDDEN_ACCESS','UNAUTHORIZED','AUTH_REQUIRED') for x in codes(result)), label+' failed for a non-authorization reason'
    log('PASS '+label+' denied: '+','.join(codes(result)))


def wait_for(check,label,timeout=150):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        value=check()
        if value:
            return value
        time.sleep(2)
    raise RuntimeError('Timed out: '+label)


def remember(key,value):
    RESULT[key]=value
    log('ARTIFACT '+key+' '+json.dumps(value))
    return value


def works():
    return query('''query($id:String!){connector(id:$id){works{id status errors{message} draft_context completed_number tracking{import_expected_number import_processed_number}}}}''',{'id':CONNECTOR_ID})['connector']['works'] or []


def malware(identifier):
    return query('''query($id:String!){malware(id:$id){id standard_id name description aliases is_family confidence}}''',{'id':identifier})['malware']


def find_malware(name):
    result=query('''query($f:FilterGroup!){malwares(first:10,filters:$f){edges{node{id name description}}}}''',
                 {'f':{'mode':'and','filters':[{'key':['name'],'values':[name],'operator':'eq','mode':'or'}],'filterGroups':[]}})
    return [e['node'] for e in result['malwares']['edges']]


SUBMIT='''mutation($i:FormSubmissionInput!,$draft:Boolean!){formSubmit(input:$i,isDraft:$draft){success entityId bundleId message}}'''


def submit_and_wait(name,description,session,draft=False):
    before={w['id'] for w in works()}
    data=query(SUBMIT,{'i':{'formId':FORM_ID,'values':json.dumps({'name':name,'description':description,'is_family':False})},'draft':draft},session)['formSubmit']
    assert data['success'] and data['entityId']
    remember('submission_'+str(len([k for k in RESULT if k.startswith('submission_')])),data)
    def completed():
        new=[w for w in works() if w['id'] not in before]
        assert len(new)<=1, 'Unexpected concurrent submission to this unique Form'
        if not new:
            return None
        assert not new[0].get('errors'), 'Submission work has import errors'
        return new[0] if new[0]['status']=='complete' else None
    work=wait_for(completed,'restricted Form worker completion')
    log('ARTIFACT completed_submission_work '+json.dumps(work))
    return data,work


def main():
    global USER_ID,FORM_ID,CONNECTOR_ID
    log('RUN '+RUN+' UTC '+datetime.now(timezone.utc).isoformat())
    initial=query('''query{about{version} capabilities(first:200){edges{node{id name}}}
      task:subType(id:"Task"){workflowEnabled statuses{id order disabled}}
      draft:entitySettingByType(targetType:"DraftWorkspace"){id workflow_configuration workflow_id workflow_published_version_id}}''')
    assert initial['about']['version']=='7.261124.0'
    caps={e['node']['name']:e['node']['id'] for e in initial['capabilities']['edges']}
    assert 'KNOWLEDGE_KNFORMINTAKE' in caps
    role=remember('role',query('mutation($i:RoleAddInput!){roleAdd(input:$i){id name}}',{'i':{'name':PREFIX+' Role'}})['roleAdd'])
    relation='mutation($id:ID!,$i:InternalRelationshipAddInput!){roleEdit(id:$id){relationAdd(input:$i){id}}}'
    query(relation,{'id':role['id'],'i':{'relationship_type':'has-capability','toId':caps['KNOWLEDGE']}})
    group=remember('group',query('mutation($i:GroupAddInput!){groupAdd(input:$i){id name}}',
        {'i':{'name':PREFIX+' Group','default_assignation':False,'auto_new_marking':False,
              'group_confidence_level':{'max_confidence':50,'overrides':[]}}})['groupAdd'])
    query('mutation($id:ID!,$i:InternalRelationshipAddInput!){groupEdit(id:$id){relationAdd(input:$i){id}}}',
          {'id':group['id'],'i':{'relationship_type':'has-role','toId':role['id']}})
    password=secrets.token_urlsafe(40)+'Aa7!'
    email='sectools-form-'+RUN+'@example.invalid'
    user=query('mutation($i:UserAddInput!){userAdd(input:$i){id name}}',{'i':{'name':PREFIX+' Submitter',
       'user_email':email,'password':password,'groups':[group['id']],'prevent_default_groups':True,'account_status':'Active',
       'account_lock_after_date':(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()}})['userAdd']
    USER_ID=user['id'];remember('user',user)
    limited=requests.Session();limited.trust_env=False;limited.headers['opencti-draft-id']=''
    query('mutation($i:UserLoginInput!){token(input:$i)}',{'i':{'email':email,'password':password}},limited)
    me=query('query{me{id capabilities{name} groups{edges{node{id}}}}}',session=limited)['me']
    assert {x['name'] for x in me['capabilities']}=={'KNOWLEDGE'}
    assert {x['node']['id'] for x in me['groups']['edges']}=={group['id']}
    log('PASS dedicated account login; exact KNOWLEDGE capability and only its new group')
    fields=[{'id':str(uuid.uuid4()),'name':name,'label':name,'type':kind,'required':required,
             'attributeMapping':{'entity':'main_entity','attributeName':name}}
            for name,kind,required in [('name','text',True),('description','textarea',False),('is_family','checkbox',False)]]
    schema={'version':'1.0','mainEntityType':'Malware','fields':fields,'isDraftByDefault':False,'allowDraftOverride':False}
    form=remember('form',query('mutation($i:FormAddInput!){formAdd(input:$i){id name active}}',
         {'i':{'name':PREFIX+' Form','description':'Fictional minimum-capability exercise','active':True,'form_schema':json.dumps(schema)}})['formAdd'])
    FORM_ID=form['id']
    connectors=query('query{connectors{id name}}')['connectors']
    connector=next(c for c in connectors if c['name']=='[FEED - FORM] '+form['name'])
    CONNECTOR_ID=connector['id'];remember('connector',connector)
    denied_name=PREFIX+' unauthorized'
    before=works()
    denied(raw(SUBMIT,{'i':{'formId':FORM_ID,'values':json.dumps({'name':denied_name,'description':'Must not exist','is_family':False})},'draft':False},limited),'submission without Form Intake capability')
    assert works()==before and not find_malware(denied_name)
    log('PASS denied submission produced no Form work or matching Malware')
    query(relation,{'id':role['id'],'i':{'relationship_type':'has-capability','toId':caps['KNOWLEDGE_KNFORMINTAKE']}})
    def granted():
        state=query('query{me{capabilities{name}}}',session=limited)['me']['capabilities']
        return state if {x['name'] for x in state}=={'KNOWLEDGE','KNOWLEDGE_KNFORMINTAKE'} else None
    wait_for(granted,'new role capability reflected')
    log('PASS exact capabilities KNOWLEDGE + KNOWLEDGE_KNFORMINTAKE; no update/import/ingestion-management/bypass')
    fresh=PREFIX+' new fictional malware'
    submitted,work=submit_and_wait(fresh,'Fictional only; created through restricted Form.',limited)
    created=wait_for(lambda:malware(submitted['entityId']),'new Malware visible')
    assert created['name']==fresh and created['description']=='Fictional only; created through restricted Form.'
    assert created['is_family'] is False
    remember('new_malware',created)
    log('PASS restricted account creates new Malware through Form; worker complete without errors')
    existing=remember('existing_fixture',query('mutation($i:MalwareAddInput!){malwareAdd(input:$i){id name}}',
          {'i':{'name':PREFIX+' existing fictional malware','description':'Original description must remain unchanged.','is_family':False,'confidence':50}})['malwareAdd'])
    before_existing=malware(existing['id'])
    assert query('query($id:String!){malware(id:$id){id description}}',{'id':existing['id']},limited)['malware']['id']==existing['id']
    duplicate,work=submit_and_wait(existing['name'],'Attempted replacement through Form; must be ignored.',limited)
    after_existing=malware(existing['id'])
    assert after_existing==before_existing and malware(duplicate['entityId'])['id']==existing['id']
    assert len(find_malware(existing['name']))==1
    log('PASS existing Malware reused with same ID and exact fields unchanged after completed Form work')
    direct_name=PREFIX+' forbidden direct create'
    denied(raw('mutation($i:MalwareAddInput!){malwareAdd(input:$i){id}}',
               {'i':{'name':direct_name,'is_family':False}},limited),'direct Malware creation')
    assert not find_malware(direct_name)
    denied(raw('mutation($id:ID!,$i:[EditInput]!){malwareEdit(id:$id){fieldPatch(input:$i){id description}}}',
               {'id':existing['id'],'i':[{'key':'description','value':['Forbidden direct replacement']}]},limited),'direct Malware update')
    assert malware(existing['id'])==before_existing
    denied(raw('mutation($id:ID!){formFieldPatch(id:$id,input:[{key:"description",value:["Forbidden edit"]}]){id}}',{'id':FORM_ID},limited),'Form definition modification')
    assert query('query($id:ID!){form(id:$id){description}}',{'id':FORM_ID})['form']['description']=='Fictional minimum-capability exercise'
    log('PASS denied direct writes and Form edit left all control fields unchanged')
    schema['isDraftByDefault']=True
    schema['draftDefaults']={'name':{'isEditable':False,'isRequired':True,'defaultValue':PREFIX+' forced draft'}}
    query('mutation($id:ID!,$i:[EditInput!]!){formFieldPatch(id:$id,input:$i){id}}',
          {'id':FORM_ID,'i':[{'key':'form_schema','value':[json.dumps(schema)]}]})
    draft_name=PREFIX+' forced draft malware'
    submission,work=submit_and_wait(draft_name,'Fictional restricted draft; not approved by submitter.',limited,draft=False)
    draft_id=submission['entityId'];RESULT['draft_id']=draft_id
    draft=query('query($id:String!){draftWorkspace(id:$id){id name draft_status processingCount objectsCount{totalCount}}}',{'id':draft_id})['draftWorkspace']
    assert draft and draft['objectsCount']['totalCount']==1
    entities=query('query($id:String!){draftWorkspaceEntities(draftId:$id,first:10){edges{node{id ... on Malware{name description}}}}}',{'id':draft_id})['draftWorkspaceEntities']['edges']
    assert len(entities)==1 and entities[0]['node']['name']==draft_name
    assert entities[0]['node']['description']=='Fictional restricted draft; not approved by submitter.'
    log('ARTIFACT forced_draft '+json.dumps({'draft':draft,'entities':entities}))
    log('OBSERVED public Work.draft_context may be null; destination verified by exact draft entity and absence in main')
    assert not find_malware(draft_name)
    log('PASS isDraft:false submission forced into Draft by own Form configuration; main Malware absent')
    denied(raw('mutation($id:ID!){draftWorkspaceValidate(id:$id){id}}',{'id':draft_id},limited),'Draft approval by form-only submitter')
    assert query('query($id:String!){draftWorkspace(id:$id){draft_status}}',{'id':draft_id})['draftWorkspace']['draft_status']=='open'
    assert not find_malware(draft_name)
    log('PASS denied approval leaves draft open and main knowledge unchanged')
    validation=query('mutation($id:ID!){draftWorkspaceValidate(id:$id){id}}',{'id':draft_id})['draftWorkspaceValidate']
    def approved():
        w=query('query($id:ID!){work(id:$id){id status errors{message}}}',{'id':validation['id']})['work']
        assert not w['errors'], 'Administrator approval work failed'
        found=find_malware(draft_name)
        return found if w['status']=='complete' and len(found)==1 else None
    published=wait_for(approved,'administrator review approval')[0]
    assert published['description']=='Fictional restricted draft; not approved by submitter.'
    assert query('query($id:String!){draftWorkspace(id:$id){draft_status}}',{'id':draft_id})['draftWorkspace']['draft_status']=='validated'
    remember('approved_draft_malware',published)
    log('PASS separate administrator approves own teaching draft; validation completes and expected Malware is readable')
    final=query('''query{task:subType(id:"Task"){workflowEnabled statuses{id order disabled}}
      draft:entitySettingByType(targetType:"DraftWorkspace"){id workflow_configuration workflow_id workflow_published_version_id}}''')
    assert final=={k:initial[k] for k in ('task','draft')}
    log('PASS Task/Draft global workflow settings unchanged')
    log('RESULT PASS '+json.dumps(RESULT))
    log('LIMIT API session tests, unmarked fictional Malware only; no UI clicks, EE draft-only capabilities, markings/organization segregation or pending-label permissions tested')


if __name__=='__main__':
    status=0
    try:
        main()
    except Exception as error:
        log('FAIL RUN '+RUN+' '+type(error).__name__+' at line '+str(traceback.extract_tb(error.__traceback__)[-1].lineno))
        log('PARTIAL '+json.dumps(RESULT));status=1
    finally:
        if FORM_ID:
            try:
                form=query('mutation($id:ID!){formFieldPatch(id:$id,input:[{key:"active",value:["false"]}]){id active}}',{'id':FORM_ID})['formFieldPatch']
                assert form['active'] is False
                log('CLEANUP own Form inactive '+FORM_ID)
            except Exception:
                log('FAIL cleanup Form '+FORM_ID);status=1
        if USER_ID:
            try:
                user=query('mutation($id:ID!){userEdit(id:$id){fieldPatch(input:[{key:"account_status",value:["Inactive"]}]){id account_status}}}',{'id':USER_ID})['userEdit']['fieldPatch']
                assert user['account_status']=='Inactive'
                log('CLEANUP own account Inactive '+USER_ID+'; password/cookie/token never printed or retained')
            except Exception:
                log('FAIL cleanup account '+USER_ID);status=1
    sys.exit(status)
