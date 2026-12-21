#!/usr/bin/env python3
"""Idempotent, source-grounded SEO enhancement for all NEXDO HTML.

Run *after* generators and before committing/deploying, on every publishing run.
Never make up Google volumes, software ratings, reviews, prices, or downloads.
"""
from __future__ import annotations
import html
import json
import re
from pathlib import Path
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from incremental_cache import StageCache, script_version, text_sha256

ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
BASE='https://nexdo.tech'
LOCALES=('en','fr','ar')
CATEGORY={
 'security-tools.html':{
  'en':('Free Security & Privacy Tools for PC | NEXDO','Explore PC security, antivirus, password managers and privacy tools with publisher links, verified sources and practical app information.','security software, free antivirus, password manager, privacy tools, PC security'),
  'fr':('Logiciels gratuits de sécurité et confidentialité PC | NEXDO','Découvrez des antivirus, gestionnaires de mots de passe et outils de confidentialité pour PC, avec des liens vers les éditeurs.','logiciel sécurité PC, antivirus gratuit, gestionnaire mots de passe, confidentialité'),
  'ar':('برامج الحماية والخصوصية للكمبيوتر | NEXDO','تصفح أدوات الحماية والخصوصية ومكافحة الفيروسات وإدارة كلمات المرور للحاسوب مع روابط الناشرين الرسمية.','حماية الكمبيوتر, مكافحة الفيروسات, مدير كلمات المرور, الخصوصية')},
 'productivity-apps.html':{
  'en':('Best Productivity Apps & Free PC Tools | NEXDO','Browse useful productivity software for notes, documents, tasks, workflow automation and collaboration with links to official publishers.','productivity apps, free PC tools, note taking, workflow automation, task management'),
  'fr':('Applications de productivité et outils PC gratuits | NEXDO','Explorez des logiciels pour les notes, documents, tâches et automatisations avec des liens directs vers les éditeurs officiels.','logiciels productivité, outils PC gratuits, prise de notes, gestion de tâches'),
  'ar':('تطبيقات الإنتاجية وأدوات الكمبيوتر | NEXDO','اكتشف برامج الملاحظات والمستندات وإدارة المهام وأتمتة العمل وروابط التحميل من الناشرين.','تطبيقات الإنتاجية, إدارة المهام, تدوين الملاحظات, برامج مجانية')},
 'creative-software.html':{
  'en':('Free Design, Video Editing & Creative Software | NEXDO','Find creative PC software for graphic design, video editing, animation, audio and 3D workflows from official developer sources.','free design software, video editing, 3D animation, audio editing, creative apps'),
  'fr':('Logiciels créatifs gratuits : vidéo, design et 3D | NEXDO','Parcourez des logiciels de design graphique, montage vidéo, animation, audio et création 3D depuis leurs sources officielles.','logiciel design gratuit, montage vidéo, création 3D, animation, audio'),
  'ar':('برامج التصميم والمونتاج والإبداع للكمبيوتر | NEXDO','تصفح برامج التصميم والمونتاج والصوت والرسوم المتحركة والتصميم ثلاثي الأبعاد من مصادر المطورين الرسمية.','برامج التصميم, المونتاج, الرسوم ثلاثية الأبعاد, تحرير الصوت')},
 'system-utilities.html':{
  'en':('Free PC Utilities & System Tools for Windows | NEXDO','Explore archive managers, system monitoring, file utilities and maintenance tools for PC with clear publisher and download information.','PC utilities, Windows tools, file compression, system monitoring, free utilities'),
  'fr':('Utilitaires PC et outils système gratuits | NEXDO','Découvrez des outils de compression, gestion des fichiers, surveillance et maintenance système avec leurs liens officiels.','utilitaires PC, outils Windows, compression fichiers, maintenance système'),
  'ar':('أدوات النظام والبرامج المساعدة للكمبيوتر | NEXDO','تصفح أدوات إدارة الملفات والضغط ومراقبة النظام وصيانة الكمبيوتر مع روابط المصادر الرسمية.','أدوات ويندوز, ضغط الملفات, صيانة الكمبيوتر, أدوات النظام')},
 'developer-tools.html':{
  'en':('Developer Tools, Code Editors & AI Coding Apps | NEXDO','Browse code editors, developer utilities, terminal tools and AI-assisted coding software with links to official release pages.','developer tools, code editor, AI coding assistant, terminal, programming software'),
  'fr':('Outils développeur et éditeurs de code IA | NEXDO','Explorez les éditeurs de code, terminaux, outils de programmation et assistants de développement IA depuis les éditeurs officiels.','outils développeur, éditeur code, assistant programmation IA, terminal'),
  'ar':('أدوات المطورين ومحررات الأكواد والبرمجة بالذكاء الاصطناعي | NEXDO','اكتشف محررات الأكواد وأدوات البرمجة والمساعدة بالذكاء الاصطناعي مع روابط الإصدارات الرسمية.','أدوات المطورين, محرر الأكواد, البرمجة بالذكاء الاصطناعي, الطرفية')}
}
VERTICAL={
 'mobile':{
  'en':('Mobile AI Chat Apps & AI Assistants for iPhone | NEXDO','Discover AI chat, virtual assistant and productivity apps for iPhone and iPad with authentic App Store listings and publisher links.','AI chat apps, AI assistant iPhone, iOS AI apps, chatbots, mobile productivity'),
  'fr':('Applications IA et chat pour iPhone et iPad | NEXDO','Découvrez les assistants IA, chatbots et applications de productivité iPhone et iPad à partir des fiches officielles App Store.','applications IA iPhone, chatbot, assistant IA, iOS'),
  'ar':('تطبيقات الدردشة والمساعد الذكي للآيفون | NEXDO','اكتشف تطبيقات الدردشة والمساعد الذكي للآيفون والآيباد مع روابط صفحات App Store الأصلية.','تطبيقات الذكاء الاصطناعي, مساعد ذكي, آيفون, شات بوت')},
 'games':{
  'en':('Free Mobile & Browser Games to Discover | NEXDO','Browse mobile and browser games with original developer listings, official game links and useful platform details.','mobile games, browser games, free games, iPhone games, online games'),
  'fr':('Jeux mobiles et jeux navigateur gratuits | NEXDO','Découvrez des jeux pour mobile et navigateur avec leurs liens officiels et informations sur les plateformes compatibles.','jeux mobiles, jeux navigateur, jeux gratuits, jeux iPhone'),
  'ar':('ألعاب الهاتف والمتصفح المجانية | NEXDO','تصفح ألعاب الهاتف والمتصفح مع الروابط الرسمية ومعلومات المنصات وطريقة الوصول إلى الألعاب.','ألعاب الهاتف, ألعاب المتصفح, ألعاب مجانية, ألعاب آيفون')}
}
for k,names in zip(('wordpress-plugins','ai-tools','mcp','browser-extensions','tv-apps'),[["WordPress Plugins","Extensions WordPress","إضافات ووردبريس"],["AI Tools","Outils IA","أدوات الذكاء الاصطناعي"],["MCP Servers","Serveurs MCP","خوادم MCP"],["Browser Extensions","Extensions navigateur","إضافات المتصفح"],["TV Apps","Applications TV","تطبيقات التلفاز"]]):
    VERTICAL[k]={lang:(names[i]+' | NEXDO',names[i]+' — '+('Discover tools with original source links.','Découvrez les outils et leurs sources.','اكتشف الأدوات ومصادرها الأصلية.')[i],names[i]) for i,lang in enumerate(LOCALES)}
