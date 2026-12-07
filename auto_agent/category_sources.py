"""Additional independently operated catalogs; validate identities and provenance."""
import json,re,html
from urllib.parse import urlencode,urlparse,quote
from bs4 import BeautifulSoup
from independent_sources import fetch
def get(url):return json.loads(fetch(url))
def https(u,host=None):
    p=urlparse(str(u or ''));return p.scheme=='https' and not p.username and not p.password and bool(p.hostname) and (host is None or p.hostname==host)
def clean(s):return BeautifulSoup(str(s or ''),'html.parser').get_text(' ',strip=True)
def firefox(existing):
    import verticals as v
    out=[];seen=set(existing)
    for term in ('productivity','privacy','developer','accessibility','tabs','search'):
        try:
            data=get('https://addons.mozilla.org/api/v5/addons/search/?'+urlencode({'q':term,'type':'extension','sort':'users','page_size':40}))
            for r in data.get('results',[]):
                slug=r.get('slug','');aid='amo-'+str(r.get('id',''))
                name=r.get('name') or {};desc=r.get('summary') or {}
                if isinstance(name,dict):name=name.get('en-US') or next(iter(name.values()),'')
                if isinstance(desc,dict):desc=desc.get('en-US') or next(iter(desc.values()),'')
                name=clean(name);desc=clean(desc);url=r.get('url','');image=r.get('icon_url','')
                if aid in seen or not re.fullmatch('[a-z0-9_-]+',slug) or len(desc)<35 or not name or not https(url,'addons.mozilla.org') or not https(image,'addons.mozilla.org') or v.BLOCK.search(name+' '+desc):continue
                seen.add(aid);out.append(dict(id=aid,slug='firefox-'+slug,name=name[:85],description=desc[:1800],publisher=', '.join(a.get('name','') for a in r.get('authors',[]) if isinstance(a,dict)),platform='Firefox',source='Mozilla Add-ons',source_url=url,url=url,source_type='mozilla_addon',image=image,image_kind='official_app_artwork',category='Browser extension',kind='browser-extensions',discovered_at=v.DATE,score=100+int(r.get('average_daily_users') or 0)/100000))
                if len(out)>=40:return out
        except Exception as ex:print('WARN Mozilla Add-ons',term,str(ex)[:140])
    return out
def registry(existing):
    import verticals as v
    out=[];seen=set(existing)
    for term in ('filesystem','database','search','automation','developer','browser'):
        try:
            data=get('https://registry.modelcontextprotocol.io/v0.1/servers?'+urlencode({'search':term,'limit':50}))
            for row in data.get('servers',[]):
                r=row.get('server') or {};name=r.get('name','');desc=clean(r.get('description'));repo=(r.get('repository') or {}).get('url','')
                aid='mcp-registry-'+name.lower()
                if aid in seen or not re.fullmatch(r'[\w.-]+/[\w.-]+',name) or len(desc)<35 or not https(repo) or v.BLOCK.search(name+' '+desc):continue
                # Registry identity plus an explicitly supplied project repository; no inferred package URLs.
                icons=r.get('icons') or [];image=next((a.get('src') for a in icons if isinstance(a,dict) and https(a.get('src')) and urlparse(a['src']).hostname in ('raw.githubusercontent.com','avatars.githubusercontent.com')),'')
                if not image:continue
                seen.add(aid);out.append(dict(id=aid,slug=v.slug(name)+'-registry',name=name[:85],description=desc[:1800],publisher=name.split('/')[0],platform='MCP / see setup',source='Official MCP Registry',source_url=repo,url=repo,source_type='mcp_registry',image=image,image_kind='official_app_artwork',category='MCP server',kind='mcp',discovered_at=v.DATE,score=90))
                if len(out)>=40:return out
        except Exception as ex:print('WARN MCP Registry',term,str(ex)[:140])
    return out
