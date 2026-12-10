"""No SDK/process/network execution. Only synthetic timing-byte validation."""
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import external_research_usage_v9_timing_analysis as A

def deny(event,args):
    if event.startswith(('socket.','winreg.')) or event in ('subprocess.Popen','os.system'):
        raise AssertionError('TIMING_ANALYSIS_EXTERNAL_ACCESS_FORBIDDEN')
sys.addaudithook(deny)
CANARY='CANARY_SECRET_QUESTION_URL_EXCEPTION'


def record():
    value=dict(schemaVersion=1,scope='V9_SYNTHETIC_SDK_TIMING_V1',sdkOrdinal=1,outcome='RETURNED',
        observation='OBSERVED',totalMs=100,syntheticOnly=True,actualCalls=0,operationallyApproved=False,liveReady=False,
        stages=[dict(phase=p,exits=0,inclusiveMs=0,selfMs=0) for p in A.PHASES])
    for p,exits,inclusive,own in (('GATE',1,90,5),('SEMANTIC',1,85,5),('AUTHORITY',1,80,5),
                                 ('PREPARATION',1,55,5),('PARENT',1,20,20),('ARTIFACT_PROOF',2,50,50)):
        value['stages'][A.PHASES.index(p)].update(exits=exits,inclusiveMs=inclusive,selfMs=own)
    return value


def raw(value):return json.dumps(value).encode()


