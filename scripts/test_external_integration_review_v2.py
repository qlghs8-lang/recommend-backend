import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import external_integration_review_v2 as r


class ReviewV2Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=r.ROOT/'target')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.data = r.prior.read_json(r.ROOT/r.FIXTURE)
        for rel in r.FILES:
            dst = self.root/rel
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes((r.ROOT/rel).read_bytes())
        # Synthetic public projections keep tests portable; no actual target receipts are required.
        movie=self.data['identities']['catalogMovie'];tv=self.data['identities']['externalTv']
        projections={'source-v1.json':{'synthetic':True},
                     'local-v1/report.json':{'mysqlSchema':'READY','catalog':[dict(id=352,**{k:v for k,v in movie.items() if k!='contentId'})]},
                     'bindings-v1/report.json':{'matches':[movie]},
                     'tmdb-v1/report.json':{'tmdbGets':6,'queries':[{'candidates':[tv]}]},
                     'readiness-v1.json':{'status':'BLOCKED_PRECONDITION'}}
        self.data['basisSha256']={}
        for suffix,data in projections.items():
            rel=r.readiness.BASE+'/'+suffix;dst=self.root/rel
            dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(json.dumps(data),encoding='utf-8')
            self.data['basisSha256'][rel]=r.prior.sha(dst)
        self.save(self.data)
        dst=self.root/r.prior.BASE/r.prior.PREPARED
        dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text('{"synthetic":true}',encoding='utf-8')
        # Other suites exercise the full 139/133-pin checks. These tests isolate v2 decisions.
        for owner,name in ((r.prior,'check'),(r.readiness,'check_sources')):
            p=patch.object(owner,name)
            p.start()
            self.addCleanup(p.stop)

    def save(self,data):
        (self.root/r.FIXTURE).write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')

    def test_observed_catalog_route_and_external_scope(self):
        result=r.review(self.root)
        self.assertEqual('OFFLINE_REVIEW_PASS_LIVE_BLOCKED',result['status'])
        self.assertEqual('1.37',result['maximumReservationUsd'])
        self.assertEqual(0,result['actualProviderCallsThisReview'])
        self.assertFalse(result['liveReady'])
        self.assertEqual('PENDING',result['humanReview'])
        self.assertEqual('BLOCKED_PRECONDITION',result['v1Status'])
        self.assertEqual(['EXTERNAL_MOVIE','EXTERNAL_AMBIGUOUS_SELECTION'],result['coverageGaps'])

    def test_old_external_movie_and_ambiguity_expectations_rejected(self):
        for sid,route in (('B1','EXTERNAL_TITLE'),('D1','EXTERNAL_AMBIGUOUS_SELECTION'),('A5','CATALOG_REFERENCE')):
            with self.subTest(sid=sid):
                data=copy.deepcopy(self.data)
                next(s for s in data['scenarios'] if s['id']==sid)['route']=route
                self.save(data)
                with self.assertRaisesRegex(r.prior.PreparationError,'V2_ROUTE_DRIFT'):r.review(self.root)

    def test_limits_model_approval_and_unverified_coverage_cannot_expand(self):
        for key,value in (('model','other'),('paidExecutionApproved',True),('liveDispatchImplemented',True),
                          ('coverageGaps',[]),('limits',dict(self.data['limits'],web=6)),
                          ('limits',dict(self.data['limits'],reservationCapUsd='2.00'))):
            with self.subTest(key=key,value=value):
                data=copy.deepcopy(self.data);data[key]=value;self.save(data)
                with self.assertRaises(r.prior.PreparationError):r.review(self.root)

    def test_question_purpose_and_dependency_changes_fail(self):
        for key,value in (('question','replacement'),('purpose','TREND_KR'),('dependsOn',None)):
            with self.subTest(key=key):
                data=copy.deepcopy(self.data);data['scenarios'][1][key]=value;self.save(data)
                with self.assertRaises(r.prior.PreparationError):r.review(self.root)

    def test_public_basis_cannot_be_silently_updated_or_dropped(self):
        rel=next(iter(self.data['basisSha256']))
        (self.root/rel).write_text('{}',encoding='utf-8')
        with self.assertRaisesRegex(r.prior.PreparationError,'V2_BASIS_CHANGED'):r.review(self.root)
        (self.root/rel).write_text('{"synthetic": true}',encoding='utf-8')
        data=copy.deepcopy(self.data);data['basisSha256'].pop(rel);self.save(data)
        with self.assertRaisesRegex(r.prior.PreparationError,'V2_BASIS_SET_DRIFT'):r.review(self.root)

    def test_frozen_review_is_immutable_and_default_check_detects_source_drift(self):
        r.freeze(self.root)
        path=self.root/r.RECEIPT;before=path.read_bytes()
        self.assertEqual(r.freeze(self.root),r.review(self.root))
        with (self.root/r.DOCUMENT).open('a',encoding='utf-8') as f:f.write('\nChanged after freeze.\n')
        for operation in (r.review,r.freeze):
            with self.assertRaisesRegex(r.prior.PreparationError,'V2_REVIEW_DRIFT_NO_REPIN'):operation(self.root)
        self.assertEqual(before,path.read_bytes())

    def test_default_checks_and_live_rejection_never_read_key_or_connect(self):
        with (patch('os.getenv',side_effect=AssertionError('environment read')),
              patch('socket.socket.connect',side_effect=AssertionError('network'))):
            result=r.review(self.root)
            self.assertEqual(0,result['serviceDatabaseCallsThisReview'])
            self.assertEqual(0,result['newLiveReservations'])
            with patch.object(r,'review') as review,patch.object(r,'freeze') as freeze:
                with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(2,r.main(['--live']))
                review.assert_not_called();freeze.assert_not_called()


if __name__=='__main__':unittest.main()
