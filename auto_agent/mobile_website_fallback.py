"""Official publisher website fallback using exact App Store developer links."""
import json,re
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request,urlopen
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]/'auto_agent/state'
# Publisher's own app catalogue, explicitly lists this app.
KNOWN={'1661312606':'https://londonappstudio.co.uk/apps.html'}
def safe(u):
    try:
        p=urlparse(u);h=p.hostname or ''
        return p.scheme=='https' and bool(h) and not p.username and not any(h==x or h.endswith('.'+x) for x in ('apple.com','google.com','facebook.com','instagram.com','x.com','twitter.com','nexdo.tech','privacypolicies.com','termsfeed.com')) and not re.search(r'privacy|terms.of|terms-and|eula',p.path,re.I)
    except Exception:return False
def resolve_websites(sites,packages):
    sites=dict(sites);sites.update(KNOWN)
    for kind in ('mobile','games'):
        path=ROOT/(kind+'-published.json')
        if not path.exists():continue
        for a in json.loads(path.read_text()):
            if not a['id'].startswith('apple-'):continue
            id=a['id'][6:]
            if id in packages or id in sites:continue
            url=a.get('url','')
            if urlparse(url).hostname!='apps.apple.com' or not re.search(r'/id'+id+r'(?:$|[/?])',url):continue
            try:
                with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0','Accept-Language':'en-US'}),timeout=8) as response:
                    if urlparse(response.geturl()).hostname!='apps.apple.com':continue
                    soup=BeautifulSoup(response.read(),'html.parser')
                for link in soup.select('a[href]'):
                    label=link.get_text(' ',strip=True).casefold()
                    u=link['href']
                    if label in ('developer website','developer’s website',"developer's website") and safe(u):
                        sites[id]=u;break
            except Exception as e:print('WARN official website lookup',id,str(e)[:80])
    print('OFFICIAL WEBSITE FALLBACK:',len(sites),'publisher URLs')
    return sites