HOME={
 'en':('MCP Servers, AI Tools, PC Software, Mobile Apps, Web Apps, Browser Extensions, WordPress Plugins, TV Apps & Games | NEXDO','Discover MCP servers, AI tools, PC software, mobile, web and TV apps, browser extensions, WordPress plugins and games. Explore official sources and downloads.'),
 'fr':('Serveurs MCP, outils IA, logiciels PC, applications mobiles, web et TV, extensions navigateur, plugins WordPress et jeux | NEXDO','Découvrez les serveurs MCP, les outils IA, les logiciels PC, les applications mobiles, web et TV, les extensions navigateur, les plugins WordPress et les jeux avec leurs sources officielles.'),
 'ar':('خوادم MCP، أدوات الذكاء الاصطناعي، برامج الكمبيوتر، تطبيقات الهاتف والويب والتلفاز، إضافات المتصفح وووردبريس والألعاب | NEXDO','اكتشف خوادم MCP وأدوات الذكاء الاصطناعي وبرامج الكمبيوتر وتطبيقات الهاتف والويب والتلفاز وإضافات المتصفح وووردبريس والألعاب مع روابط المصادر الرسمية.')
}
HEAD_CLOSE=re.compile(r'</head\s*>',re.I)
TITLE=re.compile(r'<title\b[^>]*>.*?</title\s*>',re.I|re.S)
IMG=re.compile(r'<img\b[^>]*>',re.I|re.S)
ATTR=re.compile(r'([:\w-]+)\s*=\s*(["\'])(.*?)\2',re.I|re.S)

