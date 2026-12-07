#!/usr/bin/env python3
"""Build contextual Related Apps sections on every PC, Mobile and Games app page.

Purely internal, source-grounded links; no external download controls. Uses
existing app detail pictures, category breadcrumbs, and vertical catalog tags.
Safe to re-run after any daily publisher generation.
"""
from pathlib import Path
from bs4 import BeautifulSoup
from collections import defaultdict
from urllib.parse import urlparse
import json,re
from incremental_cache import StageCache, script_version, text_sha256

SITE=Path(__file__).resolve().parents[1]/'site'
LANGS=('en','fr','ar')
WORDS={
 'en':{'pc':'Related PC tools','mobile':'Related mobile apps','games':'Related games'},
 'fr':{'pc':'Logiciels PC similaires','mobile':'Applications mobiles similaires','games':'Jeux similaires'},
 'ar':{'pc':'برامج كمبيوتر مشابهة','mobile':'تطبيقات هاتف مشابهة','games':'ألعاب مشابهة'}
}
EXTRA=('wordpress-plugins','ai-tools','mcp','browser-extensions','tv-apps')
for lang in LANGS:
    for k in EXTRA:WORDS[lang][k]={'en':'Related tools','fr':'Outils similaires','ar':'أدوات مشابهة'}[lang]
def part(file):
    seg=file.relative_to(SITE).parts
    locale=seg[0] if seg[0] in ('fr','ar') else 'en'
    fields=seg[1:] if locale!='en' else seg
    if not fields or fields[-1]!='index.html':return None
    if len(fields)==3 and fields[0]=='apps':
        kind='pc'
    elif len(fields)==4 and fields[0] in ('mobile','games',*EXTRA) and fields[1]=='apps':
        kind=fields[0]
    else:
        return None
    return locale,kind

def catalog_categories(locale,kind):
    folder=SITE/(locale if locale!='en' else '')
    listing=folder/('index.html' if kind=='pc' else kind+'/index.html')
    tags={}
    if not listing.exists():return tags
    soup=BeautifulSoup(listing.read_text(encoding='utf-8'),'html.parser')
    for card in soup.select('.flip-card[data-card],.v-card'):
        link=card.select_one('a.app-detail-link[href], .v-card-intro h2 a[href], h2 a[href], a.v-image[href]')
        if not link:continue
        path=urlparse(link.get('href','')).path.rstrip('/')
        tag=card.get('data-cat')
        if not tag:
            label=card.select_one('.v-card-meta span')
            tag=label.get_text(' ',strip=True) if label else kind
        tags[path]=tag.casefold().strip()
    return tags

def metadata(file,locale,kind,tags,meta_cache=None):
    raw=file.read_text(encoding='utf-8')
    rel=file.relative_to(SITE).as_posix()
    digest=text_sha256(raw)
    if meta_cache is not None:
        hit,cached=meta_cache.match(rel,digest+'|'+tags.get('/'+rel.removesuffix('index.html').rstrip('/'),kind))
        if hit and isinstance(cached,dict):
            return dict(cached,file=file,locale=locale,kind=kind)
    soup=BeautifulSoup(raw,'html.parser')
    area=soup.select_one('.detail-hero,.v-detail')
    if not area:
        if meta_cache is not None:meta_cache.update(rel,digest,None)
        return None
    heading=area.select_one('h1')
    if not heading:
        if meta_cache is not None:meta_cache.update(rel,digest,None)
        return None
    name=heading.get_text(' ',strip=True)
    if kind=='pc':
        name=re.split(r'(?:Download|Télécharger|تحميل)',name,maxsplit=1)[0].strip() or name
        image=area.select_one('.detail-media > img')
        breadcrumbs=soup.select('.detail-crumbs a[href$=".html"]')
        breadcrumb=breadcrumbs[-1] if breadcrumbs else None
        cat=breadcrumb.get('href','') if breadcrumb else ''
        description=area.select_one('.detail-lead')
    else:
        image=area.select_one('.v-detail-image > img')
        description=area.select_one('.v-lead')
        cat=''
    if not image or not image.get('src'):
        if meta_cache is not None:meta_cache.update(rel,digest,None)
        return None
    path='/'+file.relative_to(SITE).as_posix().removesuffix('index.html')
    path=path.replace('//','/')
    cat=cat.casefold() if cat else tags.get(path.rstrip('/'),kind)
    payload=dict(name=name,href=path,image=image['src'],category=cat,
                 desc=description.get_text(' ',strip=True) if description else '')
    if meta_cache is not None:
        meta_cache.update(rel,digest+'|'+tags.get('/'+rel.removesuffix('index.html').rstrip('/'),kind),payload)
    return dict(payload,file=file,locale=locale,kind=kind)

