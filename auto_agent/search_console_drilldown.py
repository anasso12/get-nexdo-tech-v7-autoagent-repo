#!/usr/bin/env python3
"""Read-only audit of Search Console URLs from the owner-provided December 1 export."""
import base64,collections,csv,io,json,zlib
from pathlib import Path
from urllib.parse import urlsplit,urljoin
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup
from coverage_audit import fetch,BASE,HOSTS,NS
from public_urls import public_map
ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/tmp/nexdo-drilldown')
def load():
    raw=zlib.decompress(base64.b64decode((ROOT/'auto_agent/search_console/discovered-2026-12-01.csv.zlib.b64').read_text().strip(),validate=True))
    urls=[r['URL'] for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))]
    assert len(urls)==len(set(urls))==436
    assert collections.Counter(urlsplit(u).hostname for u in urls)=={'get.nexdo.tech':393,'nexdo.tech':43}
    return urls
def audit(url,mapping,canonical_urls):
    parsed=urlsplit(url)
    migrated=parsed.hostname=='get.nexdo.tech'
    expected=BASE+mapping.get(parsed.path,parsed.path) if migrated else ''
    chain=[];seen=set();current=url;body=b'';status=0
    for _ in range(6):
        if current in seen:break
        seen.add(current)
        status,location,body=fetch(current)
        chain.append({'url':current,'status':status})
        if status not in (301,302,303,307,308) or not location:break
        target=urljoin(current,location)
        if urlsplit(target).scheme!='https' or urlsplit(target).hostname not in HOSTS:break
        current=target
    canonical=''
    if status==200:
        soup=BeautifulSoup(body,'html.parser')
        tag=soup.select_one('head link[rel="canonical"]')
        canonical=tag.get('href','') if tag else ''
    permanent=all(r['status'] in (301,308) for r in chain[:-1])
    if migrated:
        if status==200 and current==expected and canonical==expected and expected in canonical_urls and len(chain)>1 and permanent:
            result='migration_ok'
        else:result='migration_needs_review'
    else:
        # Old planners/categories/templates have no assumed equivalent.
        result='retired_url_404_or_410' if status in (404,410) else 'legacy_url_needs_review'
    return {'url':url,'expected_destination':expected,'final_url':current,'http_status':status,'canonical':canonical,'result':result,'chain':json.dumps(chain,ensure_ascii=False)}
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    urls=load()
    mapping=public_map()
    status,_,body=fetch(BASE+'/sitemap.xml')
    if status!=200:raise RuntimeError('Public sitemap unavailable: '+str(status))
    canonical_urls={n.text.strip() for n in ET.fromstring(body).iter(NS+'loc') if n.text}
    assert canonical_urls
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(lambda u:audit(u,mapping,canonical_urls),urls))
    with (OUT/'discovered-436.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    counts=dict(collections.Counter(r['result'] for r in rows))
    (OUT/'summary.json').write_text(json.dumps({'issue':'Discovered - currently not indexed','checked':len(rows),'results':counts,'note':'HTTP verification is not Google indexing status. Retired URLs should be reviewed before restoration or redirects.'},indent=2))
    print('DRILLDOWN',counts,flush=True)
    if any(r['result'].endswith('needs_review') for r in rows):raise SystemExit(1)
if __name__=='__main__':main()
