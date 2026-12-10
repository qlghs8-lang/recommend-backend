"""In-memory connections, synthetic leases and redaction canaries; no remote calls or keys."""
import contextlib
import http.client
import io
import json
from pathlib import Path
import ssl
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
import external_transport_diagnostics as x

CANARY = 'PRIVATE-key-token-url-body-exception-canary'


class Connection:
    def __init__(self, status=200, payload=b'{}', fail=None, content_type='application/json'):
        self.status = status; self.payload = payload; self.fail = fail; self.content_type = content_type
        self.sock = Mock(); self.closed = False; self.reads = 0; self.requests = 0
    def connect(self):
        if self.fail and self.fail[0] == 'CONNECT': raise self.fail[1]
    def request(self, *args):
        self.requests += 1
        if self.fail and self.fail[0] == 'REQUEST': raise self.fail[1]
    def getresponse(self):
        if self.fail and self.fail[0] == 'HEADERS': raise self.fail[1]
        return self
    def getheader(self, *args): return self.content_type
    def read1(self, n):
        self.reads += 1
        if self.fail and self.fail[0] == 'BODY': raise self.fail[1]
        part = self.payload[:n]; self.payload = self.payload[n:]; return part
    def close(self): self.closed = True


class DiagnosticsTests(unittest.TestCase):
    def http(self, connection, clock=lambda: 0):
        probe = x.Probe(20, clock); factory = Mock(return_value=connection)
        transport = x.OfflineHttpTransport(factory, clock)
        try:
            value = transport.request_observed('SDK', '/v1/responses', b'{"private":"'+CANARY.encode()+b'"}', 20, probe)
            report = probe.seal(); error = None
        except Exception as e:
            value = None; report = probe.seal(e); error = e
        self.assertNotIn(CANARY, json.dumps(report)); self.assertTrue(connection.closed)
        self.assertEqual(1, factory.call_count)
        self.assertEqual(('api.openai.com',), factory.call_args.args)
        return value, report, error

    def test_success_keeps_bytes_and_reports_only_allowlisted_fields(self):
        raw = b'{"private":"'+CANARY.encode()+b'"}'
        value, report, error = self.http(Connection(payload=raw))
        self.assertEqual(raw, value); self.assertIsNone(error)
        self.assertEqual(('RETURNED', 'NONE', 'BODY_COMPLETE', 200),
                         tuple(report[k] for k in ('outcome', 'error', 'phase', 'httpStatus')))
        self.assertEqual({'diagnosticVersion','outcome','error','phase','httpStatus','elapsedMs','remainingMs','budgetMs','clockStatus'}, set(report))

    def test_connect_request_headers_and_body_timeouts_have_distinct_phases(self):
        for phase in ('CONNECT', 'REQUEST', 'HEADERS', 'BODY'):
            with self.subTest(phase=phase):
                conn = Connection(fail=(phase, TimeoutError(CANARY)))
                _, report, _ = self.http(conn)
                self.assertEqual(phase, report['phase']); self.assertEqual('TIMEOUT', report['error'])
                self.assertEqual(200 if phase=='BODY' else None, report['httpStatus'])
                self.assertLessEqual(conn.requests, 1)

    def test_tls_io_protocol_unknown_errors_never_copy_exception_messages(self):
        for error, code in ((ssl.SSLCertVerificationError(CANARY),'TLS'), (OSError(CANARY),'OS_IO'),
                            (http.client.BadStatusLine(CANARY),'HTTP_PROTOCOL'), (RuntimeError(CANARY),'OTHER')):
            with self.subTest(code=code):
                _, report, _ = self.http(Connection(fail=('CONNECT', error)))
                self.assertEqual(code, report['error'])

    def test_http_redirect_auth_rate_limit_server_failures_do_not_read_or_retry(self):
        for status in (301,302,401,403,429,500,502,503):
            with self.subTest(status=status):
                conn=Connection(status=status, payload=CANARY.encode())
                _, report, _ = self.http(conn)
                self.assertEqual(('HTTP_STATUS', status, 'HEADERS'), tuple(report[k] for k in ('error','httpStatus','phase')))
                self.assertEqual(0, conn.reads); self.assertEqual(1, conn.requests)

    def test_content_type_and_size_limits_do_not_emit_header_or_body(self):
        _, report, _ = self.http(Connection(content_type=CANARY))
        self.assertEqual('CONTENT_TYPE', report['error'])
        _, report, _ = self.http(Connection(payload=b'x'*(4*1024*1024+1)))
        self.assertEqual('BODY_LIMIT', report['error']); self.assertEqual('BODY', report['phase'])

    def test_whole_body_deadline_is_not_reset_per_chunk(self):
        clock = [0.0]
        class Slow(Connection):
            def read1(self, n): clock[0] += 11; return b'x'
        _, report, _ = self.http(Slow(), lambda: clock[0])
        self.assertEqual('DEADLINE', report['error']); self.assertEqual(20000, report['elapsedMs'])
        self.assertEqual(0, report['remainingMs'])

    def test_cleanup_exception_does_not_replace_original_failure(self):
        class BrokenClose(Connection):
            def close(self): self.closed=True; raise RuntimeError(CANARY)
        _, report, _ = self.http(BrokenClose(status=429))
        self.assertEqual('HTTP_STATUS', report['error'])

    def test_invalid_budget_phase_status_fail_closed(self):
        for timeout in (True,0,-1,21,float('nan'),float('inf')):
            with self.assertRaises(x.P.PreparationError): x.Probe(timeout)
        probe=x.Probe(1)
        for phase,status in ((CANARY,None),('BODY',True),('BODY',99),('BODY',600),('BODY',CANARY)):
            with self.assertRaises(x.P.PreparationError): probe.observe(phase,status)
        self.assertNotIn(CANARY,json.dumps(probe.seal()))

    def test_elapsed_remaining_are_bounded_and_invalid_clocks_are_null(self):
        for start,end in ((2,1),(0,float('nan')),(0,float('inf')),(True,1),(-1e308,1e308)):
            values=iter((start,end)); report=x.Probe(15,lambda:next(values)).seal()
            self.assertEqual('INVALID',report['clockStatus']);self.assertIsNone(report['elapsedMs']);self.assertIsNone(report['remainingMs'])
        values=iter((1,1.25));report=x.Probe(15,lambda:next(values)).seal()
        self.assertEqual((250,14750,15000),tuple(report[k] for k in ('elapsedMs','remainingMs','budgetMs')))

    def test_sealed_snapshot_cannot_be_changed_by_worker_or_caller(self):
        probe=x.Probe(15,lambda:0);probe.observe('HEADERS',429);report=probe.seal(TimeoutError(CANARY))
        report['error']=CANARY;probe.observe('BODY_COMPLETE',200)
        self.assertEqual(('HEADERS',429,'TIMEOUT'),tuple(probe.seal()[k] for k in ('phase','httpStatus','error')))

    def test_cli_live_and_approved_flags_fail_before_reads_keys_or_claims(self):
        with patch.object(x,'snapshot') as snapshot,patch.object(x.A,'load_private') as private,patch.object(x.A,'claim') as claim,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0,x.main([]));self.assertEqual(2,x.main(['--live']))
            self.assertEqual(2,x.main(['--approved-entry',CANARY]))
            snapshot.assert_not_called();private.assert_not_called();claim.assert_not_called()


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='transport-diagnostic-synthetic-')
        self.addCleanup(self.tmp.cleanup);self.folder=Path(self.tmp.name)
        self.lease=x.V.Lease(self.folder,x.V.scenarios());self.lease.begin(self.lease.scenarios[0])
    def rows(self): return [json.loads(row) for row in (self.folder/'journal.jsonl').read_text(encoding='utf-8').splitlines()]
    def dispatch(self,transport,wait=20,kind='CLASSIFY',maximum=800):
        permit=self.lease.reserve(kind)
        return self.lease.dispatch(permit,lambda:x.receive(transport,b'{"private":"'+CANARY.encode()+b'"}',wait,{'max_output_tokens':maximum},kind,self.lease)[2])
    def envelope(self):return dict(status='completed',usage=dict(input_tokens=10,output_tokens=3,total_tokens=13),output=[])
    def transport(self,payload):return x.OfflineHttpTransport(lambda *a,**k:Connection(payload=payload))

    def test_success_has_safe_usage_transport_then_received_and_no_raw_data(self):
        payload=json.dumps(dict(self.envelope(),private=CANARY)).encode()
        self.dispatch(self.transport(payload));rows=self.rows()
        self.assertEqual(['SAFE_RESPONSE_DIAGNOSTIC','SAFE_TRANSPORT_DIAGNOSTIC','RECEIVED'],[r['stage'] for r in rows[-3:]])
        self.assertEqual('NONE',rows[-2]['error']);self.assertEqual(200,rows[-2]['httpStatus'])
        self.assertNotIn(CANARY,json.dumps(rows))

    def test_json_malformed_duplicate_and_nonobject_fail_without_response_retention(self):
        for raw in (CANARY.encode(), b'{"usage":{},"usage":{}}', b'null'):
            with self.subTest(rawType=type(raw).__name__):
                # Each failed scope is permanently stopped; use an independent synthetic lease.
                with tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='transport-json-') as tmp:
                    lease=x.V.Lease(Path(tmp),x.V.scenarios());lease.begin(lease.scenarios[0]);permit=lease.reserve('CLASSIFY')
                    with self.assertRaises(x.P.PreparationError):lease.dispatch(permit,lambda:x.receive(self.transport(raw),b'{}',20,{'max_output_tokens':800},'CLASSIFY',lease)[2])
                    rows=[json.loads(r) for r in (Path(tmp)/'journal.jsonl').read_text(encoding='utf-8').splitlines()]
                    self.assertEqual('JSON_INVALID' if raw!=b'null' else 'USAGE_CONTRACT',rows[-2]['error'])
                    self.assertEqual('REMOTE_OUTCOME_UNKNOWN',rows[-1]['stage']);self.assertNotIn(CANARY,json.dumps(rows))

    def test_usage_incomplete_billing_and_output_limits_retain_reservation(self):
        for update in ({'status':'incomplete'},{'error':{'message':CANARY}}, {'usage':{'input_tokens':True}}, {'usage':{'input_tokens':10,'output_tokens':801,'total_tokens':811}}):
            with tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='transport-usage-') as tmp:
                lease=x.V.Lease(Path(tmp),x.V.scenarios());lease.begin(lease.scenarios[0]);permit=lease.reserve('CLASSIFY')
                payload=json.dumps(dict(self.envelope(),**update)).encode()
                with self.assertRaises(x.P.PreparationError):lease.dispatch(permit,lambda:x.receive(self.transport(payload),b'{}',20,{'max_output_tokens':800},'CLASSIFY',lease)[2])
                self.assertTrue(lease.stopped);self.assertEqual('0.02',str(lease.reserved))
                rows=[json.loads(r) for r in (Path(tmp)/'journal.jsonl').read_text(encoding='utf-8').splitlines()]
                self.assertEqual('USAGE_CONTRACT',rows[-2]['error']);self.assertNotIn(CANARY,json.dumps(rows))
        with self.assertRaises(x.SafeFailure):x.receive(self.transport(json.dumps(self.envelope()).encode()),b'{}',20,{'max_output_tokens':800},'WEB',self.lease)
        self.assertEqual('USAGE_CONTRACT',self.rows()[-1]['error'])

    def test_http_failure_is_before_unknown_and_no_retry_or_refund(self):
        factory=Mock(return_value=Connection(status=429))
        with self.assertRaises(x.P.PreparationError):self.dispatch(x.OfflineHttpTransport(factory))
        rows=self.rows();self.assertEqual(('SAFE_TRANSPORT_DIAGNOSTIC','REMOTE_OUTCOME_UNKNOWN'),tuple(r['stage'] for r in rows[-2:]))
        self.assertEqual('HTTP_STATUS',rows[-2]['error']);self.assertEqual(429,rows[-2]['httpStatus']);self.assertEqual(1,factory.call_count)
        before=(self.folder/'journal.jsonl').read_bytes()
        with self.assertRaises(x.P.PreparationError):self.dispatch(x.OfflineHttpTransport(factory))
        self.assertEqual(1,factory.call_count);self.assertEqual('0.02',str(self.lease.reserved))
        self.assertNotIn(b'RECEIVED',before)

    def test_timeout_late_worker_cannot_append_or_change_diagnostic(self):
        release=threading.Event();finished=threading.Event()
        class Slow:
            def request_observed(inner,kind,path,body,timeout,probe):
                probe.observe('BODY',200);release.wait(2);probe.observe('BODY_COMPLETE',200);finished.set()
                return json.dumps(self.envelope()).encode()
        with self.assertRaises(x.P.PreparationError):self.dispatch(Slow(),.01)
        before=(self.folder/'journal.jsonl').read_bytes();rows=self.rows()
        self.assertEqual(('TIMEOUT','BODY',200),tuple(rows[-2][k] for k in ('error','phase','httpStatus')))
        release.set();self.assertTrue(finished.wait(2));self.assertEqual(before,(self.folder/'journal.jsonl').read_bytes())

    def test_concurrent_stop_prevents_late_diagnostic_or_usage(self):
        started=threading.Event();release=threading.Event();errors=[]
        class Slow:
            def request(inner,*args):started.set();release.wait(2);return json.dumps(self.envelope()).encode()
        def run():
            try:self.dispatch(Slow())
            except Exception:errors.append(1)
        worker=threading.Thread(target=run);worker.start();self.assertTrue(started.wait(2))
        with self.lease.mutex:
            self.lease.stopped=True;self.lease.event('SYNTHETIC_CONCURRENT_STOP',{})
        before=(self.folder/'journal.jsonl').read_bytes();release.set();worker.join(2)
        self.assertEqual([1],errors);self.assertEqual(before,(self.folder/'journal.jsonl').read_bytes())

    def test_fsync_failure_prevents_dispatch_and_unbounded_diagnostic(self):
        remote=Mock()
        with patch('os.fsync',side_effect=OSError(CANARY)),self.assertRaises(x.P.PreparationError):self.dispatch(remote)
        remote.request.assert_not_called();self.assertNotIn('DISPATCHED',[r['stage'] for r in self.rows()])

    def test_session_live_mode_and_expired_turn_stop_before_transport(self):
        remote=Mock()
        with self.assertRaises(x.P.PreparationError):x.Session(self.lease,self.lease.scenarios,remote,'APPROVED')
        session=x.Session(self.lease,self.lease.scenarios,remote,turn_clock=lambda:21)
        session.turn_started=0
        with self.assertRaises(x.P.PreparationError):session.sdk(b'{}')
        remote.request.assert_not_called();self.assertEqual('0',str(self.lease.reserved))


if __name__ == '__main__':unittest.main()
