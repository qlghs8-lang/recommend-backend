import copy
import http.client
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock,patch
import external_integration_v2_bridge as b
import external_integration_v2_driver as d


def request(s,web=False):
    r=dict(model='gpt-6-luna',store=False,max_output_tokens=797 if web else 800)
    if not web:r.update(input=[dict(role='user',content=s['question'])],text=dict(format=dict(name='chat_intent',strict=True)))
    else:r.update(input=json.dumps(dict(purpose=s['purpose'],region='KR',question='한국 OTT 작품 페이지와 승인된 보조자료 확인' if s['purpose']=='OTT_KR' else '확정된 작품의 한국 보조자료 확인',work=b.work(s),
                                       **({} if s['purpose']=='OTT_KR' else {'asOfDate':b.datetime.now(b.timezone(b.timedelta(hours=9))).date().isoformat()})),ensure_ascii=False),
                       tools=[dict(type='web_search',search_context_size='low',filters=dict(allowed_domains=sorted(b.DOMAINS[s['purpose']])))],tool_choice='required',max_tool_calls=1,parallel_tool_calls=False,include=['web_search_call.action.sources'])
    return json.dumps(r,ensure_ascii=False).encode()


class DriverBridgeTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=d.ROOT/'target');self.addCleanup(self.tmp.cleanup);self.folder=Path(self.tmp.name)
        self.scenarios=b.P.read_json(d.ROOT/d.preflight.prepared.review.FIXTURE)['scenarios'];self.clock=[0.0]
        self.lease=b.ledger.CanonicalLease(self.folder,self.scenarios,lambda:self.clock[0]);self.transport=d.SyntheticTransport()
        self.session=b.Session(self.lease,self.scenarios,self.transport,'OFFLINE',advance=lambda n:self.clock.__setitem__(0,self.clock[0]+n));self.transport.session=self.session
        self.session.control('/rooms',dict(A=1,B=2,C=3,D=4))
    def begin(self,index):
        s=self.scenarios[index]
        while self.session.control('/begin',dict(scenario=s['id']))['status']!='BEGUN':pass
        return s
    def saved(self,s):
        internal=s['room'] in {'B','D'};turn=dict(room=dict(id={'A':1,'B':2,'C':3,'D':4}[s['room']]),messages=[dict(role='user',text=s['question']),dict(role='assistant',text='합성 답변 https://www.netflix.com/kr/title/123',contents=[dict(id=352)] if internal else [])])
        proof=dict(ownerId=1,internalIds=[352] if internal else [],externalIds=[261145] if s['room']=='A' else [],historyMatches=True)
        return self.session.control('/saved',dict(scenario=s['id'],turn=turn,proof=proof))
    def prefix(self,n):
        for i in range(n):
            s=self.begin(i);self.session.sdk(request(s))
            if s['purpose']:self.session.sdk(request(s,True))
            self.saved(s);self.session.control('/finish',{})

    def test_eleven_turns_use_one_ledger_and_exact_reservations(self):
        self.prefix(11);self.assertEqual(11,self.lease.index);self.assertEqual({'CLASSIFY':11,'WEB':5},self.lease.calls)
        self.assertEqual('1.37',str(self.lease.reserved));self.assertFalse(self.lease.stopped)

    def test_request_identity_private_fields_options_and_output_reject_before_money(self):
        s=self.begin(0);base=json.loads(request(s))
        for update in ({'model':'other'},{'store':True},{'service_tier':'priority'},{'max_output_tokens':801},{'input':[dict(role='user',content='other')]}):
            with self.assertRaises(b.P.PreparationError):b.wire_request(json.dumps(dict(base,**update)).encode(),s,0)
        self.assertEqual(0,self.lease.reserved)
        self.session.sdk(request(s));self.saved(s);self.session.control('/finish',{});s=self.begin(1);self.session.sdk(request(s));base=json.loads(request(s,True))
        for key,value in [('work',dict(title='다른 작품',media='TV',releaseDate='2023-10-13')),('email','private-marker')]:
            bad=copy.deepcopy(base);data=json.loads(bad['input']);data[key]=value;bad['input']=json.dumps(data)
            with self.assertRaises(b.P.PreparationError):b.wire_request(json.dumps(bad).encode(),s,3)
        with self.assertRaises(b.P.PreparationError):b.wire_request(json.dumps(dict(base,max_output_tokens=798)).encode(),s,3)
        self.assertEqual('0.04',str(self.lease.reserved))

    def test_classifier_mismatch_stops_before_public_read_with_known_usage(self):
        s=self.begin(0);self.transport.request=Mock(return_value=d.envelope(d.fake_classification(s).replace('amazing digital circus','different movie')))
        with self.assertRaisesRegex(b.P.PreparationError,'CLASSIFICATION_MISMATCH'):self.session.sdk(request(s))
        self.assertTrue(self.lease.stopped);self.assertEqual('0.02',str(self.lease.reserved));self.assertEqual(0,self.session.tmdb)
        self.assertIn('SAFE_RESPONSE_DIAGNOSTIC',(self.folder/'journal.jsonl').read_text())

    def test_transport_error_unknown_usage_keeps_money_and_single_attempt(self):
        s=self.begin(0);self.transport.request=Mock(side_effect=RuntimeError('private-upstream-body'))
        with self.assertRaises(b.P.PreparationError):self.session.sdk(request(s))
        self.transport.request.assert_called_once();self.assertEqual('0.02',str(self.lease.reserved));self.assertTrue(self.lease.stopped)
        text=(self.folder/'journal.jsonl').read_text();self.assertIn('REMOTE_OUTCOME_UNKNOWN',text);self.assertNotIn('private-upstream-body',text)

    def test_multiple_billable_searches_stop_and_preserve_diagnostic(self):
        self.prefix(1);s=self.begin(1);self.session.sdk(request(s));real=self.transport.request
        self.transport.request=lambda *args:real(*args).replace(b'"num_requests": 1',b'"num_requests": 2')
        with self.assertRaises(b.P.PreparationError):self.session.sdk(request(s,True))
        self.assertEqual('0.27',str(self.lease.reserved));self.assertIn('"reportedBillableSearches":2',(self.folder/'journal.jsonl').read_text())

    def test_web_cannot_be_sent_twice_or_before_classifier(self):
        self.prefix(1);s=self.begin(1)
        with self.assertRaises(b.P.PreparationError):self.session.sdk(request(s,True))
        self.assertEqual('0.02',str(self.lease.reserved))

    def test_top_two_tmdb_ids_are_bound_to_search_and_no_others(self):
        s=self.begin(0);self.session.sdk(request(s));prefix='/tmdb/3/'
        self.session.public(prefix+'search/multi?language=ko-KR&include_adult=false&page=1&query=amazing+digital+circus')
        self.session.public(prefix+'tv/888888?language=ko-KR&append_to_response=aggregate_credits')
        self.session.public(prefix+'tv/261145?language=ko-KR&append_to_response=aggregate_credits');self.assertEqual(3,self.session.tmdb)
        with self.assertRaises(b.P.PreparationError):self.session.public(prefix+'tv/42?language=ko-KR&append_to_response=aggregate_credits')
        self.assertEqual(3,self.session.tmdb)

    def test_catalog_turn_cannot_search_external_titles(self):
        self.prefix(5);s=self.begin(5);self.session.sdk(request(s))
        with self.assertRaises(b.P.PreparationError):self.session.public('/tmdb/3/search/multi?query=amazing+digital+circus')
        self.assertEqual(0,self.session.tmdb)

    def test_official_url_region_scope_and_two_per_turn_limit(self):
        self.prefix(1);s=self.begin(1);self.session.sdk(request(s));self.session.sdk(request(s,True))
        self.transport.request=Mock(return_value=b'<html><title>synthetic</title></html>')
        with self.assertRaises(b.P.PreparationError):self.session.public('/official',dict(url='https://netflix.com/us/title/123'))
        for _ in range(2):self.assertIn(b'synthetic',self.session.public('/official',dict(url='https://netflix.com/kr/title/123')))
        with self.assertRaises(b.P.PreparationError):self.session.public('/official',dict(url='https://netflix.com/kr/title/123'))
        self.assertEqual(2,self.session.official);self.transport.request.assert_called_with('OFFICIAL',('netflix.com','/kr/title/123'),None,2)

    def test_source_review_waits_for_saved_hash_and_never_claims_human_certification(self):
        self.prefix(1);s=self.begin(1);self.session.sdk(request(s));self.session.sdk(request(s,True));self.saved(s);self.session.mode='APPROVED'
        self.assertEqual('WAIT_SOURCE_REVIEW',self.session.control('/finish',{})['status']);self.assertEqual(1,self.lease.index)
        p=self.folder/'reviews'/'A2.json';p.parent.mkdir()
        stamp=b.datetime.now(b.timezone(b.timedelta(hours=9))).isoformat()
        evidence=p.with_name('A2-evidence.json');evidence.write_text(json.dumps([dict(displayedClaim='합성 출처',sourceUrl='https://www.netflix.com/kr/title/123',authority='OFFICIAL',sourceTitle='합성',mediaYear='TV/2023',sourcePeriod=None,fetchedAtKst=stamp,openedAtKst=stamp,pageHash='a'*64,location='title',sampleCount=0,order='none',support='SUPPORTED',reason='synthetic only',reviewer='synthetic',humanReview='PENDING')]),encoding='utf-8')
        review=dict(scenario='A2',transcriptSha256=self.session.transcript_hash,assessment='SUPPORTED',urls=['https://www.netflix.com/kr/title/123'],humanReview='PENDING',claimsReviewed=True,evidenceSha256=b.P.sha(evidence))
        p.write_text(json.dumps(review),encoding='utf-8');self.assertEqual('FINISHED',self.session.control('/finish',{})['status'])
        self.assertIn('"humanCertification":"PENDING"',(self.folder/'journal.jsonl').read_text())

    def test_wrong_save_proof_and_review_url_cannot_advance(self):
        self.prefix(1);s=self.begin(1);self.session.sdk(request(s));self.session.sdk(request(s,True));self.saved(s)
        self.session.mode='APPROVED';p=self.folder/'reviews'/'A2.json';p.parent.mkdir()
        p.write_text(json.dumps(dict(scenario='A2',transcriptSha256='0'*64,assessment='SUPPORTED',urls=[],humanReview='PENDING',claimsReviewed=True,evidenceSha256='a'*64)),encoding='utf-8')
        with self.assertRaises(b.P.PreparationError):self.session.control('/finish',{})
        self.assertEqual(1,self.lease.index)

    def test_deadline_prevents_new_dispatch_and_duplicate_claim_cannot_reopen(self):
        self.session.turn_clock=lambda:self.clock[0];s=self.begin(0);self.clock[0]=20
        with self.assertRaises(b.P.PreparationError):self.session.sdk(request(s))
        self.assertEqual(0,self.lease.reserved)
        with self.assertRaises(b.P.PreparationError):b.ledger.CanonicalLease(self.folder,self.scenarios)

    def test_unauthenticated_loopback_call_cannot_consume_a_permit(self):
        server=b.server(self.session);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            connection=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=2);connection.request('POST','/hello',b'{}',{'Content-Type':'application/json'})
            response=connection.getresponse();self.assertEqual(502,response.status);response.read();connection.close()
            self.assertEqual(0,self.lease.reserved);self.assertFalse(self.lease.stopped)
        finally:server.shutdown();server.server_close();worker.join(2)

    def test_fixed_remote_host_has_no_redirect_retry_or_error_body_read(self):
        connection=Mock();response=Mock();connection.getresponse.return_value=response;response.status=302
        transport=b.RemoteTransport('synthetic-key','synthetic-token')
        with patch.object(b.http.client,'HTTPSConnection',return_value=connection) as factory:
            with self.assertRaises(b.P.PreparationError):transport.request('SDK','/v1/responses',b'{}',1)
            factory.assert_called_once_with('api.openai.com',timeout=1);self.assertEqual(1,connection.request.call_count)
            response.read1.assert_not_called();connection.close.assert_called_once()

    def test_timeout_preserves_reservation_and_late_result_cannot_change_journal(self):
        s=self.begin(0);self.session.turn_started=time.monotonic()-19.95
        def slow(*args):time.sleep(.15);return d.envelope(d.fake_classification(s))
        self.transport.request=Mock(side_effect=slow)
        with self.assertRaises(b.P.PreparationError):self.session.sdk(request(s))
        self.assertTrue(self.lease.stopped);self.assertEqual('0.02',str(self.lease.reserved));before=(self.folder/'journal.jsonl').read_bytes()
        time.sleep(.2);self.assertEqual(before,(self.folder/'journal.jsonl').read_bytes());self.transport.request.assert_called_once()

    def test_wrong_owner_and_internal_cards_cannot_be_saved_as_external_tv(self):
        s=self.begin(0);self.session.sdk(request(s))
        turn=dict(room=dict(id=1),messages=[dict(role='user',text=s['question']),dict(role='assistant',text='synthetic',contents=[dict(id=352)])])
        with self.assertRaises(b.P.PreparationError):self.session.control('/saved',dict(scenario='A1',turn=turn,proof=dict(ownerId=2,internalIds=[352],externalIds=[],historyMatches=True)))
        self.assertFalse((self.folder/'A1-saved.json').exists());self.assertEqual(0,self.lease.index)


if __name__=='__main__':unittest.main()