class AnalysisTests(unittest.TestCase):
    def invalid(self,value,code):
        report=A.analyze(raw(value));self.assertEqual(('INVALID_RECORD',code),(report['status'],report['code']))
        self.assertNotIn(CANARY,json.dumps(report));self.assertFalse(report['operationallyApproved'])
    def test_rank_uses_disjoint_self_not_overlapping_inclusive_total(self):
        v=record();before=deepcopy(v);result=A.analyze(raw(v))
        self.assertEqual('VALID_OBSERVED',result['status']);self.assertEqual(['ARTIFACT_PROOF'],result['dominantPhases'])
        self.assertEqual('ARTIFACT_PROOF',result['ranking'][0]['phase']);self.assertEqual([9,21],result['outsideSelectedMsRange'])
        self.assertFalse(result['inclusiveTimesAdditive']);self.assertEqual(v,before)
    def test_deterministic_ties_use_fixed_phase_order(self):
        v=record();v['stages'][6]['selfMs']=50;v['stages'][6]['inclusiveMs']=50;v['totalMs']=150
        for index,inclusive in ((0,130),(3,125),(4,120)):v['stages'][index]['inclusiveMs']=inclusive
        r=A.analyze(raw(v));self.assertEqual(['PARENT','ARTIFACT_PROOF'],r['dominantPhases'])
    def test_zero_time_is_valid_but_not_a_measurable_bottleneck(self):
        v=record();v['totalMs']=0
        for row in v['stages']:row.update(exits=0,inclusiveMs=0,selfMs=0)
        self.assertEqual('NO_MEASURABLE_STAGE',A.analyze(raw(v))['code'])
    def test_missing_extra_null_and_primitive_shapes(self):
        for key in record():
            v=record();del v[key];self.invalid(v,'RECORD_SHAPE')
        v=record();v[CANARY]=CANARY;self.invalid(v,'RECORD_SHAPE')
        for value in (None,False,0,'',[],CANARY):self.invalid(value,'RECORD_SHAPE')
    def test_identity_falsy_truthy_values_are_exact_types(self):
        for key in ('schemaVersion','actualCalls','syntheticOnly','operationallyApproved','liveReady'):
            for bad in (None,'false',[],{}):
                v=record();v[key]=bad;self.invalid(v,'RECORD_IDENTITY')
        v=record();v['schemaVersion']=True;self.invalid(v,'RECORD_IDENTITY')
        v=record();v['syntheticOnly']=1;self.invalid(v,'RECORD_IDENTITY')
    def test_ordinals_outcome_and_observation_are_bounded_enums(self):
        for value in (None,True,0,17,1.0,CANARY):
            v=record();v['sdkOrdinal']=value;self.invalid(v,'ORDINAL')
        for key,code in (('outcome','OUTCOME'),('observation','OBSERVATION')):
            v=record();v[key]=CANARY;self.invalid(v,code)
    def test_stage_missing_duplicate_order_and_arbitrary_keys_are_rejected(self):
        v=record();v['stages'].pop();self.invalid(v,'STAGE_SHAPE')
        v=record();v['stages'][0],v['stages'][1]=v['stages'][1],v['stages'][0];self.invalid(v,'STAGE_ORDER')
        v=record();v['stages'][1]=deepcopy(v['stages'][0]);self.invalid(v,'STAGE_ORDER')
        v=record();v['stages'][0][CANARY]=CANARY;self.invalid(v,'STAGE_SHAPE')
    def test_observed_numbers_reject_null_bool_float_negative_and_excess(self):
        for bad in (None,True,1.5,-1,900001):
            v=record();v['totalMs']=bad;self.invalid(v,'TOTAL_RANGE')
            v=record();v['stages'][0]['selfMs']=bad;self.invalid(v,'STAGE_RANGE')
    def test_self_inclusive_exit_and_nested_relations(self):
        v=record();v['stages'][0]['selfMs']=91;self.invalid(v,'STAGE_RELATION')
        v=record();v['stages'][0]['exits']=0;self.invalid(v,'EXIT_RELATION')
        v=record();v['stages'][4]['inclusiveMs']=86;self.invalid(v,'NESTING_RELATION')
    def test_event_count_bound(self):
        v=record();v['stages'][0]['exits']=64;self.invalid(v,'EVENT_BOUND')
    def test_known_disjoint_children_cannot_exceed_the_parent(self):
        v=record();v['stages'][5]['inclusiveMs']=80;self.invalid(v,'NESTING_SUM_RELATION')
    def test_rounding_slack_does_not_require_sum_of_ceil_values_equal_total(self):
        v=record();v['totalMs']=1
        for row in v['stages']:row.update(exits=1,inclusiveMs=1,selfMs=1)
        self.assertEqual('VALID_OBSERVED',A.analyze(raw(v))['status'])
        v['totalMs']=2
        for row in v['stages']:row.update(inclusiveMs=2,selfMs=2)
        self.invalid(v,'SELF_TOTAL_RELATION')
    def test_unobservable_is_valid_without_numbers_or_ranking(self):
        for state in A.STATES[1:]:
            v=record();v['observation']=state;v['totalMs']=None
            for row in v['stages']:row.update(exits=None,inclusiveMs=None,selfMs=None)
            r=A.analyze(raw(v));self.assertEqual('VALID_UNOBSERVABLE',r['status']);self.assertNotIn('ranking',r)
            v['stages'][0]['exits']=0;self.invalid(v,'UNOBSERVABLE_NUMBERS')
    def test_json_duplicate_nonfinite_utf8_and_partial_bytes(self):
        for body,code in ((b'{"x":1,"x":2}','JSON_DUPLICATE'),(b'NaN','JSON_NONFINITE'),
                          (b'Infinity','JSON_NONFINITE'),(b'\xff','JSON_INVALID'),(b'{','JSON_INVALID')):
            self.assertEqual(code,A.analyze(body)['code'])
    def test_input_and_nesting_limits_no_raw_echo(self):
        for body in (None,'{}',b'',b'x'*8193):self.assertEqual('INPUT_BOUND',A.analyze(body)['code'])
        self.assertEqual('STRUCTURE_BOUND',A.analyze(b'['*17+b'0'+b']'*17)['code'])
        v=record();v[CANARY]=['x']*500;self.assertNotIn(CANARY,json.dumps(A.analyze(raw(v))))
    def test_first_rejection_order_is_fixed(self):
        v=record();v['scope']=CANARY;v['sdkOrdinal']=0;v['stages']=None
        self.invalid(v,'RECORD_IDENTITY')
    def test_comparison_partitions_outcomes_without_claiming_cause_or_performance(self):
        v=record();raised=record();raised['outcome']='RAISED'
        result=A.compare([raw(v),raw(raised)])
        self.assertEqual(['RETURNED','RAISED'],[g['outcome'] for g in result['groups']])
        self.assertFalse(result['sameFailureCauseProven']);self.assertFalse(result['performanceImprovementProven'])
        self.assertEqual('ARTIFACT_PROOF',result['groups'][0]['selfTimeRanges'][0]['phase'])
    def test_comparison_bounds_invalid_and_unobservable_records(self):
        for value in (None,[],[raw(record())]*17,{}):self.assertEqual('COMPARISON_BOUND',A.compare(value)['code'])
        self.assertEqual('INVALID_COMPARISON',A.compare([raw(record()),b'bad'])['status'])
        v=record();v['observation']='EVENT_LIMIT';v['totalMs']=None
        for row in v['stages']:row.update(exits=None,inclusiveMs=None,selfMs=None)
        result=A.compare([raw(v)]);self.assertEqual(1,result['unobservableRecords']);self.assertEqual([],result['groups'])
    def test_unexpected_exception_and_forged_rejection_messages_are_withheld(self):
        for error in (RuntimeError(CANARY),A.Rejected(CANARY)):
            with patch.object(A,'validate',side_effect=error):
                self.assertNotIn(CANARY,json.dumps(A.analyze(b'{}')))
                self.assertNotIn(CANARY,json.dumps(A.compare([b'{}'])))


