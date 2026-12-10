"""Authenticated loopback SDK boundary. Remote transport is injected only by the approved driver."""
from datetime import datetime,timedelta,timezone
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import http.client
import html
import json
from pathlib import Path
import re
import queue
import secrets
import threading
import time
from urllib.parse import urlsplit,parse_qs
import external_integration_gate as ledger

P=ledger.preparation
DOMAINS={'OTT_KR':{'netflix.com','tv.apple.com','namu.wiki'},
         'TREND_KR':{'kobis.or.kr','kofic.or.kr','netflix.com'},'REVIEW_KEYWORDS_KR':{'pedia.watcha.com','namu.wiki'}}


def require(ok,code):
    if not ok:raise P.PreparationError(code)


def decode(raw):
    def unique(pairs):
        out={}
        for k,v in pairs:
            require(k not in out,'DUPLICATE_JSON_FIELD');out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=unique)


def bounded(transport,kind,path,body,timeout):
    """Late network results cannot update a stopped ledger. Remote cancellation stays unknown."""
    result=queue.Queue(maxsize=1)
    def send():
        try:result.put((True,transport.request(kind,path,body,timeout)))
        except Exception as e:result.put((False,e))
    worker=threading.Thread(target=send,daemon=True);worker.start()
    try:ok,value=result.get(timeout=timeout)
    except queue.Empty:raise TimeoutError('REMOTE_OUTCOME_UNKNOWN_NO_RETRY') from None
    if not ok:raise value
    return value


def wire_request(raw,scenario,output):
    require(len(raw)<=50000,'REQUEST_BYTES');r=decode(raw)
    require(isinstance(r,dict) and set(r)<= {'model','instructions','input','store','max_output_tokens','text','tools','tool_choice','max_tool_calls','parallel_tool_calls','include'},'UNREVIEWED_REQUEST_OPTIONS')
    require(r.get('model')=='gpt-6-luna' and r.get('store') is False and type(r.get('max_output_tokens')) is int
            and 16<=r['max_output_tokens']<=800-output,'MODEL_STORAGE_OR_OUTPUT')
    web='tools' in r
    if not web:
        require(r.get('text',{}).get('format',{}).get('name')=='chat_intent' and r['text']['format'].get('strict') is True,'UNEXPECTED_GENERATION')
        require(isinstance(r.get('input'),list) and r['input'] and r['input'][-1].get('role')=='user'
                and r['input'][-1].get('content')==scenario['question'],'QUESTION_DRIFT')
    else:
        purpose=scenario['purpose'];require(purpose in DOMAINS and len(raw)<=12000,'UNEXPECTED_WEB')
        require(r.get('max_tool_calls')==1 and r.get('parallel_tool_calls') is False and r.get('tool_choice')=='required'
                and r.get('include')==['web_search_call.action.sources'] and len(r['tools'])==1,'WEB_TOOL_LIMIT')
        t=r['tools'][0];require(t.get('type')=='web_search' and t.get('search_context_size')=='low','WEB_TOOL_TYPE')
        domains=t.get('filters',{}).get('allowed_domains',[])
        require(len(domains)==len(set(domains)) and set(domains)==DOMAINS[purpose],'DOMAIN_DRIFT')
        q=decode(r['input']);expected={'purpose','region','question','work'}|({'asOfDate'} if purpose!='OTT_KR' else set())
        require(set(q)==expected and q['purpose']==purpose and q['region']=='KR','PRIVATE_WEB_FIELDS')
        require(q['question']==('한국 OTT 작품 페이지와 승인된 보조자료 확인' if purpose=='OTT_KR' else '확정된 작품의 한국 보조자료 확인'),'WEB_QUESTION_DRIFT')
        require(q['work']==work(scenario),'WEB_IDENTITY_DRIFT')
        if purpose!='OTT_KR':require(q['asOfDate']==datetime.now(timezone(timedelta(hours=9))).date().isoformat(),'WEB_AS_OF_DATE')
    return r,'WEB' if web else 'CLASSIFY'


def work(s):
    tv=s['room']=='A'
    return dict(title='어메이징 디지털 서커스' if tv else '대도시의 사랑법',media='TV' if tv else 'MOVIE',releaseDate='2023-10-13' if tv else '2024-10-01')


