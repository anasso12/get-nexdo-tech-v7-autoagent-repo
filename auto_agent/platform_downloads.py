#!/usr/bin/env python3
"""Build truthful, locale-aware platform download buttons and auditable alternatives.

A Google Play badge requires an actual verified package listing. A GitHub badge
means SOURCE CODE, not a second executable download. Apple seller websites are
obtained by exact App Store ID from Apple's official Lookup API, never guessed.
Every rerun audits *existing* pages and regenerates badges to correct old data.
"""
from pathlib import Path
from urllib.parse import urlparse, urlencode, parse_qs
from urllib.request import urlopen, Request
from bs4 import BeautifulSoup
from collections import Counter
import json
import re
import html
import time
from incremental_cache import StageCache, script_version, text_sha256, CACHE_DIR

SITE=Path(__file__).resolve().parents[1]/'site'
ROOT=SITE.parent
REPORT=ROOT/'auto_agent/state/platform-cta-audit.json'
WORDS={
 'en':{'windows':'Windows','mac':'macOS','linux':'Linux','ios':'Download on the App Store',
       'android':'Get it on Google Play','microsoft':'Microsoft Store','browser':'Play in browser',
       'publisher':'Publisher download','github':'GitHub source code','website':'Official website'},
 'fr':{'windows':'Windows','mac':'macOS','linux':'Linux','ios':'Télécharger sur l’App Store',
       'android':'Disponible sur Google Play','microsoft':'Microsoft Store','browser':'Jouer dans le navigateur',
       'publisher':'Télécharger chez l’éditeur','github':'Code source GitHub','website':'Site officiel'},
 'ar':{'windows':'Windows','mac':'macOS','linux':'Linux','ios':'تنزيل من App Store',
       'android':'تنزيل من Google Play','microsoft':'Microsoft Store','browser':'العب عبر المتصفح',
       'publisher':'تحميل من الناشر','github':'الكود المصدري GitHub','website':'الموقع الرسمي'}
}
BADGES={
 'ios':'https://tools.applemediaservices.com/api/badges/download-on-the-app-store/black/en-us?size=250x83',
 'android':'https://play.google.com/intl/en_us/badges/static/images/badges/en_badge_web_generic.png',
 'microsoft':'https://get.microsoft.com/images/en-us%20dark.svg'
}
# Exact cross-platform identities confirmed against publisher/store listings.
ANDROID_BY_APPLE_ID={
 '6754059516':'busflow.traffic.puzzle',
 '6759412341':'com.ea.gp.collegefbmobile',
 '6453521926':'com.beside.beside',
 '6741577068':'voice.ai.assistant',
 '6743263009':'com.liberace.interviewpilot',
 '6446230583':'com.apptech.chatbot',
 '6780891673':'com.cyphergames.royalsmash',
 '6818054527':'com.pg.slice',
 '6758393788':'com.wowoo.chatbot.chatplus',
 '6748977935':'ai.anirole.mobile',
 '6448729671':'weappico.husby',
 '6711347033':'ai.app.ai',
 '6479236079':'com.connectinno.chataiultraapp',
 '6476502171':'com.codespaceapps.aichat',
 '6747601762':'com.shapes.shapesinc',
 '1158877342':'com.grammarly.android.keyboard',
 '1668805457':'evolly.ai.chatbot.chatgpt',
 '6802383216':'com.loop.packedloop',
 '6761419783':'com.webyerim.game.word.jam',
 '6450300197':'com.hmd.quickrecorder',
 '6758326278':'com.oakever.arrows',
 '6757154335':'com.rotatelab.cubeblast',
 '6755455500':'com.hollywood.merge',
 '6766297786':'com.games.mergebubbles',
 '6786206777':'com.combo.cubesmash',
 '6779167923':'com.abi.colony.flow',
 '1546176487':'com.siro.rep',
 '6751056652':'com.loomgames.pixelflow',
 '6783815362':'com.agavegames.wordtiles',
 '6670175056':'io.labhouse.audioapp',
 '6446197181':'com.crazylabs.fashion.squad',
 '6793924927':'com.nebula.rotaterings',
 '6498883328':'com.oakever.tiletrip',
 '6461268224':'com.leonfiedler.voiceai',
 '6744975195':'com.sled.surfers.game',
 '6761760135':'com.oakever.meowdoku',
 '6759763476':'jp.co.goodroid.hyper.busflow',
 '6757140488':'com.uncosoft.wordpuzzle',
 '6755183085':'com.combo.yarnflow',
 '6752672568':'com.grandgames.catblockjam',
 '414478124':'com.tencent.mm',
 '1094930513':'com.ea.gp.fifamobile',
 '1450480822':'com.iMe.android',
 '1465731199':'com.JindoBlu.TwoPlayerGamesChallenge',
 '1480763553':'io.nodle.cash',
 '1661308505':'ai.chat.gpt.bot',
 '6483539426':'com.epicgames.fortnite',
 '6499209744':'com.grandgames.magicsort',
 '6468921495':'com.vitastudio.mahjong',
 '6447763703':'chatgpt.ai.chatbot.open.chat.gpt.bot.writer.assistant',
 '329218549':'com.chess',
 '512939461':'com.kiloo.subwaysurf',
 '543186831':'com.miniclip.eightballpool',
 '553834731':'com.king.candycrushsaga',
 '638689075':'com.playrix.township',
 '698255242':'com.robtopx.geometryjumplite',
 '1193508329':'com.easybrain.sudoku.android',
 '1232780281':'notion.id',
 '1443446174':'com.youmusic.magictiles',
 '1491101673':'cn.wps.moffice_eng',
 '1545567989':'com.easybrain.number.puzzle.game',
 '1606549505':'com.dreamgames.royalkingdom',
 '1608870673':'app.nicegram',
 '1621328561':'com.scopely.monopolygo',
 '1658377526':'co.appnation.geniechat',
 '1669007652':'com.scaleup.chatai',
 '6746714949':'me.proton.android.lumo',
 '6737597349':'com.deepseek.chat',
 '6740909540':'tech.butterfly.app',
 '310633997':'com.whatsapp',   # WhatsApp
 '985746746':'com.discord',    # Discord
 '431946152':'com.roblox.client',  # Roblox
 '6477489729':'com.google.android.apps.bard',  # Google Gemini
}
ANDROID_BY_EXACT_NAME={
 'whatsapp':'com.whatsapp',
 'chatgpt':'com.openai.chatgpt',
 'canva':'com.canva.editor',
}
MARKS={
 'windows':('svg','M1 3.5 10.5 2v9H1V3.5Zm10.5-1.3L23 0v11H11.5V2.2ZM1 13h9.5v9L1 20.5V13Zm10.5 0H23v11l-11.5-2.2V13Z'),
 'github':('svg','M12 .8a11.2 11.2 0 0 0-3.54 21.83c.56.11.76-.24.76-.54v-2.13c-3.09.67-3.74-1.31-3.74-1.31-.5-1.29-1.23-1.63-1.23-1.63-1.01-.69.07-.68.07-.68 1.12.08 1.7 1.15 1.7 1.15.99 1.69 2.6 1.2 3.23.92.1-.72.39-1.2.7-1.48-2.47-.28-5.06-1.23-5.06-5.49 0-1.21.44-2.2 1.15-2.98-.11-.28-.5-1.42.11-2.95 0 0 .94-.3 3.08 1.14A10.7 10.7 0 0 1 12 6.9c.95 0 1.9.13 2.79.38 2.14-1.45 3.08-1.14 3.08-1.14.61 1.53.22 2.67.11 2.95.72.78 1.15 1.77 1.15 2.98 0 4.27-2.6 5.21-5.08 5.48.4.35.75 1.04.75 2.1v3.14c0 .3.2.66.77.54A11.2 11.2 0 0 0 12 .8Z'),
 'mac':('svg','M16.9 12.6c0-2.3 1.9-3.4 2-3.5-1-1.5-2.6-1.7-3.2-1.7-1.3-.2-2.5.8-3.2.8s-1.7-.8-2.8-.8c-1.5 0-2.9.9-3.7 2.1-1.6 2.6-.4 6.6 1.1 8.7.7 1 1.5 2.1 2.6 2.1 1 0 1.4-.7 2.8-.7 1.3 0 1.7.7 2.8.6 1.2 0 1.9-1 2.6-2.1.8-1.2 1.1-2.4 1.1-2.5-2-.8-2.1-2.9-2.1-3ZM14.8 5.8c.6-.8 1.1-1.9 1-3.1-1 .1-2.2.8-2.9 1.6-.6.7-1.1 1.8-.9 2.9 1 .1 2.1-.5 2.8-1.4Z'),
 'linux':('svg','M12 1.3c-3 0-4.4 2.6-4.4 6.7v2c0 1.7-.5 2.9-1.7 4.9l-2.3 3.5c-.9 1.3-.4 2.9.9 3.4 1.1.5 2.3 0 3.6-.2a10.8 10.8 0 0 0 7.8 0c1.3.2 2.5.7 3.6.2 1.3-.5 1.8-2.1.9-3.4L18.1 15c-1.2-2-1.7-3.2-1.7-4.9V8c0-4.1-1.4-6.7-4.4-6.7Z')
}
EXTRA_KINDS=('wordpress-plugins','ai-tools','mcp','browser-extensions','tv-apps')
DOWNLOAD_KINDS={'windows','mac','linux','ios','android','microsoft','browser','publisher'}
# Cross-platform additions are checked by exact application identity and
# official publisher/store evidence, never inferred from category keywords.
PC_VERIFIED_EXTRA={
 'canva-desktop':[
  ('android','https://play.google.com/store/apps/details?id=com.canva.editor'),
 ]
}