def set_title(page,value):
    tag='<title>'+html.escape(value)+'</title>'
    return TITLE.sub(lambda _:tag,page,count=1) if TITLE.search(page) else HEAD_CLOSE.sub(lambda _:tag+'</head>',page,count=1)

def upsert_meta(page,key,value,attr='name'):
    pattern=re.compile(r'<meta\b(?=[^>]*\b'+attr+r'\s*=\s*["\']'+re.escape(key)+r'["\'])[^>]*>',re.I|re.S)
    tag='<meta '+attr+'="'+html.escape(key,quote=True)+'" content="'+html.escape(value,quote=True)+'">'
    return pattern.sub(lambda _:tag,page,count=1) if pattern.search(page) else HEAD_CLOSE.sub(lambda _:tag+'</head>',page,count=1)

def has_schema(soup,kind):
    for s in soup.select('script[type="application/ld+json"]'):
        try:
            j=json.loads(s.string or s.get_text())
            nodes=(j.get('@graph',[]) if isinstance(j,dict) else [])
            nodes=nodes+[j] if isinstance(j,dict) else []
            if any(kind in (n.get('@type') if isinstance(n.get('@type'),list) else [n.get('@type')]) for n in nodes if isinstance(n,dict)):
                return True
        except (ValueError,AttributeError,TypeError):
            pass
    return False

def category_for(path):
    short=path.relative_to(SITE).parts
    locale=short[0] if short[0] in ('fr','ar') else 'en'
    parts=short[1:] if locale!='en' else short
    if len(parts)==1 and parts[0] in CATEGORY:return locale,'category',CATEGORY[parts[0]][locale],parts
    if parts in (('index.html',),()):return locale,'home',(*HOME[locale],''),parts
    if len(parts)==2 and parts[1]=='index.html' and parts[0] in VERTICAL:return locale,'category',VERTICAL[parts[0]][locale],parts
    return locale,'other',None,parts

