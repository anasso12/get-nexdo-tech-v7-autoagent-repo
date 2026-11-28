"""Additional catalog discovery, with canonical validation in the existing publisher.
Discovery providers do not override licensing, artwork, platform, or quality rules.
"""
import json,re
from urllib.parse import urlencode,urlparse,parse_qs
from bs4 import BeautifulSoup
from independent_sources import fetch,structured

def read_json(url):
    return json.loads(fetch(url))

def run(name, fn):
    try:
        rows=list(fn())
        print('SOURCE',name,'candidates',len(rows),flush=True)
        return rows
    except Exception as exc:
        print('SOURCE FAILED',name,type(exc).__name__,str(exc)[:180],flush=True)
        return []

def github_repo(url):
    p=urlparse(str(url or ''))
    if p.scheme!='https' or p.hostname!='github.com':return ''
    bits=p.path.strip('/').split('/')
    if len(bits)<2 or not all(re.fullmatch(r'[\w.-]+',x) for x in bits[:2]):return ''
    return '/'.join(bits[:2]).removesuffix('.git')

PC_TERMS=('password','privacy','vpn','notes','calendar','task','office','photo','video','audio','drawing','file manager','backup','desktop','terminal','developer','editor','database')
def homebrew():
    for row in read_json('https://formulae.brew.sh/api/cask.json'):
        if row.get('disabled') or row.get('deprecated'):continue
        if not any(t in str(row.get('desc','')).lower() for t in PC_TERMS):continue
        repo=github_repo(row.get('homepage')) or github_repo(row.get('url'))
        if repo:yield repo

def aur():
    for term in PC_TERMS:
        try:
            rows=read_json('https://aur.archlinux.org/rpc/v5/search/'+__import__('urllib.parse',fromlist=['quote']).quote(term)+'?by=name-desc').get('results',[])
            for row in sorted(rows,key=lambda x:x.get('NumVotes',0),reverse=True)[:25]:
                repo=github_repo(row.get('URL'))
                if repo:yield repo
        except Exception as exc:print('SOURCE FAILED AUR',term,str(exc)[:140],flush=True)

def scoop():
    import agent as a
    data=a.getjson('https://api.github.com/repos/ScoopInstaller/Extras/git/trees/master?recursive=1')
    files=[row['path'] for row in data.get('tree',[]) if re.fullmatch(r'bucket/[\w.-]+\.json',row.get('path',''))]
    # Rotate the bounded manifest sample each day so the full catalog is eventually explored.
    if not files:return
    start=sum(ord(c)*i for i,c in enumerate(a.DATE,1))%len(files)
    for path in (files[start:]+files[:start])[:45]:
        try:
            row=read_json('https://raw.githubusercontent.com/ScoopInstaller/Extras/master/'+path)
            if not any(t in str(row.get('description','')).lower() for t in PC_TERMS):continue
            repo=github_repo(row.get('homepage'))
            if repo:yield repo
        except Exception as exc:print('SOURCE FAILED Scoop',path,str(exc)[:100],flush=True)

def pc_repositories():
    seen=set()
    for name,fn in [('Homebrew Casks',homebrew),('Arch AUR',aur),('Scoop Extras',scoop)]:
        count=0
        for repo in run(name,fn):
            if repo.lower() in seen:continue
            seen.add(repo.lower())
            yield name,repo
            count+=1
            if count>=80:break

def package_ids(url,host):
    soup=BeautifulSoup(fetch(url),'html.parser')
    for a in soup.select('a[href]'):
        p=urlparse(a['href'])
        if p.hostname and p.hostname not in host:continue
        for part in reversed(p.path.strip('/').split('/')):
            if re.fullmatch(r'[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+',part) and not part.endswith(('.html','.php')):
                yield part
                break

def android_seeds(kind):
    terms=('AI chatbot','AI assistant','AI voice assistant') if kind=='mobile' else ('puzzle game','racing game','arcade game') if kind=='games' else ('android tv games','tv racing games','tv arcade games') if kind=='tv-games' else ('android tv','google tv','tv media player')
    for label,base,hosts in [
        ('F-Droid','https://search.f-droid.org/?',{'f-droid.org','search.f-droid.org','www.f-droid.org'}),
        ('AppBrain','https://www.appbrain.com/search?',{'appbrain.com','www.appbrain.com'})]:
        found=set()
        for term in terms:
            for ident in run(label+' '+term,lambda:package_ids(base+urlencode({'q':term}),hosts)):
                if ident not in found:
                    found.add(ident)
                    yield label,ident
                if len(found)>=45:break
            if len(found)>=45:break

