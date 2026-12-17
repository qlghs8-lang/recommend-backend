import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import demo


class DemoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.front = self.root / 'frontend';self.front.mkdir()
        (self.front / 'Dockerfile').write_text('FROM scratch\n')
        self.state = self.root / 'state'
        demo.initialize(self.state,self.front,18088)

    def tearDown(self): self.temp.cleanup()

    def model(self):
        return {'services': {'db': {}, 'api': {'build': {}, 'environment': {'SPRING_PROFILES_ACTIVE': 'demo'}},
                'web': {'build': {}, 'ports': [{'host_ip': '127.0.0.1', 'published': '18088', 'target': 8080}]}}}

    def test_initialization_defaults_to_disabled_provider_and_separate_credentials(self):
        values,private=demo.settings(self.state)
        self.assertEqual(values['AI_ENABLED'],'false')
        self.assertEqual(values['AI_MODEL'],'')
        self.assertEqual((private/'app.ai.api-key').stat().st_size,0)
        hashes=[hashlib.sha256((private/n).read_bytes()).digest() for n in demo.SECRET_NAMES if n!='app.ai.api-key']
        self.assertEqual(len(hashes),len(set(hashes)))
        self.assertNotIn('JWT_SECRET=',(self.state/'.env.demo').read_text())

    def test_reinitialization_never_overwrites_existing_demo_credentials(self):
        before={p.name:p.read_bytes() for p in (self.state/'.demo-secrets').iterdir()}
        with self.assertRaises(ValueError):demo.initialize(self.state,self.front,18088)
        self.assertEqual(before,{p.name:p.read_bytes() for p in (self.state/'.demo-secrets').iterdir()})

    def test_model_and_key_are_both_required_for_explicit_ai_enablement(self):
        path=self.state/'.env.demo'
        path.write_text(path.read_text().replace('AI_ENABLED=false','AI_ENABLED=true'))
        with self.assertRaises(ValueError):demo.settings(self.state)
        path.write_text(path.read_text().replace('AI_MODEL=','AI_MODEL=test-model'))
        with self.assertRaises(ValueError):demo.settings(self.state)
        (self.state/'.demo-secrets/app.ai.api-key').write_text('synthetic-provider-key-not-used')
        self.assertEqual(demo.settings(self.state)[0]['AI_MODEL'],'test-model')

    def test_missing_secret_and_unknown_configuration_fail_closed(self):
        path=self.state/'.env.demo';path.write_text(path.read_text()+'UNKNOWN=never-display\n')
        with self.assertRaises(ValueError):demo.settings(self.state)
        path.write_text(path.read_text().replace('UNKNOWN=never-display\n',''))
        (self.state/'.demo-secrets/JWT_SECRET').unlink()
        with self.assertRaises(ValueError):demo.settings(self.state)

    def test_renderer_accepts_only_three_local_demo_services(self):
        with patch.object(demo,'compose') as call:
            call.return_value.stdout=json.dumps(self.model())
            self.assertEqual(demo.check(self.state,'recommend-demo')['status'],'PASS')

    def test_exposed_database_api_external_web_and_build_secrets_are_rejected(self):
        models=[]
        for name in ('db','api'):
            m=self.model();m['services'][name]['ports']=[{'target':8080}];models.append(m)
        m=self.model();m['services']['web']['ports'][0]['host_ip']='0.0.0.0';models.append(m)
        m=self.model();m['services']['api']['build']['secrets']=['private'];models.append(m)
        m=self.model();m['services']['web']['build']['args']={'PRIVATE':'fixture'};models.append(m)
        m=self.model();m['services']['api']['environment']['SPRING_PROFILES_ACTIVE']='production';models.append(m)
        for model in models:
            with self.subTest(model=model),patch.object(demo,'compose') as call:
                call.return_value.stdout=json.dumps(model)
                with self.assertRaises(ValueError):demo.check(self.state,'recommend-demo')

    def test_parent_provider_and_compose_overrides_are_not_inherited(self):
        with patch.dict(os.environ,{'OPENAI_API_KEY':'synthetic-secret','AI_ENABLED':'true',
                                   'SPRING_DATASOURCE_URL':'private-url','COMPOSE_FILE':'elsewhere'}):
            env=demo.environment()
        self.assertFalse({'OPENAI_API_KEY','AI_ENABLED','SPRING_DATASOURCE_URL','COMPOSE_FILE'}&set(env))

    def test_stop_preserves_named_volumes_and_commands_use_structured_arguments(self):
        with patch.object(demo.subprocess,'run') as call:
            demo.compose(self.state,'recommend-demo-test',['down'])
            command=call.call_args.args[0]
            self.assertEqual(command[-1],'down');self.assertNotIn('-v',command)
            self.assertEqual(command[command.index('--env-file')+1],str(self.state/'.env.demo'))
            self.assertNotIn('shell',call.call_args.kwargs)
        with self.assertRaises(ValueError):demo.compose(self.state,'production',['down'])


if __name__ == '__main__': unittest.main()
