"""Static, localized app guides and first-paint improvements; no invented claims."""
from pathlib import Path
import re
from bs4 import BeautifulSoup
from incremental_cache import StageCache, script_version, text_sha256
SITE=Path(__file__).resolve().parents[1]/'site'
CSS=['nexdo-design-system.css','nexdo-flat-glass.css','brand-flip-cards.css','detail-artwork.css','site-detail.css','platform-downloads.css','page-quality.css']
THEME="""try{var t=localStorage.getItem('nexdo-theme');t=t==='system'?(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'):t==='dark'?'dark':'light';document.documentElement.dataset.theme=t;document.documentElement.style.colorScheme=t}catch(e){}"""
WORDS={
'en':('Table of contents','How it works','Frequently asked questions','Overview','Features and limitations','Download and compatibility','Related apps','What is {n}?','What can I use {n} for?','Where can I get {n}?','Which devices support {n}?','Is {n} free?','Open the official publisher or store link above and follow its installation or access instructions.','Check the publisher for current prices, subscriptions and in-app purchases.','Check the official listing for current device and OS requirements.','Start with the app’s documented features below; the publisher’s instructions explain the exact controls.'),
'fr':('Sommaire','Comment ça fonctionne','Questions fréquentes','Présentation','Fonctions et limites','Téléchargement et compatibilité','Applications similaires','Qu’est-ce que {n} ?','À quoi sert {n} ?','Où obtenir {n} ?','Quels appareils prennent en charge {n} ?','{n} est-il gratuit ?','Ouvrez le lien officiel de l’éditeur ou de la boutique ci-dessus et suivez ses instructions.','Consultez l’éditeur pour les tarifs, abonnements et achats intégrés actuels.','Consultez la fiche officielle pour connaître les exigences système actuelles.','Découvrez les fonctions documentées ci-dessous ; les instructions de l’éditeur précisent les commandes.'),
'ar':('جدول المحتويات','كيف يعمل التطبيق','الأسئلة الشائعة','نظرة عامة','الميزات والقيود','التحميل والتوافق','تطبيقات مشابهة','ما هو {n}؟','فيم يمكن استخدام {n}؟','من أين أحصل على {n}؟','ما الأجهزة التي تدعم {n}؟','هل {n} مجاني؟','افتح رابط الناشر أو المتجر الرسمي أعلاه واتبع تعليماته للتثبيت أو الوصول.','راجع الناشر لمعرفة الأسعار والاشتراكات والمشتريات داخل التطبيق.','راجع الصفحة الرسمية لمعرفة متطلبات الجهاز والنظام الحالية.','اطلع على الميزات الموضحة أدناه، واتبع تعليمات الناشر لمعرفة طريقة الاستخدام الدقيقة.')}
def add(s,parent,tag,txt=None,**attrs):
    node=s.new_tag(tag,attrs=attrs)
    if txt:node.string=txt
    parent.append(node)
    return node
