"""Refresh official website and logo metadata for new catalog verticals.
Repository homepage is publisher-declared; owner avatars are explicitly fallbacks.
No arbitrary website fetching or guessed store destinations.
"""
import json,re
from pathlib import Path
from urllib.parse import urlparse,quote,urlencode
from urllib.request import Request,urlopen
from bs4 import BeautifulSoup
import os
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
KINDS=('wordpress-plugins','ai-tools','mcp','browser-extensions','tv-apps')
def get(url):
    headers={'User-Agent':'NEXDO-Catalog/1.0','Accept':'application/json'}
    if urlparse(url).hostname=='api.github.com' and os.getenv('GH_TOKEN'):headers['Authorization']='Bearer '+os.environ['GH_TOKEN']
    with urlopen(Request(url,headers=headers),timeout=12) as r:return json.load(r)
def website(u):
    if not isinstance(u,str):return ''
    u=u.strip()
    if u and '://' not in u:u='https://'+u
    p=urlparse(u)
    if p.scheme!='https' or not p.hostname or p.username or p.password or p.hostname in ('github.com','wordpress.org','nexdo.tech','get.nexdo.tech','localhost') or '.' not in p.hostname:return ''
    if re.fullmatch(r'[0-9.]+',p.hostname) or p.hostname.endswith(('.local','.internal')):return ''
    return u
def icon(u):
    return 'https://www.google.com/s2/favicons?domain='+quote(urlparse(u).hostname,safe='')+'&sz=256'
def refresh():
    mapping={};records={};missing=0
    for kind in KINDS:
        path=ROOT/'auto_agent/state'/(kind+'-published.json')
        if not path.exists():continue
        rows=json.loads(path.read_text())
        for a in rows:
            old=a.get('image','');source=a.get('source_url') or a.get('url','')
            if kind=='wordpress-plugins':
                if not a.get('homepage'):
                    try:
                        p=get('https://api.wordpress.org/plugins/info/1.2/?'+urlencode({'action':'plugin_information','request[slug]':a['slug']}))
                        a['homepage']=website(p.get('homepage'))
                    except Exception as e:print('WARN WP metadata',a['slug'],str(e)[:90])
                a['image_kind']='official_plugin_icon'
            else:
                bits=urlparse(source).path.strip('/').split('/')
                if len(bits)<2:continue
                full='/'.join(bits[:2])
                if a.get('image_kind') not in ('publisher_avatar','publisher_website_icon') or not a.get('metadata_checked'):
                    try:
                        p=get('https://api.github.com/repos/'+full)
                        a['homepage']=website(p.get('homepage'))
                        a['owner_avatar']=(p.get('owner') or {}).get('avatar_url','')
                        a['metadata_checked']=True
                    except Exception as e:print('WARN repo metadata',full,str(e)[:90])
                home=website(a.get('homepage'))
                avatar=a.get('owner_avatar') or (old if urlparse(old).hostname=='avatars.githubusercontent.com' else '')
                if home:
                    a['image']=icon(home);a['image_kind']='publisher_website_icon'
                elif urlparse(avatar).hostname=='avatars.githubusercontent.com':
                    a['image']=avatar;a['image_kind']='publisher_avatar'
                else:
                    a['image']='https://github.com/'+bits[0]+'.png?size=256';a['image_kind']='publisher_avatar'
            if not website(a.get('homepage')):missing+=1
            if old and old!=a.get('image'):mapping[old]=a['image']
            records[(kind,a['slug'])]=a
        path.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    for f in SITE.rglob('*.html'):
        old=f.read_text(encoding='utf-8');new=old
        for before,after in mapping.items():
            if before in new:new=new.replace(before,after.replace('&','&amp;'))
        parts=f.relative_to(SITE).parts
        key=(parts[-4],parts[-2]) if len(parts)>=4 else None
        if key in records:
            soup=BeautifulSoup(new,'html.parser');area=soup.select_one('.v-detail')
            if area:
                area['data-nexdo-logo-only']='1'
                img=area.select_one('.v-detail-image img')
                if img:
                    r=records[key];img['src']=r['image'];img['alt']=r['name']+' — '+r['image_kind'].replace('_',' ')
                new=str(soup)
        if new!=old:f.write_text(new,encoding='utf-8')
    print('LOGO METADATA:',len(records),'apps;',missing,'without separately documented website')
if __name__=='__main__':refresh()
