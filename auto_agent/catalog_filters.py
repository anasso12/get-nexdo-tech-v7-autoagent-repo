"""One native category/platform filter per catalog page; no invented compatibility."""
import json,re
from pathlib import Path
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from catalog_reviews import records,canonical
SITE=Path(__file__).resolve().parents[1]/'site'
PLATFORMS=('Windows','macOS','Linux','Android','iOS','TV','Web','WordPress','Firefox','Chrome','Edge','Safari','MCP')
CATEGORIES={
'Security':('Security & Privacy','Sécurité et confidentialité','الأمان والخصوصية','/security-tools.html'),
'Productivity':('Work & Productivity','Travail et productivité','العمل والإنتاجية','/productivity-apps.html'),
'Creative':('Creative Software','Logiciels créatifs','برامج التصميم','/creative-software.html'),
'Utilities':('System & Utilities','Système et utilitaires','النظام والأدوات','/system-utilities.html'),
'Developer':('Developer Tools','Outils développeurs','أدوات المطورين','/developer-tools.html'),
'mobile':('Mobile Apps','Applications mobiles','تطبيقات الهاتف','/mobile/'),
'games':('Games','Jeux','الألعاب','/games/'),
'wordpress-plugins':('WordPress Plugins','Extensions WordPress','إضافات ووردبريس','/wordpress-plugins/'),
'ai-tools':('AI Tools','Outils IA','أدوات الذكاء الاصطناعي','/ai-tools/'),
'mcp':('MCP Tools','Outils MCP','أدوات MCP','/mcp/'),
'browser-extensions':('Browser Extensions','Extensions de navigateur','إضافات المتصفح','/browser-extensions/'),
'tv-apps':('TV Apps','Applications TV','تطبيقات التلفاز','/tv-apps/')}
WORDS={'en':('All categories & platforms','Game types','All Games','Mobile Games','PC Games','TV Games','Categories','Platforms','Browse other categories'),
'fr':('Toutes catégories et plateformes','Types de jeux','Tous les jeux','Jeux mobiles','Jeux PC','Jeux TV','Catégories','Plateformes','Autres catégories'),
'ar':('كل الأقسام والمنصات','أنواع الألعاب','كل الألعاب','ألعاب الهاتف','ألعاب الحاسوب','ألعاب التلفاز','الأقسام','المنصات','تصفح أقسام أخرى')}
def tokens(row,card):
    source=row.get('source_type','')
    raw=row.get('platform') or card.get('data-platform','')
    if not row and not raw:raw=card.get('data-os','')
    p=str(raw).lower()
    out=set()
    for label,rx in [('Windows',r'\bwindows\b'),('macOS',r'\b(?:macos|mac|osx)\b'),('Linux',r'\blinux\b'),('Android',r'\bandroid\b'),('iOS',r'\b(?:ios|ipados)\b'),('Web',r'\b(?:web browser|web|hosted space)\b'),('WordPress',r'\bwordpress\b'),('Firefox',r'\bfirefox\b'),('Chrome',r'\bchrome\b'),('Edge',r'\bedge\b'),('Safari',r'\bsafari\b'),('MCP',r'\bmcp\b')]:
        if re.search(rx,p):out.add(label)
    if source=='google_play' and row.get('id','').startswith('play-'):out.add('Android')
    if row.get('tv_verified') is True or re.search(r'\b(?:android tv|apple tv|tvos|google tv|smart tv|fire tv)\b',p):out.add('TV')
    for key in (row.get('platform_links') or {}):
        label={'windows':'Windows','macos':'macOS','linux':'Linux','android':'Android','ios':'iOS','browser':'Web'}.get(key)
        if label:out.add(label)
    if source in ('flathub','snapcraft'):out.add('Linux')
    for item in row.get('assets') or []:
        name=str(item.get('name','') if isinstance(item,dict) else item).lower()
        if re.search(r'windows|win64|win32|\.msi$|\.exe$',name):out.add('Windows')
        if re.search(r'macos|darwin|\.dmg$|\.pkg$',name):out.add('macOS')
        if re.search(r'linux|\.appimage$|\.deb$|\.rpm$',name):out.add('Linux')
    return out
def run():
    rows=records()
    for locale in ('en','fr','ar'):
        prefix='' if locale=='en' else '/'+locale
        folder=SITE/prefix.strip('/')
        lang=('en','fr','ar').index(locale)
        words=WORDS[locale]
        for path in [folder/'index.html',folder/'latest/index.html']+[folder/v[3].strip('/') if v[3].endswith('.html') else folder/v[3].strip('/')/'index.html' for v in CATEGORIES.values()]:
            if not path.is_file():continue
            soup=BeautifulSoup(path.read_text(encoding='utf-8'),'html.parser')
            select=soup.select_one('#v-filter,#osFilter')
            grid=soup.select_one('#v-grid,#toolsGrid')
            if not select or not grid:continue
            for old in soup.select('.v-game-tabs, main .categories'):old.decompose()
            parent=select.parent
            # Homepage discovery uses the global header search and category rails.
            # Keep legacy controls in the DOM only for existing catalog initialization.
            if path==folder/'index.html' and parent:
                parent['data-nexdo-home-toolbar']='1'
                parent['hidden']=''
            elif parent:
                parent.attrs.pop('data-nexdo-home-toolbar',None)
                parent.attrs.pop('hidden',None)
            if parent:parent['class']=[c for c in parent.get('class',[]) if c!='v-one-platform']
            select.clear()
            select['aria-label']=words[0]
            def option(container,value,label):
                tag=soup.new_tag('option',value=value);tag.string=label;container.append(tag)
            def group(label):
                node=soup.new_tag('optgroup',label=label);select.append(node);return node
            option(select,'all',words[0])
            is_games=path==folder/'games/index.html'
            if is_games:
                g=group(words[1])
                for value,label in zip(('all','mobile','pc','tv'),words[2:6]):option(g,'group:'+value,label)
            cats=set()
            for card in grid.select('.v-card,.flip-card[data-card]'):
                a=card.select_one('.v-image[href],h2 a[href],.app-detail-link[href]')
                row=rows.get(canonical(a['href']),{}) if a else {}
                cat=card.get('data-cat') or row.get('category') or row.get('kind') or ''
                if not cat:
                    node=card.select_one('.v-card-meta span')
                    cat=node.get_text(' ',strip=True) if node else ''
                if cat:cats.add(cat)
                card['data-filter-category']=cat
                card['data-filter-platforms']='|'.join(sorted(tokens(row,card)))
                if is_games and row:
                    from game_platforms import groups
                    card['data-game-platforms']=' '.join(groups(row))
            if cats:
                g=group(words[6])
                for cat in sorted(cats):option(g,'cat:'+cat,CATEGORIES[cat][lang] if cat in CATEGORIES else cat)
            g=group(words[7])
            for platform in PLATFORMS:option(g,platform,platform)
            g=group(words[8])
            for key,labels in CATEGORIES.items():
                target=labels[3]
                if path==folder/target.strip('/') or path==folder/target.strip('/')/'index.html':continue
                option(g,'go:'+prefix+target,labels[lang])
            path.write_text(str(soup),encoding='utf-8')
    print('Unified category and platform dropdowns generated for EN / FR / AR')