def classifier(response,s):
    text=''
    for item in response['output']:
        require(item.get('type') in {'message','reasoning'},'CLASSIFIER_OUTPUT_SHAPE')
        if item['type']=='message':
            for part in item.get('content',[]):
                require(part.get('type')=='output_text','CLASSIFIER_REFUSAL_OR_SHAPE');text+=part['text']
    require(len(text)<=32000,'CLASSIFIER_TEXT_LIMIT');r=decode(text)
    require(set(r)=={'composition','constraints'} and r['constraints']==[],'CLASSIFICATION_MISMATCH')
    c=r['composition'];require(set(c)=={'requests','comparison','splitAfter'} and c['comparison'] is False
                              and c['splitAfter'] is None and len(c['requests'])==1,'CLASSIFICATION_MISMATCH')
    op=c['requests'][0];sid=s['id']
    if sid=='C1' and op==dict(route='CLARIFY',reason=None,source=None):return
    require(set(op)=={'route','media','title','contentId','releaseYear','referenceTurn','referencePosition'} and op['route']=='DETAIL'
            and op['contentId'] is None,'CLASSIFICATION_MISMATCH')
    if sid in {'A1','B1','D1'}:
        require(op['referenceTurn'] is None and op['referencePosition'] is None,'CLASSIFICATION_MISMATCH')
        if sid=='A1':
            require(op['media'] in {'TV','ANY'} and op['releaseYear'] is None and isinstance(op['title'],str)
                    and op['title'].lower() in {'amazing digital circus','the amazing digital circus','어메이징 디지털 서커스'},'CLASSIFICATION_MISMATCH')
        else:require(op['title']=='대도시의 사랑법' and op['releaseYear']==2024 and op['media']==('MOVIE' if sid=='B1' else 'ANY'),'CLASSIFICATION_MISMATCH')
    else:
        require(op['media']=='ANY' and op['title'] is None and op['releaseYear'] is None and type(op['referenceTurn']) is int and op['referenceTurn']==1
                and type(op['referencePosition']) is int and op['referencePosition']==(1 if sid=='A2' else 2 if sid=='C1' else 0),'CLASSIFICATION_MISMATCH')


def usage(response,kind):
    require(response.get('status')=='completed' and not response.get('error') and not response.get('incomplete_details'),'INCOMPLETE_RESPONSE')
    u=response['usage'];require(all(type(u.get(k)) is int and u[k]>=0 for k in ('input_tokens','output_tokens','total_tokens')),'USAGE_UNKNOWN')
    searches=[x for x in response['output'] if x.get('type')=='web_search_call']
    billed=0
    if kind=='WEB':
        billed=response.get('tool_usage',{}).get('web_search',{}).get('num_requests')
        require(type(billed) is int and billed==1 and len(searches)==1 and searches[0].get('status')=='completed'
                and searches[0].get('action',{}).get('type')=='search','WEB_CONTRACT_OR_BILLING')
    else:require(not searches,'UNEXPECTED_TOOL_OUTPUT')
    return dict(status='completed',inputTokens=u['input_tokens'],outputTokens=u['output_tokens'],totalTokens=u['total_tokens'],billableSearches=billed)


class RemoteTransport:
    """Fixed hosts, standard TLS verification, no proxy/redirect/retry, bounded whole-body time."""
    def __init__(self,openai_key,tmdb_token):self.openai_key=openai_key;self.tmdb_token=tmdb_token
    def request(self,kind,path,body,timeout):
        host={'SDK':'api.openai.com','TMDB':'api.themoviedb.org'}.get(kind)
        if kind=='OFFICIAL':host,path=path
        require(host is not None and 0<timeout<=20,'REMOTE_SCOPE')
        start=time.monotonic();connection=http.client.HTTPSConnection(host,timeout=timeout)
        headers={'Accept':'application/json' if kind!='OFFICIAL' else 'text/html'}
        if kind in {'SDK','TMDB'}:headers['Authorization']='Bearer '+(self.openai_key if kind=='SDK' else self.tmdb_token)
        if body is not None:headers['Content-Type']='application/json'
        cap=128*1024 if kind=='OFFICIAL' else 512*1024 if kind=='TMDB' else 4*1024*1024
        try:
            connection.request('POST' if body is not None else 'GET',path,body,headers);response=connection.getresponse()
            require(response.status==200,'REMOTE_HTTP_FAILED')
            expected='text/html' if kind=='OFFICIAL' else 'application/json'
            require(response.getheader('Content-Type','').lower().startswith(expected),'REMOTE_CONTENT_TYPE')
            chunks=[];size=0
            while True:
                remaining=timeout-(time.monotonic()-start);require(remaining>0,'REMOTE_DEADLINE')
                if connection.sock:connection.sock.settimeout(remaining)
                part=response.read1(min(8192,cap-size+1))
                if not part:break
                chunks.append(part);size+=len(part);require(size<=cap,'REMOTE_BODY_LIMIT')
                if kind=='OFFICIAL' and b'</title>' in b''.join(chunks).lower():
                    joined=b''.join(chunks);end=joined.lower().index(b'</title>')+8;chunks=[joined[:end]];break
            require(time.monotonic()-start<timeout,'REMOTE_DEADLINE');return b''.join(chunks)
        finally:connection.close()