def huggingface(existing):
    import verticals as v
    out=[];seen=set(existing)
    for sort in ('likes','lastModified'):
        try:
            for r in get('https://huggingface.co/api/spaces?'+urlencode({'sort':sort,'direction':-1,'limit':100,'full':'true'})):
                ident=r.get('id','');aid='hf-'+ident.lower()
                if aid in seen or not re.fullmatch(r'[\w.-]+/[\w.-]+',ident) or r.get('private') or r.get('gated') or r.get('disabled'):continue
                url='https://huggingface.co/spaces/'+ident
                meta=get('https://huggingface.co/api/spaces/'+ident)
                card=meta.get('cardData') or {};name=clean(card.get('title') or ident.split('/')[-1]);desc=clean(card.get('short_description') or meta.get('description'))
                image=card.get('thumbnail') or ''
                if isinstance(image,str) and image.startswith('/'):image='https://huggingface.co'+image
                if not https(image,'huggingface.co') or len(desc)<35 or v.BLOCK.search(name+' '+desc):continue
                seen.add(aid);out.append(dict(id=aid,slug=v.slug(ident)+'-hf',name=name[:85],description=desc[:1800],publisher=ident.split('/')[0],platform='Web browser / hosted Space',source='Hugging Face Spaces',source_url=url,url=url,source_type='hf_space',image=image,image_kind='official_app_artwork',category='AI tool',kind='ai-tools',discovered_at=v.DATE,score=80))
                if len(out)>=30:return out
        except Exception as ex:print('WARN Hugging Face Spaces',sort,str(ex)[:140])
    return out
def apple_tv_apps(existing):
    import verticals as v
    out=[];seen=set(existing)
    for country in ('us','gb','ca','au','fr','de'):
        for term in ('apple tv streaming','tvos media player','apple tv education','apple tv fitness','apple tv music','apple tv weather'):
            try:
                for r in v.apple_search(term,country):
                    aid='apple-'+str(r.get('trackId',''));name=clean(r.get('trackName'));desc=clean(r.get('description'));url=r.get('trackViewUrl','');image=r.get('artworkUrl512') or r.get('artworkUrl100') or ''
                    if aid in seen or not aid[6:].isdigit() or not any('appletv' in str(x).lower().replace(' ','') for x in r.get('supportedDevices',[])) or str(r.get('primaryGenreId'))=='6014' or r.get('price',1)!=0 or len(desc)<70 or not name or not https(url,'apps.apple.com') or not v.safeurl(image,'image') or v.BLOCK.search(name+' '+desc[:500]):continue
                    if str(r.get('contentAdvisoryRating','')).startswith(('17','18')):continue
                    seen.add(aid);out.append(dict(id=aid,slug=v.slug(name)+'-'+aid[6:],name=name[:85],description=desc[:1800],publisher=r.get('sellerName',''),platform='Apple TV / tvOS',source='Apple App Store',source_url=url,url=url,source_type='apple_search',image=image,image_kind='official_app_artwork',category='TV app',kind='tv-apps',discovered_at=v.DATE,score=90,tv_verified=True))
                    if len(out)>=30:return out
            except Exception as ex:print('WARN Apple TV apps',term,str(ex)[:140])
    return out
