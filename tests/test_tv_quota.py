import sys,unittest,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'auto_agent'))
from tv_quota import game_limit,app_limit,counts
class TVQuota(unittest.TestCase):
    def test_reallocation(self):
        for games in range(11):
            self.assertEqual(games+app_limit(games),20)
        self.assertEqual(app_limit(0),20)
        self.assertEqual(app_limit(4),16)
        self.assertEqual(app_limit(10),10)
    def test_no_late_overfill(self):
        for apps in range(10,21):
            self.assertEqual(game_limit(apps)+apps,20)
        self.assertEqual(game_limit(0),10)
    def test_only_recorded_history_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);day='2026-11-30'
            for name,rows in {
                'games-'+day+'.json':{'published':['a','b','missing']},
                'games-published.json':[{'id':'a','daily_group':'tv'},{'id':'b','daily_group':'pc'},{'id':'c','daily_group':'tv'}],
                'tv-apps-'+day+'.json':{'published':['d','missing']},
                'tv-apps-published.json':[{'id':'d'},{'id':'e'}],
            }.items():(p/name).write_text(json.dumps(rows))
            self.assertEqual(counts(p,day),(1,1))
if __name__=='__main__':unittest.main()
