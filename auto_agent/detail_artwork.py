#!/usr/bin/env python3
"""Restore app-specific, source-grounded artwork to every app detail page.

Never use the shared illustrative preview or fallback tiles. An official
publisher website icon is used for legacy PC entries lacking an actual logo.
Original App Store artwork is preserved for Apple apps.
"""
from pathlib import Path
from urllib.parse import urlparse,quote
from bs4 import BeautifulSoup
import re
from incremental_cache import StageCache, file_sha256, script_version

SITE=Path(__file__).resolve().parents[1]/'site'
BLOCKED={'github.com','gitlab.com','sourceforge.net','bitbucket.org','itch.io',
         'apps.apple.com','itunes.apple.com','raw.githubusercontent.com'}
def official_icon(url):
    try:
        p=urlparse(url)
        host=(p.hostname or '').lower()
        if p.scheme!='https' or not host or host in BLOCKED or host.endswith('.github.com'):
            return None
        return 'https://www.google.com/s2/favicons?domain='+quote(host,safe='')+'&sz=256'
    except ValueError:return None

def update_pc(path):
    old=path.read_text(encoding='utf-8')
    soup=BeautifulSoup(old,'html.parser')
    hero=soup.select_one('.detail-hero')
    media=hero.select_one('.detail-media') if hero else None
    img=media.select_one('img') if media else None
    if not hero or not media or not img:return False
    name=(hero.select_one('h1').get_text(' ',strip=True).split('Download')[0].strip() if hero.select_one('h1') else path.parent.name)
    official=hero.select_one('.detail-buttons a.back-link[href]')
    previous=img.get('src','')
    # Keep publisher-hosted logo files only, not app screenshots.
    confirmed=('raw.githubusercontent.com' in previous and
               bool(re.search(r'logo|brand|icon',previous,re.I)))
    url=previous if confirmed else official_icon(official.get('href','')) if official else None
    if not url:
        # No reliable source available: retain the app-specific image but remove
        # generic preview fallback; do not pretend it is a verified logo.
        url=previous if previous and '/assets/previews/' not in previous else ''
    if url:
        img['src']=url
        img['alt']=name+' — '+('publisher logo' if confirmed else 'publisher website icon' if 's2/favicons' in url else 'application image')
        img['decoding']='async'
        img['loading']='eager'
        img.attrs.pop('onerror',None);img.attrs.pop('data-fallback',None)
        img.attrs.pop('width',None);img.attrs.pop('height',None)
    else:
        img.decompose()
    for p in media.find_all('small'):p.decompose()
    media['class']=['detail-media','nexdo-app-detail-art']
    # Visually order media first; DOM order ensures consistent RTL handling.
    if hero.contents and hero.contents[0] is not media:
        media.extract();hero.insert(0,media)
    new=str(soup)
    if new!=old:path.write_text(new,encoding='utf-8');return True
    return False

def update_mobile(path):
    old=path.read_text(encoding='utf-8');soup=BeautifulSoup(old,'html.parser')
    section=soup.select_one('.v-detail')
    img=section.select_one('.v-detail-image img') if section else None
    if not img:return False
    name=section.select_one('h1')
    if name:
        img['alt']=name.get_text(' ',strip=True)+' — official app artwork or original publisher image'
    img.attrs.pop('onerror',None)
    img.attrs.pop('data-fallback',None)
    img['loading']='eager'
    new=str(soup)
    if new!=old:path.write_text(new,encoding='utf-8');return True
    return False

def run(paths=None):
    a=b=0
    cache=StageCache('detail_artwork',script_version(Path(__file__)))
    targets=sorted(paths) if paths is not None else sorted(SITE.glob('**/apps/*/index.html'))
    valid_keys=set()
    for p in targets:
        rel=p.relative_to(SITE).as_posix()
        valid_keys.add(rel)
        digest=file_sha256(p)
        hit,_=cache.match(rel,digest)
        if hit:continue
        if '/mobile/' in str(p) or '/games/' in str(p):
            changed=update_mobile(p)
            b+=changed
        else:
            changed=update_pc(p)
            a+=changed
        cache.update(rel,file_sha256(p) if changed else digest)
    if paths is None:cache.prune(valid_keys)
    cache.save()
    print(f'APP DETAIL ARTWORK UPDATED: {a} PC detail pages, {b} mobile/game detail pages')

if __name__=='__main__':run()
