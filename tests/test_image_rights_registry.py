import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'auto_agent'))
from image_rights_registry import collect,reconcile,record_approved,csv_text

class RegistryTests(unittest.TestCase):
    def test_collect_and_history(self):
        with tempfile.TemporaryDirectory() as d:
            site=Path(d)
            (site/'assets').mkdir()
            (site/'assets/icon.svg').write_text('<svg/>')
            (site/'index.html').write_text('<img src="/assets/icon.svg"><img src="https://is1-ssl.mzstatic.com/a.jpg"><picture><source srcset="https://example.com/a.webp 1x, https://example.com/b.webp 2x"></picture><meta property="og:image" content="https://example.com/share.jpg">')
            (site/'assets/style.css').write_text('body{background:url(https://example.com/bg.png)}')
            refs=collect(site)
            self.assertEqual(len(refs),6)
            rows=reconcile(refs,{}, {},site,'2026-12-02T00:00:00Z')
            self.assertEqual(rows['https://is1-ssl.mzstatic.com/a.jpg']['status'],'needs_review')
            self.assertTrue(rows['https://is1-ssl.mzstatic.com/a.jpg']['source_evidence'])
            self.assertTrue(rows['/assets/icon.svg']['sha256'])
            self.assertTrue('official_evidence_url' in csv_text(rows))
            smaller=dict(refs);del smaller['https://example.com/a.webp']
            updated=reconcile(smaller,rows,{},site,'2026-12-03T00:00:00Z')
            self.assertFalse(updated['https://example.com/a.webp']['active'])
            self.assertEqual(updated['/assets/icon.svg']['first_seen'],rows['/assets/icon.svg']['first_seen'])
            approval={'status':'approved','license':'test','reviewed_by':'reviewer','reviewed_at':'2026-12-02','evidence_url':'https://example.com/license','conditions_satisfied':True,'sha256':rows['/assets/icon.svg']['sha256']}
            self.assertTrue(record_approved(approval,'/assets/icon.svg',approval['sha256']))
            self.assertFalse(record_approved(approval,'/assets/icon.svg','different'))
            self.assertFalse(record_approved(dict(approval,conditions_satisfied=False),'/assets/icon.svg',approval['sha256']))
if __name__=='__main__':unittest.main()
