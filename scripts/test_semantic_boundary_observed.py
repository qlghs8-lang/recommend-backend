"""Owned fake HTTP and durable observation tests. Never use real keys/sockets."""
import copy
from contextlib import redirect_stdout
from datetime import datetime,timezone,timedelta
from decimal import Decimal
import io
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock,patch

import semantic_boundary_observed as o
from test_semantic_boundary_live import envelope

c=o.c
NOW=datetime(2026,11,29,16,tzinfo=timezone.utc)


class FakeResponse:
    def __init__(self,connection):self.connection=connection;self.status=connection.status
    def getheader(self,name):
        if name=='x-request-id':return 'req_synthetic'
        raise AssertionError('Unexpected header access')
    def read(self,limit):
        self.connection.delay('READ_BODY')
        return self.connection.body[:limit]


class FakeConnection:
    def __init__(self,p,status=200,mutate=None,delay=lambda stage:None):
        self.p=p;self.status=status;self.delay=delay;self.sock=Mock();self.sent=0;self.closed=False
        value=envelope(p);value['id']='resp_synthetic'
        if mutate:mutate(value)
        self.body=c.compact(value)
    def connect(self):self.delay('CONNECT_DNS_TCP_TLS')
    def request(self,method,path,body,headers):
        self.sent+=1
        assert (method,path)==('POST','/v1/responses') and body==c.compact(self.p.wire)
        assert set(headers)=={'Authorization','Content-Type'}
        self.delay('SEND_REQUEST')
    def getresponse(self):
        self.delay('WAIT_HEADERS');return FakeResponse(self)
    def close(self):self.closed=True


class ObservedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan,cls.prepared=o.prepare(o.old.SOURCE,o.old.SOURCE,NOW)
        cls.parent=c.ROOT/o.BASE/'test-work';cls.parent.mkdir(parents=True,exist_ok=True)
        cls.price=c.read_json((o.old.SOURCE/o.POLICY).read_bytes())['pricing']

    def run_fake(self,status=200,mutate=None,delay=lambda stage:None,check=None,**limits):
        connections=[]
        def factory(seconds):
            value=FakeConnection(self.prepared[len(connections)],status,mutate,delay);connections.append(value);return value
        gateway=o.Gateway.offline(factory)
        with tempfile.TemporaryDirectory(dir=self.parent) as temp:
            directory=Path(temp)/'run'
            if check is None:report=o.evaluate(self.plan,self.prepared,directory,gateway,lambda:None,**limits)
            else:
                with patch.object(c,'check_response',side_effect=check):
                    report=o.evaluate(self.plan,self.prepared,directory,gateway,lambda:None,**limits)
            rows=[c.read_json(line) for line in (directory/'journal.jsonl').read_bytes().splitlines()]
            return report,rows,connections

    def test_default_no_inputs_keys_or_transport(self):
        with patch.object(o,'prepare') as prep,patch.object(o.Gateway,'provider') as provider,redirect_stdout(io.StringIO()):
            self.assertEqual(0,o.main([]));prep.assert_not_called();provider.assert_not_called()

    def test_direct_run_without_marker_is_rejected_before_preflight(self):
        with patch.dict(os.environ,{},clear=True),patch.object(o,'prepare') as prep,redirect_stdout(io.StringIO()):
            self.assertEqual(2,o.main(['--run']));prep.assert_not_called()

    def test_pending_only_plan_keeps_original_wires_limits_and_unknown_reservation(self):
        parent,all_prepared=o.history.load_prepared()
        self.assertEqual(all_prepared[5:],self.prepared);self.assertEqual(parent['steps'][5:],self.plan['steps'])
        self.assertEqual(12,len(self.prepared));self.assertEqual(42,sum(len(p.context['candidates']) for p in self.prepared))
        self.assertEqual('D06-B01',self.prepared[0].batch_id)
        self.assertEqual(Decimal('0.338833550'),Decimal(self.plan['sessionWorstReservationUsd']))
        self.assertEqual(Decimal('2.504055200'),Decimal(self.plan['cumulativeWorstReservationUsd']))
        self.assertEqual((20,420,4096),(self.plan['requestTimeoutSeconds'],self.plan['runTimeoutSeconds'],self.plan['maxOutputTokens']))

    def test_price_and_lower_ceiling_are_fail_closed(self):
        with self.assertRaises(o.old.Stop):o.old.verify_price(self.price,NOW+timedelta(days=2))
        with self.assertRaises(o.old.Stop):o.prepare(o.old.SOURCE,o.old.SOURCE,NOW,Decimal('0.33'))
        with self.assertRaises(o.old.Stop):o.prepare(o.old.SOURCE,o.old.SOURCE,NOW,Decimal('0.51'))

    def test_history_drift_blocks_before_loading_candidates(self):
        with patch.object(o.old,'pin',side_effect=o.old.Stop('INPUT_DRIFT')),patch.object(o.history,'load_prepared') as load:
            with self.assertRaises(o.old.Stop):o.prepare(o.old.SOURCE,o.old.SOURCE,NOW)
            load.assert_not_called()

    def test_unreviewed_sibling_paid_run_or_extra_file_blocks_budget(self):
        for kind in ('empty','extra'):
            with tempfile.TemporaryDirectory(dir=self.parent) as temp:
                root=Path(temp);known=root/'target/history/paid';known.mkdir(parents=True)
                (known/'journal.jsonl').write_bytes(b'known')
                pins={'target/history/paid/journal.jsonl':c.sha(b'known')}
                own=root/o.BASE/'paid';own.mkdir(parents=True);(own/'journal.jsonl').write_bytes(b'current run')
                o.paid_inventory(root,pins)
                if kind=='empty':(root/'target/unknown/paid').mkdir(parents=True)
                else:(known/'extra.json').write_bytes(b'extra')
                with self.assertRaises(o.old.Stop):o.paid_inventory(root,pins)

    def test_full_owned_replay_has_forced_observations_and_complete_declarations(self):
        report,rows,connections=self.run_fake()
        self.assertEqual('COMPLETE_DECLARATIONS_NOT_ENTAILED',report['status'])
        self.assertEqual((12,0),(report['usageKnown'],report['usageUnknown']))
        self.assertEqual(42,sum(len(r['checked']['declarations']) for r in report['results']))
        self.assertEqual(12,len(connections));self.assertTrue(all(x.sent==1 and x.closed and x.auto_open==0 for x in connections))
        observations=[r['data'] for r in rows if r['type']=='OBSERVATION']
        self.assertTrue(all(e['elapsedMs']>=0 for e in observations))
        self.assertEqual(set(o.PHASES),{e['phase'] for e in observations if e['kind']=='ENTER'})
        for result in report['results']:
            self.assertEqual('req_synthetic',result['observation']['metadata']['requestId'])
            self.assertEqual('resp_synthetic',result['observation']['metadata']['responseId'])
            self.assertIsNone(result['observation']['activePhase'])
        self.assertEqual('HEADER',rows[0]['type']);self.assertEqual('END',rows[-1]['type'])
        previous='0'*64
        for index,row in enumerate(rows):
            self.assertEqual(index,row['sequence']);self.assertEqual(previous,row['previous'])
            digest=row.pop('sha256');self.assertEqual(digest,c.sha(c.compact(row)));previous=digest
        self.assertFalse(report['meaningCertified']);self.assertEqual('UNKNOWN',report['actualBilledUsd'])

    def test_timeout_identifies_connect_send_headers_and_body_without_retry(self):
        for stage in ('CONNECT_DNS_TCP_TLS','SEND_REQUEST','WAIT_HEADERS','READ_BODY'):
            release=threading.Event()
            def delay(name):
                if name==stage:release.wait(1)
            try:
                report,rows,connections=self.run_fake(delay=delay,request_seconds=0.03)
                self.assertEqual('STOPPED_TIMEOUT_OUTCOME_UNKNOWN',report['status'])
                stop=[r['data'] for r in rows if r['type']=='STOP'][0]
                self.assertEqual(stage,stop['observation']['activePhase'])
                self.assertTrue(stop['cancelRequested']);self.assertFalse(stop['observation']['remoteCancellationConfirmed'])
                self.assertEqual(1,len(connections));self.assertEqual(1,report['usageUnknown'])
                if stage=='READ_BODY':self.assertEqual('req_synthetic',stop['observation']['metadata']['requestId'])
                if stage=='CONNECT_DNS_TCP_TLS':self.assertEqual(0,connections[0].sent)
            finally:release.set()

    def test_check_timeout_retains_validated_usage_and_stage(self):
        release=threading.Event()
        def check(*args):release.wait(1);raise ValueError('late synthetic')
        try:
            report,rows,connections=self.run_fake(check=check,request_seconds=0.05)
            stop=[r['data'] for r in rows if r['type']=='STOP'][0]
            self.assertEqual('CHECK_DECLARATIONS',stop['observation']['activePhase'])
            self.assertEqual((1,0),(report['usageKnown'],report['usageUnknown']))
            self.assertEqual(50,report['knownTokens']['output']);self.assertEqual(1,len(connections))
        finally:release.set()

    def test_freeze_is_immutable_and_prevents_late_side_effects(self):
        events=[];trace=o.Trace('D06-B01',events.append)
        trace.emit('ENTER','WAIT_HEADERS');before=trace.freeze();time.sleep(0.002)
        trace.emit('EXIT','WAIT_HEADERS');self.assertEqual(before,trace.freeze())
        operation=Mock()
        with self.assertRaises(o.old.Stop):trace.stage('READ_BODY',operation)
        operation.assert_not_called();self.assertEqual(1,len(events))

    def test_decode_timeout_has_phase_metadata_and_known_usage(self):
        release=threading.Event()
        original=o.old.decode
        def decode(*args):release.wait(1);return original(*args)
        try:
            with patch.object(o.old,'decode',side_effect=decode):
                report,rows,connections=self.run_fake(request_seconds=0.05)
            self.assertEqual('DECODE',report['lastObservation']['activePhase'])
            self.assertEqual('D06-B01',report['stoppedBatchId']);self.assertEqual((1,0),(report['usageKnown'],report['usageUnknown']))
            self.assertEqual(1,len(connections))
        finally:release.set()

    def test_run_deadline_after_refresh_prevents_reservation(self):
        gateway=o.Gateway.offline(Mock())
        with tempfile.TemporaryDirectory(dir=self.parent) as temp:
            report=o.evaluate(self.plan,self.prepared,Path(temp)/'run',gateway,lambda:time.sleep(0.02),run_seconds=0.01)
            self.assertEqual('STOPPED_RUN_DEADLINE',report['status']);self.assertEqual(0,report['attempts'])
            self.assertEqual(Decimal(0),Decimal(report['sessionReservedUsd']));gateway.factory.assert_not_called()

    def test_invalid_contract_keeps_metadata_failure_event_and_known_usage(self):
        report,rows,connections=self.run_fake(check=lambda *args:(_ for _ in ()).throw(ValueError('synthetic private detail')))
        self.assertEqual('STOPPED_DECLARATION_OR_SNAPSHOT_INVALID',report['status'])
        self.assertEqual((1,0),(report['usageKnown'],report['usageUnknown']))
        failures=[r['data']['phase'] for r in rows if r['type']=='OBSERVATION' and r['data']['kind']=='FAILED']
        self.assertEqual(['CHECK_DECLARATIONS'],failures);self.assertEqual(1,len(connections))
        self.assertNotIn('synthetic private detail',c.encoded(rows).decode())

    def test_incomplete_and_refusal_keep_only_sanitized_metadata(self):
        for kind in ('incomplete','refusal'):
            def mutate(value):
                if kind=='incomplete':value.update(status='incomplete',incomplete_details={'reason':'max_output_tokens','private':'synthetic secret'})
                else:value['output'][0]['content']=[{'type':'refusal','refusal':'synthetic secret'}]
                value['instructions']='synthetic secret'
            report,rows,connections=self.run_fake(mutate=mutate)
            self.assertTrue(report['status'].startswith('STOPPED_'));self.assertEqual(1,len(connections))
            meta=report['results'][0]['observation']['metadata']
            if kind=='incomplete':self.assertEqual('max_output_tokens',meta['incompleteReason'])
            else:self.assertTrue(meta['refusalPresent'])
            self.assertNotIn('synthetic secret',c.encoded(rows).decode())
            self.assertEqual((1,0),(report['usageKnown'],report['usageUnknown']))

    def test_http_errors_and_redirect_stop_and_preserve_metadata(self):
        for status in (429,500,302):
            report,rows,connections=self.run_fake(status=status)
            self.assertTrue(report['status'].startswith('STOPPED_'));self.assertEqual(1,len(connections))
            meta=[r['data'] for r in rows if r['type']=='STOP'][0]['observation']['metadata']
            self.assertEqual(status,meta['httpStatus']);self.assertEqual('req_synthetic',meta['requestId'])

    def test_error_body_message_keys_and_arbitrary_ids_never_leak(self):
        value={'error':{'code':'invalid_api_key','message':'synthetic secret','authorization':'synthetic secret'},
               'id':'resp_bad\nsynthetic secret','status':'synthetic secret'}
        meta=o.body_metadata(c.compact(value),self.plan['steps'][0]);o.validate_metadata(meta)
        self.assertEqual('invalid_api_key',meta['errorCode']);self.assertEqual('UNKNOWN',meta['responseStatus'])
        self.assertIsNone(meta['responseId']);self.assertNotIn('synthetic secret',c.encoded(meta).decode())
        self.assertIsNone(o.header_metadata(429,'req_bad\nsynthetic secret')['requestId'])

    def test_metadata_rejects_unexpected_fields_types_and_usage(self):
        value=envelope(self.prepared[0]);value['usage']['input_tokens']=True
        meta=o.body_metadata(c.compact(value),self.plan['steps'][0])
        self.assertEqual('INVALID',meta['usageState']);self.assertIsNone(meta['usage'])
        for raw in (b'bad',b'{"x":1,"x":2}',b'{"x":NaN}'):
            self.assertEqual('INVALID',o.body_metadata(raw,self.plan['steps'][0])['jsonState'])
        trace=o.Trace('D06-B01',lambda event:None)
        for data in ({'Authorization':'synthetic secret'},dict(meta,refusalPresent=1),dict(meta,errorCode='raw message')):
            with self.assertRaises(o.old.Stop):trace.emit('METADATA',metadata=data)

    def test_wire_tampering_prevents_all_http_writes_but_keeps_reservation(self):
        prepared=copy.deepcopy(self.prepared);prepared[0].wire['instructions']+='changed'
        gateway=o.Gateway.offline(Mock())
        with tempfile.TemporaryDirectory(dir=self.parent) as temp:
            report=o.evaluate(self.plan,prepared,Path(temp)/'run',gateway,lambda:None)
            self.assertEqual('STOPPED_WIRE_CHANGED',report['status']);gateway.factory.assert_not_called()
            self.assertEqual(self.plan['steps'][0]['reservedUsd'],report['sessionReservedUsd'])

    def test_result_unknown_is_preserved_on_force_failure(self):
        with tempfile.TemporaryDirectory(dir=self.parent) as temp:
            directory=Path(temp)/'run';factory=Mock();gateway=o.Gateway.offline(factory)
            count=0;real=o.old.os.fsync
            def force(fd):
                nonlocal count
                count+=1
                if count==4:raise OSError('synthetic fsync failure')
                return real(fd)
            with patch.object(o.old.os,'fsync',side_effect=force):
                with self.assertRaises(o.old.Stop):o.evaluate(self.plan,self.prepared,directory,gateway,lambda:None)
            factory.assert_not_called();self.assertFalse((directory/'report').exists())
            self.assertNotIn(b'END',(directory/'journal.jsonl').read_bytes())

    def test_owned_journal_cannot_be_resumed(self):
        with tempfile.TemporaryDirectory(dir=self.parent) as temp:
            directory=Path(temp)/'run';journal=o.old.Journal(directory,self.plan,'TEST_SYNTHETIC');journal.close()
            with self.assertRaises(o.old.Stop):o.old.Journal(directory,self.plan,'TEST_SYNTHETIC')

    def test_provider_is_private_marker_and_fixed_tls_only_without_socket(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(o.old.Stop):o.Gateway.provider('synthetic-key')
        connection=FakeConnection(self.prepared[0])
        with patch.dict(os.environ,{'SEMANTIC_BOUNDARY_OBSERVED_LAUNCH':o.MARKER},clear=True),\
             patch.object(o.ssl,'create_default_context',return_value=Mock()),\
             patch.object(o.http.client,'HTTPSConnection',return_value=connection) as factory:
            gateway=o.Gateway.provider('synthetic-key');trace=o.Trace('D06-B01',lambda event:None)
            gateway.call(c.compact(self.prepared[0].wire),0.5,trace,self.plan['steps'][0])
            self.assertEqual(('api.openai.com',443),factory.call_args.args);self.assertTrue(gateway.live)


if __name__=='__main__':unittest.main()
