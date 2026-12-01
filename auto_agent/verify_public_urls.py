#!/usr/bin/env python3
"""Verify production with curl, without treating a blocked client as success."""
import json,subprocess,tempfile,time,re,xml.etree.ElementTree as ET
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
# Validate the staged sitemap first, then allow bounded propagation time.
def locations(xml):
    return {node.text for node in ET.fromstring(xml).iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')}
expected={BASE+new for new in mapping.values()}
obsolete={BASE+old for old in mapping}
local=locations(Path('site/sitemap.xml').read_text(encoding='utf-8'))
assert expected<=local,('Staged sitemap missing',sorted(expected-local)[:10])
assert not obsolete&local,('Staged sitemap retains old URLs',sorted(obsolete&local)[:10])
for attempt in range(6):
    sitemap=get('/sitemap.xml?nexdo_verify='+str(time.time_ns()))
    live=locations(sitemap)
    missing=expected-live;stale=obsolete&live
    if not missing and not stale:break
    print('Sitemap propagation check',attempt+1,'missing',len(missing),'obsolete',len(stale),flush=True)
    if attempt<5:time.sleep(10)
else:
    raise AssertionError(('Live sitemap differs from staged sitemap',sorted(missing)[:10],sorted(stale)[:10]))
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

# A missing URL must return a true 404, never a soft-404 homepage or offer.
status,_,body=request('/nexdo-missing-page-coverage-test-404/')
assert status==404,('Expected real 404 status',status)
assert 'NEXDO · HTTP 404' in body,'Custom 404 asset missing'
print('LIVE CUSTOM 404 VERIFIED',flush=True)

# The five historical .html aliases must now use permanent canonical redirects.
from canonical_aliases import HTML_ALIASES
from bs4 import BeautifulSoup
for alias in HTML_ALIASES:
    target=alias.removesuffix('.html')
    status,headers,_=request(alias)
    locations_found=re.findall(r'^location:\s*(.+)\r?$',headers,re.I|re.M)
    assert status==301,(alias,status)
    assert locations_found and urljoin(BASE,locations_found[-1].strip())==BASE+target,(alias,locations_found)
    soup=BeautifulSoup(get(target),'html.parser')
    canon=soup.select('head link[rel="canonical"]')
    assert len(canon)==1 and canon[0].get('href')==BASE+target and BASE+target in live,target
    print('LIVE PERMANENT HTML ALIAS:',alias,'->',target,flush=True)
