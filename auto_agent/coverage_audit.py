#!/usr/bin/env python3
"""Coverage checks and conservative canonical-link repair; no invented redirects."""
import argparse,csv,json,random,re,time,urllib.error,urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urljoin,urlsplit,urlunsplit,unquote
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup
from incremental_cache import StageCache, script_version, text_sha256
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
BASE='https://nexdo.tech'
HOSTS={'nexdo.tech','get.nexdo.tech'}
NS='{http://www.sitemaps.org/schemas/sitemap/0.9}'
ERROR_HTML="""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,follow"><title>Page not found | NEXDO</title><style>html{color-scheme:light dark}body{font:16px/1.6 system-ui,sans-serif;max-width:44rem;margin:12vh auto;padding:1.5rem}h1{font-size:2rem}a{color:inherit}nav{display:flex;flex-wrap:wrap;gap:1.25rem}</style></head><body><main><small>NEXDO · HTTP 404</small><h1>Page not found</h1><p>This address may have changed or the listing is no longer available. Browse the directory or report a broken link.</p><nav aria-label="Directory"><a href="/">Home</a><a href="/mobile/">Mobile apps</a><a href="/games/">Games</a><a href="/latest/">Latest apps</a><a href="/contact">Report a broken link</a></nav><p lang="fr">Page introuvable. <a href="/fr/">Retour à l’accueil</a>.</p><p lang="ar" dir="rtl">الصفحة غير موجودة. <a href="/ar/">العودة إلى الرئيسية</a>.</p></main></body></html>"""
def canonical_routes(site):
    routes={}
    for p in site.rglob('*.html'):
        rel=p.relative_to(site)
        if rel.parts[0]=='assets' or p.name in ('404.html','locker.html'):continue
        raw='/'+rel.as_posix()
        if p.name=='index.html':
            canonical='/' if rel.parent.as_posix()=='.' else '/'+rel.parent.as_posix()+'/'
            keys=(raw,canonical,canonical.rstrip('/') or '/')
        else:
            canonical=raw[:-5];keys=(raw,canonical)
        for k in keys:routes[k]=canonical
    return routes
def stage_coverage_repairs(site,mapping):
    aliases=canonical_routes(site)
    for old,new in mapping.items():
        if new not in aliases:raise ValueError('Missing redirect target: '+new)
        for key in (old,old.rstrip('/'),old+'index.html'):
            if key in aliases and aliases[key]!=new:raise ValueError('Conflicting route: '+key)
            aliases[key]=new
    changes=0;broken={}
    cache=StageCache('coverage_stage',script_version(Path(__file__),text_sha256(json.dumps(aliases,sort_keys=True))))
    valid_keys=set()
    for p in sorted(site.rglob('*.html')):
        rel=p.relative_to(site)
        if p.name in ('404.html','locker.html') or rel.parts[0]=='assets':continue
        page=aliases.get('/'+rel.as_posix())
        if not page:continue
        rel_str=rel.as_posix()
        valid_keys.add(rel_str)
        raw=p.read_text(encoding='utf-8')
        digest=text_sha256(raw)
        hit,cached_broken=cache.match(rel_str,digest)
        if hit and isinstance(cached_broken,list):
            for entry in cached_broken:broken[(entry['page'],entry['resolved'])]=entry
            continue
        s=BeautifulSoup(raw,'html.parser')
        changed=False;page_broken=[]
        for a in s.select('a[href]'):
            href=a['href'].strip()
            if not href or href.startswith('#'):continue
            u=urlsplit(urljoin(BASE+page,href))
            if u.scheme not in ('http','https') or u.hostname not in HOSTS:continue
            path=unquote(u.path or '/')
            dest=aliases.get(path)
            if dest:
                # Only rewrite known legacy aliases or the retired subdomain.
                # Preserve canonical absolute links and all query/fragment data.
                if path==dest and u.hostname=='nexdo.tech':continue
                new=urlunsplit(('','',dest,u.query,u.fragment))
                if href!=new:a['href']=new;changed=True;changes+=1
            elif not (site/path.lstrip('/')).is_file() and path not in ('/locker','/fr/locker','/ar/locker'):
                key=(page,path)
                rec={'page':page,'href':href,'resolved':path}
                broken[key]=rec;page_broken.append(rec)
        if changed:
            raw=str(s)
            p.write_text(raw,encoding='utf-8')
            digest=text_sha256(raw)
        cache.update(rel_str,digest,page_broken)
    cache.prune(valid_keys)
    cache.save()
    (site/'404.html').write_text(ERROR_HTML,encoding='utf-8')
    (ROOT/'coverage-internal-links.json').write_text(json.dumps({'links_normalized':changes,'unresolved_links':list(broken.values())},ensure_ascii=False,indent=2),encoding='utf-8')
    print('COVERAGE STAGE:',changes,'known canonical links normalized;',len(broken),'unresolved source/target pairs; true 404 asset prepared',flush=True)
    return list(broken.values())
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'NEXDO-Coverage-QA/1.0','Accept':'text/html,application/xml,*/*'})
    opener=urllib.request.build_opener(NoRedirect)
    for attempt in range(3):
        try:
            with opener.open(req,timeout=15) as res:
                return res.status,res.headers.get('Location',''),res.read(4_000_000)
        except urllib.error.HTTPError as exc:
            if exc.code not in (429,500,502,503,504) or attempt==2:return exc.code,exc.headers.get('Location',''),b''
        except (OSError,urllib.error.URLError):
            if attempt==2:return 0,'',b''
        time.sleep(2*(attempt+1))
