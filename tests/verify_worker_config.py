import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'auto_agent'))
from verify_worker_config import validate

class TestConfig(unittest.TestCase):
    def setUp(self):
        self.cfg=json.loads((ROOT/'wrangler.jsonc').read_text())
    def test_current(self):
        self.assertTrue(validate(self.cfg))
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
