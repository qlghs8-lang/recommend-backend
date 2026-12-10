"""Run-record auditor tests over owned synthetic journals, never provider calls."""
import copy
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import analyze_semantic_boundary_live as a
from test_semantic_boundary_live import FakeGateway, envelope

c=a.c; live=a.live


def rechain(rows):
    previous='0'*64; output=[]
    for index,row in enumerate(copy.deepcopy(rows)):
        unsigned={'sequence':index,'previous':previous,'type':row['type'],'data':row['data']}
        digest=c.sha(c.compact(unsigned)); output.append(c.compact(dict(unsigned,sha256=digest)))
        previous=digest
    return b'\n'.join(output)+b'\n'


class RunAnalysisTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan,cls.prepared=a.load_prepared()
        cls.parent=c.ROOT/a.BASE/'test-work';cls.parent.mkdir(parents=True,exist_ok=True)
        cls.fixtures={}
        for kind in ('complete','error','incomplete'):
            with tempfile.TemporaryDirectory(dir=cls.parent) as temp:
                mutate=None
                if kind=='error': mutate=lambda p:(500,b'not logged')
                elif kind=='incomplete':
                    def incomplete(p):
                        value=envelope(p);value['status']='incomplete';value['incomplete_details']={'reason':'max_output_tokens'}
                        return 200,c.compact(value)
                    mutate=incomplete
                directory=Path(temp)/'run'
                live.evaluate(cls.plan,cls.prepared,directory,FakeGateway(cls.prepared,mutate),lambda:None)
                files=a.capture(cls.plan,directory)
                cls.fixtures[kind]=(files['journal.jsonl'],files['result.json'],{
                    p.batch_id:files['response-'+p.batch_id+'.json'] for p in cls.prepared if 'response-'+p.batch_id+'.json' in files})

    def audit(self,kind='complete',journal=None,result=None,responses=None):
        j,r,s=self.fixtures[kind]
        return a.audit(self.plan,self.prepared,j if journal is None else journal,r if result is None else result,
                       s if responses is None else responses,expected_domain='TEST_SYNTHETIC')

    def test_default_does_not_load_records_or_start_transport(self):
        with patch.object(a,'load_prepared') as loader,patch.object(a.live,'Provider') as provider,redirect_stdout(io.StringIO()):
            self.assertEqual(0,a.main([]));loader.assert_not_called();provider.assert_not_called()

    def test_complete_replay_covers_all_declarations_without_certifying_meaning(self):
        result=self.audit()
        self.assertEqual(61,result['checkedCandidateDeclarations']);self.assertEqual(0,result['uncheckedCandidateDeclarations'])
        self.assertEqual({'UNKNOWN':61},result['declaredDecisions'])
        self.assertEqual({'input':1700,'cached':340,'output':850,'reasoning':170},result['recordedTokens'])
        self.assertEqual((17,0),(result['recordedUsageKnown'],result['recordedUsageUnknown']))
        self.assertIsNone(result['accuracy']);self.assertFalse(result['meaningCertified']);self.assertFalse(result['applicationEligible'])
        self.assertEqual('UNKNOWN',result['actualBilledUsd'])

    def test_synthetic_domain_cannot_be_reported_as_live(self):
        with self.assertRaises(live.Stop):a.audit(self.plan,self.prepared,*self.fixtures['complete'])

    def test_stopped_unknown_usage_retains_reservation(self):
        result=self.audit('error')
        self.assertEqual('STOPPED_PROVIDER_ERROR',result['recordedRunStatus'])
        self.assertEqual((1,0,1),(result['recordedTransportAttempts'],result['recordedUsageKnown'],result['recordedUsageUnknown']))
        self.assertEqual(self.plan['steps'][0]['reservedUsd'],result['sessionReservedUsd'])
        self.assertEqual(61,result['uncheckedCandidateDeclarations'])

    def test_incomplete_usage_is_known_but_no_declarations_are_accepted(self):
        result=self.audit('incomplete')
        self.assertEqual('STOPPED_INCOMPLETE_OR_ERROR',result['recordedRunStatus'])
        self.assertEqual(1,result['recordedUsageKnown']);self.assertEqual(0,result['checkedCandidateDeclarations'])

    def test_truncated_duplicate_and_broken_hash_chain_rejected(self):
        j,_,_=self.fixtures['complete']
        for bad in (j[:-1],j+b'{',j.replace(b'"sequence":0',b'"sequence":1',1),j.replace(b'"sequence":0',b'"sequence":0,"sequence":0',1)):
            with self.assertRaises(Exception):self.audit(journal=bad)

    def test_rechained_wrong_header_and_reserve_binding_rejected(self):
        for index,key,value in ((0,'domain','LIVE'),(2,'wireSha256','0'*64)):
            rows=[c.read_json(line) for line in self.fixtures['complete'][0].splitlines()]
            rows[index]['data'][key]=value
            with self.assertRaises(live.Stop):self.audit(journal=rechain(rows))

    def test_double_reservation_and_record_after_end_rejected(self):
        rows=[c.read_json(line) for line in self.fixtures['complete'][0].splitlines()]
        for bad in (rows[:3]+[rows[2]]+rows[3:],rows+[rows[2]]):
            with self.assertRaises(live.Stop):self.audit(journal=rechain(bad))

    def test_false_completion_of_stopped_run_rejected(self):
        j,r,s=self.fixtures['error'];rows=[c.read_json(line) for line in j.splitlines()]
        rows[-1]['data']['status']='COMPLETE_DECLARATIONS_NOT_ENTAILED'
        with self.assertRaises(live.Stop):self.audit('error',journal=rechain(rows))

    def test_tampered_report_amount_flags_and_boolean_counter_rejected(self):
        for key,value in (('sessionReservedUsd','0'),('meaningCertified',True),('meaningCertified',0),('attempts',True)):
            report=c.read_json(self.fixtures['error'][1]);report[key]=value
            with self.assertRaises(live.Stop):self.audit('error',result=c.encoded(report))

    def test_rechained_boolean_usage_is_rejected(self):
        rows=[c.read_json(line) for line in self.fixtures['complete'][0].splitlines()]
        rows[3]['data']['usage']['input']=True
        with self.assertRaises(live.Stop):self.audit(journal=rechain(rows))

    def test_response_hash_and_extra_missing_responses_rejected(self):
        original=self.fixtures['complete'][2]
        for kind in ('changed','extra','missing'):
            responses=dict(original);batch=next(iter(responses))
            if kind=='changed':responses[batch]=b'{}'
            elif kind=='extra':responses['outside']=b'{}'
            else:responses.pop(batch)
            with self.assertRaises(live.Stop):self.audit(responses=responses)

    def test_checked_declaration_cannot_be_modified_even_with_valid_chain(self):
        rows=[c.read_json(line) for line in self.fixtures['complete'][0].splitlines()]
        rows[3]['data']['checked']['meaningCertified']=0
        with self.assertRaises(live.Stop):self.audit(journal=rechain(rows))

    def test_immutable_archive_does_not_overwrite_originals(self):
        with tempfile.TemporaryDirectory(dir=self.parent) as temp:
            path=Path(temp)/'raw';live.immutable(path,{'response.json':b'original'})
            with self.assertRaises(live.Stop):live.immutable(path,{'response.json':b'changed'})
            self.assertEqual(b'original',(path/'response.json').read_bytes())

    def test_archival_capture_requires_report_and_bounded_files(self):
        with tempfile.TemporaryDirectory(dir=self.parent) as temp:
            path=Path(temp);(path/'journal.jsonl').write_bytes(b'x')
            with self.assertRaises(live.Stop):a.capture(self.plan,path)
            (path/'report').mkdir();(path/'report/result.json').write_bytes(b'{}')
            (path/'journal.jsonl').write_bytes(b' '*524289)
            with self.assertRaises(live.Stop):a.capture(self.plan,path)


if __name__=='__main__':unittest.main()