def ensure_image_alts(page):
    # App card title is the accessible image label; decorative/brand images are not search-spammed.
    def article_replace(m):
        block=m.group(0)
        title=re.search(r'<h[23]\b[^>]*>(?:<a[^>]*>)?(.{1,240}?)(?:</a>)?</h[23]>',block,re.I|re.S)
        if not title:
            title=re.search(r'\bdata-name=(["\'])(.*?)\1',block,re.I|re.S)
            name=html.unescape(title.group(2)).strip() if title else 'Application'
        else:name=re.sub(r'<[^>]*>','',html.unescape(title.group(1))).strip()
        def rewrite_img(im):
            tag=im.group(0)
            old=re.search(r'\balt\s*=\s*(["\'])(.*?)\1',tag,re.I|re.S)
            source=re.search(r'\bsrc\s*=\s*(["\'])(.*?)\1',tag,re.I|re.S)
            src=html.unescape(source.group(2)) if source else ''
            default=(name+' — official app artwork' if ('mzstatic.com' in src or 'favicon' in src or 'raw.githubusercontent.com' in src)
                     else name+' — software preview')
            current=html.unescape(old.group(2)) if old else ''
            bad=(not current.strip() or 'not an app screenshot' in current or 'GitHub repository preview' in current)
            if old and not bad:return tag
            if old:tag=tag[:old.start()]+tag[old.end():]
            return tag[:-1].rstrip()+' alt="'+html.escape(default,quote=True)+'">'
        return IMG.sub(rewrite_img,block)
    page=re.sub(r'<article\b[^>]*>.*?</article\s*>',article_replace,page,flags=re.I|re.S)
    def missing(m):
        tag=m.group(0)
        if re.search(r'\balt\s*=',tag,re.I):return tag
        return tag[:-1].rstrip()+' alt="" aria-hidden="true">'
    return IMG.sub(missing,page)

def canonical_for(file,soup):
    existing=soup.select_one('link[rel="canonical"]')
    if existing and existing.get('href','').startswith(BASE+'/'):return existing['href']
    rel=file.relative_to(SITE).as_posix()
    if rel.endswith('index.html'):rel=rel[:-10]
    return BASE+'/'+rel

