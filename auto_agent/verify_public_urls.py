#!/usr/bin/env python3
import json,urllib.request,urllib.error,urllib.parse
from pathlib import Path
BASE='https://get.nexdo.tech'
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
opener=urllib.request.build_opener(NoRedirect)
mapping=json.loads(Path('public-url-live-check.json').read_text())
sitemap=urllib.request.urlopen(BASE+'/sitemap.xml',timeout=35).read().decode()
for prefix in ('/mobile/apps/','/games/apps/','/fr/mobile/apps/','/ar/games/apps/'):
    old,new=next((a,b) for a,b in mapping.items() if a.startswith(prefix))
    try:opener.open(BASE+old,timeout=30);raise RuntimeError('Missing permanent redirect '+old)
    except urllib.error.HTTPError as e:
        assert e.code==301,(old,e.code)
        assert urllib.parse.urljoin(BASE,e.headers['Location'])==BASE+new,(old,e.headers['Location'])
    with urllib.request.urlopen(BASE+new,timeout=30) as r:
        page=r.read().decode()
        assert r.status==200 and BASE+new in page and 'data-nexdo-guide' in page,new
    assert '<loc>'+BASE+new+'</loc>' in sitemap,new
    assert '<loc>'+BASE+old+'</loc>' not in sitemap,old
    print('LIVE 301 + 200 + guide + sitemap:',old,'->',new)
