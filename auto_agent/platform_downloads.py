#!/usr/bin/env python3
"""Build platform-specific download CTAs for every GET.NEXDO app detail page.

Only emit platforms backed by existing publisher OS evidence, a verified
App Store URL, a verified Google Play listing, or an authentic browser link.
Never infer Android/iOS availability from a desktop listing or a similar name.
All anchors retain the site's shared optional partner-offer flow.
"""
from pathlib import Path
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import re
import json
import html

SITE=Path(__file__).resolve().parents[1]/'site'
# These identifiers refer to independently checked official Google Play listings.
VERIFIED_ANDROID={
    'whatsapp':'https://play.google.com/store/apps/details?id=com.whatsapp',
    'chatgpt':'https://play.google.com/store/apps/details?id=com.openai.chatgpt',
    'canva':'https://play.google.com/store/apps/details?id=com.canva.editor',
}
WORDS={
 'en':{'windows':'Download Windows','mac':'Download macOS','linux':'Download Linux',
       'ios':'Download iPhone','android':'Download Play Store','browser':'Play in browser',
       'publisher':'Publisher downloads','note':'Official publisher page: choose the installer for your platform.'},
 'fr':{'windows':'Télécharger Windows','mac':'Télécharger macOS','linux':'Télécharger Linux',
       'ios':'Télécharger iPhone','android':'Télécharger Play Store','browser':'Jouer dans le navigateur',
       'publisher':"Page de l’éditeur",'note':"Choisissez la version adaptée sur le site officiel de l’éditeur."},
 'ar':{'windows':'تحميل Windows','mac':'تحميل macOS','linux':'تحميل Linux',
       'ios':'تحميل iPhone','android':'تحميل Play Store','browser':'اللعب عبر المتصفح',
       'publisher':'التحميل من المطور','note':'اختر النسخة المناسبة لجهازك من الموقع الرسمي للمطور.'},
}
ICONS={'windows':'⊞','mac':'⌘','linux':'🐧','ios':'','android':'▶','browser':'↗','publisher':'↓'}
OS_ORDER=('windows','mac','linux','android','ios')
def valid_https(url):
    try:
        p=urlparse(url)
        return p.scheme=='https' and bool(p.hostname) and p.hostname not in {'get.nexdo.tech','localhost'}
    except ValueError:return False

def link(soup,platform,url,name,locale):
    a=soup.new_tag('a',href=url)
    a['class']=['nexdo-platform-download']
    a['data-nexdo-official']=''
    a['data-platform']=platform
    a['target']='_blank'
    a['rel']='noopener noreferrer'
    a['aria-label']=WORDS[locale][platform]+' — '+name
    icon=soup.new_tag('span')
    icon['class']=['nexdo-platform-icon']
    icon['aria-hidden']='true'
    icon.string=ICONS[platform]
    label=soup.new_tag('span')
    label.string=WORDS[locale][platform]
    a.append(icon);a.append(label)
    return a

def normalize_name(v):
    return re.sub(r'[^a-z0-9]+',' ',v.lower()).strip()

def create_grid(soup,name,locale,links,main):
    old=main.select_one('.nexdo-platform-grid')
    if old:old.decompose()
    old_note=main.select_one('.nexdo-platform-note')
    if old_note:old_note.decompose()
    container=soup.new_tag('div')
    container['class']=['nexdo-platform-grid']
    container['data-count']=str(len(links))
    container['role']='group'
    container['aria-label']=name+' download options'
    for platform,url in links:
        if valid_https(url):container.append(link(soup,platform,url,name,locale))
    container['data-count']=str(len(container.find_all('a')))
    if not container.find('a'):return False
    main.insert(0,container)
    if any(p in ('windows','mac','linux') for p,_ in links):
        note=soup.new_tag('p')
        note['class']=['nexdo-platform-note']
        note.string=WORDS[locale]['note']
        container.insert_after(note)
    return True

def run_pc(soup,locale):
    hero=soup.select_one('.detail-hero')
    if not hero:return False
    main=hero.select_one('.detail-buttons')
    if not main:return False
    name=hero.select_one('h1')
    name=(name.get_text(' ',strip=True).split('Download')[0].split('Télécharger')[0].strip() if name else 'Application')
    official=main.select_one('a.back-link[href]')
    if not official or not valid_https(official['href']):return False
    url=official['href']
    strong=hero.select_one('.detail-os strong')
    # Only original supported-OS labels count as platform evidence.
    stated=strong.get_text(' ',strip=True).lower() if strong else ''
    links=[]
    if 'windows' in stated:links.append(('windows',url))
    if 'macos' in stated or 'mac os' in stated:links.append(('mac',url))
    if 'linux' in stated:links.append(('linux',url))
    if not links:links=[('publisher',url)]
    for b in main.select('button[data-download]'):b.decompose()
    official['class']=['back-link','nexdo-publisher-source']
    return create_grid(soup,name,locale,links,main)

def run_vertical(soup,locale):
    section=soup.select_one('.v-detail')
    if not section:return False
    h1=section.select_one('h1')
    if not h1:return False
    name=h1.get_text(' ',strip=True)
    action=section.select_one('a.v-primary[href], a.v-btn[href]')
    if not action or not valid_https(action['href']):return False
    url=action['href'];host=urlparse(url).hostname.lower()
    platform=section.select_one('.v-kicker')
    platform=platform.get_text(' ',strip=True).lower() if platform else ''
    links=[]
    if host=='apps.apple.com' and ('ios' in platform or 'ipados' in platform):
        links.append(('ios',url))
        # Only exact, externally verified product identity; never guess package ID.
        andurl=VERIFIED_ANDROID.get(normalize_name(name))
        if andurl:links.append(('android',andurl))
    elif 'web browser' in platform or 'browser' in platform:
        links.append(('browser',url))
    else:
        return False
    action.decompose()
    target=section.find_all('div',recursive=False)[-1]
    return create_grid(soup,name,locale,links,target)

def run():
    changed_pc=changed_vertical=0
    for file in sorted(SITE.glob('**/apps/*/index.html')):
        old=file.read_text(encoding='utf-8')
        soup=BeautifulSoup(old,'html.parser')
        locale=(soup.html.get('lang','en') if soup.html else 'en')
        locale=locale if locale in WORDS else 'en'
        if soup.select_one('.detail-hero'):
            changed=run_pc(soup,locale)
            if changed:changed_pc+=1
        elif soup.select_one('.v-detail'):
            changed=run_vertical(soup,locale)
            if changed:changed_vertical+=1
        else:continue
        if changed:
            file.write_text(str(soup),encoding='utf-8')
    print(f'PLATFORM CTA REBUILD: {changed_pc} desktop detail pages, {changed_vertical} mobile/game detail pages')

if __name__=='__main__':run()
