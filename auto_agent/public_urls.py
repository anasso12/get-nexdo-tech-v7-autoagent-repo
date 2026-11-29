#!/usr/bin/env python3
"""Stage public SEO URLs only after source generation/commit.
Source slugs and publisher IDs stay intact for existing agents and audits.
"""
import json,re,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
BASE='https://nexdo.tech'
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
def write_search_indexes(mapping):
    source_paths={target:source for source,target in mapping.items()}
    catalogs=(('apps','published.json'),('mobile/apps','mobile-published.json'),('games/apps','games-published.json'),('wordpress-plugins/apps','wordpress-plugins-published.json'),('ai-tools/apps','ai-tools-published.json'),('mcp/apps','mcp-published.json'),('browser-extensions/apps','browser-extensions-published.json'),('tv-apps/apps','tv-apps-published.json'))
    names={}
    for folder,state_file in catalogs:
        p=ROOT/'auto_agent/state'/state_file
        state=json.loads(p.read_text(encoding='utf-8')) if p.exists() else []
        for item in state:
            if item.get('slug') and item.get('name'):
                names[f"/{folder}/{item['slug']}/"]=item['name']
    for locale,prefix in (('en',''),('fr','/fr'),('ar','/ar')):
        entries=[]
        for folder,_ in catalogs:
            for page in sorted((SITE/prefix.lstrip('/')/folder).glob('*/index.html')):
                url='/'+page.parent.relative_to(SITE).as_posix()+'/'
                source=source_paths.get(url,url).removeprefix(prefix)
                name=names.get(source) or page.parent.name.replace('-',' ')
                entries.append([name,url])
        target=SITE/'assets'/f'catalog-search-{locale}.json'
        target.write_text(json.dumps(entries,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

def rebuild_canonical_sitemap():
    """Use final Cloudflare auto-trailing-slash routes, not source HTML filenames."""
    from bs4 import BeautifulSoup
    from urllib.parse import urlsplit
    ns='http://www.sitemaps.org/schemas/sitemap/0.9'
    xhtml='http://www.w3.org/1999/xhtml'
    ET.register_namespace('',ns);ET.register_namespace('xhtml',xhtml)
    q=lambda n:'{'+ns+'}'+n
    def route(file):
        rel=file.relative_to(SITE)
        if rel.name=='index.html':
            parent=rel.parent.as_posix()
            return '/' if parent=='.' else '/'+parent+'/'
        return '/'+rel.as_posix().removesuffix('.html')
    pages={}
    aliases={}
    for file in sorted(SITE.rglob('*.html')):
        if file.relative_to(SITE).parts[0]=='assets':continue
        canonical=BASE+route(file)
        if canonical in pages:raise RuntimeError('Canonical route collision: '+canonical)
        pages[canonical]=file
        aliases[BASE+'/'+file.relative_to(SITE).as_posix()]=canonical
        aliases[canonical]=canonical
    def normalize(value):
        return aliases.get(value,value)
    sitemap=SITE/'sitemap.xml'
    previous=ET.parse(sitemap).getroot()
    lastmod={}
    for node in previous.findall(q('url')):
        loc=node.findtext(q('loc'))
        mod=node.findtext(q('lastmod'))
        if loc and mod:lastmod[normalize(loc)]=mod
    root=ET.Element(q('urlset'))
    indexable={}
    for canonical,file in pages.items():
        old=file.read_text(encoding='utf-8')
        soup=BeautifulSoup(old,'html.parser')
        if not soup.head:continue
        robots=' '.join(tag.get('content','') for tag in soup.head.find_all('meta',attrs={'name':re.compile(r'^(robots|googlebot)
    from migrate_domain import migrate
    migrate()
    mapping=public_map()
    if not mapping:raise RuntimeError('No numeric routes found; deploy only from source checkout')
    # Replace only site-relative or same-origin URL paths, never publisher URLs.
    keys=sorted((p.rstrip('/') for p in mapping),key=len,reverse=True)
    rx=re.compile(r'(?<![A-Za-z0-9_./-])(?P<origin>https://nexdo\.tech)?(?P<path>'+ '|'.join(map(re.escape,keys))+r')(?P<tail>/index\.html|/)?(?=$|[\s"\'<>?#),;])')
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
    sitemap_path=SITE/'sitemap.xml'
    ns='http://www.sitemaps.org/schemas/sitemap/0.9'; xhtml='http://www.w3.org/1999/xhtml'
    ET.register_namespace('',ns); ET.register_namespace('xhtml',xhtml)
    tree=ET.parse(sitemap_path); root=tree.getroot(); q=lambda n:'{'+ns+'}'+n
    existing={}
    for entry in list(root.findall(q('url'))):
        loc=entry.find(q('loc'))
        if loc is None or not loc.text:continue
        if loc.text in existing:root.remove(entry)
        else:existing[loc.text]=entry
    for old,new in mapping.items():
        if BASE+old in existing:raise RuntimeError('Old sitemap URL '+old)
        if BASE+new not in existing:
            entry=ET.SubElement(root,q('url'));ET.SubElement(entry,q('loc')).text=BASE+new;existing[BASE+new]=entry
        entry=existing[BASE+new]
        unlocalized=re.sub(r'^/(fr|ar)(?=/)', '', new)
        for link in list(entry.findall('{'+xhtml+'}link')):entry.remove(link)
        for lang,prefix in [('en',''),('fr','/fr'),('ar','/ar'),('x-default','')]:
            alt=prefix+unlocalized
            if (SITE/alt.strip('/')/'index.html').is_file():ET.SubElement(entry,'{'+xhtml+'}link',{'rel':'alternate','hreflang':lang,'href':BASE+alt})
    tree.write(sitemap_path,encoding='utf-8',xml_declaration=True)
    rebuild_canonical_sitemap()
    write_search_indexes(mapping)
    from first_paint import run as prepare_first_paint
    prepare_first_paint()
    from social_previews import run as prepare_social_previews
    prepare_social_previews(SITE)
    print('Sitemap includes every staged localized route:',len(mapping))
    print(f'SEO URL staging complete: {len(mapping)} localized routes; {len(rules)} permanent redirects')
    # Artifact for live smoke check; outside served site.
    (ROOT/'public-url-live-check.json').write_text(json.dumps(mapping),encoding='utf-8')
if __name__=='__main__':stage()
,re.I)}))
        if file.name in ('locker.html','404.html') or re.search(r'\bnoindex\b',robots,re.I) or soup.head.find('meta',attrs={'http-equiv':re.compile('^refresh
    from migrate_domain import migrate
    migrate()
    mapping=public_map()
    if not mapping:raise RuntimeError('No numeric routes found; deploy only from source checkout')
    # Replace only site-relative or same-origin URL paths, never publisher URLs.
    keys=sorted((p.rstrip('/') for p in mapping),key=len,reverse=True)
    rx=re.compile(r'(?<![A-Za-z0-9_./-])(?P<origin>https://nexdo\.tech)?(?P<path>'+ '|'.join(map(re.escape,keys))+r')(?P<tail>/index\.html|/)?(?=$|[\s"\'<>?#),;])')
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
    sitemap_path=SITE/'sitemap.xml'
    ns='http://www.sitemaps.org/schemas/sitemap/0.9'; xhtml='http://www.w3.org/1999/xhtml'
    ET.register_namespace('',ns); ET.register_namespace('xhtml',xhtml)
    tree=ET.parse(sitemap_path); root=tree.getroot(); q=lambda n:'{'+ns+'}'+n
    existing={}
    for entry in list(root.findall(q('url'))):
        loc=entry.find(q('loc'))
        if loc is None or not loc.text:continue
        if loc.text in existing:root.remove(entry)
        else:existing[loc.text]=entry
    for old,new in mapping.items():
        if BASE+old in existing:raise RuntimeError('Old sitemap URL '+old)
        if BASE+new not in existing:
            entry=ET.SubElement(root,q('url'));ET.SubElement(entry,q('loc')).text=BASE+new;existing[BASE+new]=entry
        entry=existing[BASE+new]
        unlocalized=re.sub(r'^/(fr|ar)(?=/)', '', new)
        for link in list(entry.findall('{'+xhtml+'}link')):entry.remove(link)
        for lang,prefix in [('en',''),('fr','/fr'),('ar','/ar'),('x-default','')]:
            alt=prefix+unlocalized
            if (SITE/alt.strip('/')/'index.html').is_file():ET.SubElement(entry,'{'+xhtml+'}link',{'rel':'alternate','hreflang':lang,'href':BASE+alt})
    tree.write(sitemap_path,encoding='utf-8',xml_declaration=True)
    write_search_indexes(mapping)
    from first_paint import run as prepare_first_paint
    prepare_first_paint()
    from social_previews import run as prepare_social_previews
    prepare_social_previews(SITE)
    print('Sitemap includes every staged localized route:',len(mapping))
    print(f'SEO URL staging complete: {len(mapping)} localized routes; {len(rules)} permanent redirects')
    # Artifact for live smoke check; outside served site.
    (ROOT/'public-url-live-check.json').write_text(json.dumps(mapping),encoding='utf-8')
if __name__=='__main__':stage()
,re.I)}):
            continue
        for node in soup.head.find_all('link',rel='canonical'):node.decompose()
        soup.head.append(soup.new_tag('link',attrs={'rel':'canonical','href':canonical}))
        for node in soup.head.find_all('meta',property='og:url'):node['content']=canonical
        for node in soup.head.find_all('link',rel='alternate',hreflang=True):
            if node.get('href'):node['href']=normalize(node['href'])
        # Normalize exact first-party URLs in structured data; preserve fragments.
        def normalize_json(value):
            if isinstance(value,str):
                prefix,sep,fragment=value.partition('#')
                return normalize(prefix)+(sep+fragment if sep else '')
            if isinstance(value,list):return [normalize_json(v) for v in value]
            if isinstance(value,dict):return {k:normalize_json(v) for k,v in value.items()}
            return value
        for node in soup.head.find_all('script',type='application/ld+json'):
            try:
                data=json.loads(node.string or node.get_text())
            except (TypeError,ValueError):continue
            revised=normalize_json(data)
            if revised!=data:node.string=json.dumps(revised,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
        indexable[canonical]=(file,soup)
        new=str(soup)
        if new!=old:file.write_text(new,encoding='utf-8')
    for canonical,(file,soup) in indexable.items():
        entry=ET.SubElement(root,q('url'))
        ET.SubElement(entry,q('loc')).text=canonical
        if canonical in lastmod:ET.SubElement(entry,q('lastmod')).text=lastmod[canonical]
        seen=set()
        for node in soup.head.find_all('link',rel='alternate',hreflang=True):
            href=node.get('href');lang=node.get('hreflang')
            if href in indexable and lang and lang not in seen:
                ET.SubElement(entry,'{'+xhtml+'}link',{'rel':'alternate','hreflang':lang,'href':href})
                seen.add(lang)
    assert len(indexable)>750,'Unexpectedly small canonical sitemap'
    assert not any(urlsplit(url).hostname!='nexdo.tech' or url.endswith('.html') for url in indexable)
    ET.ElementTree(root).write(sitemap,encoding='utf-8',xml_declaration=True)
    (SITE/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+BASE+'/sitemap.xml\n',encoding='utf-8')
    print(f'CANONICAL SITEMAP: {len(indexable)} indexable pages; {len(pages)-len(indexable)} excluded; apex only; no HTML redirects',flush=True)

def stage():
    from migrate_domain import migrate
    migrate()
    mapping=public_map()
    if not mapping:raise RuntimeError('No numeric routes found; deploy only from source checkout')
    # Replace only site-relative or same-origin URL paths, never publisher URLs.
    keys=sorted((p.rstrip('/') for p in mapping),key=len,reverse=True)
    rx=re.compile(r'(?<![A-Za-z0-9_./-])(?P<origin>https://nexdo\.tech)?(?P<path>'+ '|'.join(map(re.escape,keys))+r')(?P<tail>/index\.html|/)?(?=$|[\s"\'<>?#),;])')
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
    sitemap_path=SITE/'sitemap.xml'
    ns='http://www.sitemaps.org/schemas/sitemap/0.9'; xhtml='http://www.w3.org/1999/xhtml'
    ET.register_namespace('',ns); ET.register_namespace('xhtml',xhtml)
    tree=ET.parse(sitemap_path); root=tree.getroot(); q=lambda n:'{'+ns+'}'+n
    existing={}
    for entry in list(root.findall(q('url'))):
        loc=entry.find(q('loc'))
        if loc is None or not loc.text:continue
        if loc.text in existing:root.remove(entry)
        else:existing[loc.text]=entry
    for old,new in mapping.items():
        if BASE+old in existing:raise RuntimeError('Old sitemap URL '+old)
        if BASE+new not in existing:
            entry=ET.SubElement(root,q('url'));ET.SubElement(entry,q('loc')).text=BASE+new;existing[BASE+new]=entry
        entry=existing[BASE+new]
        unlocalized=re.sub(r'^/(fr|ar)(?=/)', '', new)
        for link in list(entry.findall('{'+xhtml+'}link')):entry.remove(link)
        for lang,prefix in [('en',''),('fr','/fr'),('ar','/ar'),('x-default','')]:
            alt=prefix+unlocalized
            if (SITE/alt.strip('/')/'index.html').is_file():ET.SubElement(entry,'{'+xhtml+'}link',{'rel':'alternate','hreflang':lang,'href':BASE+alt})
    tree.write(sitemap_path,encoding='utf-8',xml_declaration=True)
    write_search_indexes(mapping)
    from first_paint import run as prepare_first_paint
    prepare_first_paint()
    from social_previews import run as prepare_social_previews
    prepare_social_previews(SITE)
    print('Sitemap includes every staged localized route:',len(mapping))
    print(f'SEO URL staging complete: {len(mapping)} localized routes; {len(rules)} permanent redirects')
    # Artifact for live smoke check; outside served site.
    (ROOT/'public-url-live-check.json').write_text(json.dumps(mapping),encoding='utf-8')
if __name__=='__main__':stage()