def valid_url(url):
    try:
        p=urlparse(url)
        return p.scheme=='https' and p.hostname not in ('nexdo.tech','get.nexdo.tech','localhost',None) and not p.username
    except (TypeError,ValueError):
        return False

def repo_root(url):
    try:
        p=urlparse(url)
        if p.hostname not in ('github.com','www.github.com'):return None
        bits=[b for b in p.path.strip('/').split('/') if b]
        if len(bits)<2 or bits[0].lower() in ('topics','orgs','settings','login','features'):return None
        if bits[1].endswith('.git'):bits[1]=bits[1][:-4]
        return 'https://github.com/'+bits[0]+'/'+bits[1]
    except Exception:return None

def resolve_apple_sites(ids):
    """Apple's Lookup API is source-of-truth for an app's own seller website."""
    result={}
    ids=sorted(set(x for x in ids if str(x).isdigit()))
    cache_path=CACHE_DIR/'apple-sites.json'
    cached={}
    now=time.time()
    if cache_path.is_file():
        try:
            raw=json.loads(cache_path.read_text(encoding='utf-8'))
            if isinstance(raw,dict):cached=raw
        except (OSError,ValueError):cached={}
    todo=[]
    for aid in ids:
        entry=cached.get(aid)
        if isinstance(entry,dict) and (now-entry.get('ts',0))<172800:
            if entry.get('url'):result[aid]=entry['url']
        else:
            todo.append(aid)
    dirty=False
    for i in range(0,len(todo),70):
        batch=todo[i:i+70]
        try:
            req=Request('https://itunes.apple.com/lookup?'+urlencode({'id':','.join(batch),'country':'us','entity':'software'}),headers={'User-Agent':'GET-NEXDO-Directory/1.0'})
            with urlopen(req,timeout=12) as response:
                rows=json.load(response).get('results',[])
            seen=set()
            for row in rows:
                id=str(row.get('trackId',''))
                seen.add(id)
                website=row.get('sellerUrl') or ''
                host=urlparse(website).hostname or ''
                if id in batch and valid_url(website) and not (
                    host.endswith('apple.com') or host.endswith('itunes.apple.com')
                    or host.endswith('facebook.com') or host.endswith('instagram.com')
                    or host.endswith('twitter.com') or host.endswith('x.com')
                ):
                    result[id]=website
                    cached[id]={'url':website,'ts':now}
                elif id in batch:
                    cached[id]={'url':'','ts':now}
            for id in batch:
                if id not in seen:cached[id]={'url':'','ts':now}
            dirty=True
        except Exception as exc:
            print('WARN Apple website lookup:',str(exc)[:100])
    if dirty:
        cache_path.parent.mkdir(parents=True,exist_ok=True)
        cache_path.write_text(json.dumps(cached,separators=(',',':')),encoding='utf-8')
    return result

