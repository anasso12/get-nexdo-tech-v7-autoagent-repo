#!/usr/bin/env python3
"""Verify production with curl, without treating a blocked client as success."""
import json,subprocess,tempfile,time,re
from pathlib import Path
from urllib.parse import urljoin
BASE='https://nexdo.tech'
def request(path):
    for attempt in range(5):
        with tempfile.TemporaryDirectory() as tmp:
            body=Path(tmp)/'body'; headers=Path(tmp)/'headers'
            p=subprocess.run(['curl','-sS','--connect-timeout','10','--max-time','35','-H','Cache-Control: no-cache','-D',str(headers),'-o',str(body),'-w','%{http_code}',BASE+path],capture_output=True,text=True)
            if p.returncode==0 and p.stdout.strip() not in ('403','429','500','502','503','504'):
                return int(p.stdout.strip()),headers.read_text(errors='replace'),body.read_text(errors='replace')
            print('Retry HTTP',path,p.stdout.strip(),p.stderr[:150],flush=True)
        time.sleep(3)
    raise RuntimeError('Live request blocked or unavailable: '+path)
def get(path):
    status,_,body=request(path)
    assert status==200,(path,status)
    return body
# The old host must redirect directly to the corresponding path on the apex.
for path in ('/', '/mobile/', '/games/', '/latest/?lang=fr'):
    p=subprocess.run(['curl','-sS','--connect-timeout','10','--max-time','35','-o','/dev/null','-w','%{http_code} %{redirect_url}','https://get.nexdo.tech'+path],capture_output=True,text=True,check=True)
    assert p.stdout.strip()=='301 '+BASE+path,(path,p.stdout)
    print('DOMAIN MIGRATION 301:',path,flush=True)
mapping=json.loads(Path('public-url-live-check.json').read_text())
sitemap=get('/sitemap.xml')
for old,new in mapping.items():
    assert '<loc>'+BASE+new+'</loc>' in sitemap,new
    assert '<loc>'+BASE+old+'</loc>' not in sitemap,old
for prefix in ('/mobile/apps/','/games/apps/','/fr/mobile/apps/','/ar/games/apps/'):
    old,new=next((a,b) for a,b in mapping.items() if a.startswith(prefix))
    status,headers,_=request(old)
    location=re.findall(r'^location:\s*(.+)\r?$',headers,re.I|re.M)
    assert status==301,(old,status)
    assert location and urljoin(BASE,location[-1].strip())==BASE+new,(old,location)
    page=get(new)
    assert BASE+new in page and 'data-nexdo-guide' in page,new
    print('LIVE 301 + 200 + guide + sitemap:',old,'->',new,flush=True)
css=get('/assets/nexdo-design-system.css')
assert 'V21: seamless mobile header' in css,'New mobile header CSS not deployed'
print('LIVE header CSS and all staged sitemap entries verified',flush=True)
