"""Build a decorative, animated app-icon wall from actual store artwork.
Static markup reserves layout before JS; no video decoding or autoplay required.
"""
from pathlib import Path
import re
from bs4 import BeautifulSoup
SITE=Path(__file__).resolve().parents[1]/'site'
def icons():
    found=[]
    for kind in ('mobile','games'):
        soup=BeautifulSoup((SITE/kind/'index.html').read_text(encoding='utf-8'),'html.parser')
        items=[]
        for img in soup.select('.v-card .v-image img[src]'):
            src=img['src']
            if not re.match(r'https://[a-z0-9-]+\.mzstatic\.com/',src):continue
            src=re.sub(r'/\d+x\d+bb\.(jpg|png|webp)$',r'/128x128bb.\1',src)
            if src not in items:items.append(src)
        # Prefer established artwork from the catalog, balanced between apps and games.
        found.append(items[:16])
    combined=[]
    for i in range(max(map(len,found),default=0)):
        for group in found:
            if i<len(group):combined.append(group[i])
    return combined[:30]
def render():
    images=icons()
    if len(images)<12:raise RuntimeError('Too few actual store icons for hero wall')
    for locale in ('','fr','ar'):
        p=SITE/locale/'index.html'
        soup=BeautifulSoup(p.read_text(encoding='utf-8'),'html.parser')
        hero=soup.select_one('main .hero')
        if not hero:continue
        for old in hero.select('.hero-collage,.nexdo-hero-wall'):old.decompose()
        hero['class']=list(dict.fromkeys(hero.get('class',[])+['nexdo-motion-hero']))
        content=hero.find('div',recursive=False)
        if content:content['class']=list(dict.fromkeys(content.get('class',[])+['nexdo-motion-copy']))
        wall=soup.new_tag('div',attrs={'class':'nexdo-hero-wall','aria-hidden':'true','inert':''})
        plane=soup.new_tag('div',attrs={'class':'nexdo-hero-plane'})
        wall.append(plane)
        for i in range(8):
            col=soup.new_tag('div',attrs={'class':'nexdo-hero-column','style':f'--column:{i}'})
            # Two identical tracks yield a seamless loop.
            for repeat in range(2):
                track=soup.new_tag('div',attrs={'class':'nexdo-hero-track'})
                for j in range(12):
                    url=images[(i*7+j*3)%len(images)]
                    img=soup.new_tag('img',attrs={'src':url,'alt':'','width':'128','height':'128','decoding':'async','loading':'eager','fetchpriority':'low','referrerpolicy':'no-referrer'})
                    track.append(img)
                col.append(track)
            plane.append(col)
        hero.insert(0,wall)
        from platform_marquee import insert as insert_marquee
        insert_marquee(soup,hero,locale)
        from catalog_metrics import insert as insert_metrics
        insert_metrics(soup,locale)
        from latest_featured import insert as insert_latest
        insert_latest(soup,locale)
        p.write_text(str(soup),encoding='utf-8')
    print('Hero motion wall: 3 locales, actual store artwork, alternating columns')
