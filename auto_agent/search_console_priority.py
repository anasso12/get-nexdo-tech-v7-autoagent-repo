#!/usr/bin/env python3
"""Audit the two owner-exported Search Console issue lists without forcing indexing."""
import base64,collections,csv,json,re,zlib
from pathlib import Path
from urllib.parse import urlsplit,urljoin
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup
from coverage_audit import fetch,BASE,HOSTS,NS
ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/tmp/nexdo-priority')
def load():
    d=json.loads(zlib.decompress(base64.b64decode((ROOT/'auto_agent/search_console/crawled-alternate-2026-12-01.json.zlib.b64').read_text().strip(),validate=True)))
    for kind,count in [('crawled',268),('alternate',185)]:
        assert len(d[kind])==len(set(d[kind]))==count
    assert collections.Counter(urlsplit(u).hostname for u in d['crawled'])=={'nexdo.tech':265,'get.nexdo.tech':3}
    assert collections.Counter(urlsplit(u).hostname for u in d['alternate'])=={'get.nexdo.tech':146,'nexdo.tech':38,'cloud.nexdo.tech':1}
    return d
def trace(url):
    chain=[];seen=set();current=url;status=0;body=b''
    for _ in range(6):
        if current in seen:return current,status,body,chain,'redirect_loop'
        seen.add(current)
        if urlsplit(current).hostname not in HOSTS:return current,status,body,chain,'external_or_other_product'
        status,location,body=fetch(current)
        chain.append({'url':current,'status':status})
        if status not in (301,302,303,307,308) or not location:return current,status,body,chain,''
        current=urljoin(current,location)
        if urlsplit(current).scheme not in ('http','https'):return current,status,body,chain,'unsupported_redirect'
    return current,status,body,chain,'redirect_limit'
def audit(job,sitemap):
    kind,url=job
    row={'issue':kind,'url':url,'final_url':'','status':'','canonical':'','result':'','content_words':0,'repeated_paragraphs':0,'source_link':False,'hreflang_count':0,'chain':''}
    if urlsplit(url).hostname not in HOSTS:
        row['result']='other_product_no_change';return row
    current,status,body,chain,err=trace(url)
    row.update(final_url=current,status=status,chain=json.dumps(chain))
    if err:row['result']=err;return row
    if status!=200:
        row['result']='http_'+str(status);return row
    if urlsplit(current).path.endswith(('.ico','.png','.svg','.webp')):
        row['result']='non_html_asset';return row
    soup=BeautifulSoup(body,'html.parser')
    tags=soup.select('head link[rel="canonical"]')
    canonical=tags[0].get('href','') if tags else ''
    row['canonical']=canonical
    row['hreflang_count']=len(soup.select('head link[rel="alternate"][hreflang]'))
    robots=' '.join(t.get('content','') for t in soup.select('head meta[name="robots"],head meta[name="googlebot"]'))
    if len(tags)!=1 or canonical not in sitemap:row['result']='canonical_needs_review'
    elif re.search(r'\bnoindex\b',robots,re.I):row['result']='noindex_needs_review'
    elif canonical!=current:
        row['result']='alternate_target_needs_check'
    elif any(x['status'] not in (301,308) for x in chain[:-1]):row['result']='temporary_redirect_needs_review'
    elif kind=='alternate':row['result']='canonical_destination_ok_recheck_google'
    elif url!=current:row['result']='migrated_to_canonical'
    else:row['result']='indexable_content_review'
    core=soup.select_one('.detail-copy,.v-article,main article')
    if core:
        paragraphs=[' '.join(p.get_text(' ',strip=True).casefold().split()) for p in core.select('p')]
        paragraphs=[p for p in paragraphs if p]
        row['content_words']=sum(len(p.split()) for p in set(paragraphs))
        row['repeated_paragraphs']=sum(n-1 for n in collections.Counter(paragraphs).values() if n>1)
        row['source_link']=bool(soup.select_one('[data-nexdo-source-card] a[href^="https://"],.nexdo-platform-grid a[href^="https://"]'))
    return row
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    d=load()
    status,_,body=fetch(BASE+'/sitemap.xml')
    if status!=200:raise RuntimeError('Sitemap unavailable: '+str(status))
    sitemap={n.text.strip() for n in ET.fromstring(body).iter(NS+'loc') if n.text}
    jobs=[(k,u) for k,urls in d.items() for u in urls]
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(lambda job:audit(job,sitemap),jobs))
    with (OUT/'priority-453.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    counts={k:dict(collections.Counter(r['result'] for r in rows if r['issue']==k)) for k in d}
    (OUT/'summary.json').write_text(json.dumps({'checked':len(rows),'results':counts,'note':'Content metrics are screening signals, not Google quality judgments or proof of indexation. No canonical or URL changes are made by this audit.'},indent=2))
    print('PRIORITY AUDIT',json.dumps(counts),flush=True)
if __name__=='__main__':main()
