"""Independent public-store discovery. Never bypass access denials or infer TV support."""
import json,re,html
from urllib.parse import urlencode,urlparse,parse_qs
import urllib.request
from bs4 import BeautifulSoup
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'NEXDO-Catalog/1.0','Accept-Language':'en-US,en;q=0.9'}),timeout=15) as r:
        return r.read()
def structured(soup):
    def walk(x):
        if isinstance(x,list):
            for a in x:yield from walk(a)
        elif isinstance(x,dict):
            if x.get('@type') in ('SoftwareApplication','MobileApplication','VideoGame'):yield x
            if '@graph' in x:yield from walk(x['@graph'])
    for tag in soup.select('script[type="application/ld+json"]'):
        try:yield from walk(json.loads(tag.string or tag.get_text()))
        except (ValueError,TypeError):continue
def play_candidates(existing,kind='games',tv=False,seed_packages=None,seed_source='Cafe Bazaar'):
    import verticals as v
    if tv:
        pages=['https://play.google.com/store/apps/collection/promotion_3000e24_androidtv_games_all?hl=en-US','https://play.google.com/store/games?device=tv&hl=en-US']
        # Search discovery is not compatibility proof. Require explicit publisher text below.
        pages += ['https://play.google.com/store/search?'+urlencode({'q':term,'c':'apps','hl':'en-US','device':'tv','gl':country}) for country in ('US','GB','CA') for term in ('Android TV games','Google TV games','Android TV racing','Android TV arcade','Android TV puzzle','Android TV gamepad')]
    else:
        terms=('AI chatbot','AI assistant','AI companion','AI voice assistant') if kind=='mobile' else ('puzzle games','racing games','arcade games')
        pages=['https://play.google.com/store/search?'+urlencode({'q':t,'c':'apps','hl':'en-US'}) for t in terms]
    ids=set();seen=set(existing);out=[]
    if seed_packages is not None:pages=['https://cafebazaar.ir/game' if seed_source=='Cafe Bazaar' else 'https://play.google.com/store/games']
    for page in pages:
        try:
            if seed_packages is not None:
                candidates=seed_packages
            else:
                soup=BeautifulSoup(fetch(page),'html.parser')
                candidates=[parse_qs(urlparse(a['href']).query).get('id',[''])[0] for a in soup.select('a[href*="/store/apps/details?"]')]
            for ident in candidates:
                if not re.fullmatch(r'[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+',ident) or ident in ids or 'play-'+ident in seen:continue
                ids.add(ident)
                url='https://play.google.com/store/apps/details?'+urlencode({'id':ident,'hl':'en-US','gl':'US'})
                try:
                    detail=BeautifulSoup(fetch(url),'html.parser')
                    data=next(structured(detail),{})
                    if not data:continue
                    name=str(data.get('name') or '').strip();desc=BeautifulSoup(str(data.get('description') or ''),'html.parser').get_text(' ',strip=True)
                    cat=str(data.get('applicationCategory') or '')
                    if kind=='games' and not re.search('game',cat,re.I):continue
                    if tv and (seed_packages is not None or '/store/search?' in page):
                        # Only accept explicit publisher statements that the app supports TV.
                        # A keyword match in the title, search result or device query alone is insufficient.
                        tv_support=re.search(r'(?:support(?:s|ed)?|compatib(?:le|ility)|works?|play(?:able)?|available|designed|optimized|optimised|built|made|ready|version|enjoy|experience|for)\b[^.!?\n]{0,65}\b(?:Android TV|Google TV|NVIDIA SHIELD TV)\b|\b(?:Android TV|Google TV|NVIDIA SHIELD TV)\b[^.!?\n]{0,65}\b(?:support(?:s|ed)?|compatib(?:le|ility)|version|gamepad|remote control|controller|playable)\b',desc,re.I)
                        if not tv_support or re.search(r'(?:not|no longer|does not|doesn.t|unsupported|incompatible)\b[^.!?\n]{0,50}\b(?:Android TV|Google TV|NVIDIA SHIELD TV)\b',desc,re.I):continue
                    if kind=='mobile' and not (v.AI_TITLE.search(name) or v.CHAT_TITLE.search(name)):continue
                    offers=data.get('offers') or []
                    if isinstance(offers,dict):offers=[offers]
                    if not any(str(o.get('price','')).strip() in ('0','0.0','0.00') for o in offers if isinstance(o,dict)):continue
                    rating=str(data.get('contentRating') or '')
                    if re.search(r'mature|adult|18\+|17\+',rating,re.I):continue
                    im=data.get('image') or ''
                    if isinstance(im,dict):im=im.get('url','')
                    if isinstance(im,list):im=im[0] if im else ''
                    if not im:
                        tag=detail.select_one('meta[property="og:image"]');im=tag.get('content','') if tag else ''
                    fallback=None
                    if not isinstance(im,str) or urlparse(im).scheme!='https' or urlparse(im).hostname not in ('play-lh.googleusercontent.com','lh3.googleusercontent.com'):
                        fallback=apkpure_icon(ident)
                        if not fallback:continue
                        im=fallback['image']
                    if not name or len(desc)<70 or v.BLOCK.search(name+' '+desc[:500]):continue
                    author=data.get('author') or {}
                    publisher=author.get('name','') if isinstance(author,dict) else str(author)
                    if not publisher:
                        tag=detail.select_one('meta[name="author"]');publisher=tag.get('content','') if tag else ''
                    aid='play-'+ident;seen.add(aid)
                    platform='Android TV' if tv else 'Android'
                    out.append(dict(id=aid,slug=v.slug(name)+'-'+v.slug(ident),name=name[:85],publisher=publisher[:110],description=desc[:1800],image=im,image_kind='third_party_app_artwork' if fallback else 'official_app_artwork',image_source_url=fallback['source_url'] if fallback else url,url=url,source_url=url,source='Google Play',source_type='google_play',platform=platform,platform_links={'android':url},category=cat,kind=kind,discovered_at=v.DATE,score=85,tv_verified=tv,daily_group='tv' if tv else 'mobile',compatibility_source=(url if seed_packages is not None or '/store/search?' in page else page) if tv else url,discovery_source=seed_source if seed_packages is not None else 'Google Play'))
                    if len(out)>=30:return out
                except Exception as ex:print('WARN Google Play detail',ident,str(ex)[:120])
        except Exception as ex:print('WARN Google Play collection',str(ex)[:140])
    return out