class Session:
    def __init__(self,lease,scenarios,transport,mode='APPROVED',account_ids=None,advance=None,turn_clock=time.monotonic):
        self.lease=lease;self.scenarios=scenarios;self.transport=transport;self.mode=mode;self.account_ids=account_ids or [1,2]
        self.advance=advance;self.turn_clock=turn_clock;self.secret=secrets.token_hex(32);self.mutex=threading.RLock();self.rooms={};self.saved=False
        self.evaluation_date=datetime.now(timezone(timedelta(hours=9))).date()
        self.tmdb=0;self.official=0;self.turn_tmdb=0;self.turn_official=0;self.candidates=set();self.urls=set();self.source_urls=set()
        self.lease.event('BOUND_V2_PROTOCOL',dict(scope='EXTERNAL_INTEGRATION_FIXED_11_V2',mode=mode))
    def stop(self,code):self.lease.require(False,code)
    def active(self):self.lease.require(not self.lease.stopped and self.lease.current is not None,'NO_ACTIVE_TURN')
    def allowance(self,reserve=0):
        self.active();remaining=20-(self.turn_clock()-self.turn_started)-reserve
        self.lease.require(remaining>0 and self.lease.clock()-self.lease.started<900,'DRIVER_DEADLINE');return remaining
    def control(self,path,data):
        with self.mutex:
            require(not self.lease.stopped,'RUN_STOPPED')
            require(self.lease.clock()-self.lease.started<900,'RUN_DEADLINE')
            if path=='/hello':
                if hasattr(self,'hello_hook'):self.hello_hook()
                return dict(scope='EXTERNAL_INTEGRATION_FIXED_11_V2',mode=self.mode,accountIds=self.account_ids)
            if path=='/rooms':
                require(not self.rooms and set(data)=={'A','B','C','D'} and len(set(data.values()))==4
                        and all(type(v) is int and v>0 for v in data.values()),'ROOM_BINDING_INVALID')
                self.rooms=data;self.lease.event('ROOMS_BOUND',{'rooms':data});return dict(status='BOUND')
            if path=='/begin':
                require(set(data)=={'scenario'} and self.rooms,'SCENARIO_SCOPE');s=self.scenarios[self.lease.index]
                require(data['scenario']==s['id'],'SCENARIO_DRIFT')
                needed=2 if s['purpose'] else 1;recent=[t for t in self.lease.window if self.lease.clock()-t<60]
                if len(recent)+needed>6:
                    if self.advance:self.advance(11)
                    return dict(status='WAIT_RATE_WINDOW')
                self.lease.begin(s);self.turn_started=self.turn_clock();self.turn_tmdb=0;self.turn_official=0;self.saved=False
                return dict(status='BEGUN')
            if path=='/saved':
                self.active();s=self.lease.current;require(not self.saved and set(data)=={'scenario','turn','proof'},'SAVE_PROOF_INVALID')
                require(data['scenario']==s['id'] and data['turn']['room']['id']==self.rooms[s['room']],'SAVE_ROOM_MISMATCH')
                messages=data['turn']['messages'];require(len(messages)==2 and messages[0]['role']=='user' and messages[0]['text']==s['question']
                                                        and messages[1]['role']=='assistant','SAVE_MESSAGES_INVALID')
                expected=[352] if s['room'] in {'B','D'} else []
                require([v['id'] for v in messages[1]['contents']]==expected,'SAVE_CONTENT_IDS')
                proof=data['proof'];require(proof==dict(ownerId=self.account_ids[0],internalIds=expected,externalIds=[261145] if s['room']=='A' else [],historyMatches=True),'SAVE_REFERENCES_OR_OWNER')
                require(len(self.lease.turn_kinds)==(2 if s['purpose'] else 1) and self.lease.pending is None,'SDK_TURN_NOT_COMPLETE')
                body=json.dumps(data,ensure_ascii=False).encode();require(len(body)<=50000,'TRANSCRIPT_LIMIT')
                ledger.durable(self.lease.directory/(s['id']+'-saved.json'),data)
                self.transcript_hash=hashlib.sha256(body).hexdigest();self.saved=True
                self.source_urls={u for u in re.findall(r'https://[^\s<>]+',messages[1]['text'])
                                  if (urlsplit(u).hostname or '').removeprefix('www.') in DOMAINS.get(s['purpose'],set())}
                self.lease.event('SAVED_AND_RELOADED',{'transcriptSha256':self.transcript_hash});return dict(status='SAVED')
            if path=='/finish':
                self.active();require(self.saved,'SAVE_PROOF_REQUIRED');s=self.lease.current;review=None
                if s['purpose']:
                    if self.mode=='OFFLINE':review='SAFE_ABSTENTION'
                    else:
                        p=self.lease.directory/'reviews'/(s['id']+'.json')
                        if not p.exists():return dict(status='WAIT_SOURCE_REVIEW')
                        r=P.read_json(p);require(set(r)=={'scenario','transcriptSha256','assessment','urls','humanReview','claimsReviewed','evidenceSha256'}
                            and r['scenario']==s['id'] and r['transcriptSha256']==self.transcript_hash and r['humanReview']=='PENDING'
                            and r['claimsReviewed'] is True and r['assessment'] in {'SUPPORTED','SAFE_ABSTENTION','UNVERIFIABLE'}
                            and isinstance(r['urls'],list) and len(r['urls'])<=3 and len(set(r['urls']))==len(r['urls'])
                            and set(r['urls'])<=self.source_urls,'SOURCE_REVIEW_INVALID')
                        require(r['assessment']!='SUPPORTED' or bool(r['urls']),'SUPPORTED_REQUIRES_SOURCE')
                        evidence_path=p.with_name(s['id']+'-evidence.json');require(P.sha(evidence_path)==r['evidenceSha256'],'SOURCE_EVIDENCE_HASH')
                        evidence=P.read_json(evidence_path);require(isinstance(evidence,list) and len(evidence)<=50,'SOURCE_EVIDENCE_LIMIT')
                        require(r['assessment']!='SUPPORTED' or bool(evidence),'SUPPORTED_REQUIRES_EVIDENCE')
                        fields={'displayedClaim','sourceUrl','authority','sourceTitle','mediaYear','sourcePeriod','fetchedAtKst','openedAtKst','pageHash','location','sampleCount','order','support','reason','reviewer','humanReview'}
                        samples={}
                        for row in evidence:
                            require(isinstance(row,dict) and set(row)==fields and row['sourceUrl'] in r['urls'] and row['humanReview']=='PENDING'
                                    and row['support'] in {'SUPPORTED','UNVERIFIABLE'} and type(row['sampleCount']) is int and 0<=row['sampleCount']<=10
                                    and all(isinstance(row[k],str) and len(row[k])<=2048 for k in fields-{'sourcePeriod','pageHash','sampleCount'})
                                    and (row['pageHash'] is None and row['support']=='UNVERIFIABLE' or isinstance(row['pageHash'],str) and re.fullmatch('[a-f0-9]{64}',row['pageHash'])),'SOURCE_EVIDENCE_INVALID_OR_CONTRADICTED')
                            if s['purpose']=='REVIEW_KEYWORDS_KR':
                                require(row['sampleCount']<=5 and samples.get(row['sourceUrl'],row['sampleCount'])==row['sampleCount'],'REVIEW_SAMPLE_LIMIT')
                                samples[row['sourceUrl']]=row['sampleCount']
                            else:require(row['sampleCount']==0,'NON_REVIEW_SAMPLE')
                            if row['support']=='SUPPORTED':
                                fetched=datetime.fromisoformat(row['fetchedAtKst']);opened=datetime.fromisoformat(row['openedAtKst'])
                                require(fetched.utcoffset()==opened.utcoffset()==timedelta(hours=9) and fetched<=opened<=datetime.now(timezone.utc)+timedelta(seconds=5)
                                        and opened.date()==self.evaluation_date,'SOURCE_TIME_INVALID')
                                if s['purpose']=='TREND_KR':
                                    period=row['sourcePeriod'];require(isinstance(period,dict) and set(period)=={'start','end'},'TREND_PERIOD_REQUIRED')
                                    start=datetime.fromisoformat(period['start']).date();end=datetime.fromisoformat(period['end']).date()
                                    require(self.evaluation_date-timedelta(days=31)<=start<=end<=self.evaluation_date,'TREND_PERIOD_INVALID')
                        require(sum(samples.values())<=10,'REVIEW_SAMPLE_LIMIT')
                        require(len(self.urls|set(r['urls']))<=15,'SOURCE_URL_LIMIT');self.urls.update(r['urls']);review=r['assessment']
                self.lease.finish(review);return dict(status='FINISHED')
            raise P.PreparationError('CONTROL_OPERATION_NOT_ALLOWED')
    def sdk(self,raw):
        with self.mutex:
            self.allowance();s=self.lease.current;r,kind=wire_request(raw,s,self.lease.output)
            require(datetime.now(timezone(timedelta(hours=9))).date()==self.evaluation_date,'EVALUATION_DATE_CHANGED')
            require((kind=='WEB')==(len(self.lease.turn_kinds)==1 and s['purpose'] is not None),'SDK_KIND_DRIFT')
            wait=self.allowance(5 if kind=='WEB' else 0);permit=self.lease.reserve(kind);box={}
            def send():
                body=bounded(self.transport,'SDK','/v1/responses',raw,wait);decoded=decode(body);box['body']=body;box['decoded']=decoded
                diagnostic={}
                for k,v in decoded.get('usage',{}).items():
                    if k in {'input_tokens','output_tokens','total_tokens'} and type(v) is int and 0<=v<=2_000_000_000:diagnostic[k]=v
                billed=decoded.get('tool_usage',{}).get('web_search',{}).get('num_requests')
                if type(billed) is int and 0<=billed<=2_000_000_000:diagnostic['reportedBillableSearches']=billed
                self.lease.event('SAFE_RESPONSE_DIAGNOSTIC',diagnostic)
                u=usage(decoded,kind);require(u['outputTokens']<=r['max_output_tokens'],'REQUEST_OUTPUT_LIMIT');return u
            self.lease.dispatch(permit,send)
            try:
                if kind=='CLASSIFY':classifier(box['decoded'],s)
            except Exception:self.stop('CLASSIFICATION_MISMATCH')
            if self.advance:self.advance(11)
            return box['body']
    def public(self,path,body=None):
        with self.mutex:
            self.allowance(5);require(self.lease.pending is None and self.lease.turn_kinds,'PUBLIC_BEFORE_CLASSIFICATION');s=self.lease.current
            if path.startswith('/tmdb/3/'):
                require(self.turn_tmdb<3 and self.tmdb<33,'TMDB_LIMIT');u=urlsplit(path.removeprefix('/tmdb'))
                q=parse_qs(u.query,strict_parsing=True);require(all(len(v)==1 for v in q.values()),'TMDB_QUERY')
                if u.path=='/3/search/multi':require(s['id']=='A1' and q=={'language':['ko-KR'],'include_adult':['false'],'page':['1'],'query':['amazing digital circus']},'TMDB_SEARCH_SCOPE')
                else:
                    m=re.fullmatch(r'/3/(tv|movie)/(\d+)',u.path);require(m is not None,'TMDB_PATH')
                    key=(m[1],int(m[2]));allowed=self.candidates if s['id']=='A1' else {('tv',261145)} if s['room']=='A' else {('movie',1154154)} if s['room'] in {'B','D'} else set()
                    require(key in allowed and q=={'language':['ko-KR'],'append_to_response':['aggregate_credits' if key[0]=='tv' else 'credits']},'TMDB_IDENTITY_SCOPE')
                self.tmdb+=1;self.turn_tmdb+=1;self.lease.event('PUBLIC_RESERVED_BEFORE_HTTP',{'kind':'TMDB','count':self.tmdb})
                result=bounded(self.transport,'TMDB',u.path+'?'+u.query,None,min(4,self.allowance(5)))
                if u.path=='/3/search/multi':
                    keys=[]
                    for row in decode(result).get('results',[])[:20]:
                        name=row.get('name' if row.get('media_type')=='tv' else 'title')
                        if row.get('adult') is False and row.get('media_type') in {'tv','movie'} and type(row.get('id')) is int and 0<row['id']<=2147483647 and isinstance(name,str) and 0<len(name.strip())<=200:
                            key=(row['media_type'],row['id'])
                            if key not in keys:keys.append(key)
                        if len(keys)==2:break
                    self.candidates=set(keys)
                return result
            require(path=='/official' and s['purpose']=='OTT_KR' and self.official<4 and self.turn_official<2,'OFFICIAL_SCOPE_OR_LIMIT')
            require(set(body)=={'url'} and isinstance(body['url'],str) and len(body['url'])<=2048,'OFFICIAL_INPUT')
            u=urlsplit(body['url']);require(u.scheme=='https' and not u.query and not u.fragment and not u.username and not u.port,'OFFICIAL_URL')
            netflix=u.hostname in {'netflix.com','www.netflix.com'} and re.fullmatch(r'/kr/title/\d{1,12}/?',u.path)
            apple=u.hostname=='tv.apple.com' and re.fullmatch(r'/kr/'+('(?:show|tv-show)' if s['room']=='A' else 'movie')+r'/[^/]{1,600}/umc\.cmc\.[A-Za-z0-9]{5,80}/?',u.path)
            require(bool(netflix or apple) and not re.search(r'(?i)%2f|%5c|%2e|%25|[\x00-\x20\\]',u.path),'OFFICIAL_PATH')
            self.official+=1;self.turn_official+=1;self.lease.event('PUBLIC_RESERVED_BEFORE_HTTP',{'kind':'OFFICIAL','count':self.official})
            raw=bounded(self.transport,'OFFICIAL',(u.hostname,u.path),None,min(2,self.allowance(5))).decode('utf-8')
            found=re.search(r'(?is)<title(?:\s[^>]*)?>(.{1,600}?)</title\s*>',raw);title=html.unescape(found[1]) if found else None
            return json.dumps({'title':title if title and len(title)<=300 else None},ensure_ascii=False).encode()


