#!/usr/bin/env python3
"""Stage public SEO URLs only after source generation/commit.
Source slugs and publisher IDs stay intact for existing agents and audits.
"""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
BASE='https://get.nexdo.tech'
def public_map(site=SITE):
    fixed=json.loads((ROOT/'auto_agent/public-url-map.json').read_text())
    occupied={'/'+p.parent.relative_to(site).as_posix()+'/' for k in ('mobile','games') for p in (site/k/'apps').glob('*/index.html')}
    used=set(fixed.values())|occupied
    mapping=dict(fixed)
    for old in sorted(occupied):
        if old in mapping:continue
        m=re.fullmatch(r'/(mobile|games)/apps/(.+)-\d{6,}/',old)
        if not m:continue
        kind,name=m.groups()
        suffix=('game' if kind=='games' else 'app')
        if re.search(r'(?:^|-)(?:game|games|app|chat|assistant|editor)(?:-|$)',name):suffix=''
        new=f'/{kind}/apps/{name}'+('-'+suffix if suffix else '')+'/'
        if new in used:new=f'/{kind}/apps/{name}-'+('mobile-game' if kind=='games' else 'mobile-download')+'/'
        if new in used:
            print('Collision: keeping source URL',old);continue
        used.add(new);mapping[old]=new
    result={}
    for old,new in mapping.items():
        for locale in ('','/fr','/ar'):
            a,b=locale+old,locale+new
            if (site/a.strip('/')/'index.html').is_file():result[a]=b
    assert len(set(result.values()))==len(result),'Duplicate destination'
    assert not set(result)&set(result.values()),'Redirect cycle'
    return result
def stage():
    mapping=public_map()
    if not mapping:raise RuntimeError('No numeric routes found; deploy only from source checkout')
    # Replace only site-relative or same-origin URL paths, never publisher URLs.
    keys=sorted((p.rstrip('/') for p in mapping),key=len,reverse=True)
    rx=re.compile(r'(?<![A-Za-z0-9_./-])(?P<origin>https://get\.nexdo\.tech)?(?P<path>'+ '|'.join(map(re.escape,keys))+r')(?P<tail>/index\.html|/)?(?=$|[\s"\'<>?#),;])')
    def rewrite(text):
        return rx.sub(lambda m:(m['origin'] or '')+mapping[m['path']+'/'],text)
    rules=[]
    for old,new in sorted(mapping.items()):
        rules.append(f'{old} {new} 301')
        rules.append(f'{old.rstrip("/")} {new} 301')
    redirects=SITE/'_redirects'
    if redirects.exists():raise RuntimeError('Unexpected existing redirect file; merge rules before deployment')
    if len(rules)>2000:raise RuntimeError('Static redirect budget exceeded; migrate to scalable redirect storage')
    for p in list(SITE.rglob('*.html'))+[SITE/'sitemap.xml']+list((SITE/'assets').glob('*.js')):
        if not p.is_file():continue
        old=p.read_text(encoding='utf-8');new=rewrite(old)
        if old!=new:p.write_text(new,encoding='utf-8')
    for old,new in mapping.items():
        src=SITE/old.strip('/')/'index.html';dst=SITE/new.strip('/')/'index.html'
        if dst.exists():raise RuntimeError(f'Destination exists: {dst}')
        dst.parent.mkdir(parents=True,exist_ok=True);src.rename(dst)
        if not any(src.parent.iterdir()):src.parent.rmdir()
        html=dst.read_text(encoding='utf-8')
        if BASE+new not in html:raise RuntimeError(f'Canonical destination missing: {new}')
    redirects.write_text('\n'.join(rules)+'\n',encoding='utf-8')
    sitemap=(SITE/'sitemap.xml').read_text(encoding='utf-8')
    for old,new in mapping.items():
        if '<loc>'+BASE+old+'</loc>' in sitemap:raise RuntimeError('Old sitemap URL '+old)
    print(f'SEO URL staging complete: {len(mapping)} localized routes; {len(rules)} permanent redirects')
    # Artifact for live smoke check; outside served site.
    (ROOT/'public-url-live-check.json').write_text(json.dumps(mapping),encoding='utf-8')
if __name__=='__main__':stage()