def gog_candidates(existing):
    import verticals as v
    out=[];seen=set(existing)
    # GOG's public catalog; require explicit zero base/final price and platform.
    for offset in (0,48,96):
        try:
            data=json.loads(fetch('https://catalog.gog.com/v1/catalog?'+urlencode({'limit':48,'productType':'in:game','price':'between:0,0','countryCode':'US','locale':'en-US','currencyCode':'USD','searchAfter':offset})))
            for p in data.get('products',[]):
                ident=str(p.get('id') or p.get('externalProductId') or '')
                aid='gog-'+ident
                if not ident.isdigit() or aid in seen:continue
                if p.get('productType')!='game':continue
                price=p.get('price') or {}
                try:
                    if float(price.get('final','-1'))!=0 or float(price.get('base','-1'))!=0:continue
                except (ValueError,TypeError):continue
                detail=json.loads(fetch('https://api.gog.com/products/'+ident+'?expand=description'))
                if detail.get('isUsingDosBox') is None and not detail.get('title'):continue
                name=str(detail.get('title') or p.get('title') or '')
                desc=detail.get('description') or {}
                if isinstance(desc,dict):desc=desc.get('lead') or desc.get('full') or ''
                desc=BeautifulSoup(str(desc),'html.parser').get_text(' ',strip=True)
                slug=str(p.get('slug') or '')
                if not re.fullmatch('[a-z0-9_]+',slug):continue
                url='https://www.gog.com/en/game/'+slug
                platforms=[str(x) for x in p.get('operatingSystems',[]) if isinstance(x,str) and x.lower() in ('windows','osx','macos','linux')]
                image=p.get('coverHorizontal') or p.get('coverVertical') or ''
                if not isinstance(image,str):continue
                if image.startswith('//'):image='https:'+image
                if urlparse(image).hostname not in ('images.gog-statics.com','images-1.gog.com','images-2.gog.com','images-3.gog.com','images-4.gog.com'):continue
                if len(desc)<70 or not platforms or not name or v.BLOCK.search(name+' '+desc[:500]):continue
                if any(str(a.get('ageRating','')) in ('17','18') for a in p.get('ageRatings',[]) if isinstance(a,dict)):continue
                seen.add(aid);out.append(dict(id=aid,slug=v.slug(name)+'-gog-'+ident,name=name[:85],publisher=', '.join(str(x) for x in p.get('publishers',[]) if isinstance(x,str)),description=desc[:1800],image=image,url=url,source_url=url,source='GOG',source_type='gog_store',platform=' / '.join(platforms).replace('osx','macOS'),kind='games',category='PC game',daily_group='pc',discovered_at=v.DATE,score=80))
                if len(out)>=30:return out
        except Exception as ex:print('WARN GOG catalog',str(ex)[:140])
    return out