def flathub_pc(existing):
    """Independent Linux application catalog; use verified AppStream v2 metadata."""
    import agent as a
    import urllib.request
    out=[];seen=set(existing);app_ids=[]
    seen_ids=set()
    # Prioritize Security, Utilities, and Productivity deficits.
    queries=('password manager','encryption','firewall','privacy','vpn','backup','file manager','disk','system monitor','archive','office','notes','calendar','task manager','markdown','time tracking','todo','video editor','code editor')
    for query in queries:
        try:
            req=urllib.request.Request(
                'https://flathub.org/api/v2/search',
                data=json.dumps({'query':query,'filters':[]}).encode('utf-8'),
                headers={'User-Agent':'NEXDO-Catalog/1.0','Content-Type':'application/json','Accept':'application/json'},
            )
            with urllib.request.urlopen(req,timeout=15) as r:
                hits=json.load(r).get('hits',[])
            for h in hits[:15]:
                ident=h.get('app_id') or h.get('id') or ''
                if ident and ident not in seen_ids:
                    seen_ids.add(ident);app_ids.append(ident)
        except Exception as ex:print('WARN Flathub search',query,str(ex)[:140])
    for cat_name in ('System','Utility','Office','Graphics','Development'):
        try:
            data=get(f'https://flathub.org/api/v2/collection/category/{cat_name}?page=1&per_page=30')
            for h in data.get('hits',[]):
                ident=h.get('app_id') or h.get('id') or ''
                if ident and ident not in seen_ids:
                    seen_ids.add(ident);app_ids.append(ident)
        except Exception as ex:print('WARN Flathub category',cat_name,str(ex)[:140])
    for ident in app_ids:
        if not re.fullmatch(r'[\w-]+(?:\.[\w-]+){2,}',ident):continue
        try:
            r=get('https://flathub.org/api/v2/appstream/'+ident)
            if r.get('is_eol'):continue
            name=clean(r.get('name'))
            slug=a.slugify(name or ident.split('.')[-1])
            if not slug or slug in seen:continue
            summary=clean(r.get('summary'))
            detail=clean(r.get('description'))
            full_readme=(summary+' '+detail).strip()
            icon=r.get('icon') or ''
            if not icon and isinstance(r.get('icons'),list):
                icon=next((i.get('url','') for i in r['icons'] if isinstance(i,dict) and https(i.get('url'))),'')
            license_=r.get('project_license') or ''
            if not isinstance(license_,str) or not license_ or license_ in ('NOASSERTION','NONE','OTHER','LicenseRef-proprietary'):continue
            if len(summary)<25 or len(full_readme)<350 or not name or a.BLOCK_RE.search(name+' '+summary):continue
            if not https(icon) or urlparse(icon).hostname not in ('dl.flathub.org','flathub.org'):continue
            cats=r.get('categories') or []
            if not isinstance(cats,list):cats=[]
            if 'Game' in cats:continue
            url='https://flathub.org/apps/'+ident
            cat=a.category({'description':summary+' '+detail[:400],'topics':[str(x) for x in cats]})
            score=68 if cat in ('Security','Utilities') else 54
            seen.add(slug);out.append(dict(id=ident,slug=slug,name=name[:90],description=summary[:400],stars=0,last_release='',last_push='',license=license_,assets=['Flatpak application'],repo_url=url,release_url=url,topics=[str(x) for x in cats],category=cat,score=score,trends=[],selected_date=a.DATE,source_type='flathub',discovery_source='Flathub',logo_url=icon,source_readme=full_readme[:4200]))
            if len(out)>=100:break
        except Exception as ex:print('WARN Flathub appstream',ident,str(ex)[:140])
    return out


def google_tv_apps(existing):
    """Discover non-game TV apps from the official TV-filtered Google Play catalog."""
    import verticals as v
    from independent_sources import structured
    from urllib.parse import parse_qs
    seen=set(existing);out=[]
    pages=['https://play.google.com/store/apps?device=tv&hl=en-US']
    for page in pages:
        try:
            soup=BeautifulSoup(fetch(page),'html.parser')
            for link in soup.select('a[href*="/store/apps/details?"]'):
                ident=parse_qs(urlparse(link['href']).query).get('id',[''])[0]
                aid='play-'+ident
                if aid in seen or not re.fullmatch(r'[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+',ident):continue
                seen.add(aid)
                try:
                    url='https://play.google.com/store/apps/details?'+urlencode({'id':ident,'hl':'en-US','gl':'US'})
                    detail=BeautifulSoup(fetch(url),'html.parser')
                    d=next(structured(detail),{})
                    name=clean(d.get('name'));desc=clean(d.get('description'));cat=str(d.get('applicationCategory') or '')
                    if not cat or re.search('game',cat,re.I) or not name or len(desc)<70 or v.BLOCK.search(name+' '+desc[:500]):continue
                    if re.search(r'pirat|crack|free paid|unlicensed|iptv.*(?:playlist|m3u)',name+' '+desc,re.I):continue
                    if re.search(r'mature|adult|18\+|17\+',str(d.get('contentRating')),re.I):continue
                    offers=d.get('offers') or []
                    if isinstance(offers,dict):offers=[offers]
                    if not any(str(o.get('price')) in ('0','0.0','0.00') for o in offers if isinstance(o,dict)):continue
                    im=d.get('image') or ''
                    if isinstance(im,list):im=im[0] if im else ''
                    if isinstance(im,dict):im=im.get('url','')
                    if not https(im) or urlparse(im).hostname not in ('play-lh.googleusercontent.com','lh3.googleusercontent.com'):continue
                    author=d.get('author') or {}
                    publisher=author.get('name','') if isinstance(author,dict) else str(author)
                    out.append(dict(id=aid,slug=v.slug(name)+'-'+v.slug(ident),name=name[:85],description=desc[:1800],publisher=publisher[:110],platform='Android TV',source='Google Play',source_url=url,url=url,source_type='google_play',image=im,image_kind='official_app_artwork',category='TV app',kind='tv-apps',discovered_at=v.DATE,score=95,tv_verified=True,compatibility_source=page))
                    if len(out)>=40:return out
                except Exception as ex:print('WARN Google TV detail',ident,str(ex)[:140])
        except Exception as ex:print('WARN Google TV catalog',str(ex)[:140])
    return out