def make_button(soup,platform,url,name,locale):
    a=soup.new_tag('a',href=url)
    a['class']=['nexdo-platform-download']
    if platform in DOWNLOAD_KINDS:
        a['data-nexdo-official']=''  # exclusively actual installation / store options
    else:
        a['data-nexdo-secondary']='' # informational, NEVER treated as download
    a['data-platform']=platform
    a['target']='_blank';a['rel']='noopener noreferrer'
    a['aria-label']=WORDS[locale][platform]+' — '+name
    if platform in ('ios','android'):
        # Draw brand icon and localized text on the SAME native badge surface as
        # Windows/macOS. A black store-badge bitmap cannot become a white button
        # without making its white lettering disappear.
        a['class'].append('nexdo-official-store-badge')
        symbol=soup.new_tag('svg',xmlns='http://www.w3.org/2000/svg',viewBox='0 0 24 24')
        symbol['class']=['nexdo-platform-brand-svg','nexdo-store-brand-svg']
        symbol['aria-hidden']='true';symbol['focusable']='false'
        if platform=='ios':
            path=soup.new_tag('path',d=MARKS['mac'][1],fill='currentColor')
            symbol.append(path)
        else:
            # Four official Google Play symbol colors, kept intact in both themes.
            for d,color in [
                ('M3.4 1.5 13 12 3.4 22.5Z','#34A853'),
                ('M3.4 1.5 16.2 8.6 13 12Z','#4285F4'),
                ('M13 12 16.2 8.6 21.8 11.6 21.8 12.4 16.2 15.4Z','#FBBC04'),
                ('M3.4 22.5 13 12 16.2 15.4Z','#EA4335')
            ]:
                symbol.append(soup.new_tag('path',d=d,fill=color))
        a.append(symbol)
        caption=soup.new_tag('span');caption['class']=['nexdo-platform-label']
        small=soup.new_tag('small');small.string=(
            {'en':'Download on the','fr':'Télécharger sur','ar':'تنزيل من'}[locale] if platform=='ios'
            else {'en':'GET IT ON','fr':'Disponible sur','ar':'متوفر على'}[locale])
        strong=soup.new_tag('strong');strong.string='App Store' if platform=='ios' else 'Google Play'
        caption.append(small);caption.append(strong);a.append(caption)
    elif platform in BADGES:
        a['class'].append('nexdo-official-store-badge')
        image=soup.new_tag('img',src=BADGES[platform])
        image['class']=['nexdo-official-badge-img'];image['alt']=WORDS[locale][platform]
        image['width']='180';image['height']='54';image['loading']='eager'
        a.append(image)
    else:
        a['class'].append('nexdo-publisher-badge')
        mark=MARKS.get(platform)
        if mark:
            svg=soup.new_tag('svg',xmlns='http://www.w3.org/2000/svg',viewBox='0 0 24 24')
            svg['class']=['nexdo-platform-brand-svg']
            svg['aria-hidden']='true';svg['focusable']='false'
            path=soup.new_tag('path',d=mark[1],fill='currentColor');svg.append(path);a.append(svg)
        elif platform=='website':
            sym=soup.new_tag('span');sym['aria-hidden']='true';sym['class']=['nexdo-platform-brand-symbol'];sym.string='↗';a.append(sym)
        label=soup.new_tag('span');label['class']=['nexdo-platform-label']
        small=soup.new_tag('small');small.string={'en':'OFFICIAL','fr':'OFFICIEL','ar':'رسمي'}[locale]
        strong=soup.new_tag('strong');strong.string=WORDS[locale][platform]
        label.append(small);label.append(strong);a.append(label)
    return a

