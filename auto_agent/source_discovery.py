"""Additional catalog discovery, with canonical validation in the existing publisher.
Discovery providers do not override licensing, artwork, platform, or quality rules.
"""
import json,re,os
from pathlib import Path
from datetime import datetime,timezone
from urllib.error import HTTPError
from urllib.request import Request,urlopen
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

def appbrain_seeds(kind,terms):
    """Use the documented search API, not the protected HTML website.
    One ten-result request per category per UTC day; persist only package IDs.
    Never log the authenticated URL or response body.
    """
    key=os.environ.get('APPBRAIN_API_KEY','').strip()
    if not key:
        print('SOURCE SKIPPED AppBrain: APPBRAIN_API_KEY not configured',flush=True)
        return []
    today=datetime.now(timezone.utc).date()
    path=Path(__file__).resolve().parent/'state'/('appbrain-'+today.strftime('%Y-%m')+'.json')
    try:
        cache=json.loads(path.read_text()) if path.exists() else {}
        if not isinstance(cache,dict):raise ValueError()
    except (OSError,ValueError):
        print('SOURCE SKIPPED AppBrain: cannot read usage ledger safely',flush=True)
        return []
    slot=today.isoformat()+'|'+kind
    if slot in cache:
        return cache[slot].get('packages',[])
    # Four category slots per day, maximum 496 estimated credits in 31 days.
    # Charge attempted calls conservatively, even when the service errors.
    if len(cache)*4+4>500:
        print('SOURCE SKIPPED AppBrain: monthly local credit cap reached',flush=True)
        return []
    if any(k.startswith(today.isoformat()+'|') and row.get('status') in ('HTTP 401','HTTP 403','HTTP 429') for k,row in cache.items()):
        print('SOURCE SKIPPED AppBrain: auth or rate limit already reported today',flush=True)
        return []
    def save():
        path.parent.mkdir(parents=True,exist_ok=True)
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(cache,indent=2),encoding='utf-8')
        tmp.replace(path)
    cache[slot]={'packages':[],'status':'attempted'}
    save()
    params={'apikey':key,'query':terms[(today.day-1)%len(terms)],'platform':'ANDROID','limit':10,'offset':((today.day-1)//len(terms))*10}
    url='https://api.appbrain.com/v2/info/search?'+urlencode(params)
    try:
        req=Request(url,headers={'Accept':'application/json','User-Agent':'NEXDO-Catalog/1.0'})
        with urlopen(req,timeout=20) as response:
            payload=json.load(response)
        ids=list(dict.fromkeys(row['package'] for row in payload.get('apps',[]) if isinstance(row,dict) and re.fullmatch(r'[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+',str(row.get('package','')))))
        cache[slot]={'packages':ids[:10],'status':'ok'}
        print('SOURCE AppBrain API',kind,'package candidates',len(ids),flush=True)
    except HTTPError as exc:
        cache[slot]['status']='HTTP '+str(exc.code)
        print('SOURCE FAILED AppBrain API',kind,'HTTP',exc.code,flush=True)
    except Exception as exc:
        cache[slot]['status']=type(exc).__name__
        print('SOURCE FAILED AppBrain API',kind,type(exc).__name__,flush=True)
    save()
    return cache[slot]['packages']

def android_seeds(kind):
    terms=('AI chatbot','AI assistant','AI voice assistant') if kind=='mobile' else ('puzzle game','racing game','arcade game') if kind=='games' else ('android tv games','tv racing games','tv arcade games') if kind=='tv-games' else ('android tv','google tv','tv media player')
    found=set()
    for ident in appbrain_seeds(kind,terms):
        found.add(ident)
        yield 'AppBrain API',ident
    for term in terms:
        for ident in run('F-Droid '+term,lambda:package_ids('https://search.f-droid.org/?'+urlencode({'q':term}),{'f-droid.org','search.f-droid.org','www.f-droid.org'})):
            if ident not in found:
                found.add(ident)
                yield 'F-Droid',ident
            if len(found)>=45:break
        if len(found)>=45:break

def android_candidates(existing,kind='mobile',tv=False):
    import verticals as v
    from independent_sources import apkpure_icon
    seen=set(existing);out=[];tv_ids=set()
    if tv and kind=='games':
        # Directly verify every AppBrain/F-Droid lead on its actual Google Play listing.
        # The small TV landing collection is not an exhaustive compatibility list.
        from independent_sources import play_candidates
        leads={}
        for source,ident in android_seeds('tv-games'):
            leads.setdefault(source,[]).append(ident)
        for source,ids in leads.items():
            out.extend(run(source+' TV game detail verification',lambda:play_candidates(seen|{x['id'] for x in out},kind='games',tv=True,seed_packages=ids,seed_source=source)))
        return out[:30]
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