def apkpure_icon(package):
    """Read the actual app icon from an exact-package public APKPure listing.
    Never download APKs or bypass access restrictions.
    """
    if not re.fullmatch(r'[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+',package):return None
    url='https://apkpure.com/app/'+package
    try:
        soup=BeautifulSoup(fetch(url),'html.parser')
        canonical=soup.select_one('link[rel="canonical"]')
        if not canonical:return None
        cp=urlparse(canonical.get('href',''))
        if cp.scheme!='https' or cp.hostname not in ('apkpure.com','www.apkpure.com') or cp.path.rstrip('/').split('/')[-1]!=package:return None
        for d in structured(soup):
            im=d.get('image') or ''
            if isinstance(im,dict):im=im.get('url','')
            if isinstance(im,list):im=im[0] if im else ''
            if isinstance(im,str) and urlparse(im).scheme=='https' and urlparse(im).hostname in ('image.winudf.com','image.apkpure.com','static.apkpure.com'):
                return {'image':im,'source_url':canonical['href']}
        # Only explicit icon elements; do not use promotional banners or screenshots.
        for tag in soup.select('.icon img, img.app-icon, .app-icon img'):
            im=tag.get('data-src') or tag.get('src') or ''
            if urlparse(im).scheme=='https' and urlparse(im).hostname in ('image.winudf.com','image.apkpure.com','static.apkpure.com'):
                return {'image':im,'source_url':canonical['href']}
    except Exception as ex:print('WARN APKPure icon',package,str(ex)[:140])
    return None

def apkpure_candidates(existing,kind='mobile',tv=False):
    """APKPure is discovery only; confirm identity, free listing and platform via Google Play."""
    import verticals as v
    terms=('android tv','google tv','tv media player') if tv else ('AI chatbot','AI assistant','AI voice assistant') if kind=='mobile' else ('puzzle games','racing games','arcade games')
    seen=set(existing);out=[]
    # TV compatibility must also appear in an official TV-filtered catalog.
    tv_ids=set()
    if tv:
        page='https://play.google.com/store/'+('games' if kind=='games' else 'apps')+'?device=tv&hl=en-US'
        try:
            for link in BeautifulSoup(fetch(page),'html.parser').select('a[href*="/store/apps/details?"]'):
                tv_ids.add(parse_qs(urlparse(link['href']).query).get('id',[''])[0])
        except Exception as ex:print('WARN official TV validation',str(ex)[:140]);return []
    for term in terms:
        try:
            soup=BeautifulSoup(fetch('https://apkpure.com/search?'+urlencode({'q':term})),'html.parser')
            for link in soup.select('a[href]'):
                p=urlparse(link['href'])
                if p.hostname and p.hostname not in ('apkpure.com','www.apkpure.com'):continue
                ident=p.path.rstrip('/').split('/')[-1]
                if not re.fullmatch(r'[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+',ident) or 'play-'+ident in seen or (tv and ident not in tv_ids):continue
                seen.add('play-'+ident)
                try:
                    url='https://play.google.com/store/apps/details?'+urlencode({'id':ident,'hl':'en-US','gl':'US'})
                    detail=BeautifulSoup(fetch(url),'html.parser')
                    d=next(structured(detail),{})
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
                    app=dict(id='play-'+ident,slug=v.slug(name)+'-'+v.slug(ident),name=name[:85],description=desc[:1800],publisher=publisher[:110],platform='Android TV' if tv else 'Android',source='Google Play (discovered via APKPure)',source_url=url,url=url,source_type='google_play',image=im,image_kind='third_party_app_artwork' if fallback else 'official_app_artwork',category=cat,kind=kind,discovered_at=v.DATE,score=75,tv_verified=tv,discovery_source='APKPure',platform_links={'android':url})
                    if fallback:app['image_source_url']=fallback['source_url']
                    if tv:app['compatibility_source']=page
                    if kind=='games':app['daily_group']='tv' if tv else 'mobile'
                    out.append(app)
                    if len(out)>=30:return out
                except Exception as ex:print('WARN APKPure candidate',ident,str(ex)[:120])
        except Exception as ex:print('WARN APKPure search',term,str(ex)[:140])
    return out
