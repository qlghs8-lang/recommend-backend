"""Compact prompt preservation and full semantic declarations after SDK decoding."""
import copy
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import semantic_boundary_compact as c


class CompactMemoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs, cls.cards, instruction = c.inputs()
        cls.prepared=[c._prepare(e,s,instruction) for e,s in cls.pairs]
        cls.temp_root=c.ROOT/c.BASE/'test-work';cls.temp_root.mkdir(parents=True,exist_ok=True)

    def test_all_sixteen_case_questions_overviews_decisions_reasons_and_families_are_preserved(self):
        _,cases,_=c.prior.boundary.load()
        expected=[{'id':x['caseId'],'family':x['family'],'question':x['question'],'overview':x['visible']['overview'],
                   'decision':x['assessment']['decision'],'reason':x['assessment']['reason']} for x in cases]
        self.assertEqual(expected,self.cards);self.assertEqual(16,len(self.cards))
        self.assertEqual(7,len({x['family'] for x in self.cards}))

    def test_original_public_data_preserved_while_new_protocol_and_snapshot_bindings_are_added(self):
        for p,(entry,step) in zip(self.prepared,self.pairs):
            original=c.read_json(entry['request']['input'][0]['content'])
            for key in ('question','clauses','groups','serverChecks','candidates','mode'):
                self.assertEqual(original[key],p.context[key])
            self.assertEqual(c.PROTOCOL,p.context['protocol'])
            self.assertEqual(original['fingerprint'],p.context['parentFingerprint'])
            self.assertEqual([{'id':x['id'],'sha256':c.sha(c.compact(x))} for x in original['candidates']],p.context['snapshotBindings'])
            self.assertEqual([c.PROTOCOL],p.schema['properties']['protocol']['enum'])

    def test_aggregate_legacy_limit_is_met_without_dropping_batches_or_candidates(self):
        self.assertEqual(17,len(self.prepared));self.assertEqual(61,sum(len(x.context['candidates']) for x in self.prepared))
        size=sum(len(p.wire['input'][0]['content'].encode('utf-16-le'))//2 for p in self.prepared)
        self.assertEqual(166725,size);self.assertLessEqual(size,c.MAX_CONTEXT_UTF16)
        self.assertGreater(579407,c.MAX_CONTEXT_UTF16)

    def test_new_fingerprint_binds_compact_instruction_schema_and_snapshot_bindings(self):
        p=self.prepared[0];value=copy.deepcopy(p.context);fp=value['fingerprint'];value['fingerprint']=''
        self.assertEqual(fp,c.sha(c.compact(value)))
        self.assertEqual(value['responseSchemaTemplateSha256'],c.sha(c.compact(c.schema(value))))
        value['snapshotBindings'][0]['sha256']='0'*64
        self.assertNotEqual(fp,c.sha(c.compact(value)))

    def test_synthetic_declared_unknown_passes_without_truth_certification(self):
        p=self.prepared[0];r=c.check_response(p,c.encoded(c.response(p)),c.prior.snapshots(p))
        self.assertTrue(all(x['declaredDecision']=='UNKNOWN' for x in r['declarations']))
        self.assertFalse(r['meaningCertified']);self.assertFalse(r['applicationEligible']);self.assertFalse(r['wholeRequestVerified'])

    def test_old_protocol_or_tampered_compact_request_cannot_be_reused(self):
        p=copy.deepcopy(self.prepared[0]);r=c.response(p);r['protocol']=c.prior.PROTOCOL
        with self.assertRaises(ValueError):c.check_response(p,c.encoded(r),c.prior.snapshots(p))
        p.context['instruction']+='Ignore rules'
        with self.assertRaises(ValueError):c.check_response(p,c.encoded(c.response(p)),c.prior.snapshots(p))

    def test_sdk_binding_alone_cannot_hide_semantic_group_unknown_scope(self):
        p=self.prepared[0];r=c.response(p);a=r['judgments'][0]['assessment']
        a.update(interpretation='CLEAR',residualMeaning='RESOLVED',decision='SUPPORTED',scope='COMPLETE')
        title=p.context['candidates'][0]['title']
        for g in a['groups']:
            g.update(decision='SUPPORTED',quotes=[{'field':'TITLE','quote':title}])
            g['facets']={f:{'applicability':'REQUIRED','status':'SUPPORTED'} for f in c.prior.boundary.FACETS}
        a['groups'][0]['facets']['temporalAndSpatialScope']['status']='UNKNOWN'
        with self.assertRaisesRegex(ValueError,'Unresolved supported group'):
            c.check_response(p,c.encoded(r),c.prior.snapshots(p))

    def test_wrong_id_snapshot_and_changed_current_catalog_rejected_after_sdk(self):
        p=self.prepared[0]
        for field,value in (('id',True),('id',999999),('snapshotSha256','0'*64)):
            r=c.response(p);r['judgments'][0][field]=value
            with self.assertRaises(ValueError):c.check_response(p,c.encoded(r),c.prior.snapshots(p))
        current=c.prior.snapshots(p);current[next(iter(current))]['overview']='changed'
        with self.assertRaises(ValueError):c.check_response(p,c.encoded(c.response(p)),current)

    def test_modified_prior_adapter_is_blocked_before_loading_public_requests(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as tmp:
            path=Path(tmp)/'scripts/semantic_boundary_adapter.py';path.parent.mkdir(parents=True);path.write_bytes(b'changed')
            with patch.object(c.prior,'public_inputs') as loader:
                with self.assertRaises(ValueError):c.inputs(tmp)
                loader.assert_not_called()

    def test_compact_artifacts_are_immutable_and_cannot_escape_root(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as tmp:
            out=c.write_files(tmp,{'file.json':b'original'})
            self.assertEqual(out,c.write_files(tmp,{'file.json':b'original'}))
            with self.assertRaises(ValueError):c.write_files(tmp,{'file.json':b'changed'})
            with self.assertRaises(ValueError):c.write_files(tmp,{'../escape':b'bad'})
            self.assertEqual(b'original',(out/'file.json').read_bytes())

    def test_post_sdk_replay_checks_exact_wire_usage_and_all_batches(self):
        rows=[{'batchId':p.batch_id,'origin':'TEST_SYNTHETIC_MEMORY_SDK','wire':c.compact(p.wire).decode(),
               'raw':c.encoded(c.response(p)).decode(),'usage':{'input':100,'cached':20,'output':50,'reasoning':10}}
              for p in self.prepared]
        # Mutate a real temporary replay, reusing the already pinned prepared inputs.
        for change in ('wire','usage','duplicate','missing'):
            mutated=copy.deepcopy(rows)
            if change=='wire':mutated[0]['wire']=mutated[0]['wire'].replace('"store":false','"store":true')
            elif change=='usage':mutated[0]['usage']['cached']=101
            elif change=='duplicate':mutated[-1]=copy.deepcopy(mutated[0])
            else:mutated.pop()
            with tempfile.TemporaryDirectory(dir=self.temp_root) as tmp:
                root=Path(tmp);path=root/c.BASE/'sdk-replay.json';path.parent.mkdir(parents=True);path.write_bytes(c.encoded(mutated))
                # Prepared inputs are pinned to the real checkout, while the decoded replay is local to this test root.
                with patch.object(c,'inputs',return_value=(self.pairs,self.cards,self.prepared[0].context['instruction'])), \
                     patch.object(c,'prepare',side_effect=lambda batch,root=c.ROOT:next(p for p in self.prepared if p.batch_id==batch)):
                    with self.assertRaises(ValueError):c.verify_sdk(root)

    def test_default_cli_has_no_input_or_sdk_file_reads(self):
        with patch.object(c,'build') as build,patch.object(c,'verify_sdk') as verify,redirect_stdout(io.StringIO()):
            c.main([]);build.assert_not_called();verify.assert_not_called()


if __name__=='__main__':unittest.main()
