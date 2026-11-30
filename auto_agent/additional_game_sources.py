"""Public Xbox and Cafe Bazaar discovery; require actual platform and free-game evidence."""
import re
from urllib.parse import urljoin,urlparse
from bs4 import BeautifulSoup
from independent_sources import fetch

def section(soup,label):
    for head in soup.find_all(re.compile(r'^h[1-6]$')):
        if head.get_text(' ',strip=True).casefold()==label.casefold():
            chunks=[]
            for node in head.next_siblings:
                if getattr(node,'name',None) and re.fullmatch(r'h[1-6]',node.name):break
                if getattr(node,'get_text',None):chunks.append(node.get_text(' ',strip=True))
            if chunks:return ' '.join(chunks)
            parent=head.parent
            if parent and parent.name not in ('main','body','html'):
                return parent.get_text(' ',strip=True).removeprefix(head.get_text(' ',strip=True)).strip()
    return ''

def xbox_candidates(existing):
    import verticals as v
    urls={}
    pages=['https://www.xbox.com/en-US/games/browse/pc','https://www.xbox.com/en-US/games/free-to-play','https://www.microsoft.com/en-us/store/top-free/games/pc?gamecapabilities=XboxLive','https://www.microsoft.com/en-us/store/top-free/games/pc']
    for page in pages:
        try:
            soup=BeautifulSoup(fetch(page),'html.parser')
            for a in soup.select('a[href]'):
                url=urljoin(page,a['href']);u=urlparse(url)
                if u.hostname not in ('www.xbox.com','www.microsoft.com','apps.microsoft.com'):continue
                m=re.search(r'/(?:games/store/[^/]+/|p/[^/]+/|detail/)([a-z0-9]{12})(?:/|$)',u.path,re.I)
                if m:urls.setdefault(m.group(1).lower(),url)
            print('SOURCE Xbox discovery',page,len(urls),flush=True)
        except Exception as exc:print('SOURCE FAILED Xbox discovery',type(exc).__name__,flush=True)
    out=[]
    for ident in list(urls)[:90]:
        if 'xbox-'+ident in existing:continue
        # Microsoft Store IDs resolve to the same publisher's Xbox product detail when available.
        url=urls[ident]
        if urlparse(url).hostname!='www.xbox.com':
            url='https://www.xbox.com/en-US/games/store/game/'+ident
        try:
            soup=BeautifulSoup(fetch(url),'html.parser')
            title=soup.find('h1')
            name=title.get_text(' ',strip=True) if title else ''
            playable=section(soup,'Play with') or section(soup,'Playable on')
            if not re.search(r'(?:^|\s)PC(?:\s|$)',playable):continue
            # Explicit free price from a standalone visible product-price label.
            free=any(re.fullmatch(r'Free\+?|\$0\.00',node.get_text(' ',strip=True),re.I) for node in soup.find_all(['span','div','p','button']) if not node.find(['span','div','p','button']))
            if not free:continue
            desc=section(soup,'Description')
            publisher=section(soup,'Published by')
            if not name or len(desc)<70 or v.BLOCK.search(name+' '+desc[:500]):continue
            if re.search(r'\b(?:demo|trial|starter pack|add-on|dlc|upgrade)\b',name,re.I):continue
            if any(re.search(r'^(?:MATURE 17\+?|ADULTS ONLY 18\+?)$',node.get_text(' ',strip=True),re.I) for node in soup.find_all(['span','a','p'])):continue
            image=''
            tag=soup.select_one('meta[property="og:image"]')
            if tag:image=tag.get('content','')
            if urlparse(image).hostname not in ('store-images.s-microsoft.com','store-images.microsoft.com'):
                image=next((urljoin(url,n.get('src','')) for n in soup.select('img[src]') if n.get('alt','').strip()==name and urlparse(urljoin(url,n.get('src',''))).hostname in ('store-images.s-microsoft.com','store-images.microsoft.com')),'')
            if not image:continue
            out.append(dict(id='xbox-'+ident,slug=v.slug(name)+'-xbox-'+ident,name=name[:85],publisher=publisher[:110],description=desc[:1800],image=image,url=url,source_url=url,source='Xbox / Microsoft Store',source_type='xbox_store',platform='Windows',platform_links={'windows':url},kind='games',category='PC game',daily_group='pc',discovered_at=v.DATE,score=90))
            if len(out)>=30:break
        except Exception as exc:print('SOURCE FAILED Xbox product',ident,type(exc).__name__,flush=True)
    print('SOURCE Xbox verified PC games',len(out),flush=True)
    return out

def bazaar_game_seeds():
    """Read official game listings; package IDs are leads, never TV proof."""
    root='https://cafebazaar.ir/game'
    ids=set()
    pages=[root,root+'?l=en']
    for page in pages:
        try:
            soup=BeautifulSoup(fetch(page),'html.parser')
            for a in soup.select('a[href]'):
                u=urlparse(urljoin(page,a['href']))
                if u.hostname not in ('cafebazaar.ir','www.cafebazaar.ir'):continue
                m=re.fullmatch(r'/app/([A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+)/?',u.path)
                if m:ids.add(m.group(1))
        except Exception as exc:print('SOURCE FAILED Cafe Bazaar',type(exc).__name__,flush=True)
    print('SOURCE Cafe Bazaar game package leads',len(ids),flush=True)
    return sorted(ids)[:90]