def server(session):
    class Handler(BaseHTTPRequestHandler):
        protocol_version='HTTP/1.1'
        def log_message(self,*args):pass
        def do_GET(self):self.handle_call(False)
        def do_POST(self):self.handle_call(True)
        def handle_call(self,post):
            try:
                require(hmac.compare_digest(self.headers.get('Authorization',''),'Bearer '+session.secret),'BRIDGE_AUTHENTICATION')
                size=int(self.headers.get('Content-Length','0'));require(0<=size<=50000,'BRIDGE_REQUEST_BYTES')
                self.connection.settimeout(20);raw=self.rfile.read(size) if post else b'{}';require(len(raw)==size if post else True,'BRIDGE_TRUNCATED_BODY')
                if self.path=='/v1/responses':require(post,'METHOD');result=session.sdk(raw)
                elif self.path.startswith('/tmdb/3/'):require(not post,'METHOD');result=session.public(self.path)
                elif self.path=='/official':require(post,'METHOD');result=session.public(self.path,decode(raw))
                else:result=json.dumps(session.control(self.path,decode(raw)),ensure_ascii=False).encode()
                self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(result)));self.end_headers();self.wfile.write(result)
            except Exception:
                if self.headers.get('Authorization','')=='Bearer '+session.secret and not session.lease.stopped:
                    session.lease.stopped=True;session.lease.event('STOPPED_REVIEW_REQUIRED',{'reason':'BRIDGE_FAILED_DETAILS_WITHHELD'})
                body=b'{"error":{"message":"DRIVER_STOPPED_REVIEW_REQUIRED","type":"server_error"}}'
                try:self.send_response(502);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
                except OSError:pass
    class QuietServer(ThreadingHTTPServer):
        def handle_error(self,request,client_address):pass
    return QuietServer(('127.0.0.1',0),Handler)