def snapcraft_pc(existing):
    """Independent Snap Store desktop catalog, with official listing metadata and artwork."""
    import agent as a
    import urllib.request
    out=[];seen=set(existing);counts={}
    for section in ('security','productivity','art-and-design','utilities','development'):
        try:
            url='https://api.snapcraft.io/v2/snaps/find?'+urlencode({'category':section,'fields':'name,title,summary,description,license,media,website,links,store-url','architecture':'amd64'})
            req=urllib.request.Request(url,headers={'User-Agent':'NEXDO-Catalog/1.0','Snap-Device-Series':'16','Accept':'application/json'})
            with urllib.request.urlopen(req,timeout=20) as response:data=json.load(response)
            for row in data.get('results',[]):
                try:
                    snap=row.get('snap') or row
                    ident=snap.get('name') or row.get('name') or ''
                    if not re.fullmatch('[a-z0-9-]+',ident):continue
                    name=clean(snap.get('title') or ident)
                    slug=a.slugify(name)
                    if not slug or slug in seen or ident in seen:continue
                    desc=clean(snap.get('description'));summary=clean(snap.get('summary'))
                    lic=snap.get('license') or ''
                    if not isinstance(lic,str) or not lic or lic.lower() in ('proprietary','unset','unknown','none','other','noassertion'):continue
                    if len(desc)<350 or len(summary)<35 or a.BLOCK_RE.search(name+' '+summary):continue
                    icon=next((m.get('url','') for m in snap.get('media',[]) if isinstance(m,dict) and m.get('type')=='icon' and https(m.get('url')) and urlparse(m['url']).hostname in ('dashboard.snapcraft.io','api.snapcraft.io','snapcraft.io')), '')
                    if not icon:continue
                    # Require a desktop listing with explicit GUI evidence; exclude server-only packages.
                    if not re.search(r'desktop|graphical|gui|window|editor|viewer|player|application',summary+' '+desc,re.I):continue
                    cat=a.category({'description':summary+' '+desc[:300],'topics':[]})
                    if counts.get(cat,0)>=25:continue
                    listing='https://snapcraft.io/'+ident
                    seen.update((slug,ident));counts[cat]=counts.get(cat,0)+1
                    out.append(dict(id='snap:'+ident,slug=slug,name=name[:90],description=summary[:400],stars=0,last_release='',last_push='',license=lic,assets=['Snap package for Linux'],repo_url=listing,release_url=listing,topics=[section],category=cat,score=48,trends=[],selected_date=a.DATE,source_type='snapcraft',logo_url=icon,source_readme=desc[:4200]))
                except Exception as ex:print('WARN Snap candidate',str(ex)[:120])
        except Exception as ex:print('WARN Snap Store',section,str(ex)[:140])
    return out
