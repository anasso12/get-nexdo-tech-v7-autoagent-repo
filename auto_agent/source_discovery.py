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

SCOOP_PRIORITY_RX = re.compile(
    r'keepass|bitwarden|veracrypt|crypt|pass|vault|privacy|firewall|vpn|wireguard|'
    r'rclone|restic|kopia|syncthing|bleachbit|windirstat|wiztree|everything|7zip|'
    r'peazip|monitor|backup|files|clipboard|sharex|greenshot|powertoys|rufus|etcher|'
    r'gpg|tor|tailscale|nextcloud|proton|clam|sandbox|auth|ssh|disk|clean|hash',
    re.I,
)


def scoop():
    import agent as a
    for bucket_repo in ('ScoopInstaller/Extras', 'ScoopInstaller/Main'):
        try:
            data=a.getjson(f'https://api.github.com/repos/{bucket_repo}/git/trees/master?recursive=1')
            files=[row['path'] for row in data.get('tree',[]) if re.fullmatch(r'bucket/[\w.-]+\.json',row.get('path',''))]
            if not files:continue
            priority=[p for p in files if SCOOP_PRIORITY_RX.search(p)]
            others=[p for p in files if not SCOOP_PRIORITY_RX.search(p)]
            start=sum(ord(c)*i for i,c in enumerate(a.DATE,1))%max(len(others),1)
            rotated=(others[start:]+others[:start])[:35] if others else []
            for path in (priority[:45] + rotated):
                try:
                    row=read_json(f'https://raw.githubusercontent.com/{bucket_repo}/master/{path}')
                    if not any(t in str(row.get('description','')).lower() for t in PC_TERMS):continue
                    repo=github_repo(row.get('homepage')) or github_repo(row.get('url'))
                    if not repo and isinstance(row.get('checkver'), dict):
                        repo=github_repo(row['checkver'].get('github')) or github_repo(row['checkver'].get('url'))
                    if repo:yield repo
                except Exception as exc:print('SOURCE FAILED Scoop',bucket_repo,path,str(exc)[:100],flush=True)
        except Exception as exc:print('SOURCE FAILED Scoop bucket',bucket_repo,str(exc)[:140],flush=True)


def winget_repositories():
    terms=('password manager','encryption','firewall','vpn','backup','disk utility','file manager','system monitor','archive')
    for term in terms:
        try:
            data=read_json('https://api.winget.run/v2/packages?'+urlencode({'query':term,'take':20}))
            for pkg in data.get('Packages',[]):
                latest=pkg.get('Latest') or {}
                repo=github_repo(latest.get('Homepage'))
                if repo:yield repo
        except Exception as exc:print('SOURCE FAILED WinGet repo',term,str(exc)[:140],flush=True)


def _fetch_xml(url):
    with urlopen(Request(url,headers={'User-Agent':'NEXDO-Catalog/1.0'}),timeout=15) as r:
        return r.read()


def chocolatey_repositories():
    import xml.etree.ElementTree as ET
    ns_atom='{http://www.w3.org/2005/Atom}'
    ns_meta='{http://schemas.microsoft.com/ado/2007/08/dataservices/metadata}'
    for tag in ('security','password','encryption','backup','utilities','file-manager'):
        try:
            url='https://community.chocolatey.org/api/v2/Search()?'+urlencode({
                'searchTerm':f"'{tag}'",
                'targetFramework':"''",
                'includePrerelease':'false',
                '$top':'25',
            })
            root=ET.fromstring(_fetch_xml(url))
            for entry in root.findall(ns_atom+'entry'):
                props=entry.find(ns_meta+'properties')
                if props is None:continue
                vals={c.tag.split('}')[-1]:(c.text or '').strip() for c in props}
                repo=github_repo(vals.get('ProjectSourceUrl')) or github_repo(vals.get('ProjectUrl'))
                if repo:yield repo
        except Exception as exc:print('SOURCE FAILED Chocolatey repo',tag,str(exc)[:140],flush=True)


def pc_repositories():
    seen=set()
    for name,fn in [
        ('WinGet',winget_repositories),
        ('Scoop',scoop),
        ('Chocolatey',chocolatey_repositories),
        ('Homebrew Casks',homebrew),
        ('Arch AUR',aur),
    ]:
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


