import copy
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import shutil
import tempfile
import unittest
import uuid
from unittest.mock import patch
import chat_quality_provider as A
import prepare_chat_quality_review as Q


class ProviderJournalTests(unittest.TestCase):
    def setUp(self):
        self.run=getattr(self,'verified_run',None)
        self.assertIsNotNone(self.run,'Run target/chat-quality-provider-adapter-20261211/run_checks.py')
        self.run=Path(self.run);self.binding=Q.decode((self.run/'binding.json').read_bytes())

    def copy(self,name='NONE'):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);path=Path(temp.name).resolve()/name
        shutil.copytree(self.run/name,path);return path

    def edit(self,path,change):
        rows=[Q.decode(p.read_bytes())for p in sorted(path.glob('*.json'))];change(rows)
        previous='0'*64
        for number,row in enumerate(rows,1):
            row['sequence']=number;row['previousSha256']=previous
            row['sha256']=A.digest({k:v for k,v in row.items()if k!='sha256'});previous=row['sha256']
            (path/f'{number:06d}.json').write_bytes(A.canonical(row))

    def test_default_cli_and_explicit_enable(self):
        out=StringIO()
        with patch.object(A,'dry_run',side_effect=AssertionError()),redirect_stdout(out):self.assertEqual(0,A.main())
        self.assertEqual('PROVIDER_ADAPTER_DISABLED',Q.decode(out.getvalue().encode())['status'])
        with patch.object(A,'packet',side_effect=AssertionError()):
            for enabled in (False,None,1,'yes'):
                with self.assertRaises(ValueError):A.dry_run(enabled=enabled)

    def test_actual_sdk_normal_four_turns(self):
        report=A.journal(self.run/'NONE',self.binding,operation='NONE')
        self.assertEqual((9,9,9),(report['requests'],report['countAttempts'],report['generationAttempts']))
        self.assertEqual(['RECORDED']*4,[t['status']for t in report['selectedTurns']])
        self.assertEqual('0.05283630',report['reservedUsd'])

    def test_late_failure_preserves_prior_turn_and_remaining_not_run(self):
        report=A.journal(self.run/'LATE_ROUTE',self.binding,operation='LATE_ROUTE')
        self.assertEqual(['RECORDED','FAILED','NOT_RUN','NOT_RUN'],[t['status']for t in report['selectedTurns']])
        self.assertEqual((6,6),(report['countAttempts'],report['generationAttempts']))

    def test_timeout_preserves_unknown_and_reservation(self):
        for name in ('COUNT_TIMEOUT','GENERATION_TIMEOUT'):
            with self.subTest(name=name):
                r=A.journal(self.run/name,self.binding,operation=name)
                self.assertEqual([1],r['uncertainRequests']);self.assertTrue(r['reservationRetained'])
                self.assertGreater(A.Decimal(r['reservedUsd']),0)

    def test_missing_usage_is_recorded_as_explicit_null_and_rejected(self):
        path=self.run/'MISSING_USAGE';rows=[Q.decode(p.read_bytes())for p in sorted(path.glob('*.json'))]
        response=next(r['payload']for r in rows if r['type']=='RESPONSE_RECORDED')
        self.assertIn('usage',response);self.assertIsNone(response['usage'])
        self.assertEqual('MISSING_OR_INVALID_USAGE',A.journal(path,self.binding,operation='MISSING_USAGE')['stopCode'])

    def test_invalid_negative_count_preserves_failure_evidence_without_generation(self):
        path=self.copy('INPUT_LIMIT');self.edit(path,lambda rows:next(r['payload']for r in rows if r['type']=='COUNT_RECORDED').update(inputTokens=-1))
        report=A.journal(path,self.binding,operation='INPUT_LIMIT')
        self.assertEqual('INPUT_LIMIT',report['stopCode']);self.assertEqual(0,report['generationAttempts']);self.assertTrue(report['reservationRetained'])

    def test_cross_process_duplicate_and_crash_replays_rejected(self):
        self.assertEqual(dict(missingApprovalKeyReads=0,crossProcessDuplicatesRejected=2,crashStages=5,crashReplaysRejected=5,sourceDriftRejectedBeforeLock=True,dryPlanCannotAuthorizeProvider=True),
            Q.decode((self.run/'policy-result.json').read_bytes()))

    def test_all_crash_prefixes_are_read_only_and_never_complete(self):
        for stage in ('RESERVED','COUNT_ATTEMPTED','COUNT_RECORDED','GENERATION_ATTEMPTED','RESPONSE_RECORDED'):
            path=self.run/('child-'+stage);before={p.name:Q.sha(p.read_bytes())for p in path.iterdir()}
            report=A.journal(path,self.binding,operation='crash-'+stage)
            self.assertEqual('INCOMPLETE_NO_REPLAY',report['status']);self.assertEqual('0.00579920',report['reservedUsd'])
            self.assertEqual([1]if stage in ('COUNT_ATTEMPTED','GENERATION_ATTEMPTED')else [],report['uncertainRequests'])
            self.assertEqual(before,{p.name:Q.sha(p.read_bytes())for p in path.iterdir()})

    def test_byte_tamper_chain_gap_and_extra_file_rejected(self):
        for modification in ('byte','gap','extra','truncated'):
            path=self.copy();files=sorted(path.glob('*.json'))
            if modification=='byte':files[1].write_bytes(files[1].read_bytes()+b' ')
            if modification=='gap':files[1].unlink()
            if modification=='extra':(path/'notes.json').write_bytes(b'{}')
            if modification=='truncated':files[-1].write_bytes(b'{')
            with self.subTest(modification=modification),self.assertRaises((ValueError,KeyError)):A.journal(path,self.binding)
            self.assertEqual('CORRUPT_OR_TAMPERED_NO_REPLAY',A.recover(path,self.binding)['status'])

    def reject(self,change):
        path=self.copy();self.edit(path,change)
        with self.assertRaises((ValueError,KeyError,TypeError)):A.journal(path,self.binding,operation='NONE')

    def test_rehashed_model_and_tier_drift_rejected(self):
        for key,value in (('model','other-model'),('serviceTier','priority')):
            self.reject(lambda rows,key=key,value=value:next(r['payload']for r in rows if r['type']=='RESPONSE_RECORDED').update({key:value}))

    def test_rehashed_usage_lie_and_type_confusion_rejected(self):
        for key,value in (('total_tokens',999),('input_tokens',True),('output_tokens',801)):
            self.reject(lambda rows,key=key,value=value:next(r['payload']for r in rows if r['type']=='RESPONSE_RECORDED')['usage'].update({key:value}))

    def test_rehashed_payload_drift_rejected(self):
        self.reject(lambda rows:next(r['payload']for r in rows if r['type']=='RESERVED')['countPayload'].update(instructions='changed'))

    def test_rehashed_private_tool_rejected(self):
        self.reject(lambda rows:next(r['payload']for r in rows if r['type']=='TOOL_ATTEMPTED').update(name='get_my_interactions'))

    def test_rehashed_reservation_release_and_overflow_rejected(self):
        self.reject(lambda rows:next(r['payload']for r in rows if r['type']=='RESERVED').update(reservationUsd='0.00'))
        self.reject(lambda rows:next(r['payload']for r in rows if r['type']=='RESERVED').update(reservedOutput=801))

    def test_rehashed_grounding_and_classification_lies_rejected(self):
        self.reject(lambda rows:next(r['payload']for r in rows if r['type']=='TURN_RECORDED').update(selectedContentIds=[999999]))
        self.reject(lambda rows:next(r['payload']for r in rows if r['type']=='CLASSIFICATION_RECORDED').update(route='PERSONALIZED'))

    def test_mock_cannot_be_relabelled_as_provider(self):
        self.reject(lambda rows:rows[0]['payload'].update(origin='PROVIDER'))
        with self.assertRaises(ValueError):A.journal(self.run/'NONE',self.binding,origin='PROVIDER')

    def test_missing_or_wrong_external_plan_pin_rejected(self):
        changed=copy.deepcopy(self.binding);changed['fixtureSha256']='0'*64
        with self.assertRaises(ValueError):A.journal(self.run/'NONE',changed)
        with self.assertRaises(ValueError):A.journal(self.run/'NONE',self.binding,plan_pin='0'*64)

    def test_failed_selected_turn_cannot_be_promoted(self):
        path=self.copy('LATE_ROUTE')
        self.edit(path,lambda rows:next(r for r in rows if r['type']=='TURN_NOT_RUN').update(type='TURN_RECORDED'))
        with self.assertRaises((ValueError,KeyError)):A.journal(path,self.binding)

    def authorization_fixture(self):
        # Synthetic parser fixture only; no execute_provider, SDK, environment key, or real consent.
        temp=tempfile.TemporaryDirectory(dir=A.ROOT/A.WORK);self.addCleanup(temp.cleanup)
        parent=Path(temp.name).resolve();self.assertTrue(parent.is_relative_to(A.ROOT/A.WORK))
        directory=parent/('ready-'+uuid.uuid4().hex);directory.mkdir()
        # The real preflight requires the ready directory directly under its fixed store.
        relative=directory.relative_to(A.ROOT)
        plan=A.binding('EXECUTION_PLAN');plan.update(offlineVerified=True,dryRun='SYNTHETIC_ONLY',dryRunResultSha256='0'*64,pricingCheckedAtMillis=1000)
        raw=Q.encode(plan);(directory/'execution-plan.json').write_bytes(raw);(directory/'binding.json').write_bytes(raw);pin=Q.sha(raw)
        clearance=dict(planSha256=pin,accountAccess='VERIFIED',countBilling='VERIFIED',pricing='VERIFIED',checkedAtMillis=1000)
        approval=dict(decision='APPROVE_SINGLE_RUN',planSha256=pin,clearanceSha256='',issuedAtMillis=1000,expiresAtMillis=2000)
        return directory,relative,pin,clearance,approval

    def test_provider_clearance_and_approval_types_expiry_and_bindings(self):
        if A.ROOT!=Path('C:/Users/jaehyeon/recommend-backend'):
            with self.assertRaises(ValueError):A.provider_preflight('unused','0'*64,'0'*64,'0'*64,now_millis=1500)
            return
        directory,relative,pin,clearance,approval=self.authorization_fixture()
        def save(c,a):
            c_raw=Q.encode(c);(directory/'clearance.json').write_bytes(c_raw);a=dict(a,clearanceSha256=Q.sha(c_raw))
            a_raw=Q.encode(a);(directory/'approval.json').write_bytes(a_raw);return Q.sha(c_raw),Q.sha(a_raw)
        # Copy into the fixed parent; copying is bounded and all files are synthetic.
        fixed=(A.ROOT/A.WORK/directory.name).resolve();self.assertTrue(fixed.is_relative_to(A.ROOT/A.WORK))
        shutil.copytree(directory,fixed);self.addCleanup(shutil.rmtree,fixed)
        directory=fixed;relative=directory.relative_to(A.ROOT)
        c_pin,a_pin=save(clearance,approval)
        with patch.object(A,'verify_dry_run',return_value={}):
            actual,plan=A.provider_preflight(relative,pin,c_pin,a_pin,now_millis=1500);self.assertEqual(directory,actual)
            for key,value in (('decision','NOT_REQUESTED'),('issuedAtMillis',True),('expiresAtMillis',1400),('planSha256','0'*64)):
                c_pin,a_pin=save(clearance,dict(approval,**{key:value}))
                with self.subTest(key=key),self.assertRaises(ValueError):A.provider_preflight(relative,pin,c_pin,a_pin,now_millis=1500)
            for key,value in (('accountAccess','UNVERIFIED'),('countBilling','UNVERIFIED'),('pricing','UNVERIFIED'),('checkedAtMillis',True)):
                c_pin,a_pin=save(dict(clearance,**{key:value}),approval)
                with self.subTest(key=key),self.assertRaises(ValueError):A.provider_preflight(relative,pin,c_pin,a_pin,now_millis=1500)
            c_pin,a_pin=save(clearance,approval)
            with self.assertRaises(ValueError):A.provider_preflight(relative,pin,c_pin,a_pin,now_millis=86402000)

    def test_paid_entry_without_clearance_never_reads_key_or_starts_child(self):
        with patch.object(A,'provider_preflight',side_effect=ValueError('MISSING_CONSENT')),patch.dict(A.os.environ,{},clear=True),patch.object(A.V,'review',side_effect=AssertionError()):
            with self.assertRaises(ValueError):A.execute_provider('unused','0'*64,'0'*64,'0'*64,enabled=True)

    def test_unknown_billing_requires_explicit_risk_and_pinned_successful_probe(self):
        if A.ROOT!=Path('C:/Users/jaehyeon/recommend-backend'):
            with self.assertRaises(ValueError):A.provider_preflight('unused','0'*64,'0'*64,'0'*64,now_millis=1500)
            return
        directory,_,_,_,_=self.authorization_fixture()
        fixed=(A.ROOT/A.WORK/directory.name).resolve();self.assertTrue(fixed.is_relative_to(A.ROOT/A.WORK))
        shutil.copytree(directory,fixed);self.addCleanup(shutil.rmtree,fixed)
        plan=Q.decode((fixed/'execution-plan.json').read_bytes());plan['connectivityReservationUsd']='0.00035200'
        raw=Q.encode(plan);pin=Q.sha(raw)
        for name in ('execution-plan.json','binding.json'):(fixed/name).write_bytes(raw)
        clearance=dict(planSha256=pin,accountAccess='VERIFIED',countBilling='UNKNOWN',pricing='VERIFIED',checkedAtMillis=1000)
        c_raw=Q.encode(clearance);(fixed/'clearance.json').write_bytes(c_raw);c_pin=Q.sha(c_raw)
        receipt=dict(protocol='CHAT_QUALITY_CONNECTION_V1',origin='PROVIDER',status='PASS_CONNECTION_PROBE',planSha256=pin,
            model='gpt-6-luna',serviceTier='default',countAttempts=1,generationAttempts=1,countedInput=8,
            usage=dict(input_tokens=8,output_tokens=1,total_tokens=9),text='OK',reservationUsd='0.00035200',
            countBilling='UNKNOWN',actualBilling='UNKNOWN',finishedAtMillis=1400)
        approval=dict(decision='APPROVE_SINGLE_RUN',planSha256=pin,clearanceSha256=c_pin,issuedAtMillis=1400,expiresAtMillis=2000,
            countBillingRiskAccepted=True,connectivityReportSha256='')
        def save(report,changes=None):
            data=Q.encode(report);(fixed/'connectivity-report.json').write_bytes(data)
            actual=dict(approval,connectivityReportSha256=Q.sha(data));actual.update(changes or {})
            data=Q.encode(actual);(fixed/'approval.json').write_bytes(data);return Q.sha(data)
        with patch.object(A,'verify_dry_run',return_value={}):
            a_pin=save(receipt);A.provider_preflight(fixed.relative_to(A.ROOT),pin,c_pin,a_pin,now_millis=1500)
            for changes in ({'countBillingRiskAccepted':False},{'countBillingRiskAccepted':1},{'connectivityReportSha256':'0'*64}):
                a_pin=save(receipt,changes)
                with self.subTest(changes=changes),self.assertRaises(ValueError):A.provider_preflight(fixed.relative_to(A.ROOT),pin,c_pin,a_pin,now_millis=1500)
            for key,value in (('origin','MOCK_HTTP'),('status','FAILED'),('model','wrong'),('serviceTier','priority'),
                ('countAttempts',True),('finishedAtMillis',1600),('planSha256','0'*64),('text','wrong'),('countBilling','VERIFIED')):
                a_pin=save(dict(receipt,**{key:value}))
                with self.subTest(key=key),self.assertRaises(ValueError):A.provider_preflight(fixed.relative_to(A.ROOT),pin,c_pin,a_pin,now_millis=1500)


if __name__=='__main__':unittest.main()
