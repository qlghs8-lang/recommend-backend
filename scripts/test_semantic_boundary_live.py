"""Offline transport, ledger and fail-closed checks. No sockets or real keys."""
import copy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch, Mock

import semantic_boundary_live as live

c = live.c
NOW = datetime(2026,11,29,12,tzinfo=timezone.utc)


def envelope(p):
    return {'model':'gpt-6-luna','service_tier':'default','status':'completed','error':None,'incomplete_details':None,
            'usage':{'input_tokens':100,'input_tokens_details':{'cached_tokens':20},'output_tokens':50,
                     'output_tokens_details':{'reasoning_tokens':10},'total_tokens':150},
            'output':[{'type':'message','role':'assistant','status':'completed',
                       'content':[{'type':'output_text','text':c.compact(c.response(p)).decode()}]}]}


class FakeGateway:
    def __init__(self, prepared, mutate=None):
        self.prepared = prepared; self.mutate = mutate; self.calls = 0; self.cancelled = False
    def call(self, wire, timeout):
        p = self.prepared[self.calls]; self.calls += 1
        if self.mutate: return self.mutate(p)
        return 200,c.compact(envelope(p))
    def cancel(self): self.cancelled = True


class CompactLiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan,cls.prepared = live.prepare(live.SOURCE,live.EXECUTION,NOW)
        cls.parent = c.ROOT/live.BASE/'test-work'; cls.parent.mkdir(parents=True,exist_ok=True)
        cls.price = c.read_json((c.ROOT/live.POLICY).read_bytes())['pricing']

    def run_fake(self, mutate=None, refresh=lambda:None, **limits):
        with tempfile.TemporaryDirectory(dir=self.parent) as temp:
            gateway = FakeGateway(self.prepared,mutate)
            directory = Path(temp)/'run'
            result = live.evaluate(self.plan,self.prepared,directory,gateway,refresh,**limits)
            lines = [c.read_json(x) for x in (directory/'journal.jsonl').read_bytes().splitlines()]
            return result,lines,gateway

    def test_default_has_no_input_key_or_transport_access(self):
        with patch.object(live,'prepare') as prep,patch.object(live,'Provider') as transport,patch.dict(os.environ,{},clear=True):
            output = io.StringIO()
            with redirect_stdout(output): self.assertEqual(0,live.main([]))
            self.assertFalse(json.loads(output.getvalue())['inputsParsed'])
            prep.assert_not_called(); transport.assert_not_called()

    def test_direct_run_without_private_marker_blocks_before_preflight(self):
        with patch.object(live,'prepare') as prep,patch.dict(os.environ,{},clear=True),redirect_stdout(io.StringIO()):
            self.assertEqual(2,live.main(['--run'])); prep.assert_not_called()

    def test_prepare_pins_fixed_public_inputs_and_budget_without_paid_parsing(self):
        self.assertEqual(17,len(self.plan['steps']))
        self.assertEqual(61,sum(len(p.context['candidates']) for p in self.prepared))
        self.assertEqual(Decimal('0.480800650'),Decimal(self.plan['sessionWorstReservationUsd']))
        self.assertEqual(Decimal('2.474872750'),Decimal(self.plan['cumulativeWorstReservationUsd']))
        self.assertEqual(12,len(self.plan['priorPaidSha256']))
        self.assertEqual('UNVERIFIED',self.plan['outputAdequacy'])
        self.assertEqual(3,len(self.plan['serverOnlyStepsExcluded']))
        self.assertFalse((live.SOURCE/live.BASE/'paid').exists())

    def test_price_stale_future_or_tampered_fails_closed(self):
        for delta in (-86400,86400,172800):
            with self.assertRaises(live.Stop): live.verify_price(self.price,NOW+timedelta(seconds=delta))
        price = dict(self.price,reserveInput='0.1')
        with self.assertRaises(live.Stop): live.verify_price(price,NOW)
        live.verify_price(self.price,NOW)

    def test_price_or_input_drift_stops_before_preparing_public_bodies(self):
        with patch.object(live,'pin',side_effect=live.Stop('INPUT_DRIFT')),patch.object(c,'build') as build:
            with self.assertRaisesRegex(live.Stop,'INPUT_DRIFT'): live.prepare(c.ROOT,c.ROOT,NOW)
            build.assert_not_called()
        with patch.object(live,'verify_price',side_effect=live.Stop('PRICE_STALE')),patch.object(c,'build') as build:
            with self.assertRaisesRegex(live.Stop,'PRICE_STALE'): live.prepare(c.ROOT,c.ROOT,NOW)
            build.assert_not_called()

    def test_downward_budget_ceiling_blocks_entire_run(self):
        with self.assertRaisesRegex(live.Stop,'BUDGET_LIMIT'): live.prepare(live.SOURCE,live.EXECUTION,NOW,Decimal('0.48'))
        for value in (Decimal('0'),Decimal('0.51')):
            with self.assertRaisesRegex(live.Stop,'CEILING_INVALID'): live.prepare(c.ROOT,c.ROOT,NOW,value)

    def test_schemas_fit_reviewed_subset_but_unsupported_composition_rejected(self):
        for p in self.prepared:
            stats = live.schema_audit(p.schema)
            self.assertLessEqual(stats['maxDepth'],10)
            self.assertLessEqual(stats['properties'],5000)
        for key in ('allOf','$ref','if','patternProperties'):
            schema = copy.deepcopy(self.prepared[0].schema); schema[key] = []
            with self.assertRaises(live.Stop): live.schema_audit(schema)
        schema = copy.deepcopy(self.prepared[0].schema); schema['required'] = []
        with self.assertRaises(live.Stop): live.schema_audit(schema)

    def test_complete_synthetic_replay_has_durable_reserve_before_each_call(self):
        report,lines,gateway = self.run_fake()
        self.assertEqual('COMPLETE_DECLARATIONS_NOT_ENTAILED',report['status'])
        self.assertEqual((17,17,0),(gateway.calls,report['usageKnown'],report['usageUnknown']))
        self.assertEqual(61,sum(len(r['checked']['declarations']) for r in report['results']))
        self.assertEqual(['HEADER','START']+['RESERVE','RESULT']*17+['END'],[e['type'] for e in lines])
        previous = '0'*64
        for sequence,row in enumerate(lines):
            digest = row.pop('sha256'); self.assertEqual(sequence,row['sequence']); self.assertEqual(previous,row['previous'])
            self.assertEqual(digest,c.sha(c.compact(row))); previous = digest
        self.assertEqual(Decimal('0.480800650'),Decimal(report['sessionReservedUsd']))
        self.assertFalse(report['meaningCertified']); self.assertFalse(report['applicationEligible'])
        self.assertFalse(report['wholeRequestVerified']); self.assertEqual('UNKNOWN',report['actualBilledUsd'])

    def test_429_500_and_redirect_never_retry_or_refund(self):
        for status in (429,500,302):
            report,lines,gateway = self.run_fake(lambda p:(status,b'{"error":"private synthetic detail"}'))
            self.assertEqual(1,gateway.calls); self.assertEqual(1,report['usageUnknown'])
            self.assertEqual(self.plan['steps'][0]['reservedUsd'],report['sessionReservedUsd'])
            self.assertNotIn('private synthetic detail',json.dumps(report))
            self.assertEqual(1,len([x for x in lines if x['type']=='RESERVE']))

    def test_incomplete_and_refusal_stop_with_known_usage(self):
        for kind in ('incomplete','refusal'):
            def mutate(p):
                value = envelope(p)
                if kind=='incomplete': value['status']='incomplete'; value['incomplete_details']={'reason':'max_output_tokens'}
                else: value['output'][0]['content']=[{'type':'refusal','refusal':'no'}]
                return 200,c.compact(value)
            report,_,gateway = self.run_fake(mutate)
            self.assertEqual(1,gateway.calls); self.assertEqual(1,report['usageKnown'])
            self.assertTrue(report['status'].startswith('STOPPED_'))

    def test_model_tier_usage_output_and_duplicate_json_fail(self):
        p = self.prepared[0]; step = self.plan['steps'][0]
        for change in ('model','tier','usage','bool','multiple','textsize','total','reasoning'):
            value = envelope(p)
            if change=='model': value['model']='other'
            if change=='tier': value['service_tier']='fast'
            if change=='usage': value['usage']['output_tokens']=4097
            if change=='bool': value['usage']['input_tokens']=True
            if change=='total': value['usage']['total_tokens']=151
            if change=='reasoning': value['usage']['output_tokens_details']['reasoning_tokens']=51
            if change=='multiple': value['output']*=2
            if change=='textsize': value['output'][0]['content'][0]['text']='가'*22000
            with self.assertRaises(live.Stop): live.decode(200,c.compact(value),step)
        for raw in (b'{"a":1,"a":2}',b'{"a":NaN}',b'bad',b' '*262145):
            with self.assertRaises(live.Stop): live.decode(200,raw,step)

    def test_binding_and_full_semantic_declarations_are_checked_before_acceptance(self):
        for kind in ('fingerprint','id','snapshot','scope'):
            def mutate(p):
                value = envelope(p); raw = c.response(p); row=raw['judgments'][0]
                if kind=='fingerprint': raw['fingerprint']='0'*64
                if kind=='id': row['id']=999999
                if kind=='snapshot': row['snapshotSha256']='0'*64
                if kind=='scope': row['assessment']['scope']='COMPLETE'
                value['output'][0]['content'][0]['text']=c.compact(raw).decode()
                return 200,c.compact(value)
            report,_,gateway = self.run_fake(mutate)
            self.assertEqual('STOPPED_DECLARATION_OR_SNAPSHOT_INVALID',report['status'])
            self.assertEqual(1,gateway.calls); self.assertIsNone(report['results'][0]['checked'])

    def test_timeout_ignores_late_result_and_prevents_next_call(self):
        release = threading.Event()
        def wait(p):
            release.wait(2); return 200,c.compact(envelope(p))
        try:
            report,_,gateway = self.run_fake(wait,request_seconds=0.01)
            self.assertEqual('STOPPED_TIMEOUT_OUTCOME_UNKNOWN',report['status'])
            self.assertTrue(gateway.cancelled); self.assertEqual(1,gateway.calls); self.assertEqual([],report['results'])
        finally: release.set()

    def test_run_deadline_after_refresh_prevents_reservation_and_dispatch(self):
        report,lines,gateway = self.run_fake(refresh=lambda:time.sleep(0.02),run_seconds=0.01)
        self.assertEqual('STOPPED_RUN_DEADLINE',report['status']); self.assertEqual(0,gateway.calls)
        self.assertEqual(Decimal(0),Decimal(report['sessionReservedUsd']))
        self.assertNotIn('RESERVE',[x['type'] for x in lines])

    def test_drift_after_response_prevents_acceptance_and_next_call(self):
        count = 0
        def refresh():
            nonlocal count
            count += 1
            if count==3: raise live.Stop('LIVE_PLAN_CHANGED')
        report,_,gateway = self.run_fake(refresh=refresh)
        self.assertEqual('STOPPED_LIVE_PLAN_CHANGED',report['status']); self.assertEqual(1,gateway.calls)
        self.assertEqual([],report['results']); self.assertEqual(1,report['usageUnknown'])

    def test_exclusive_claim_survives_close_and_never_resumes(self):
        with tempfile.TemporaryDirectory(dir=self.parent) as temp:
            directory=Path(temp)/'run'; one=live.Journal(directory,self.plan,'TEST_SYNTHETIC')
            try:
                with self.assertRaisesRegex(live.Stop,'ALREADY_STARTED'): live.Journal(directory,self.plan,'TEST_SYNTHETIC')
            finally: one.close()
            with self.assertRaisesRegex(live.Stop,'ALREADY_STARTED'): live.Journal(directory,self.plan,'TEST_SYNTHETIC')

    def test_reservation_force_failure_never_dispatches_or_repairs_journal(self):
        count = 0
        real_fsync = os.fsync
        def force(fd):
            nonlocal count
            count += 1
            if count==3: raise OSError('synthetic lost fsync acknowledgement')
            return real_fsync(fd)
        with tempfile.TemporaryDirectory(dir=self.parent) as temp:
            gateway = FakeGateway(self.prepared); directory=Path(temp)/'run'
            with patch.object(live.os,'fsync',side_effect=force):
                with self.assertRaisesRegex(live.Stop,'JOURNAL_WRITE_OUTCOME_UNKNOWN'):
                    live.evaluate(self.plan,self.prepared,directory,gateway,lambda:None)
            self.assertEqual(0,gateway.calls)
            lines=(directory/'journal.jsonl').read_bytes().splitlines()
            self.assertEqual(['HEADER','START','RESERVE'],[c.read_json(x)['type'] for x in lines])
            self.assertFalse((directory/'report').exists())

    def test_immutable_artifacts_and_path_escape_cannot_overwrite(self):
        with tempfile.TemporaryDirectory(dir=self.parent) as temp:
            path=Path(temp)/'artifacts'; live.immutable(path,{'p.json':b'old'})
            live.immutable(path,{'p.json':b'old'})
            with self.assertRaises(live.Stop): live.immutable(path,{'p.json':b'new'})
            self.assertEqual(b'old',(path/'p.json').read_bytes())
            with self.assertRaises(live.Stop): live.clean_path(Path(temp),'../outside')

    def test_provider_requires_marker_and_fixed_tls_endpoint_without_sockets(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(live.Stop): live.Provider('synthetic-key')
        connection=Mock(); response=Mock(); response.status=302; response.read.return_value=b'no redirect'
        connection.getresponse.return_value=response
        with patch.dict(os.environ,{'SEMANTIC_BOUNDARY_LIVE_LAUNCH':live.MARKER},clear=True),\
             patch.object(live.ssl,'create_default_context',return_value=Mock()),\
             patch.object(live.http.client,'HTTPSConnection',return_value=connection) as factory:
            provider=live.Provider('synthetic-key')
            self.assertEqual((302,b'no redirect'),provider.call(b'{}',0.5))
            self.assertEqual(('api.openai.com',443),factory.call_args.args)
            connection.connect.assert_called_once(); self.assertEqual(0,connection.auto_open)
            self.assertEqual(('POST','/v1/responses'),connection.request.call_args.args)
            self.assertEqual(1,connection.request.call_count); connection.close.assert_called_once()
            provider.cancel()
            with self.assertRaises(live.Stop): provider.call(b'{}',0.5)

    def test_cancel_during_connect_prevents_late_header_dispatch(self):
        connection=Mock()
        with patch.dict(os.environ,{'SEMANTIC_BOUNDARY_LIVE_LAUNCH':live.MARKER},clear=True),\
             patch.object(live.ssl,'create_default_context',return_value=Mock()),\
             patch.object(live.http.client,'HTTPSConnection',return_value=connection):
            provider=live.Provider('synthetic-key')
            connection.connect.side_effect=provider.cancel
            with self.assertRaisesRegex(live.Stop,'TRANSPORT_CANCELLED'): provider.call(b'{}',0.5)
            connection.request.assert_not_called()


if __name__=='__main__': unittest.main()