def _verify_image_url(url):
    p=urlparse(str(url or ''))
    if p.scheme!='https' or not p.hostname:return False
    for method in ('HEAD','GET'):
        try:
            headers={'User-Agent':'NEXDO-Catalog/1.0'}
            if method=='GET':headers['Range']='bytes=0-63'
            with urlopen(Request(url,headers=headers,method=method),timeout=10) as r:
                ctype=r.headers.get('Content-Type','').lower()
                if ctype.startswith('image/'):return True
                if method=='HEAD':continue
        except Exception:
            if method=='HEAD':continue
            return False
    return False


def _clean_text(raw):
    return BeautifulSoup(str(raw or ''),'html.parser').get_text(' ',strip=True)


def chocolatey_pc(existing):
    """Independent Windows package catalog (Chocolatey OData v2)."""
    import agent as a
    import xml.etree.ElementTree as ET
    ns_atom='{http://www.w3.org/2005/Atom}'
    ns_meta='{http://schemas.microsoft.com/ado/2007/08/dataservices/metadata}'
    out=[];seen=set(existing)
    tags=('security','password','encryption','privacy','backup','utilities','system','file-manager','antivirus','productivity','notes','calendar','markdown','office','task')
    for tag in tags:
        try:
            url='https://community.chocolatey.org/api/v2/Search()?'+urlencode({
                'searchTerm':f"'{tag}'",
                'targetFramework':"''",
                'includePrerelease':'false',
                '$top':'25',
            })
            root=ET.fromstring(_fetch_xml(url))
            for entry in root.findall(ns_atom+'entry'):
                props=entry.find(ns_meta+'properties')
                if props is None:continue
                vals={c.tag.split('}')[-1]:(c.text or '').strip() for c in props}
                ident=vals.get('Id') or (entry.findtext(ns_atom+'title') or '').strip()
                name=vals.get('Title') or ident
                slug=a.slugify(name or ident)
                if not ident or not slug or slug in seen or 'choco:'+ident in seen:continue
                desc=_clean_text(vals.get('Description'))
                summary=_clean_text(vals.get('Summary')) or desc[:300]
                if len(desc)<350 or len(summary)<30 or a.BLOCK_RE.search(name+' '+summary):continue
                icon=vals.get('IconUrl','')
                project=vals.get('ProjectUrl','')
                pkg_url='https://community.chocolatey.org/packages/'+ident
                if not project.startswith('https://') or not _verify_image_url(icon):continue
                cat=a.category({'description':summary+' '+desc[:400],'topics':[tag]})
                seen.update((slug,'choco:'+ident))
                out.append(dict(
                    id='choco:'+ident,slug=slug,name=name[:90],description=summary[:400],
                    stars=0,last_release=(vals.get('Published') or '')[:10],last_push='',
                    license=vals.get('LicenseUrl') or 'Publisher license',
                    assets=['Chocolatey Windows package'],
                    repo_url=project,release_url=pkg_url,topics=[tag],category=cat,
                    score=66 if cat in ('Security','Utilities') else 52,
                    trends=[],selected_date=a.DATE,source_type='chocolatey',
                    discovery_source='Chocolatey',logo_url=icon,source_readme=desc[:4200],
                ))
                if len(out)>=45:return out
        except Exception as exc:print('SOURCE FAILED Chocolatey',tag,str(exc)[:140],flush=True)
    return out


def winget_pc(existing):
    """Independent Windows Package Manager catalog (WinGet)."""
    import agent as a
    out=[];seen=set(existing)
    terms=('password manager','encryption','firewall','vpn','antivirus','backup','disk utility','file manager','system monitor','note taking','markdown','calendar','task manager','time tracker','productivity')
    for term in terms:
        try:
            data=read_json('https://api.winget.run/v2/packages?'+urlencode({'query':term,'take':20}))
            for pkg in data.get('Packages',[]):
                ident=str(pkg.get('Id') or '')
                latest=pkg.get('Latest') or {}
                name=str(latest.get('Name') or ident).strip()
                slug=a.slugify(name or ident)
                if not ident or not slug or slug in seen or 'winget:'+ident in seen:continue
                desc=_clean_text(latest.get('Description'))
                homepage=str(latest.get('Homepage') or '')
                icon=str(pkg.get('IconUrl') or pkg.get('Logo') or '')
                lic=str(latest.get('License') or '')
                if not homepage.startswith('https://') or not lic or len(desc)<350 or a.BLOCK_RE.search(name+' '+desc):continue
                if not _verify_image_url(icon):continue
                tags=[str(t) for t in (latest.get('Tags') or []) if isinstance(t,str)]
                cat=a.category({'description':desc,'topics':tags+[term]})
                pkg_url='https://winget.run/pkg/'+ident.replace('.','/',1)
                seen.update((slug,'winget:'+ident))
                out.append(dict(
                    id='winget:'+ident,slug=slug,name=name[:90],description=desc[:400],
                    stars=0,last_release=str(pkg.get('UpdatedAt') or '')[:10],last_push='',
                    license=lic[:80],assets=['WinGet Windows package'],
                    repo_url=homepage,release_url=pkg_url,topics=tags[:12],category=cat,
                    score=65 if cat in ('Security','Utilities') else 51,
                    trends=[],selected_date=a.DATE,source_type='winget',
                    discovery_source='WinGet',logo_url=icon,source_readme=desc[:4200],
                ))
                if len(out)>=40:return out
        except Exception as exc:print('SOURCE FAILED WinGet',term,str(exc)[:140],flush=True)
    return out


