"""Real store ratings and directory-only sidebar. No synthetic ratings."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
from urllib.parse import urlencode,urlparse
from urllib.request import urlopen,Request
from bs4 import BeautifulSoup
import json,re
from incremental_cache import StageCache, script_version, text_sha256
ROOT=Path(__file__).resolve().parents[1];SITE=ROOT/'site'
CACHE=SITE/'assets/catalog-ratings.json'
KINDS=(('pc','apps','published.json'),('mobile','mobile/apps','mobile-published.json'),('games','games/apps','games-published.json'),('wordpress-plugins','wordpress-plugins/apps','wordpress-plugins-published.json'),('ai-tools','ai-tools/apps','ai-tools-published.json'),('mcp','mcp/apps','mcp-published.json'),('browser-extensions','browser-extensions/apps','browser-extensions-published.json'),('tv-apps','tv-apps/apps','tv-apps-published.json'))
TEXT={
'en':('Rating unavailable','App Store rating (US)','ratings','Latest in this category','Explore more','No verified rating is available for this app.','Source: US App Store','GitHub stars are not user ratings.'),
'fr':('Note indisponible','Note App Store (US)','évaluations','Nouveautés de cette catégorie','Découvrir plus','Aucune note vérifiée disponible pour cette application.','Source : App Store américain','Les étoiles GitHub ne sont pas des notes utilisateurs.'),
'ar':('التقييم غير متاح','تقييم App Store (أمريكا)','تقييم','أحدث التطبيقات في هذا القسم','اكتشف المزيد','لا يوجد تقييم موثّق لهذا التطبيق.','المصدر: متجر App Store الأمريكي','نجوم GitHub ليست تقييمات المستخدمين.')}
def records():
    rows={}
    for kind,folder,file in KINDS:
        state=ROOT/'auto_agent/state'/file
        for r in (json.loads(state.read_text(encoding='utf-8')) if state.exists() else []):
            slug=r.get('slug')
            if slug and (SITE/folder/slug/'index.html').is_file():rows['/'+folder+'/'+slug+'/']=dict(r,kind=kind)
    return rows
def valid(score,count):
    return isinstance(score,(int,float)) and not isinstance(score,bool) and 0<score<=5 and isinstance(count,int) and count>0
def read_cache():
    try:return json.loads(CACHE.read_text(encoding='utf-8'))
    except (OSError,ValueError):return {'items':{}}
def refresh(rows):
    old=read_cache();items=old.get('items',{});now=datetime.now(timezone.utc)
    ids={}
    for key,r in rows.items():
        match=re.fullmatch(r'apple-(\d+)',str(r.get('id','')))
        if not match:continue
        aid=match[1];ids[aid]=key
        if valid(r.get('rating_average'),r.get('rating_count')) and r.get('rating_checked_at'):
            current=items.get(aid,{})
            if r['rating_checked_at']>current.get('checked_at',''):
                items[aid]={'score':round(r['rating_average'],2),'count':r['rating_count'],'checked_at':r['rating_checked_at']}
    todo=[]
    for aid in ids:
        try:fresh=now-datetime.fromisoformat(items[aid]['checked_at'])<timedelta(days=2)
        except (KeyError,ValueError,TypeError):fresh=False
        if not fresh:todo.append(aid)
    for offset in range(0,len(todo),30):
        try:
            url='https://itunes.apple.com/lookup?'+urlencode({'id':','.join(todo[offset:offset+30]),'country':'us','entity':'software'})
            with urlopen(Request(url,headers={'User-Agent':'GET-NEXDO public catalog ratings/1.0'}),timeout=10) as res:data=json.load(res)
            for r in data.get('results',[]):
                aid=str(r.get('trackId',''));score=r.get('averageUserRating');count=r.get('userRatingCount')
                if aid in ids and valid(score,count):
                    items[aid]={'score':round(score,2),'count':count,'checked_at':now.isoformat()}
                elif aid in ids and isinstance(count,int) and count==0:
                    items.pop(aid,None)
        except Exception as e:print('WARN store rating refresh:',str(e)[:160])
    ratings={key:items[aid] for aid,key in ids.items() if aid in items and valid(items[aid].get('score'),items[aid].get('count'))}
    from store_ratings import refresh_extra
    ratings.update(refresh_extra(rows,items,now))
    CACHE.parent.mkdir(parents=True,exist_ok=True)
    CACHE.write_text(json.dumps({'items':items,'ratings':ratings},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    return ratings
def canonical(href):
    path=urlparse(href or '').path
    path=re.sub(r'^/(fr|ar)(?=/)','',path)
    return '/'+path.strip('/').removesuffix('/index.html').strip('/')+'/'
def rating_source(entry,lang):
    source=entry.get('source','apple')
    labels={'mozilla':'Mozilla Add-ons','wordpress':'WordPress.org','google_play':'Google Play (US)','apple':'App Store (US)'}
    return labels.get(source,source)

def rating_count_label(entry,lang):
    if entry.get('count_kind')=='reviews':return {'en':'reviews','fr':'avis','ar':'مراجعة'}[lang]
    return TEXT[lang][2]

def badge(soup,href,lang,ratings,detail=False):
    t=TEXT[lang];entry=ratings.get(canonical(href));node=soup.new_tag('span',attrs={'class':'nexdo-app-rating','data-nexdo-rating':'1'})
    star=soup.new_tag('span',attrs={'class':'nexdo-rating-star','aria-hidden':'true'});star.string='★' if entry else '☆';node.append(star)
    label=soup.new_tag('span',attrs={'class':'nexdo-rating-value'})
    if entry and entry.get('kind')=='github':
        label.string=f"{entry['stars']:,} GitHub Stars"
        node['title']=t[7];node['aria-label']=label.string+' — '+t[7]
        node['data-nexdo-github-stars']='1'
    elif entry:
        label.string=f"{entry['score']:.1f}/5"
        source=rating_source(entry,lang);count_label=rating_count_label(entry,lang)
        node['title']=f"{source} · {entry['score']:.1f}/5 · {entry['count']:,} {count_label} · {entry['checked_at'][:10]}"
        node['aria-label']=node['title']
        label.string+=f" · {entry['count']:,}" + (f" {count_label} · {source} · {entry['checked_at'][:10]}" if detail else '')
    else:
        label.string=t[5] if detail else '—'
        node['title']=t[0];node['aria-label']=t[0]
    node.append(label);return node
def card_data(card):
    link=card.select_one('.app-detail-link[href],.v-card-intro h2 a[href],a.v-image[href]')
    image=card.select_one('.front-preview img,.v-image img')
    name=card.select_one('.card-info h3,.v-card-intro h2')
    desc=card.select_one('.card-info p,.v-summary')
    if not link or not image or not name:return None
    return {'href':link['href'],'image':image.get('src',''),'name':name.get_text(' ',strip=True),'desc':desc.get_text(' ',strip=True) if desc else ''}
def layout(soup,main,listing,lang,ratings,rows):
    if main.select_one('.nexdo-category-shell'):return
    candidates=[x for c in listing.select('.flip-card[data-card],.v-card') if (x:=card_data(c))]
    if not candidates:return
    candidates.sort(key=lambda x:rows.get(canonical(x['href']),{}).get('selected_date') or rows.get(canonical(x['href']),{}).get('discovered_at') or '',reverse=True)
    shell=soup.new_tag('div',attrs={'class':'nexdo-category-shell'})
    # Preserve filter IDs and original cards. Wrap the listing only, keeping the original page heading and search controls.
    listing.insert_before(shell);shell.append(listing.extract())
    main['class']=list(dict.fromkeys(main.get('class',[])+['nexdo-category-page']))
    side=soup.new_tag('aside',attrs={'class':'nexdo-category-sidebar','aria-label':TEXT[lang][3]})
    h=soup.new_tag('h2');h.string=TEXT[lang][3];side.append(h)
    for i,item in enumerate(candidates[:7]):
        a=soup.new_tag('a',href=item['href'],attrs={'class':'nexdo-sidebar-app'+(' nexdo-sidebar-lead' if i==0 else '')})
        img=soup.new_tag('img',src=item['image'],alt='',loading='lazy',decoding='async',width='72',height='72')
        copy=soup.new_tag('div',attrs={'class':'nexdo-sidebar-copy'})
        title=soup.new_tag('strong');title.string=item['name'];copy.append(title)
        if item['desc']:
            p=soup.new_tag('p');p.string=item['desc'][:100];copy.append(p)
        copy.append(badge(soup,item['href'],lang,ratings));a.append(img);a.append(copy);side.append(a)
    shell.append(side)
def category_hero(soup,main,wall):
    """Reuse the homepage wall without repeating the category heading or changing catalog data."""
    if not wall:return
    from copy import deepcopy
    hero=main.select_one('.nexdo-category-hero, .hero, .v-hero')
    if not hero:
        # Latest PC uses a section head rather than a separate hero.
        head=main.select_one('.section-head')
        title=head.select_one('h1') if head else None
        if not title:return
        hero=soup.new_tag('section',attrs={'class':'hero'})
        main.insert(0,hero)
        content=soup.new_tag('div',attrs={'class':'nexdo-motion-copy'})
        hero.append(content)
        source=title.parent
        if source is not head:
            for child in list(source.contents):content.append(child.extract())
            source.decompose()
        else:
            for child in list(head.contents):
                if getattr(child,'name',None) in ('h1','p') or 'kicker' in getattr(child,'attrs',{}).get('class',[]):content.append(child.extract())
    hero['class']=list(dict.fromkeys(hero.get('class',[])+['hero','nexdo-motion-hero','nexdo-category-hero']))
    hero.attrs.pop('style',None)
    for old in hero.select('.hero-collage,.nexdo-hero-wall,.hero-actions'):old.decompose()
    content=hero.select_one(':scope > .nexdo-motion-copy')
    if not content:
        first=hero.find('div',recursive=False)
        if first and first.find('h1'):
            content=first
            content['class']=list(dict.fromkeys(content.get('class',[])+['nexdo-motion-copy']))
        else:
            content=soup.new_tag('div',attrs={'class':'nexdo-motion-copy'})
            for child in list(hero.contents):content.append(child.extract())
            hero.append(content)
    # Preserve counts, search, filters and #library. Remove only redundant descriptive heading.
    for head in main.select('.section-head'):
        for block in head.find_all('div',recursive=False):
            if block.find('h2') and not block.select_one('#resultCount'):
                block.decompose()
        if not head.get_text(strip=True) and not head.find(True):head.decompose()
        else:head['class']=list(dict.fromkeys(head.get('class',[])+['nexdo-count-only']))
    if 'wrap' in main.get('class',[]):
        main['class']=list(dict.fromkeys(main.get('class',[])+['nexdo-wide-directory']))
    cloned=deepcopy(wall)
    for img in cloned.select('img'):
        img['loading']='lazy';img['fetchpriority']='low'
    hero.insert(0,cloned)

def guide_artwork(home_soup):
    from urllib.parse import urljoin
    by_name={};by_url={}
    for card in home_soup.select('.flip-card[data-card],.v-card'):
        data=card_data(card)
        if not data:continue
        path=urlparse(urljoin('https://nexdo.tech/',data['href'])).path
        if not path.startswith('/') or '..' in path.split('/'):continue
        item=dict(data,href=path)
        official=card.select_one('.back-link[href],.v-btn[href]')
        if official:by_url[official['href'].rstrip('/')]=item
        by_name[data['name'].strip().casefold()]=item
    return by_name,by_url

def enhance_editorial(soup,main,index,lang):
    from urllib.parse import urljoin
    by_name,by_url=index
    labels={'en':'App details','fr':'Fiche de l’application','ar':'تفاصيل التطبيق'}
    for section in main.select('.guide-section'):
        for article in section.select('.guide-list > article.guide'):
            title=article.select_one('h3')
            official=article.select_one('a[href]:not(.nexdo-editorial-detail):not(.nexdo-editorial-media)')
            if not title or not official:continue
            name=re.split(r': practical overview| — guide d’utilisation| — دليل الاستخدام',title.get_text(' ',strip=True),maxsplit=1)[0].strip()
            item=by_name.get(name.casefold()) or by_url.get(official['href'].rstrip('/'))
            for old in article.select('.nexdo-editorial-media,.nexdo-editorial-detail'):old.decompose()
            if not item:continue
            path=SITE/item['href'].lstrip('/')
            detail_path=path/'index.html' if path.is_dir() else path
            src=urljoin('/' if lang=='en' else '/'+lang+'/',item['image']);alt=item['name']
            if detail_path.is_file():
                detail=BeautifulSoup(detail_path.read_text(encoding='utf-8'),'html.parser')
                art=detail.select_one('.detail-media img[src],.v-detail-image img[src]')
                if art:
                    src=urljoin(item['href'],art['src'])
                    alt=art.get('alt') or item['name']
            if not src:continue
            media=soup.new_tag('a',href=item['href'],attrs={'class':'nexdo-editorial-media','aria-label':item['name']})
            img=soup.new_tag('img',attrs={'src':src,'alt':alt,'width':'320','height':'150','loading':'lazy','decoding':'async','referrerpolicy':'no-referrer'})
            media.append(img);article.insert(0,media)
            link=soup.new_tag('a',href=item['href'],attrs={'class':'nexdo-editorial-detail'})
            link.string=labels[lang]+' →'
            official.insert_before(link)
            official['class']=list(dict.fromkeys(official.get('class',[])+['nexdo-editorial-official']))
        section['class']=list(dict.fromkeys(section.get('class',[])+['nexdo-editorial-grid']))

RECENT_LABELS={
'en':('Recent apps','View all'),
'fr':('Applications récentes','Tout voir'),
'ar':('أحدث التطبيقات','عرض الكل')
}
SOURCE_LABELS={
'en':('Source & verification','Publisher','Source','Platform','License','Release date','Source details unavailable',
      'Partner offers are optional. You can use official links without completing an offer.'),
'fr':('Source et vérification','Éditeur','Source','Plateforme','Licence','Date de sortie','Source non renseignée',
      'Les offres partenaires sont facultatives. Les liens officiels restent accessibles sans y participer.'),
'ar':('المصدر والتحقق','الناشر','المصدر','المنصة','الترخيص','تاريخ الإصدار','بيانات المصدر غير متاحة',
      'عروض الشركاء اختيارية. يمكنك استخدام الروابط الرسمية دون إكمال أي عرض.')
}
REVIEW_COPY={
'en':('App review','What it offers','Consider before installing','Editorial assessment based on listed publisher information; not a hands-on test.','User rating','No verified numerical user rating available.','Read publisher or store information','Read editorial review','GitHub stars (community interest, not ratings)'),
'fr':('Avis éditorial','Fonctionnalités','Points à vérifier avant installation','Analyse éditoriale fondée sur les informations de l’éditeur ; aucun test pratique revendiqué.','Note des utilisateurs','Aucune note numérique vérifiée disponible.','Consulter les informations de la source','Lire l’avis éditorial','Étoiles GitHub (intérêt communautaire, pas une note)'),
'ar':('مراجعة التطبيق','ما يقدمه التطبيق','ما يجب التحقق منه قبل التثبيت','مراجعة تحريرية مبنية على معلومات الناشر، وليست اختبارا عمليا.','تقييم المستخدمين','لا يتوفر تقييم رقمي موثّق.','اطلع على معلومات الناشر أو المتجر','اقرأ المراجعة التحريرية','نجوم GitHub (اهتمام المجتمع وليست تقييما)')}
def editorial_review(soup,article,lang,record):
    t=REVIEW_COPY[lang]
    for old in article.select('[data-nexdo-editorial-review]'):old.decompose()
    copy=record.get('copy',{}).get(lang,{})
    def paragraph(section_id):
        section=article.find(id=section_id)
        p=section.find('p') if section else None
        return p.get_text(' ',strip=True) if p else ''
    overview=copy.get('summary') or paragraph('guide-section-1')
    features=copy.get('benefits') or copy.get('why') or paragraph('guide-section-2')
    caution=copy.get('limitations') or copy.get('caution') or paragraph('guide-section-3')
    assert overview and features and caution, 'Missing app-specific review material'
    section=soup.new_tag('section',attrs={'id':'app-review','data-nexdo-editorial-review':'1','class':'nexdo-editorial-review'})
    def add(tag,value):
        node=soup.new_tag(tag);node.string=value;section.append(node)
    add('h2',t[0])
    repo_url=record.get('repo_url') or record.get('source_url') or ''
    if urlparse(repo_url).hostname=='github.com' and isinstance(record.get('stars'),int) and record['stars']>=0:
        metric=soup.new_tag('p',attrs={'class':'nexdo-review-github-stars','data-nexdo-github-stars':'1'})
        metric.string=f"★ {record['stars']:,} — {t[8]}"
        section.append(metric)
    add('p',overview);add('h3',t[1]);add('p',features);add('h3',t[2]);add('p',caution);add('p',t[3])
    faq=article.find(id='faq')
    if faq:faq.insert_before(section)
    else:article.append(section)
    toc=article.select_one('.nexdo-guide-toc ol')
    if toc and not toc.select_one('a[href="#app-review"]'):
        li=soup.new_tag('li');a=soup.new_tag('a',href='#app-review');a.string=t[0];li.append(a);toc.append(li)
def source_verification_card(soup,column,lang,record,current,ratings):
    title,publisher_label,source_label,platform_label,license_label,date_label,unavailable,note=SOURCE_LABELS[lang]
    card=column.select_one(':scope > .detail-aside')
    previous_link=card.select_one('a[href]') if card else None
    source=record.get('repo_url') or record.get('source_url') or (previous_link['href'] if previous_link else '')
    previous_fields={}
    if card:
        previous_fields={term.get_text(' ',strip=True):item.get_text(' ',strip=True)
                         for term,item in zip(card.select('dl > dt'),card.select('dl > dd'))}
    publisher=(record.get('publisher') or (record.get('id') if record.get('kind')=='pc' else '')
               or previous_fields.get(publisher_label) or previous_fields.get('Publisher'))
    if not source:
        for script in soup.select('script[type="application/ld+json"]'):
            try:data=json.loads(script.string or '')
            except (TypeError,ValueError):continue
            if isinstance(data,dict) and data.get('@type') in ('SoftwareApplication','WebApplication'):
                candidate=data.get('sameAs')
                if isinstance(candidate,str) and candidate.startswith('https://'):
                    source=candidate
                    break
    parsed=urlparse(source)
    source_name=({'apps.apple.com':'Apple App Store','itunes.apple.com':'Apple App Store',
                  'play.google.com':'Google Play','github.com':'GitHub'}.get(parsed.hostname)
                 or parsed.hostname) if parsed.scheme=='https' else None

    if card is not None:
        card.decompose()
    card=soup.new_tag('aside',attrs={'class':'detail-aside','data-nexdo-source-card':'1',
                                   'aria-labelledby':'app-source-verification-title'})
    heading=soup.new_tag('h2',id='app-source-verification-title')
    heading.string=title
    card.append(heading)
    details=soup.new_tag('dl')
    link=None
    if source_name:
        link=soup.new_tag('a',href=source,target='_blank',rel='noopener noreferrer')
        link.string=source_name+' ↗'
    license_id=record.get('license') or previous_fields.get(license_label) or previous_fields.get('License identifier')
    if license_id in ('NOASSERTION','NONE','OTHER','Unknown'):license_id=None
    release=str(record.get('last_release') or record.get('release_date')
                or previous_fields.get(date_label) or previous_fields.get('Release date') or '')[:10]
    date=None
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}',release):
        date=soup.new_tag('time',datetime=release)
        date.string=release
    for label,value in ((publisher_label,publisher),(source_label,link or unavailable),
                        (platform_label,record.get('platform') or previous_fields.get(platform_label)),(license_label,license_id),(date_label,date)):
        if not value:continue
        term=soup.new_tag('dt');term.string=label
        item=soup.new_tag('dd',dir='auto')
        item.append(value)
        details.extend((term,item))
    t=REVIEW_COPY[lang]
    term=soup.new_tag('dt');term.string=t[4]
    value=soup.new_tag('dd',attrs={'data-nexdo-source-review':'1'})
    entry=ratings.get(canonical(current))
    if entry and entry.get('kind')!='github':value.append(badge(soup,current,lang,ratings,True))
    else:value.string=t[5]
    details.extend((term,value))
    if isinstance(record.get('stars'),int) and record['stars']>=0 and parsed.hostname=='github.com':
        term=soup.new_tag('dt');term.string=t[8];value=soup.new_tag('dd');value.string=f"{record['stars']:,}";details.extend((term,value))
    card.append(details)
    review_link=soup.new_tag('a',href='#app-review',attrs={'class':'nexdo-source-review-link','data-nexdo-review-link':'1'});review_link.string=t[7];card.append(review_link)
    if source_name:
        direct=soup.new_tag('a',href=source,target='_blank',rel='noopener noreferrer',attrs={'class':'nexdo-source-review-link','data-nexdo-review-link':'1'});direct.string=t[6];card.append(direct)
    disclosure=soup.new_tag('p');disclosure.string=note
    card.append(disclosure)
    column.insert(0,card)

def detail_recent_sidebar(soup,main,lang,current,featured,rows,ratings):
    kind=current.strip('/').split('/')[0] if current.strip('/').split('/')[0] in ('wordpress-plugins','ai-tools','mcp','browser-extensions','tv-apps','mobile','games') else 'pc'
    prefix='' if lang=='en' else '/'+lang
    related=main.select_one('.detail-related,.v-related')
    layout=main.select_one('.nexdo-detail-layout')
    article=main.select_one('.detail-copy,.v-article')
    if not article:return
    if not layout:
        layout=main.select_one('.detail-content')
        if not layout:
            layout=soup.new_tag('div')
            article.insert_before(layout)
        layout['class']=list(dict.fromkeys(layout.get('class',[])+['nexdo-detail-layout']))
    primary=layout.select_one(':scope > .nexdo-detail-primary')
    if not primary:
        primary=soup.new_tag('div',attrs={'class':'nexdo-detail-primary'})
        layout.insert(0,primary)
    if article.parent is not primary:primary.append(article.extract())
    if related and related.parent is not primary:primary.append(related.extract())
    column=layout.select_one(':scope > .nexdo-detail-side-column')
    if not column:
        column=soup.new_tag('div',attrs={'class':'nexdo-detail-side-column'})
        layout.append(column)
    verification=layout.select_one('.detail-aside')
    if verification and verification.parent is not column:column.insert(0,verification.extract())
    source_verification_card(soup,column,lang,rows.get(canonical(current),{}),current,ratings)
    for old in column.select('.nexdo-detail-recent'):old.decompose()
    recent=soup.new_tag('aside',attrs={'class':'nexdo-detail-recent','aria-label':RECENT_LABELS[lang][0]})
    title=soup.new_tag('h2');title.string=RECENT_LABELS[lang][0];recent.append(title)
    listing=soup.new_tag('div',attrs={'class':'nexdo-detail-recent-list'})
    # Most recent published apps in the same vertical first, then other recent apps.
    ordered=sorted(featured,key=lambda item:item.get('category')!=kind)
    seen={canonical(current)}
    for item in ordered:
        href=item.get('href','');key=canonical(href)
        if key in seen or not href.startswith('/') or not item.get('image'):continue
        if not (SITE/href.strip('/')/'index.html').is_file():continue
        seen.add(key)
        a=soup.new_tag('a',href=href,attrs={'class':'nexdo-sidebar-app nexdo-recent-app'})
        img=soup.new_tag('img',attrs={'src':item['image'],'alt':'','loading':'lazy','decoding':'async','width':'64','height':'64','referrerpolicy':'no-referrer'})
        copy=soup.new_tag('div',attrs={'class':'nexdo-sidebar-copy'})
        name=soup.new_tag('strong');name.string=item['name'];copy.append(name)
        record=rows.get(key,{})
        desc=record.get('description','') if lang=='en' else ''
        if isinstance(desc,str) and desc.strip():
            p=soup.new_tag('p');p.string=desc[:120].rsplit(' ',1)[0]+'…' if len(desc)>120 else desc;copy.append(p)
        copy.append(badge(soup,href,lang,ratings))
        a.append(img);a.append(copy);listing.append(a)
        if len(listing.find_all('a',recursive=False))>=20:break
    if not listing.contents:return
    recent.append(listing)
    more=soup.new_tag('a',href=prefix+('/latest/' if kind=='pc' else '/'+kind+'/'),attrs={'class':'nexdo-recent-more'})
    more.string=RECENT_LABELS[lang][1]+' →';recent.append(more);column.append(recent)

def run():
    rows=records();ratings=refresh(rows)
    apple_count=sum(x.get('source','apple')=='apple' for x in ratings.values())
    for key,record in rows.items():
        repo=record.get('repo_url') or record.get('source_url') or ''
        stars=record.get('stars')
        if urlparse(repo).hostname=='github.com' and type(stars) is int and stars>=0 and key not in ratings:
            ratings[key]={'kind':'github','stars':stars,'url':repo}
    # Reuse the same locale-specific featured selection generated for the homepage.
    featured={};walls={};editorial={}
    for locale in TEXT:
        home_path=SITE/('' if locale=='en' else locale)/'index.html'
        home_soup=BeautifulSoup(home_path.read_text(encoding='utf-8'),'html.parser')
        walls[locale]=home_soup.select_one('.nexdo-hero-wall')
        editorial[locale]=guide_artwork(home_soup)
        source=home_soup.select_one('#nexdo-latest-data')
        if source:
            data=json.loads(source.string or '[]')
            for item in data:item['rating']=ratings.get(canonical(item['href']))
            featured[locale]=data
    cache=StageCache('catalog_reviews',script_version(Path(__file__)))
    valid_keys=set()
    reviewed=0
    for p in SITE.rglob('*.html'):
        if p.name=='locker.html':continue
        old=p.read_text(encoding='utf-8')
        relative=p.relative_to(SITE).as_posix()
        valid_keys.add(relative)
        path=re.sub(r'^(fr|ar)/','',relative)
        detail='/apps/' in '/'+path and path.endswith('/index.html')
        if detail and 'data-nexdo-editorial-review' in old and 'data-nexdo-source-review' in old:
            cur_key='/'+path.removesuffix('index.html')
            lang_guess='fr' if relative.startswith('fr/') else 'ar' if relative.startswith('ar/') else 'en'
            dep_sig=text_sha256(old)+'|'+text_sha256(json.dumps({'r':ratings.get(canonical(cur_key)),'f':featured.get(lang_guess,[]),'row':rows.get(canonical(cur_key),{}).get('stars')},ensure_ascii=False,sort_keys=True))
            hit,_=cache.match(relative,dep_sig)
            if hit:
                reviewed+=1
                continue
        soup=BeautifulSoup(old,'html.parser')
        lang=(soup.html.get('lang','en') if soup.html else 'en')[:2]
        if lang not in TEXT:lang='en'
        main=soup.select_one('main')
        if not main:continue
        home=path=='index.html'
        listing=main.select_one('#toolsGrid,#v-grid')
        if not (listing or detail or home):continue
        # Keep earlier generated sidebar intact only until rebuilding it from current listing.
        for node in soup.select('[data-nexdo-rating]'):node.decompose()
        if listing and not home:
            previous=main.select_one('.nexdo-category-shell')
            if previous:
                previous.insert_before(listing.extract());previous.decompose()
            layout(soup,main,listing,lang,ratings,rows)
            category_hero(soup,main,walls.get(lang))
            if lang in editorial:enhance_editorial(soup,main,editorial[lang],lang)
        for card in main.select('.flip-card[data-card],.v-card'):
            data=card_data(card)
            if not data:continue
            target=card.select_one('.card-info,.v-card-intro')
            if target:target.append(badge(soup,data['href'],lang,ratings))
        if detail:
            heading=main.select_one('.detail-hero h1,.v-detail h1')
            if heading:heading.insert_after(badge(soup,'/'+path.removesuffix('index.html'),lang,ratings,True))
            current='/'+path.removesuffix('index.html')
            article=main.select_one('.detail-copy,.v-article')
            assert article, f'Missing review article: {p}'
            editorial_review(soup,article,lang,rows.get(canonical(current),{}))
            detail_recent_sidebar(soup,main,lang,current,featured.get(lang,[]),rows,ratings)
            assert len(soup.select('[data-nexdo-editorial-review]'))==1 and len(soup.select('[data-nexdo-source-review]'))==1, f'Review QA failed: {p}'
            reviewed+=1
        for card in main.select('.detail-related-card[href],.v-related-card[href]'):
            card.append(badge(soup,card['href'],lang,ratings))
        if listing and not home:
            for old_featured in soup.select('#nexdo-latest-data'):old_featured.decompose()
            if lang in featured:
                node=soup.new_tag('script',attrs={'type':'application/json','id':'nexdo-latest-data'})
                node.string=json.dumps(featured[lang],ensure_ascii=False).replace('</','<\\/')
                soup.body.append(node)
        if home:
            node=soup.select_one('#nexdo-latest-data')
            if node:
                data=json.loads(node.string or '[]')
                for item in data:item['rating']=ratings.get(canonical(item['href']))
                node.string=json.dumps(data,ensure_ascii=False).replace('</','<\\/')
        new=str(soup)
        if old!=new:p.write_text(new,encoding='utf-8')
        if detail:
            cur_key='/'+path.removesuffix('index.html')
            dep_sig=text_sha256(new)+'|'+text_sha256(json.dumps({'r':ratings.get(canonical(cur_key)),'f':featured.get(lang,[]),'row':rows.get(canonical(cur_key),{}).get('stars')},ensure_ascii=False,sort_keys=True))
            cache.update(relative,dep_sig)
    cache.prune(valid_keys)
    cache.save()
    expected=sum(1 for p in SITE.rglob('index.html') if re.fullmatch(r'(?:(?:fr|ar)/)?(?:apps|mobile/apps|games/apps|wordpress-plugins/apps|ai-tools/apps|mcp/apps|browser-extensions/apps|tv-apps/apps)/[^/]+/index.html',p.relative_to(SITE).as_posix()))
    assert reviewed==expected and expected>0,(reviewed,expected)
    print('GitHub star card coverage:',sum(1 for x in ratings.values() if x.get('kind')=='github'))
    print(f'REVIEW COVERAGE: {reviewed}/{expected} localized app pages; editorial review and source rating status verified')
    print('Verified App Store scores:',apple_count,'; all verified user ratings:',sum(x.get('kind')!='github' for x in ratings.values()),'of',len(rows),'published records; missing scores remain unavailable.')