def android_candidates(existing,kind='mobile',tv=False):
    import verticals as v
    from independent_sources import apkpure_icon
    seen=set(existing);out=[];tv_ids=set()
    if tv:
        page='https://play.google.com/store/'+('games' if kind=='games' else 'apps')+'?device=tv&hl=en-US'
        try:
            for a in BeautifulSoup(fetch(page),'html.parser').select('a[href*="/store/apps/details?"]'):
                tv_ids.add(parse_qs(urlparse(a['href']).query).get('id',[''])[0])
        except Exception as exc:
            print('SOURCE FAILED TV compatibility',str(exc)[:140],flush=True);return []
    for source,ident in android_seeds('tv-games' if tv and kind=='games' else 'tv-apps' if tv else kind):
        aid='play-'+ident
        if aid in seen or (tv and ident not in tv_ids):continue
        seen.add(aid)
        try:
            url='https://play.google.com/store/apps/details?'+urlencode({'id':ident,'hl':'en-US','gl':'US'})
            d=next(structured(BeautifulSoup(fetch(url),'html.parser')),{})
            name=str(d.get('name') or '').strip()
            desc=BeautifulSoup(str(d.get('description') or ''),'html.parser').get_text(' ',strip=True)
            cat=str(d.get('applicationCategory') or '')
            if not cat or bool(re.search('game',cat,re.I))!=(kind=='games'):continue
            if kind=='mobile' and not (v.AI_TITLE.search(name) or v.CHAT_TITLE.search(name)):continue
            if not name or len(desc)<70 or v.BLOCK.search(name+' '+desc[:500]):continue
            if re.search(r'pirat|crack|free paid|unlicensed|iptv.*(?:playlist|m3u)',name+' '+desc,re.I):continue
            if re.search(r'mature|adult|18\+|17\+',str(d.get('contentRating')),re.I):continue
            offers=d.get('offers') or []
            if isinstance(offers,dict):offers=[offers]
            if not any(str(o.get('price')) in ('0','0.0','0.00') for o in offers if isinstance(o,dict)):continue
            im=d.get('image') or ''
            if isinstance(im,list):im=im[0] if im else ''
            if isinstance(im,dict):im=im.get('url','')
            fallback=None
            if not isinstance(im,str) or urlparse(im).scheme!='https' or urlparse(im).hostname not in ('play-lh.googleusercontent.com','lh3.googleusercontent.com'):
                fallback=apkpure_icon(ident)
                if not fallback:continue
                im=fallback['image']
            author=d.get('author') or {}
            publisher=author.get('name','') if isinstance(author,dict) else str(author)
            row=dict(id=aid,slug=v.slug(name)+'-'+v.slug(ident),name=name[:85],description=desc[:1800],publisher=publisher[:110],platform='Android TV' if tv else 'Android',source='Google Play',source_url=url,url=url,source_type='google_play',image=im,image_kind='third_party_app_artwork' if fallback else 'official_app_artwork',category=cat,kind=kind,discovered_at=v.DATE,score=73,tv_verified=tv,discovery_source=source,platform_links={'android':url})
            if fallback:row['image_source_url']=fallback['source_url']
            if tv:row['compatibility_source']=page
            if kind=='games':row['daily_group']='tv' if tv else 'mobile'
            out.append(row)
            if len(out)>=30:break
        except Exception as exc:print('SOURCE FAILED',source,ident,str(exc)[:140],flush=True)
    return out

def npm_repositories():
    for term in ('keywords:mcp-server','model context protocol'):
        rows=run('npm '+term,lambda:read_json('https://registry.npmjs.org/-/v1/search?'+urlencode({'text':term,'size':100})).get('objects',[]))
        for row in rows:
            repo=github_repo((row.get('package',{}).get('links') or {}).get('repository'))
            if repo:yield repo

def wordpress_slug(url):
    p=urlparse(str(url or ''))
    if p.scheme!='https' or p.hostname not in ('wordpress.org','www.wordpress.org'):return ''
    m=re.fullmatch(r'/plugins/([a-z0-9-]+)/?',p.path)
    return m.group(1) if m else ''

def wordpress_seeds():
    import verticals as v
    terms=('wordpress-plugin','woocommerce-plugin','wordpress-security','wordpress-seo')
    for provider in ('GitHub','GitLab'):
        seen=set()
        for term in terms:
            try:
                if provider=='GitHub':
                    rows=v.jget('https://api.github.com/search/repositories?'+urlencode({'q':'topic:'+term+' archived:false fork:false','sort':'updated','per_page':50}),v.GHHEAD).get('items',[])
                    urls=[x.get('homepage') for x in rows]
                else:
                    rows=read_json('https://gitlab.com/api/v4/projects?'+urlencode({'search':term,'simple':'true','archived':'false','per_page':50}))
                    # Only explicitly linked directory identities; no name/slug inference.
                    urls=[u for x in rows for u in re.findall(r'https://wordpress\.org/plugins/[a-z0-9-]+/?',str(x.get('description') or ''))]
                for url in urls:
                    slug=wordpress_slug(url)
                    if slug and slug not in seen:
                        seen.add(slug)
                        yield provider,slug
            except Exception as exc:print('SOURCE FAILED WordPress',provider,term,str(exc)[:140],flush=True)
        print('SOURCE WordPress',provider,'explicit directory identities',len(seen),flush=True)