def build(soup,area,media,name,locale,options):
    """One/two badges beneath art; three or more immediately below description."""
    distinct=[];seen=set()
    for platform,url in options:
        if platform not in WORDS[locale] or not valid_url(url):continue
        key=(platform,url.rstrip('/'))
        if key not in seen:
            distinct.append((platform,url));seen.add(key)
    if not distinct:return []

    # Remove previous generation regardless of its original column. Prevent
    # old duplicates when the number of verified platforms changes.
    for previous in area.select('.nexdo-platform-grid,.nexdo-platform-note'):
        previous.decompose()

    grid=soup.new_tag('div')
    grid['class']=['nexdo-platform-grid']
    grid['role']='group';grid['aria-label']=name+' official download destinations'
    grid['data-count']=str(len(distinct))
    for platform,url in distinct:grid.append(make_button(soup,platform,url,name,locale))

    media['class']=list(dict.fromkeys(media.get('class',[])+['nexdo-download-below-art']))
    # 3+ badges must not fight for space in the artwork column.
    if len(distinct)>=3:
        lead=area.select_one('.detail-lead,.v-lead')
        if lead:
            grid['class'].append('nexdo-download-after-description')
            lead.insert_after(grid)
        else:
            media.append(grid)
    else:
        media.append(grid)
    return distinct


