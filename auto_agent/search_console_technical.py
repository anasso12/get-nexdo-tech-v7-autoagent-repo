#!/usr/bin/env python3
"""Check 72 exported issue URLs; separate healthy exclusions from real failures."""
import collections,csv,json,re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit,urljoin,urlunsplit
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup
from coverage_audit import fetch,BASE,NS
from public_urls import public_map
ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/tmp/nexdo-technical-coverage')
HOSTS={'nexdo.tech','get.nexdo.tech','www.nexdo.tech'}
def trace(url):
    chain=[];seen=set();current=url
    for _ in range(8):
        if current in seen:return current,0,b'',chain,'redirect_loop'
        seen.add(current)
        u=urlsplit(current)
        if u.scheme not in ('http','https') or u.hostname not in HOSTS:return current,0,b'',chain,'external_redirect_review'
        status,location,body=fetch(current)
        chain.append({'url':current,'status':status,'location':location})
        if status not in (301,302,303,307,308):return current,status,body,chain,''
        if not location:return current,status,body,chain,'redirect_missing_location'
        current=urljoin(current,location)
    return current,0,b'',chain,'redirect_limit'
def audit(kind,url,sitemap,mapping):
    u=urlsplit(url);path=u.path or '/'
    candidates=[mapping.get(path,path),mapping.get(path.rstrip('/')+'/',path.rstrip('/')+'/'),path,path[:-5] if path.endswith('.html') else path]
    expected=next((BASE+p for p in candidates if BASE+p in sitemap),'')
    row={'export_issue':kind,'url':url,'expected_canonical':expected,'final_url':'','status':0,'canonical':'','result':'','chain':''}
    current,status,body,chain,error=trace(url)
    row.update(final_url=current,status=status,chain=json.dumps(chain,ensure_ascii=False))
    if error:row['result']=error;return row
    if status>=500 or status==0:row['result']='server_or_connection_failure';return row
    if status in (403,429) and not path.startswith('/cdn-cgi/'):row['result']='blocked_or_rate_limited';return row
    if path.startswith('/cdn-cgi/'):
        row['result']='cloudflare_non_content_endpoint' if status in (200,403,404,410) else 'cloudflare_endpoint_review'
        return row
    soup=BeautifulSoup(body,'html.parser') if status==200 else None
    tags=soup.select('head link[rel="canonical"]') if soup else []
    canonical=tags[0].get('href','') if tags else ''
    row['canonical']=canonical
    noindex=bool(soup and any(re.search(r'\bnoindex\b',t.get('content',''),re.I) for t in soup.select('meta[name="robots"],meta[name="googlebot"]')))
    if expected:
        final=urlsplit(current)
        final_without_query=urlunsplit((final.scheme,final.netloc,final.path,'',''))
        if status==200 and final_without_query==expected and canonical==expected and len(tags)==1 and not noindex and all(x['status'] in (301,308) for x in chain[:-1]) and final.query==u.query:
            row['result']='current_page_ok'
        else:row['result']='current_page_needs_fix'
    elif status in (404,410):
        row['result']='removed_url_correctly_excluded'
    elif status==200 and noindex and path in ('/login','/register','/agent'):
        row['result']='private_page_correctly_noindexed'
    else:row['result']='legacy_url_needs_review'
    return row
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    issues=json.loads((ROOT/'auto_agent/search_console/technical-2026-12-01.json').read_text())
    assert {k:len(v) for k,v in issues.items()}=={'server_error':31,'redirect':28,'not_found':12,'noindex':1}
    status,_,body=fetch(BASE+'/sitemap.xml')
    if status!=200:raise RuntimeError('Sitemap unavailable: '+str(status))
    sitemap={x.text.strip() for x in ET.fromstring(body).iter(NS+'loc') if x.text}
    staged=ROOT/'public-url-live-check.json'
    mapping=json.loads(staged.read_text()) if staged.is_file() else public_map()
    jobs=[(k,u) for k,urls in issues.items() for u in urls]
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(lambda j:audit(*j,sitemap,mapping),jobs))
    with (OUT/'technical-72.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    ok={'current_page_ok','removed_url_correctly_excluded','private_page_correctly_noindexed','cloudflare_non_content_endpoint'}
    pending=[r for r in rows if r['result'] not in ok]
    counts={k:dict(collections.Counter(r['result'] for r in rows if r['export_issue']==k)) for k in issues}
    summary={'checked':len(rows),'results':counts,'needs_review':len(pending),'note':'Current HTTP results; not a Search Console validation result.'}
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2))
    print('TECHNICAL COVERAGE',json.dumps(summary),flush=True)
    for r in pending:print('REVIEW',json.dumps(r,ensure_ascii=False),flush=True)
    if pending:raise SystemExit(1)
if __name__=='__main__':main()