def enhance(file):
    text=file.read_text(encoding='utf-8')
    if not HEAD_CLOSE.search(text):return False
    locale,kind,entry,parts=category_for(file)
    soup=BeautifulSoup(text,'html.parser')
    title=soup.title.get_text(' ',strip=True) if soup.title else 'NEXDO'
    desc_node=soup.find('meta',attrs={'name':'description'})
    desc=desc_node.get('content','').strip() if desc_node else ''
    if entry:
        title,desc,keywords=entry
        text=set_title(text,title)
        text=upsert_meta(text,'description',desc)
        text=upsert_meta(text,'keywords',keywords) # organizational only; not a Google ranking signal
    canonical=canonical_for(file,soup)
    if not soup.select_one('link[rel="canonical"]'):
        text=HEAD_CLOSE.sub(lambda _: '<link rel="canonical" href="'+html.escape(canonical,quote=True)+'"></head>',text,count=1)
    text=upsert_meta(text,'robots','index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1')
    text=upsert_meta(text,'og:site_name','NEXDO','property')
    text=upsert_meta(text,'og:title',title,'property')
    text=upsert_meta(text,'og:description',desc,'property')
    text=upsert_meta(text,'og:url',canonical,'property')
    text=upsert_meta(text,'og:type','website' if kind!='other' else 'article','property')
    text=upsert_meta(text,'twitter:card','summary_large_image')
    text=upsert_meta(text,'twitter:title',title)
    text=upsert_meta(text,'twitter:description',desc)
    text=upsert_meta(text,'theme-color','#f7f9fe')
    text=ensure_image_alts(text)
    path='/'+file.relative_to(SITE).as_posix()
    if locale!='en':
        path='/'+('/'.join(parts))
        if not path.startswith('/'):path='/'+path
    if path.endswith('/index.html'):path=path[:-10]
    graph=[]
    if kind=='home':
        graph.extend([
         {'@type':'Organization','@id':BASE+'/#organization','name':'NEXDO','url':BASE+'/'},
         {'@type':'WebSite','@id':BASE+'/#website','name':'NEXDO','url':BASE+'/',
          'inLanguage':list(LOCALES),'publisher':{'@id':BASE+'/#organization'}}])
    h1=soup.find('h1')
    visible_title=h1.get_text(' ',strip=True) if h1 else title.replace(' | NEXDO','')
    page_type='CollectionPage' if kind=='category' else 'WebPage'
    graph.append({'@type':page_type,'@id':canonical+'#webpage','url':canonical,'name':title,
                  'description':desc,'inLanguage':locale,'isPartOf':{'@id':BASE+'/#website'}})
    if kind=='category':
        cards=soup.select('.flip-card[data-card],.v-card')
        items=[]
        for i,card in enumerate(cards[:150],1):
            name=(card.get('data-name') or '')
            if not name:
                h=card.select_one('h2 a, h3')
                name=h.get_text(' ',strip=True) if h else ''
            link=card.select_one('.app-detail-link[href],.v-card h2 a[href],h2 a[href]')
            url=link.get('href','') if link else ''
            if name and url.startswith('/') and len(items)<150:
                items.append({'@type':'ListItem','position':len(items)+1,'name':name,
                              'url':BASE+url})
        if items:
            graph.append({'@type':'ItemList','name':visible_title,'numberOfItems':len(items),
                          'itemListElement':items})
    if kind=='other' and '/apps/' in canonical and not has_schema(soup,'SoftwareApplication'):
        graph.append({'@type':'SoftwareApplication','name':visible_title,'url':canonical,
                      'description':desc})
    # Never invent aggregateRating, ratingCount, price, offers or search traffic.
    if graph:
        schema={'@context':'https://schema.org','@graph':graph}
        # Namespaced signature allows update without duplicate schema on retries.
        mark='data-getnexdo-seo="v1"'
        tag='<script type="application/ld+json" '+mark+'>'+json.dumps(schema,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+'</script>'
        text=re.sub(r'<script\b[^>]*data-getnexdo-seo=["\']v1["\'][^>]*>.*?</script\s*>','',text,flags=re.I|re.S)
        text=HEAD_CLOSE.sub(lambda _:tag+'</head>',text,count=1)
    old=file.read_text(encoding='utf-8')
    if text!=old:
        file.write_text(text,encoding='utf-8')
        return True
    return False

def run(only_policies=False,paths=None):
    from site_policies import prepare,finish,policy_files
    if not only_policies and paths is None:
        from migrate_domain import migrate
        migrate()
    prepare()
    targets=policy_files() if only_policies else sorted(paths) if paths is not None else sorted(SITE.rglob('*.html'))
    cache=None if only_policies else StageCache('seo_enhance',script_version(Path(__file__)))
    valid_keys=set()
    changed=0;total=0
    for idx,file in enumerate(targets,1):
        if file.name=='locker.html':continue # private optional offer pages are not search landing pages
        total+=1
        rel=file.relative_to(SITE).as_posix()
        valid_keys.add(rel)
        is_detail=('/apps/' in '/'+rel or '/blog/' in '/'+rel) and file.name=='index.html'
        if cache is not None and is_detail:
            old_text=file.read_text(encoding='utf-8')
            in_digest=text_sha256(old_text)
            hit,_=cache.match(rel,in_digest)
            if hit:
                continue
            did_change=enhance(file)
            changed+=did_change
            cache.update(rel,text_sha256(file.read_text(encoding='utf-8')) if did_change else in_digest)
        else:
            changed+=enhance(file)
        if idx % 500 == 0 or idx == len(targets):
            print(f'SEO ENHANCE PROGRESS: {idx}/{len(targets)}',flush=True)
    if cache is not None:
        if paths is None:cache.prune(valid_keys)
        cache.save()
    from page_quality import run as improve_pages
    subset=targets if (only_policies or paths is not None) else None
    improve_pages(paths=subset, skip_catalog=only_policies)
    finish(paths=subset)
    if not only_policies:
        from adsense_compliance import run as compliance_preflight
        compliance_preflight(paths=subset)
    print(f'SEO ENHANCED: {changed}/{total} indexable HTML pages; unique category intent, social metadata, real counts and image alts',flush=True)

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('--only-policies',action='store_true',help='Regenerate and enhance only the 30 localized Footer/policy pages')
    args=ap.parse_args()
    run(only_policies=args.only_policies)