def pc(soup,locale,slug=None):
    hero=soup.select_one('.detail-hero')
    if not hero:return None
    media=hero.select_one('.detail-media');source=hero.select_one('.detail-buttons .nexdo-publisher-source[href],.detail-buttons .back-link[href]')
    if not media:return None
    title=hero.select_one('h1')
    name=(title.get_text(' ',strip=True).split('Download')[0].split('Télécharger')[0].strip() if title else 'Software')
    existing=hero.select('.nexdo-platform-grid a[data-platform][href]')
    options=[(a['data-platform'],a['href']) for a in existing]
    if not options and source and valid_url(source['href']):
        url=source['href']
        strong=hero.select_one('.detail-os strong')
        stated=strong.get_text(' ',strip=True).lower() if strong else ''
        if 'windows' in stated:options.append(('windows',url))
        if 'macos' in stated or 'mac os' in stated:options.append(('mac',url))
        if 'linux' in stated:options.append(('linux',url))
        if not options:options=[('publisher',url)]
    for extra_platform,extra_url in PC_VERIFIED_EXTRA.get(slug or '',[]):
        if not any(p==extra_platform for p,_ in options):
            options.append((extra_platform,extra_url))
    # The repository icon links to code, *not* a false second installer.
    github=None
    for a in soup.select('a[href]'):
        href=a.get('href','')
        root=repo_root(href)
        if root:
            github=root;break
    if github and not any(p=='github' for p,_ in options):
        options.append(('github',github))
    if source and source.get('href') and valid_url(source['href']):
        u=source['href']
        host=urlparse(u).hostname or ''
        if not github and not any(p=='website' for p,_ in options) and host not in ('github.com','www.github.com'):
            # Official download already points to same site; do not create duplicate.
            pass
    built=build(soup,hero,media,name,locale,options)
    for b in hero.select('.detail-buttons button[data-download]'):b.decompose()
    if source:source['class']=['back-link','nexdo-publisher-source']
    return {'name':name,'platforms':[p for p,_ in built], 'urls':[u for _,u in built]}