def kde_pc(existing):
    """Independent KDE desktop application catalog (apps.kde.org)."""
    import agent as a
    out=[];seen=set(existing)
    for cat_path in ('utilities','system','office','productivity'):
        try:
            soup=BeautifulSoup(fetch(f'https://apps.kde.org/categories/{cat_path}/'),'html.parser')
            links=[]
            for link in soup.find_all('a',href=True):
                href=link['href']
                if href.startswith('/') and href.endswith('/') and href.count('/')==2 and not href.startswith(('/categories','/platforms')):
                    if href not in links:links.append(href)
            for href in links[:35]:
                app_slug=href.strip('/')
                slug=a.slugify(app_slug)
                if not slug or slug in seen or 'kde:'+app_slug in seen:continue
                try:
                    page_url='https://apps.kde.org'+href
                    page=BeautifulSoup(fetch(page_url),'html.parser')
                    h1=page.find('h1')
                    name=_clean_text(h1.get_text()) if h1 else app_slug
                    paras=[_clean_text(p.get_text()) for p in page.select('main p') if len(_clean_text(p.get_text()))>=40]
                    detail=' '.join(paras)
                    if len(detail)<350 or a.BLOCK_RE.search(name+' '+detail):continue
                    icon=''
                    for img in page.select('img[src]'):
                        src=img.get('src','')
                        if src.startswith('/'):src='https://apps.kde.org'+src
                        if ('app-icons' in src or 'icon' in src or app_slug in src) and _verify_image_url(src):
                            icon=src;break
                    if not icon:
                        og=page.select_one('meta[property="og:image"]')
                        if og and _verify_image_url(og.get('content','')):icon=og['content']
                    if not icon:continue
                    cat=a.category({'description':detail[:500],'topics':[cat_path,'kde']})
                    seen.update((slug,'kde:'+app_slug))
                    out.append(dict(
                        id='kde:'+app_slug,slug=slug,name=name[:90],description=paras[0][:400],
                        stars=0,last_release='',last_push='',license='GPL-2.0-or-later',
                        assets=['KDE desktop application'],repo_url=page_url,release_url=page_url,
                        topics=['kde',cat_path],category=cat,score=64 if cat in ('Security','Utilities') else 50,
                        trends=[],selected_date=a.DATE,source_type='kde',
                        discovery_source='KDE Apps',logo_url=icon,source_readme=detail[:4200],
                    ))
                    if len(out)>=30:return out
                except Exception as exc:print('WARN KDE app',app_slug,str(exc)[:120],flush=True)
        except Exception as exc:print('SOURCE FAILED KDE',cat_path,str(exc)[:140],flush=True)
    return out


