"""Launcher rejection paths: no JVM, provider or network is started by these tests."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import check_chat_comparison as C

class ComparisonChecks(unittest.TestCase):
    def test_default_does_not_execute(self):
        result=subprocess.run([sys.executable,'-B',str(C.ROOT/'scripts/check_chat_comparison.py')],
            capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0)
        self.assertEqual(result.stdout.strip(),'CHAT_COMPARISON_DISABLED')

    def test_product_result_cannot_reuse_changed_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);product=root/'target/check';product.mkdir(parents=True)
            (root/'source.java').write_text('original')
            C.write(product/'result.json',dict(status='PASS',inputHashes={'source.java':C.sha(b'original')}))
            with patch.object(C,'ROOT',root):
                self.assertEqual(C.checked_product(product)['status'],'PASS')
                (root/'source.java').write_text('changed')
                with self.assertRaisesRegex(ValueError,'STALE_PRODUCT_CHECK'):C.checked_product(product)
                with self.assertRaisesRegex(ValueError,'PRODUCT_PATH'):C.checked_product(root)

    def pair(self,directory):
        paths=[]
        for name in ('before','after'):
            folder=Path(directory)/name;folder.mkdir()
            raw=json.dumps(dict(catalog=[{'id':1}],origin='H2_FAKE_AI_HTTP')).encode()
            (folder/'capture.json').write_bytes(raw)
            packet=dict(origin='H2_FAKE_AI_HTTP',capture='capture.json',captureSha256=C.sha(raw),corpusSha256=C.sha(C.CORPUS.read_bytes()))
            C.write(folder/'packet.json',packet);paths.append(folder/'packet.json')
        return paths

    def test_catalog_mismatch_is_rejected_before_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            before,after=self.pair(directory)
            raw=json.dumps(dict(catalog=[{'id':2}],origin='H2_FAKE_AI_HTTP')).encode()
            (before.parent/'capture.json').write_bytes(raw)
            packet=json.loads(before.read_text());packet['captureSha256']=C.sha(raw);C.write(before,packet)
            with patch.object(C,'runtime',return_value=(Path('unused-node'),Path('unused-cli'))):
                with self.assertRaisesRegex(ValueError,'CATALOG_MISMATCH'):
                    C.evaluate(after,Path(directory),C.ASSETS,before)

    def test_mismatched_baseline_corpus_and_capture_are_rejected(self):
        for field in ('corpusSha256','captureSha256'):
            with self.subTest(field=field),tempfile.TemporaryDirectory() as directory:
                before,after=self.pair(directory)
                packet=json.loads(before.read_text());packet[field]='changed';C.write(before,packet)
                with patch.object(C,'runtime',return_value=(Path('unused-node'),Path('unused-cli'))):
                    with self.assertRaisesRegex(ValueError,'BASELINE_BINDING'):
                        C.evaluate(after,Path(directory),C.ASSETS,before)

if __name__=='__main__':unittest.main()