def mobile(soup,locale,apple_sites):
    area=soup.select_one('.v-detail')
    if not area:return None
    media=area.select_one('.v-detail-image')
    h1=area.select_one('h1')
    if not media or not h1:return None
    name=h1.get_text(' ',strip=True)
    existing=area.select('.nexdo-platform-grid a[data-platform][href]')
    options=[(a['data-platform'],a['href']) for a in existing]
    if not options:
        action=area.select_one('a.v-primary[href],a.v-btn[href]')
        if action:
            url=action['href'];host=urlparse(url).hostname or ''
            if host=='apps.apple.com':options.append(('ios',url))
            elif area.select_one('.v-kicker') and 'browser' in area.select_one('.v-kicker').get_text(' ',strip=True).lower():
                options.append(('browser',url))
            action.decompose()
    apple=next((u for p,u in options if p=='ios'),None)
    apple_id=None
    if apple:
        m=re.search(r'(?:/id|[?&]id=)(\d{6,15})',apple)
        if m:apple_id=m.group(1)
    if apple_id:
        package=ANDROID_BY_APPLE_ID.get(apple_id)
        if not package and re.fullmatch(r'[\w\s]+',name):
            package=ANDROID_BY_EXACT_NAME.get(name.strip().lower())
        if package and not any(p=='android' for p,_ in options):
            options.append(('android','https://play.google.com/store/apps/details?id='+package))
        website=apple_sites.get(apple_id)
        if website and not any(p=='website' for p,_ in options):
            options.append(('website',website))
    # Browser games with a confirmed GitHub project can expose source separately.
    if any(p=='browser' for p,_ in options):
        repo=next((repo_root(a.get('href','')) for a in soup.select('.v-article a[href]') if repo_root(a.get('href',''))),None)
        if repo and not any(p=='github' for p,_ in options):options.append(('github',repo))
    built=build(soup,area,media,name,locale,options)
    return {'name':name,'platforms':[p for p,_ in built], 'urls':[u for _,u in built]}

def extra(soup,locale,record,kind):
    """Use authoritative catalog destinations, not the mobile/game heuristics."""
    area=soup.select_one('.v-detail')
    media=area.select_one('.v-detail-image') if area else None
    h1=area.select_one('h1') if area else None
    if not media or not h1:raise RuntimeError('Missing detail layout for '+str(record.get('name')))
    name=h1.get_text(' ',strip=True)
    source=record.get('source_url') or record.get('url') or ''
    options=[]
    if kind=='wordpress-plugins' and urlparse(source).hostname=='wordpress.org' and re.fullmatch(r'/plugins/[a-z0-9-]+/?',urlparse(source).path):
        options.append(('publisher',source))
    elif repo_root(source):
        options.append(('github',repo_root(source)))
    elif valid_url(source):
        options.append(('website',source))
    # Only use separately documented store/publisher URLs, never guessed IDs or release assets.
    for key in ('url','download_url','website','homepage','store_url','release_url'):
        url=record.get(key)
        if not isinstance(url,str) or not valid_url(url) or any(url.rstrip('/')==u.rstrip('/') for _,u in options):continue
        host=urlparse(url).hostname
        platform=('android' if host=='play.google.com' else 'ios' if host=='apps.apple.com' else 'github' if repo_root(url) else 'website')
        if platform=='github':continue
        if not any(p==platform for p,_ in options):options.append((platform,url))
    if not any(p=='website' for p,_ in options) and record.get('homepage') and valid_url(record['homepage']) and not repo_root(record['homepage']) and not any(record['homepage'].rstrip('/')==u.rstrip('/') for _,u in options):
        options.append(('website',record['homepage']))
    built=build(soup,area,media,name,locale,options)
    if not built:raise RuntimeError('No verified official action for '+name)
    for old in area.select('a.v-primary,a.v-btn'):old.decompose()
    return {'name':name,'platforms':[p for p,_ in built],'urls':[u for _,u in built]}
