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
from incremental_cache import StageCache, script_version, text_sha256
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
def official_image(a):
    image=a.get('image','')
    parsed=urlparse(image)
    if parsed.scheme!='https':return False
    host=parsed.hostname
    source=a.get('source_type')
    if source=='mozilla_addon':
        return host=='addons.mozilla.org' and '/addon_icons/' in parsed.path
    if source=='google_play':
        return host in ('play-lh.googleusercontent.com','lh3.googleusercontent.com') or (
            a.get('image_kind')=='third_party_app_artwork' and host in ('image.winudf.com','image.apkpure.com','static.apkpure.com')
            and urlparse(a.get('image_source_url','')).hostname in ('apkpure.com','www.apkpure.com'))
    if source in ('apple_search','apple_chart'):
        return bool(host and host.endswith('.mzstatic.com'))
    if source=='hf_space':return host=='huggingface.co'
    if source=='mcp_registry':return host in ('raw.githubusercontent.com','avatars.githubusercontent.com')
    return False

def repair_store_images():
    """Restore exact app identities from historical discovery, not shared placeholder URLs."""
    from verticals import rebuild
    from independent_sources import fetch,structured,apkpure_icon
    state=ROOT/'auto_agent/state'
    repaired=0;unresolved=[]
    for kind in ('browser-extensions','tv-apps','ai-tools','mcp'):
        path=state/(kind+'-published.json')
        if not path.exists():continue
        rows=json.loads(path.read_text(encoding='utf-8'))
        originals={}
        for queue in sorted(state.glob(kind+'-*.json')):
            if not re.fullmatch(re.escape(kind)+r'-\d{4}-\d{2}-\d{2}\.json',queue.name):continue
            data=json.loads(queue.read_text(encoding='utf-8'))
            for row in data.get('queue',[]):
                if official_image(row):originals[(row['id'],row.get('source_type'))]=row
        changed=0
        for a in rows:
            source=a.get('source_type')
            if source not in ('mozilla_addon','google_play','apple_search','apple_chart','hf_space','mcp_registry'):continue
            if official_image(a):continue
            row=originals.get((a['id'],source))
            if row:
                a['image']=row['image']
                a['image_kind']=row.get('image_kind','official_app_artwork')
                if row.get('image_source_url'):a['image_source_url']=row['image_source_url']
            else:
                try:
                    if source=='mozilla_addon' and a['id'].startswith('amo-'):
                        ident=a['id'][4:]
                        d=get('https://addons.mozilla.org/api/v5/addons/addon/'+quote(ident,safe='')+'/')
                        if str(d.get('id'))==ident:
                            a['image']=d.get('icon_url','')
                            a['image_kind']='official_app_artwork'
                    elif source=='google_play' and a['id'].startswith('play-'):
                        package=a['id'][5:]
                        url='https://play.google.com/store/apps/details?'+urlencode({'id':package,'hl':'en-US','gl':'US'})
                        for d in structured(BeautifulSoup(fetch(url),'html.parser')):
                            image=d.get('image') or ''
                            if isinstance(image,list):image=image[0] if image else ''
                            if isinstance(image,dict):image=image.get('url','')
                            if isinstance(image,str) and urlparse(image).hostname in ('play-lh.googleusercontent.com','lh3.googleusercontent.com'):
                                a['image']=image;a['image_kind']='official_app_artwork';break
                        if not official_image(a):
                            fallback=apkpure_icon(package)
                            if fallback:
                                a['image']=fallback['image'];a['image_kind']='third_party_app_artwork';a['image_source_url']=fallback['source_url']
                    elif source in ('apple_search','apple_chart') and a['id'].startswith('apple-'):
                        from verticals import apple_lookup
                        ident=a['id'][6:]
                        for d in apple_lookup([ident]):
                            if str(d.get('trackId'))==ident:
                                a['image']=d.get('artworkUrl512') or d.get('artworkUrl100') or ''
                                a['image_kind']='official_app_artwork';break
                except Exception as exc:print('WARN artwork recovery',a['id'],type(exc).__name__,flush=True)
            if official_image(a):
                changed+=1
                a.pop('owner_avatar',None)
                a.pop('metadata_checked',None)
            else:
                unresolved.append(a['id'])
        if changed:
            path.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
            rebuild(kind)
        repaired+=changed
        print('STORE ARTWORK',kind,'restored',changed,flush=True)
    print('STORE ARTWORK TOTAL',repaired,'unresolved',len(unresolved),flush=True)
    if unresolved:print('::warning::Artwork not recovered: '+', '.join(unresolved),flush=True)

def refresh():
    repair_store_images()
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
            elif a.get('source_type') in ('github_project','github_web') and urlparse(source).hostname in ('github.com','www.github.com'):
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
    records_sig=text_sha256(json.dumps({f'{k[0]}:{k[1]}':(r.get('image',''),r.get('image_kind',''),r.get('name','')) for k,r in sorted(records.items())},ensure_ascii=False,sort_keys=True)+'|'+json.dumps(mapping,sort_keys=True))
    cache=StageCache('extra_logos_html',script_version(Path(__file__),records_sig))
    valid_keys=set()
    for f in sorted(SITE.rglob('*.html')):
        rel=f.relative_to(SITE).as_posix()
        valid_keys.add(rel)
        old=f.read_text(encoding='utf-8')
        digest=text_sha256(old)
        hit,_=cache.match(rel,digest)
        if hit and not mapping:continue
        new=old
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
        if new!=old:
            f.write_text(new,encoding='utf-8')
            cache.update(rel,text_sha256(new))
        else:
            cache.update(rel,digest)
    cache.prune(valid_keys)
    cache.save()
    print('LOGO METADATA:',len(records),'apps;',missing,'without separately documented website')
if __name__=='__main__':refresh()