def build_section(soup,app,choices,ratings=None):
    section=soup.new_tag('section')
    section['class']=['detail-related' if app['kind']=='pc' else 'v-related']
    section['data-related-apps']='v2'
    title=soup.new_tag('h2')
    title.string=WORDS[app['locale']][app['kind']]
    grid=soup.new_tag('div')
    grid['class']=['detail-related-grid' if app['kind']=='pc' else 'v-related-grid']
    if ratings is None:
        from catalog_reviews import read_cache
        ratings=read_cache().get('ratings',{})
    for item in choices:
        anchor=soup.new_tag('a',href=item['href'])
        anchor['class']=['detail-related-card' if app['kind']=='pc' else 'v-related-card']
        img=soup.new_tag('img',src=item['image'])
        img['alt']=item['name']+' app logo'
        img['loading']='lazy';img['decoding']='async'
        img['referrerpolicy']='no-referrer'
        name=soup.new_tag('strong');name.string=item['name']
        anchor.append(img);anchor.append(name)
        if item['desc']:
            excerpt=soup.new_tag('span')
            excerpt.string=item['desc'][:105]
            anchor.append(excerpt)
        from catalog_reviews import badge
        anchor.append(badge(soup,item['href'],app['locale'],ratings))
        grid.append(anchor)
    section.append(title);section.append(grid)
    return section

def run(paths=None):
    target_rels={p.relative_to(SITE).as_posix() for p in paths} if paths is not None else None
    if target_rels is not None and not any('/apps/' in '/'+rel for rel in target_rels):
        print('RELATED APPS: 0 changed detail pages')
        return
    from catalog_reviews import read_cache
    ratings=read_cache().get('ratings',{})
    ver=script_version(Path(__file__))
    meta_cache=StageCache('related_meta',ver)
    out_cache=StageCache('related_out',ver)
    apps=[];groups=defaultdict(list);cats={}
    for locale in LANGS:
        for kind in ('pc','mobile','games',*EXTRA):
            cats[(locale,kind)]=catalog_categories(locale,kind)
    valid_meta=set()
    for file in sorted(SITE.glob('**/apps/*/index.html')):
        valid_meta.add(file.relative_to(SITE).as_posix())
        key=part(file)
        if not key:continue
        app=metadata(file,*key,cats[key],meta_cache)
        if not app:continue
        apps.append(app);groups[key].append(app)
    meta_cache.prune(valid_meta)
    meta_cache.save()
    updated=0;not_enough=0
    for app in apps:
        rel=app['file'].relative_to(SITE).as_posix()
        if target_rels is not None and rel not in target_rels:
            continue
        candidates=[x for x in groups[(app['locale'],app['kind'])] if x['href']!=app['href']]
        preferred=[x for x in candidates if x['category']==app['category']]
        if len(preferred)<4:
            preferred += [x for x in candidates if x not in preferred]
        choices=preferred[:4]
        if not choices:
            not_enough+=1
            continue
        file=app['file'];old=file.read_text(encoding='utf-8')
        choice_sig=text_sha256(json.dumps([(c['href'],c['name'],c['image'],c['desc'][:105],ratings.get(c['href'].lstrip('/'))) for c in choices],ensure_ascii=False))
        in_sig=text_sha256(old)+'|'+choice_sig
        hit,_=out_cache.match(rel,in_sig)
        if hit:continue
        soup=BeautifulSoup(old,'html.parser')
        # Replace legacy incomplete PC and all prior generated related sections.
        for section in soup.select('section.detail-related,section.v-related,section.game-related,section.related-apps,section.related-games'):
            section.decompose()
        related=build_section(soup,app,choices,ratings)
        main=soup.select_one('main')
        if not main:continue
        primary=main.select_one('.nexdo-detail-primary')
        if primary:
            primary.append(related)
        elif app['kind']!='pc':
            article=main.select_one('.v-article')
            if article:article.insert_after(related)
            else:main.append(related)
        else:
            main.append(related)
        new=str(soup)
        if new!=old:
            file.write_text(new,encoding='utf-8');updated+=1
            out_cache.update(rel,text_sha256(new)+'|'+choice_sig)
        else:
            out_cache.update(rel,in_sig)
    if target_rels is None:out_cache.prune(valid_meta)
    out_cache.save()
    print(f'RELATED APPS: {updated}/{len(apps)} detail pages enriched; {not_enough} without peers')
if __name__=='__main__':run()
