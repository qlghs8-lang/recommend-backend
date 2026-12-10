import contextlib,copy,http.client,io,json,runpy,tempfile,threading,time,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import external_integration_v2_classifier_diagnostics as diag
import external_integration_v2_driver as d
import test_external_integration_v2_bridge as helpers

b=diag.legacy
SCENARIOS=b.P.read_json(d.ROOT/d.preflight.prepared.review.FIXTURE)['scenarios']


def response(text):return b.decode(d.envelope(text))


class ProjectionTest(unittest.TestCase):
    def setUp(self):self.s=SCENARIOS[2];self.plan=json.loads(d.fake_classification(self.s))
    def assess(self,plan=None):return diag.diagnose(response(json.dumps(self.plan if plan is None else plan)),self.s)
    def test_all_fixed_classifications_keep_frozen_acceptance(self):
        for s in SCENARIOS:
            r=response(d.fake_classification(s));b.classifier(r,s)
            with self.subTest(s=s['id']):self.assertEqual('PASS',diag.diagnose(r,s)['reason'])
    def test_root_and_constraint_values_and_unknown_names_are_never_copied(self):
        marker='secret-canary-api-key-email-conversation'
        p=copy.deepcopy(self.plan);p[marker]=marker;r=self.assess(p)
        self.assertEqual('ROOT_FIELDS',r['reason']);self.assertNotIn(marker,json.dumps(r))
        p=copy.deepcopy(self.plan);p['constraints']=[{'kind':marker,'source':marker}];r=self.assess(p)
        self.assertEqual('CONSTRAINTS_NOT_EMPTY',r['reason']);self.assertEqual('ARRAY',r['observedType']);self.assertNotIn(marker,json.dumps(r))
    def test_route_exposes_only_known_enum(self):
        self.plan['composition']['requests'][0]['route']='RATIONALE';r=self.assess()
        self.assertEqual(('ROUTE','KNOWN_RATIONALE'),(r['reason'],r['observedEnum']))
        self.plan['composition']['requests'][0]['route']='private-route-value'
        r=self.assess();self.assertEqual('OTHER',r['observedEnum']);self.assertNotIn('private-route-value',json.dumps(r))
    def test_reference_boolean_is_not_integer_and_numbers_are_redacted(self):
        for value,kind in ((True,'BOOL'),(2,'INTEGER'),('private-reference','STRING'),(None,'NULL')):
            self.plan['composition']['requests'][0]['referenceTurn']=value;r=self.assess()
            with self.subTest(value=value):self.assertEqual(('REFERENCE_TURN',kind),(r['reason'],r['observedType']))
        self.plan['composition']['requests'][0]['referenceTurn']=1
        self.plan['composition']['requests'][0]['referencePosition']=True
        self.assertEqual('REFERENCE_POSITION',self.assess()['reason'])
    def test_first_failure_order_is_stable(self):
        self.plan['constraints']=['private'];self.plan['composition']['comparison']=True
        self.assertEqual('CONSTRAINTS_NOT_EMPTY',self.assess()['reason'])
        self.plan['constraints']=[];self.assertEqual('COMPARISON',self.assess()['reason'])
        r=response('x'*32001);r['output'].append({'type':'private-kind'})
        self.assertEqual('OUTPUT_ITEM_KIND',diag.diagnose(r,self.s)['reason'])
    def test_missing_and_wrong_structure_are_safe(self):
        cases=[(None,'ROOT_TYPE'),([], 'ROOT_TYPE'),({'composition':{},'constraints':[]},'COMPOSITION_FIELDS'),
               ({'composition':None,'constraints':[]},'COMPOSITION_TYPE')]
        for p,reason in cases:
            with self.subTest(reason=reason):self.assertEqual(reason,diag.diagnose(response(json.dumps(p)),self.s)['reason'])
        r=diag.diagnose({'output':[{}]},self.s);self.assertEqual(('OUTPUT_ITEM_KIND','MISSING'),(r['reason'],r['observedType']))
    def test_refusal_reasoning_and_unknown_output_do_not_leak_text(self):
        marker='do-not-log-private-provider-body'
        r={'output':[{'type':'message','content':[{'type':'refusal','refusal':marker}]}]}
        report=diag.diagnose(r,self.s);self.assertEqual('CONTENT_PART_KIND',report['reason']);self.assertNotIn(marker,json.dumps(report))
        r={'output':[{'type':marker,'text':marker}]};report=diag.diagnose(r,self.s)
        self.assertEqual('OUTPUT_ITEM_KIND',report['reason']);self.assertNotIn(marker,json.dumps(report))
        r=response(json.dumps(self.plan));r['output'].insert(0,{'type':'reasoning','summary':[{'text':marker}]})
        self.assertEqual('PASS',diag.diagnose(r,self.s)['reason'])
    def test_malformed_duplicate_and_oversize_text_have_fixed_codes(self):
        for text,reason in (('private broken json','JSON_DECODE'),('{"private":1,"private":2}','DUPLICATE_JSON_FIELD'),('x'*32001,'TEXT_LIMIT')):
            with self.subTest(reason=reason):
                report=diag.diagnose(response(text),self.s);self.assertEqual(reason,report['reason']);self.assertNotIn('private',json.dumps(report))
    def test_title_and_scalar_private_values_are_redacted(self):
        for key,reason in (('title','FOLLOWUP_TITLE'),('releaseYear','FOLLOWUP_YEAR'),('contentId','CONTENT_ID'),('media','FOLLOWUP_MEDIA')):
            p=copy.deepcopy(self.plan);p['composition']['requests'][0][key]='private-scalar'
            r=self.assess(p)
            with self.subTest(key=key):self.assertEqual(reason,r['reason']);self.assertNotIn('private-scalar',json.dumps(r))
    def test_acceptance_matches_legacy_on_mutated_corpus(self):
        count=0
        for s in SCENARIOS:
            base=json.loads(d.fake_classification(s));cases=[base,None,[],{},dict(base,constraints=['private'])]
            for key in ('route','media','title','contentId','releaseYear','referenceTurn','referencePosition'):
                for value in (None,True,2,'private',[],{}):
                    p=copy.deepcopy(base);p['composition']['requests'][0][key]=value;cases.append(p)
            for plan in cases:
                r=response(json.dumps(plan))
                try:b.classifier(r,s);accepted=True
                except Exception:accepted=False
                self.assertEqual(accepted,diag.diagnose(r,s)['decision']=='ACCEPTED');count+=1
        self.assertEqual(517,count)
    def test_default_has_no_transport_or_private_lookup(self):
        with patch.object(b,'RemoteTransport',side_effect=AssertionError('remote')),contextlib.redirect_stdout(io.StringIO()) as out:
            runpy.run_path(str(Path(diag.__file__)),run_name='__main__')
        self.assertEqual('DISABLED_NO_REQUESTS_NO_PAID_ENTRY',json.loads(out.getvalue())['status'])


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=d.ROOT/'target');self.addCleanup(self.tmp.cleanup);self.folder=Path(self.tmp.name)
        self.scenarios=SCENARIOS;self.clock=[0.0]
        self.lease=b.ledger.CanonicalLease(self.folder,self.scenarios,lambda:self.clock[0]);self.transport=d.SyntheticTransport()
        self.session=diag.DiagnosticSession(self.lease,self.scenarios,self.transport,'OFFLINE',advance=lambda n:self.clock.__setitem__(0,self.clock[0]+n))
        self.transport.session=self.session;self.session.control('/rooms',dict(A=1,B=2,C=3,D=4))
    begin=helpers.DriverBridgeTest.begin
    saved=helpers.DriverBridgeTest.saved
    prefix=helpers.DriverBridgeTest.prefix
    def journal(self):return [json.loads(l) for l in (self.folder/'journal.jsonl').read_text(encoding='utf-8').splitlines()]
    def test_all_eleven_turns_keep_exact_calls_reservation_and_no_reject_event(self):
        self.prefix(11);self.assertEqual({'CLASSIFY':11,'WEB':5},self.lease.calls);self.assertEqual('1.37',str(self.lease.reserved))
        self.assertFalse(self.lease.stopped);self.assertFalse(any(r['stage']=='CLASSIFIER_CONTRACT_DIAGNOSTIC' for r in self.journal()))
    def test_synthetic_a3_rejection_records_after_usage_before_stop(self):
        self.prefix(2);s=self.begin(2);plan=json.loads(d.fake_classification(s));plan['composition']['requests'][0]['referenceTurn']=2
        self.transport.request=Mock(return_value=d.envelope(json.dumps(plan)))
        with self.assertRaisesRegex(b.P.PreparationError,'CLASSIFICATION_MISMATCH'):self.session.sdk(helpers.request(s))
        rows=self.journal();self.assertEqual(['RECEIVED','CLASSIFIER_CONTRACT_DIAGNOSTIC','STOPPED_REVIEW_REQUIRED'],[r['stage'] for r in rows[-3:]])
        self.assertEqual('REFERENCE_TURN',rows[-2]['reason']);self.assertEqual('A3',rows[-2]['scenario'])
        self.assertTrue(self.lease.stopped);self.assertEqual('0.29',str(self.lease.reserved));self.assertEqual(1,self.transport.request.call_count)
        with self.assertRaises(b.P.PreparationError):self.session.sdk(helpers.request(s))
        self.assertEqual(1,self.transport.request.call_count)
    def test_unknown_usage_does_not_publish_a_classifier_diagnosis(self):
        s=self.begin(0);bad=b.decode(d.envelope('private invalid classification'));bad.pop('usage')
        self.transport.request=Mock(return_value=json.dumps(bad).encode())
        with self.assertRaises(b.P.PreparationError):self.session.sdk(helpers.request(s))
        self.assertTrue(self.lease.stopped);self.assertFalse(any(r['stage']=='CLASSIFIER_CONTRACT_DIAGNOSTIC' for r in self.journal()))
    def test_timeout_late_worker_never_changes_journal_and_restores_transport(self):
        s=self.begin(0);self.session.turn_started=time.monotonic()-19.95
        def slow(*args):time.sleep(.2);return d.envelope('private malformed classifier')
        self.transport.request=Mock(side_effect=slow)
        with self.assertRaises(b.P.PreparationError):self.session.sdk(helpers.request(s))
        before=(self.folder/'journal.jsonl').read_bytes();time.sleep(.3)
        self.assertEqual(before,(self.folder/'journal.jsonl').read_bytes());self.assertIs(self.transport,self.session.transport)
        self.assertEqual('0.02',str(self.lease.reserved));self.assertTrue(self.lease.stopped)
    def test_diagnostic_disk_failure_still_stops_and_retains_reservation(self):
        s=self.begin(0);self.transport.request=Mock(return_value=d.envelope('private bad json'))
        real=b.ledger.durable
        def write(path,value,mode='x'):
            if value.get('stage')=='CLASSIFIER_CONTRACT_DIAGNOSTIC':raise OSError('private disk failure')
            return real(path,value,mode)
        with patch.object(b.ledger,'durable',side_effect=write):
            with self.assertRaisesRegex(b.P.PreparationError,'DURABLE_JOURNAL_FAILED'):self.session.sdk(helpers.request(s))
        self.assertTrue(self.lease.stopped);self.assertEqual('0.02',str(self.lease.reserved));self.assertNotIn('private',(self.folder/'journal.jsonl').read_text())
    def test_authenticated_http_boundary_records_only_fixed_projection(self):
        s=self.begin(0);self.transport.request=Mock(return_value=d.envelope('private broken json'))
        server=b.server(self.session);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3)
            conn.request('POST','/v1/responses',helpers.request(s),{'Content-Type':'application/json','Authorization':'Bearer '+self.session.secret})
            result=conn.getresponse();self.assertEqual(502,result.status);body=result.read();conn.close()
            self.assertNotIn(b'private',body);self.assertNotIn(b'private',(self.folder/'journal.jsonl').read_bytes())
            self.assertEqual('JSON_DECODE',[r for r in self.journal() if r['stage']=='CLASSIFIER_CONTRACT_DIAGNOSTIC'][0]['reason'])
        finally:server.shutdown();server.server_close();worker.join(3)


if __name__=='__main__':unittest.main()
