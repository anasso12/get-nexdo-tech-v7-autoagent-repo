import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'auto_agent'))
from verify_worker_config import D1_DETAIL_PREFIXES, validate
from canonical_aliases import HTML_ALIASES

class TestConfig(unittest.TestCase):
    def setUp(self):
        self.cfg=json.loads((ROOT/'wrangler.jsonc').read_text())
    def test_current(self):
        self.assertTrue(validate(self.cfg))
    def test_selective_d1_binding_passes(self):
        cfg=copy.deepcopy(self.cfg)
        cfg['assets']['run_worker_first']=list(HTML_ALIASES)+list(D1_DETAIL_PREFIXES)
        cfg['d1_databases']=[{'binding':'DB','database_name':'nexdo-catalog','database_id':'8161d7f1-96de-4770-a583-40c1081200ff','migrations_dir':'worker/migrations'}]
        self.assertEqual(len(cfg['assets']['run_worker_first']),32)
        self.assertTrue(validate(cfg))
    def test_reject_unsafe_d1_binding(self):
        cfg=copy.deepcopy(self.cfg)
        cfg['assets']['run_worker_first']=list(HTML_ALIASES)+list(D1_DETAIL_PREFIXES)
        cfg['d1_databases']=[{'binding':'DB','database_name':'nexdo-catalog','database_id':'wrong-id','migrations_dir':'worker/migrations'}]
        with self.assertRaises(AssertionError):validate(cfg)
        cfg['d1_databases']=[{'binding':'DB','database_name':'nexdo-catalog','database_id':'8161d7f1-96de-4770-a583-40c1081200ff','migrations_dir':'worker/migrations'}]
        cfg['assets']['run_worker_first']=list(HTML_ALIASES)
        with self.assertRaises(AssertionError):validate(cfg)
    def test_reject_unsafe_changes(self):
        variants=[('name','another-worker'),('workers_dev',True),('main','other.mjs'),('routes',[]),('env',{})]
        for key,value in variants:
            with self.subTest(key=key):
                cfg=copy.deepcopy(self.cfg);cfg[key]=value
                with self.assertRaises(AssertionError):validate(cfg)
        for key,value in [('directory','./other'),('binding','OTHER'),('run_worker_first',True),('run_worker_first',['/*']),('not_found_handling','404-page'),('not_found_handling','single-page-application')]:
            with self.subTest(key=key):
                cfg=copy.deepcopy(self.cfg);cfg['assets'][key]=value
                with self.assertRaises(AssertionError):validate(cfg)
if __name__=='__main__':unittest.main()