def gnome_pc(existing):
    """Independent GNOME desktop application catalog (apps.gnome.org + gitlab.gnome.org)."""
    import agent as a
    out=[];seen=set(existing)
    for term in ('password','encrypt','backup','disk','clean','secrets','authenticator','monitor','utility','notes','calendar','tasks','markdown'):
        try:
            rows=read_json('https://gitlab.gnome.org/api/v4/groups/GNOME/projects?'+urlencode({'include_subgroups':'true','search':term,'order_by':'star_count','per_page':20}))
            for r in rows:
                name=_clean_text(r.get('name'))
                slug=a.slugify(name)
                gid=str(r.get('id') or '')
                if not slug or not gid or slug in seen or 'gnome:'+gid in seen:continue
                desc=_clean_text(r.get('description'))
                web=str(r.get('web_url') or '')
                icon=str(r.get('avatar_url') or '')
                if len(desc)<40 or not web.startswith('https://gitlab.gnome.org/') or a.BLOCK_RE.search(name+' '+desc):continue
                if not _verify_image_url(icon):continue
                readme=''
                try:
                    branch=r.get('default_branch') or 'main'
                    for fname in ('README.md','README','README.rst'):
                        try:
                            raw=fetch(f'{web}/-/raw/{branch}/{fname}')
                            readme=_clean_text(raw.decode('utf-8','replace'))
                            if len(readme)>=200:break
                        except Exception:continue
                except Exception:pass
                full_readme=(desc+' '+readme).strip()
                if len(full_readme)<350:continue
                cat=a.category({'description':desc+' '+full_readme[:400],'topics':['gnome',term]})
                seen.update((slug,'gnome:'+gid))
                out.append(dict(
                    id='gnome:'+gid,slug=slug,name=name[:90],description=desc[:400],
                    stars=int(r.get('star_count') or 0),last_release='',last_push='',
                    license='GPL-3.0-or-later',assets=['GNOME desktop application'],
                    repo_url=web,release_url=web,topics=['gnome',term],category=cat,
                    score=63 if cat in ('Security','Utilities') else 49,
                    trends=[],selected_date=a.DATE,source_type='gnome',
                    discovery_source='GNOME',logo_url=icon,source_readme=full_readme[:4200],
                ))
                if len(out)>=25:return out
        except Exception as exc:print('SOURCE FAILED GNOME',term,str(exc)[:140],flush=True)
    return out


def fosshub_pc(existing):
    """Independent FossHub PC software catalog (Security & Utilities)."""
    import agent as a
    out=[];seen=set(existing)
    for page_name in ('Security.html','System-Utilities.html','File-Management.html','Backup-and-Recovery.html'):
        try:
            soup=BeautifulSoup(fetch('https://www.fosshub.com/'+page_name),'html.parser')
            links=[]
            for link in soup.find_all('a',href=True):
                href=link['href']
                if href.endswith('.html') and '/' not in href.strip('/') and href.strip('/') not in ('categories.html','about.html','contact.html','index.html',page_name):
                    if href not in links:links.append(href)
            for href in links[:20]:
                app_slug=href.strip('/').removesuffix('.html')
                slug=a.slugify(app_slug)
                if not slug or slug in seen or 'fosshub:'+app_slug in seen:continue
                try:
                    url='https://www.fosshub.com/'+href.lstrip('/')
                    detail_soup=BeautifulSoup(fetch(url),'html.parser')
                    h1=detail_soup.find('h1')
                    name=_clean_text(h1.get_text()) if h1 else app_slug.replace('-',' ')
                    paras=[_clean_text(p.get_text()) for p in detail_soup.select('main p, .software-description p, article p') if len(_clean_text(p.get_text()))>=40]
                    detail=' '.join(paras)
                    if len(detail)<350 or a.BLOCK_RE.search(name+' '+detail):continue
                    og=detail_soup.select_one('meta[property="og:image"]')
                    icon=og.get('content','') if og else ''
                    if not _verify_image_url(icon):continue
                    cat='Security' if page_name=='Security.html' else 'Utilities'
                    seen.update((slug,'fosshub:'+app_slug))
                    out.append(dict(
                        id='fosshub:'+app_slug,slug=slug,name=name[:90],description=paras[0][:400],
                        stars=0,last_release='',last_push='',license='Freeware / Open Source',
                        assets=['Windows / Desktop installer'],repo_url=url,release_url=url,
                        topics=[page_name.removesuffix('.html').lower()],category=cat,
                        score=64,trends=[],selected_date=a.DATE,source_type='fosshub',
                        discovery_source='FossHub',logo_url=icon,source_readme=detail[:4200],
                    ))
                    if len(out)>=25:return out
                except Exception as exc:print('WARN FossHub item',app_slug,str(exc)[:120],flush=True)
        except Exception as exc:print('SOURCE FAILED FossHub',page_name,str(exc)[:140],flush=True)
    return out


def independent_pc_catalogs(existing):
    """Run independent verified PC catalogs with automatic provider failover."""
    from category_sources import flathub_pc,snapcraft_pc
    out=[];seen=set(existing)
    providers=[
        ('Flathub',flathub_pc),
        ('Snapcraft',snapcraft_pc),
        ('Chocolatey',chocolatey_pc),
        ('WinGet',winget_pc),
        ('KDE Apps',kde_pc),
        ('GNOME',gnome_pc),
        ('FossHub',fosshub_pc),
    ]
    for name,fn in providers:
        rows=run(name,lambda:fn(seen))
        for r in rows:
            if r['slug'] in seen:continue
            seen.add(r['slug'])
            out.append(r)
    return out