class ReaderTests(unittest.TestCase):
    def test_only_fixed_checkouts_and_default_cli_no_io(self):
        with patch.object(Path,'open',side_effect=AssertionError(CANARY)),patch.object(Path,'write_bytes',side_effect=AssertionError(CANARY)):
            self.assertEqual('CHECKOUT',A.collect(A.ROOT/'other')['code'])
            out=StringIO()
            with redirect_stdout(out):self.assertEqual(0,A.main())
            self.assertIn('V9_TIMING_ANALYSIS_DISABLED',out.getvalue())
    def test_helper_refuses_secret_even_if_caller_adds_it_to_allowlist(self):
        p=A.ROOT/'src/main/resources/application.properties'
        with patch.object(Path,'open',side_effect=AssertionError('MUST_NOT_OPEN')):
            with self.assertRaisesRegex(A.Rejected,'^READ_PATH$'):A._read(p,{p},8192)
        with self.assertRaisesRegex(A.Rejected,'^READ_BOUND$'):A._read(next(iter(A.PINS)),set(A.PINS),8193)
    def test_symlink_reparse_and_read_identity_changes_are_rejected(self):
        p=next(iter(A.PINS))
        with patch.object(Path,'lstat',return_value=SimpleNamespace(st_mode=0,st_file_attributes=0x400)):
            with self.assertRaises(A.Rejected):A._components(p)
        with patch.object(A.os,'fstat',side_effect=OSError(CANARY)):
            result=A.collect(A.ROOT);self.assertEqual('READ_UNAVAILABLE',result['code']);self.assertNotIn(CANARY,json.dumps(result))
    def test_missing_and_unreadable_files_are_not_hash_mismatches(self):
        for error,code in ((FileNotFoundError(CANARY),'FILE_MISSING'),(PermissionError(CANARY),'READ_UNAVAILABLE')):
            with patch.object(A,'_read',side_effect=error):self.assertEqual(code,A.collect(A.ROOT)['code'])
    def test_manifest_and_snapshot_hash_mismatches(self):
        with patch.object(A,'_read',return_value=b'{}'):self.assertEqual('MANIFEST_HASH',A.collect(A.ROOT)['code'])
        original=A._read
        def changed(path,allowed,cap):return original(path,allowed,cap) if path==A.ROOT/A.MANIFEST else b'{}'
        with patch.object(A,'_read',side_effect=changed):self.assertEqual('RECORD_HASH',A.collect(A.ROOT)['code'])
    def test_unknown_directory_entry_and_directory_bound(self):
        with patch.object(A,'_inventory',side_effect=A.Rejected('DIRECTORY_SET')):
            self.assertEqual('DIRECTORY_SET',A.collect(A.ROOT)['code'])
    def test_collector_exception_code_is_sanitized(self):
        with patch.object(A,'_read',side_effect=A.Rejected(CANARY)):
            self.assertEqual('ANALYSIS_UNAVAILABLE',A.collect(A.ROOT)['code'])
    def test_actual_inventory_loop_rejects_extra_entries_and_iteration_limit(self):
        import stat
        for count,code in ((2,'DIRECTORY_SET'),(17,'DIRECTORY_BOUND')):
            entries=[SimpleNamespace(name=f'{n:02}.json',stat=lambda **kwargs:SimpleNamespace(st_mode=stat.S_IFREG,st_file_attributes=0)) for n in range(1,count+1)]
            with patch.object(A,'_components'),patch.object(A.os,'scandir') as scan:
                scan.return_value.__enter__.return_value=iter(entries)
                with self.assertRaisesRegex(A.Rejected,'^'+code+'$'):A._inventory(next(iter(A.PINS)).parent)
    def test_open_handle_identity_change_is_detected_before_body_read(self):
        original=A.os.fstat
        def changed(fd):
            v=original(fd)
            return SimpleNamespace(st_dev=v.st_dev,st_ino=v.st_ino+1,st_mode=v.st_mode,st_size=v.st_size,st_mtime_ns=v.st_mtime_ns)
        p=next(iter(A.PINS))
        with patch.object(A.os,'fstat',side_effect=changed):
            with self.assertRaisesRegex(A.Rejected,'^READ_CHANGED$'):A._read(p,set(A.PINS),8192)
    def test_manifest_reread_detects_change_after_records(self):
        original=A._read;reads=[0]
        def changing(path,allowed,cap):
            if path==A.ROOT/A.MANIFEST:
                reads[0]+=1
                if reads[0]==2:return b'{}'
            return original(path,allowed,cap)
        with patch.object(A,'_read',side_effect=changing):self.assertEqual('MANIFEST_CHANGED',A.collect(A.ROOT)['code'])


if __name__=='__main__':unittest.main()