def run(paths=None):
    all_paths=paths
    paths=sorted(p for p in paths if '/apps/' in p.as_posix() and p.name=='index.html') if paths is not None else sorted(SITE.glob('**/apps/*/index.html'))
    if all_paths is not None and not paths:
        print('PLATFORM AUDIT: 0 changed detail pages')
        return
    from game_platforms import load_games, game_options
    games=load_games()
    from mobile_store_match import resolve
    matched=resolve()
    ANDROID_BY_APPLE_ID.update(matched)
    records={}
    for kind in EXTRA_KINDS:
        state=ROOT/'auto_agent/state'/(kind+'-published.json')
        if state.exists():
            for row in json.loads(state.read_text(encoding='utf-8')):records[(kind,row['slug'])]=row
    apple_ids=[]
    for file in paths:
        # Extract exact IDs only from already documented Apple store listing links.
        source=file.read_text(encoding='utf-8')
        apple_ids.extend(re.findall(r'https://apps\.apple\.com/[^"<> ]+/id(\d{6,15})',source))
    sites=resolve_apple_sites(apple_ids)
    from mobile_website_fallback import resolve_websites
    sites=resolve_websites(sites,matched | ANDROID_BY_APPLE_ID)
    cache=StageCache('platform_downloads',script_version(Path(__file__)))
    valid_keys=set()
    counts=Counter();unresolved=[];report=[];changed=0
    for file in paths:
        rel=file.relative_to(SITE).as_posix()
        valid_keys.add(rel)
        old=file.read_text(encoding='utf-8')
        parts=file.relative_to(SITE).parts
        kind=parts[-4] if len(parts)>=4 else ''
        slug=file.parent.name
        dep_obj={'record':records.get((kind,slug)) if kind in EXTRA_KINDS else games.get(slug) if kind=='games' else None,'matched':{k:matched.get(k) for k in re.findall(r'https://apps\.apple\.com/[^"<> ]+/id(\d{6,15})',old)},'sites':{k:sites.get(k) for k in re.findall(r'https://apps\.apple\.com/[^"<> ]+/id(\d{6,15})',old)}}
        in_sig=text_sha256(old)+'|'+text_sha256(json.dumps(dep_obj,ensure_ascii=False,sort_keys=True))
        hit,cached_entry=cache.match(rel,in_sig)
        if hit:
            if isinstance(cached_entry,dict):
                cat=cached_entry['kind']
                counts[cat]+=1
                if cached_entry['download_count']<2:
                    unresolved.append({'path':cached_entry['path'],'app':cached_entry['app'],'real_downloads':cached_entry['download_count'],'available':cached_entry['platforms']})
                report.append(cached_entry)
            continue
        soup=BeautifulSoup(old,'html.parser')
        loc=(soup.html.get('lang','en') if soup.html else 'en')
        if loc not in WORDS:loc='en'
        if kind in EXTRA_KINDS:
            record=records.get((kind,file.parent.name))
            if not record:raise RuntimeError('Missing catalog source for '+str(file))
            result=extra(soup,loc,record,kind)
        elif kind=='games' and file.parent.name in games:
            record=games[file.parent.name]
            area=soup.select_one('.v-detail');media=area.select_one('.v-detail-image');name=area.select_one('h1').get_text(' ',strip=True)
            options=game_options(record,sites,ANDROID_BY_APPLE_ID)
            if not any(p=='website' for p,u in options) and not any(p=='android' for p,u in options):
                previous=area.select_one('.nexdo-platform-grid a[data-platform="website"][href]')
                if previous and valid_url(previous['href']):options.append(('website',previous['href']))
            built=build(soup,area,media,name,loc,options)
            if not built:raise RuntimeError('Missing game action '+name)
            for old_btn in area.select('a.v-primary,a.v-btn'):old_btn.decompose()
            result={'name':name,'platforms':[p for p,_ in built],'urls':[u for _,u in built]}
        else:result=pc(soup,loc,file.parent.name) if soup.select_one('.detail-hero') else mobile(soup,loc,sites)
        if result is None:
            cache.update(rel,in_sig,None)
            continue
        category=kind if kind in EXTRA_KINDS else 'pc' if soup.select_one('.detail-hero') else 'games' if '/games/' in str(file) else 'mobile'
        options=result['platforms']
        if category in EXTRA_KINDS:
            grid=soup.select_one('.v-detail .nexdo-platform-grid')
            assert grid and options and int(grid['data-count'])==len(options),str(file)
            if len(options)<=2:assert 'v-detail-image' in grid.parent.get('class',[]),str(file)
            else:assert 'v-lead' in grid.find_previous_sibling().get('class',[]),str(file)
            assert len(set(result['urls']))==len(options),str(file)
        counts[category]+=1
        real=sum(p in DOWNLOAD_KINDS for p in options)
        if real<2:
            unresolved.append({'path':file.relative_to(SITE).as_posix(),'app':result['name'],
                               'real_downloads':real,'available':options})
        entry={'path':file.relative_to(SITE).as_posix(),'app':result['name'],
               'kind':category,'locale':loc,'platforms':options,
               'download_count':real,'action_count':len(options)}
        report.append(entry)
        new=str(soup)
        if new!=old:
            file.write_text(new,encoding='utf-8');changed+=1
            out_sig=text_sha256(new)+'|'+text_sha256(json.dumps(dep_obj,ensure_ascii=False,sort_keys=True))
            cache.update(rel,out_sig,entry)
        else:
            cache.update(rel,in_sig,entry)
    if all_paths is None:
        cache.prune(valid_keys)
    cache.save()
    if all_paths is None:
        REPORT.parent.mkdir(parents=True,exist_ok=True)
        REPORT.write_text(json.dumps({'pages':len(report),'by_category':dict(counts),
            'with_two_or_more_downloads':sum(r['download_count']>=2 for r in report),
            'with_two_or_more_total_actions':sum(r['action_count']>=2 for r in report),
            'missing_second_download':len(unresolved),
            'examples_missing_second':unresolved[:80],
            'mobile_store_coverage':{'eligible_pages':sum(r['kind'] in ('mobile','games') and 'ios' in r['platforms'] for r in report),'both_stores':sum(r['kind'] in ('mobile','games') and {'ios','android'}.issubset(r['platforms']) for r in report),'missing_play':[r['path'] for r in report if r['kind'] in ('mobile','games') and 'ios' in r['platforms'] and 'android' not in r['platforms']]},
            'mobile_second_action_coverage':{'eligible_pages':sum(r['kind'] in ('mobile','games') and 'ios' in r['platforms'] for r in report),'with_play_or_website':sum(r['kind'] in ('mobile','games') and 'ios' in r['platforms'] and bool({'android','website'}.intersection(r['platforms'])) for r in report),'website_fallback_only':[r['path'] for r in report if r['kind'] in ('mobile','games') and 'ios' in r['platforms'] and 'website' in r['platforms'] and 'android' not in r['platforms']],'missing_both':[r['path'] for r in report if r['kind'] in ('mobile','games') and 'ios' in r['platforms'] and not {'android','website'}.intersection(r['platforms'])]},
            'pages_detail':report},ensure_ascii=False,indent=2),encoding='utf-8')
    print('PLATFORM AUDIT: pages',len(report),'category',dict(counts),
          '>=2 true download platforms',sum(r['download_count']>=2 for r in report),
          '>=2 total verified actions',sum(r['action_count']>=2 for r in report),
          'need second verified download',len(unresolved),
          'files updated',changed)
if __name__=='__main__':run()
