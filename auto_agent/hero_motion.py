"""Build a decorative, animated app-icon wall from actual store artwork.
Static markup reserves layout before JS; no video decoding or autoplay required.
"""
from pathlib import Path
import re,json
from bs4 import BeautifulSoup
SITE=Path(__file__).resolve().parents[1]/'site'
HERO_COPY={
  "": [
    [
      "Your Global Destination for Apps, Games & Software",
      "Explore and download the latest applications for mobile, desktop, web and beyond."
    ],
    [
      "The World of Digital Tools. Unlocked.",
      "Access the latest software, intelligent tools, games and digital innovations in one powerful directory."
    ],
    [
      "Find Anything. Download Faster.",
      "Your shortcut to discovering the best apps, software and games across every major platform."
    ],
    [
      "Every Platform. Endless Possibilities.",
      "Explore apps and software for Windows, macOS, Linux, Android, iOS, web and Smart TV."
    ]
  ],
  "fr": [
    [
      "Votre destination mondiale pour les applications, jeux et logiciels",
      "Explorez et téléchargez les dernières applications pour mobile, ordinateur, web et bien plus."
    ],
    [
      "Le monde des outils numériques. À votre portée.",
      "Accédez aux derniers logiciels, outils intelligents, jeux et innovations numériques dans un répertoire unique."
    ],
    [
      "Trouvez tout. Téléchargez plus vite.",
      "Votre raccourci pour découvrir les meilleures applications, logiciels et jeux sur les grandes plateformes."
    ],
    [
      "Toutes les plateformes. Des possibilités infinies.",
      "Explorez les applications et logiciels pour Windows, macOS, Linux, Android, iOS, le web et les Smart TV."
    ]
  ],
  "ar": [
    [
      "وجهتك العالمية للتطبيقات والألعاب والبرامج",
      "استكشف وحمّل أحدث التطبيقات للهواتف وأجهزة الكمبيوتر والويب وغيرها."
    ],
    [
      "عالم الأدوات الرقمية. بين يديك.",
      "اكتشف أحدث البرامج والأدوات الذكية والألعاب والابتكارات الرقمية في دليل واحد متكامل."
    ],
    [
      "اعثر على كل ما تحتاجه. حمّل بسرعة أكبر.",
      "طريقك المختصر لاكتشاف أفضل التطبيقات والبرامج والألعاب عبر جميع المنصات الرئيسية."
    ],
    [
      "كل المنصات. إمكانيات لا حدود لها.",
      "استكشف التطبيقات والبرامج لأنظمة Windows وmacOS وLinux وAndroid وiOS والويب والتلفزيونات الذكية."
    ]
  ]
}
HERO_LINES={
  "": [
    [
      "Your Global Destination",
      "for Apps, Games & Software"
    ],
    [
      "The World of Digital Tools.",
      "Unlocked."
    ],
    [
      "Find Anything.",
      "Download Faster."
    ],
    [
      "Every Platform.",
      "Endless Possibilities."
    ]
  ],
  "fr": [
    [
      "Votre destination mondiale",
      "pour les applications, jeux et logiciels"
    ],
    [
      "Le monde des outils numériques.",
      "À votre portée."
    ],
    [
      "Trouvez tout.",
      "Téléchargez plus vite."
    ],
    [
      "Toutes les plateformes.",
      "Des possibilités infinies."
    ]
  ],
  "ar": [
    [
      "وجهتك العالمية",
      "للتطبيقات والألعاب والبرامج"
    ],
    [
      "عالم الأدوات الرقمية.",
      "بين يديك."
    ],
    [
      "اعثر على كل ما تحتاجه.",
      "حمّل بسرعة أكبر."
    ],
    [
      "كل المنصات.",
      "إمكانيات لا حدود لها."
    ]
  ]
}
def install_rotator(soup,hero,locale):
    content=hero.select_one('.nexdo-motion-copy')
    if not content:return
    title=content.find('h1')
    description=content.find('p',recursive=False)
    if not title or not description:return
    slides=HERO_COPY[locale]
    title.clear()
    pairs=HERO_LINES[locale]
    assert all(' '.join(pair)==slide[0] for pair,slide in zip(pairs,slides))
    for i,line in enumerate(pairs[0]):
        span=soup.new_tag('span',attrs={'class':'nexdo-hero-line'+(' nexdo-hero-accent' if i==1 else '')})
        span.string=line+(' ' if i==0 else '')
        title.append(span)
    content['data-hero-lines']=json.dumps(pairs,ensure_ascii=False,separators=(',',':'))
    description.clear()
    description.string=slides[0][1]
    content['data-nexdo-hero-rotation']=json.dumps(slides,ensure_ascii=False,separators=(',',':'))
    content['data-hero-interval']='3000'
    title['data-hero-title']='1'
    description['data-hero-description']='1'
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
        install_rotator(soup,hero,locale)
        hero.insert(0,wall)
        from platform_marquee import insert as insert_marquee
        insert_marquee(soup,hero,locale)
        from catalog_metrics import insert as insert_metrics
        insert_metrics(soup,locale)
        from latest_featured import insert as insert_latest
        insert_latest(soup,locale)
        p.write_text(str(soup),encoding='utf-8')
    print('Hero motion wall: 3 locales, actual store artwork, alternating columns')