def inspect(url):
    status,location,body=fetch(url)
    row={'url':url,'http_status':status,'location':location,'canonical':'','issue':''}
    if status!=200:
        row['issue']='server_error' if status>=500 else 'redirect' if 300<=status<400 else 'not_found' if status==404 else 'blocked_or_unavailable'
        return row
    s=BeautifulSoup(body,'html.parser')
    tags=s.select('head link[rel="canonical"]')
    row['canonical']=tags[0].get('href','') if tags else ''
    robots=' '.join(t.get('content','') for t in s.select('head meta[name="robots"],head meta[name="googlebot"]'))
    if len(tags)!=1 or row['canonical']!=url:row['issue']='canonical_mismatch'
    elif re.search(r'\bnoindex\b',robots,re.I):row['issue']='noindex'
    elif not s.select_one('main h1'):row['issue']='missing_main_heading'
    return row
def main():
    p=argparse.ArgumentParser();p.add_argument('--limit',type=int,default=180);p.add_argument('--report-dir',default='/tmp/nexdo-coverage');p.add_argument('--urls-csv');args=p.parse_args()
    out=Path(args.report_dir);out.mkdir(parents=True,exist_ok=True)
    status,_,body=fetch(BASE+'/sitemap.xml')
    if status!=200:raise RuntimeError('Sitemap unavailable: '+str(status))
    urls=sorted({n.text.strip() for n in ET.fromstring(body).iter(NS+'loc') if n.text and urlsplit(n.text.strip()).scheme=='https' and urlsplit(n.text.strip()).hostname=='nexdo.tech'})
    if not urls:raise RuntimeError('Empty sitemap')
    explicit=[]
    if args.urls_csv:
        with open(args.urls_csv,encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                u=(row.get('URL') or row.get('url') or '').strip()
                if urlsplit(u).scheme=='https' and urlsplit(u).hostname in HOSTS:explicit.append(u)
    rng=random.Random(datetime.now(timezone.utc).strftime('%Y-%m-%d'))
    chosen=urls if not args.limit else rng.sample(urls,min(len(urls),args.limit))
    chosen=sorted(set(chosen+explicit+[u for u in urls if len(urlsplit(u).path.strip('/').split('/'))<=1]))
    rows=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for row in pool.map(inspect,chosen):
            row['source']='sitemap' if row['url'] in urls else 'search_console_export'
            rows.append(row)
            if row['issue']:print('COVERAGE',row['issue'],row['http_status'],row['url'],flush=True)
    notfound,_,_=fetch(BASE+'/nexdo-missing-page-coverage-test-404/')
    with (out/'live-coverage.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['url','http_status','location','canonical','issue','source']);w.writeheader();w.writerows(rows)
    issues=[r for r in rows if r['issue']]
    sitemap_issues=[r for r in issues if r['source']=='sitemap']
    summary={'sitemap_urls':len(urls),'checked':len(rows),'issues':len(issues),'sitemap_issues':len(sitemap_issues),'missing_route_status':notfound,'full_scan':len(set(urls)&set(chosen))==len(urls),'note':'QA HTTP results, not Google index status. Search Console example URLs require individual issue exports.'}
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print('COVERAGE AUDIT',json.dumps(summary),flush=True)
    if sitemap_issues or notfound!=404:raise SystemExit(1)
if __name__=='__main__':main()