def text(node):return node.get_text(' ',strip=True) if node else ''
def enhance(p):
    old=p.read_text(encoding='utf-8')
    s=BeautifulSoup(old,'html.parser')
    if not s.head or not s.body:return False
    if not s.select_one('script[data-nexdo-first-paint]'):
        n=s.new_tag('script',attrs={'data-nexdo-first-paint':'1'});n.string=THEME
        first=s.head.find('link',rel='stylesheet')
        if first:first.insert_before(n)
        else:s.head.append(n)
    for css in CSS:
        href='/assets/'+css
        link=s.select_one('link[href="'+href+'"]')
        if not link:link=add(s,s.head,'link',rel='stylesheet',href=href)
        if css==CSS[0]:link['data-nexdo-design']='1'
    # Keep stylesheet ordering stable, before the deferred navigation upgrades.
    for img in s.select('img'):
        img['decoding']='async'
        if not img.get('loading'):img['loading']='lazy'
    hero=s.select_one('.detail-media img,.v-detail-image img')
    if hero:hero['loading']='eager';hero['fetchpriority']='high'
    article=s.select_one('.detail-copy,.v-article')
    if article and '/apps/' in '/'+p.relative_to(SITE).as_posix():
        lang=(s.html.get('lang','en') if s.html else 'en')[:2]
        w=WORDS.get(lang,WORDS['en'])
        for n in s.select('[data-nexdo-guide]'):n.decompose()
        lead=s.select_one('.detail-lead,.v-lead')
        name=text(s.select_one('.detail-crumbs [aria-current="page"]')) or text(s.select_one('h1'))
        if not name:name=p.parent.name
        desc=text(lead)
        sections=article.find_all('section',recursive=False)
        overview=text(sections[0].find('p')) if sections else desc
        features=text(sections[1].find('p')) if len(sections)>1 else desc
        platform=text(s.select_one('.detail-os,.v-kicker'))
        toc=s.new_tag('nav',attrs={'data-nexdo-guide':'toc','class':'nexdo-guide-toc','aria-label':w[0]})
        add(s,toc,'h2',w[0]);listing=add(s,toc,'ol')
        article.insert(0,toc)
        how=add(s,article,'section',**{'data-nexdo-guide':'how','id':'how-it-works'})
        add(s,how,'h2',w[1]);add(s,how,'p',desc or overview)
        add(s,how,'p',features if features and features!=desc else w[15])
        add(s,how,'p',w[12])
        faq=add(s,article,'section',**{'data-nexdo-guide':'faq','id':'faq','class':'nexdo-guide-faq'})
        add(s,faq,'h2',w[2])
        for q,a in zip(w[7:12],[overview or desc or w[15],features or desc or w[15],w[12],(platform+' — ' if platform else '')+w[14],w[13]]):
            d=add(s,faq,'details');add(s,d,'summary',q.format(n=name));add(s,d,'p',a)
        related=s.select_one('.detail-related,.v-related')
        if related:related['id']='related-apps'
        for i,section in enumerate(article.find_all('section',recursive=False)):
            h=section.find('h2')
            if not h:continue
            if not section.get('id'):section['id']='guide-section-'+str(i+1)
            add(s,add(s,listing,'li'),'a',text(h),href='#'+section['id'])
        if related:add(s,add(s,listing,'li'),'a',w[6],href='#related-apps')
        # Existing publisher-derived lead supplies page-specific search snippets.
        meta=s.find('meta',attrs={'name':'description'})
        if meta and len(meta.get('content',''))<70 and desc:
            snippet=desc[:157].rsplit(' ',1)[0]+'…' if len(desc)>160 else desc
            meta['content']=snippet
            for m in s.select('meta[property="og:description"],meta[name="twitter:description"]'):m['content']=snippet
    new=str(s)
    if new!=old:p.write_text(new,encoding='utf-8');return True
    return False
def run(paths=None, skip_catalog=False):
    pages=[p for p in (paths if paths is not None else SITE.rglob('*.html')) if p.name!='locker.html']
    cache=StageCache('page_quality',script_version(Path(__file__),SITE/'assets/page-quality.css'))
    changed=0
    valid_keys=set()
    for p in sorted(pages):
        rel=p.relative_to(SITE).as_posix()
        valid_keys.add(rel)
        is_detail=('/apps/' in '/'+rel or '/blog/' in '/'+rel) and p.name=='index.html'
        if is_detail:
            digest=text_sha256(p.read_text(encoding='utf-8'))
            hit,_=cache.match(rel,digest)
            if hit:continue
            did=enhance(p)
            changed+=did
            cache.update(rel,text_sha256(p.read_text(encoding='utf-8')) if did else digest)
        else:
            changed+=enhance(p)
    if paths is None:cache.prune(valid_keys)
    cache.save()
    if not skip_catalog:
        from hero_motion import render as render_hero
        render_hero()
        from catalog_reviews import run as enrich_catalog
        enrich_catalog()
        from catalog_filters import run as build_filters
        build_filters()
    print(f'PAGE QUALITY: {changed}/{len(pages)} pages; localized static guides and first-paint CSS',flush=True)
if __name__=='__main__':run()
