#!/usr/bin/env python3
"""NEXDO compliance preflight: factual checks, not Google approval or legal clearance."""
import argparse, collections, csv, json, os, re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
ID_RE=re.compile(r'pub-[0-9]{16}\Z')
FAQ={
'en':('Is an offer required to get the app?','No. Official links are independent of sponsored offers. You can access them without opening or completing any offer.'),
'fr':('Une offre est-elle nécessaire pour obtenir une application ?','Non. Les liens officiels sont indépendants des offres sponsorisées. Vous pouvez les utiliser sans ouvrir ni compléter une offre.'),
'ar':('هل يلزم إكمال عرض للحصول على التطبيق؟','لا. الروابط الرسمية مستقلة عن العروض الممولة. يمكنك استخدامها دون فتح أي عرض أو إكماله.')}
LEGACY={
'Approved offers can unlock our optional guides only.':'Sponsored offers are optional and never unlock content.',
'If a partner tab appears, it is separate from the official download; you may close it.':'Sponsored offers open only when you choose a clearly labeled offer link.',
'Publisher links are free. An optional partner offer may open in another tab; it is never required for a download.':'Official publisher links are independent of optional sponsored offers.',
'Unlock our optional guides':'Explore optional guides'}
def configure_adsense():
    f=SITE/'ads.txt'
    lines=f.read_text(encoding='utf-8').splitlines() if f.exists() else []
    known={parts[1].strip() for line in lines if len(parts:=line.split(','))>=3 and parts[0].strip().lower()=='google.com' and parts[2].strip().upper()=='DIRECT' and ID_RE.fullmatch(parts[1].strip())}
    if len(known)>1:raise ValueError('Multiple direct Google publisher IDs; owner must resolve')
    publisher=os.getenv('ADSENSE_PUBLISHER_ID','').strip() or next(iter(known),'')
    if publisher.startswith('ca-'):publisher=publisher[3:]
    if not publisher:
        print('ADSENSE OWNER ACTION: supply actual ADSENSE_PUBLISHER_ID; no fabricated ads.txt or tag')
        return False
    if not ID_RE.fullmatch(publisher) or publisher=='pub-'+'0'*16:raise ValueError('Invalid AdSense publisher ID')
    line=f'google.com, {publisher}, DIRECT, f08c47fec0942fa0'
    # Do not silently overwrite another Google account.
    if any(x.strip().startswith('google.com,') and x.strip()!=line for x in lines):
        raise ValueError('Existing Google ads.txt seller differs; owner must resolve')
    if line not in lines:lines.append(line)
    f.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    for prefix in ('','fr/','ar/'):
        p=SITE/prefix/'index.html';s=BeautifulSoup(p.read_text(encoding='utf-8'),'html.parser')
        tags=s.select('meta[name="google-adsense-account"]')
        if len(tags)==1 and tags[0].get('content')=='ca-'+publisher and tags[0].parent==s.head:continue
        if any(m.get('content') not in ('ca-'+publisher,None,'') for m in tags):raise ValueError('Existing AdSense verification account differs')
        for m in tags:m.decompose()
        s.head.append(s.new_tag('meta',attrs={'name':'google-adsense-account','content':'ca-'+publisher}))
        p.write_text(str(s),encoding='utf-8')
    print('ADSENSE: ads.txt and ownership meta tags configured; ad serving not enabled')
    return True
def configure_search_console():
    token=os.getenv('SEARCH_CONSOLE_HTML_TOKEN','').strip()
    if not token:
        print('SEARCH CONSOLE OWNER ACTION: verify Domain property with DNS; optional HTML token is for URL-prefix property only')
        return False
    if not re.fullmatch(r'[A-Za-z0-9_-]{10,200}',token):
        raise ValueError('Supply only the Google site verification meta content, not HTML')
    p=SITE/'index.html'
    original=p.read_text(encoding='utf-8')
    soup=BeautifulSoup(original,'html.parser')
    tags=soup.select('meta[name="google-site-verification"]')
    if not any(t.get('content')==token for t in tags):
        soup.head.append(soup.new_tag('meta',attrs={'name':'google-site-verification','content':token}))
        p.write_text(str(soup),encoding='utf-8')
    print('SEARCH CONSOLE: HTML token installed; owner still must verify URL-prefix property')
    return True

def image_origin(src):
    host=(urlsplit(src).hostname or '').lower()
    if host in ('upload.wikimedia.org','commons.wikimedia.org'):
        return 'Wikimedia file: check individual license and attribution'
    if host in ('raw.githubusercontent.com','github.com','avatars.githubusercontent.com','opengraph.githubassets.com','githubusercontent.com') or host.endswith('.githubusercontent.com'):
        return 'Repository artwork: check asset-specific license and trademark terms'
    if host.endswith(('.mzstatic.com','.googleusercontent.com','.steamstatic.com','.gog-statics.com')) or host in ('ps.w.org','addons.mozilla.org','image.winudf.com','image.apkpure.com','static.apkpure.com','huggingface.co'):
        return 'Store/registry artwork: check reuse terms and publisher authorization'
    return 'Third-party or publisher site: verify rights holder and permitted use'

def rights_inventory(report,output):
    ledger_path=ROOT/'auto_agent/image-rights-evidence.json'
    ledger=json.loads(ledger_path.read_text(encoding='utf-8')) if ledger_path.exists() else {}
    rows=[]
    for url,pages in sorted(report['remote_images'].items()):
        rec=ledger.get(url,{})
        evidence=rec.get('evidence_url','')
        licensed=rec.get('status')=='approved' and bool(rec.get('license') and rec.get('reviewed_by') and rec.get('reviewed_at')) and urlsplit(evidence).scheme=='https'
        status='documented_approval' if licensed else 'needs_review'
        rows.append({'image_url':url,'host':urlsplit(url).hostname,'origin_category':image_origin(url),'status':status,'license':rec.get('license',''),'evidence_url':evidence,'attribution':rec.get('attribution',''),'reviewed_by':rec.get('reviewed_by',''),'reviewed_at':rec.get('reviewed_at',''),'affected_pages':len(pages),'example_page':pages[0]})
    report['image_rights_counts']=dict(collections.Counter(row['status'] for row in rows))
    report['image_rights_inventory']=rows
    if output:
        with Path(output).open('w',encoding='utf-8-sig',newline='') as f:
            keys=['image_url','host','origin_category','status','license','evidence_url','attribution','reviewed_by','reviewed_at','affected_pages','example_page']
            w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
    return rows

def normalized(s):return ' '.join(s.casefold().split())
def inspect_page(p,report):
    raw=p.read_text(encoding='utf-8');s=BeautifulSoup(raw,'html.parser')
    lang=(s.html.get('lang','en') if s.html else 'en')[:2]
    lang=lang if lang in FAQ else 'en'
    changed=False
    if p.name=='locker.html':
        # Keep existing noindex direct-visit fallback; do not add ad units.
        return
    main=s.find('main')
    if not main:return
    for item in s.select('.nexdo-prefooter-faq details, section.faq details'):
        title=item.find('summary');body=item.find('p')
        if not title or not body:continue
        t=normalized(title.get_text(' ',strip=True))
        if re.search(r'\boffer\b|offre|عرض',t,re.I) and re.search(r'requir|nécess|oblig|يلزم|شرط|يجب|مطلوب',t,re.I):
            question,answer=FAQ[lang]
            if title.get_text(strip=True)!=question or body.get_text(strip=True)!=answer:
                title.string=question;body.string=answer;changed=True
    for node in main.find_all(string=True):
        if node.parent.name in ('script','style'):continue
        val=str(node);new=val
        for a,b in LEGACY.items():new=new.replace(a,b).replace(a.lower(),b)
        if val!=new:node.replace_with(new);changed=True
    rel=p.relative_to(SITE).as_posix()
    if '/apps/' in '/'+rel:
        report['app_pages']+=1
        article=main.select_one('.detail-copy,.v-article')
        if article:
            # Remove repeated overview/features paragraphs only from the generated how-to
            # section; keep the practical installation instruction and all source material.
            how=article.select_one('[data-nexdo-guide="how"]')
            if how:
                elsewhere={normalized(n.get_text(' ',strip=True)) for n in article.select('section p') if how not in n.parents}
                ps=how.find_all('p',recursive=False)
                for n in ps[:-1]:
                    if normalized(n.get_text(' ',strip=True)) in elsewhere:n.decompose();changed=True;report['duplicate_paragraphs_removed']+=1
            content=[normalized(n.get_text(' ',strip=True)) for n in article.select('section p') if len(n.get_text(' ',strip=True))>=60]
            if len(set(content))<3:report['editorial_review_needed'].append(rel)
        else:report['editorial_review_needed'].append(rel)
        if not main.select_one('[data-nexdo-source-card] a[href^="https://"],.nexdo-platform-grid a[href^="https://"]'):
            report['source_review_needed'].append(rel)
    for img in main.select('img[src]'):
        src=img['src'];u=urlsplit(src)
        if u.scheme in ('https','http') and u.hostname not in ('nexdo.tech','get.nexdo.tech'):
            # Origin evidence is not proof of a commercial image license.
            report['remote_image_hosts'][u.hostname or 'unknown']+=1
            pages=report['remote_images'].setdefault(src,[])
            if rel not in pages:pages.append(rel)
        elif src.startswith('/') and not (SITE/src.split('?',1)[0].lstrip('/')).is_file():
            report['missing_local_images'].add(src)
    for a in main.select('a[href]'):
        url=a['href']
        if 'hub.hoprly.com/' in url and ('sponsored' not in a.get('rel',[]) or a.get('target')!='_blank'):
            report['unexpected_smart_links'].append(rel)
    if changed:p.write_text(str(s),encoding='utf-8');report['pages_cleaned']+=1
def run(output=None,rights_csv=None):
    configured=configure_adsense()
    search_token_configured=configure_search_console()
    report={'app_pages':0,'pages_cleaned':0,'duplicate_paragraphs_removed':0,'editorial_review_needed':[],'source_review_needed':[],'remote_image_hosts':collections.Counter(),'remote_images':{},'missing_local_images':set(),'unexpected_smart_links':[],'adsense_owner_configured':configured,'rights_status':'Remote image origin recorded; permissions and trademarks need evidence, not automatically cleared','smart_link_status':'Destination varies by location/device; owner/provider review required; no automated affiliate clicks'}
    for p in sorted(SITE.rglob('*.html')):inspect_page(p,report)
    report['missing_local_images']=sorted(report['missing_local_images'])
    report['search_console_html_token_configured']=search_token_configured
    rights_inventory(report,rights_csv)
    gate=(SITE/'assets/download-gate.js').read_text()
    if 'window.open(' in gate or "cta.target='_blank'" not in gate or 'autoLaunch' in (SITE/'assets/locker-continue.js').read_text():
        raise RuntimeError('Automatic offer launch or unsafe offer link regression')
    if report['unexpected_smart_links']:raise RuntimeError('Unexpected static Smart Link: '+str(report['unexpected_smart_links'][:5]))
    if output:Path(output).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('ADSENSE PREFLIGHT:',json.dumps({k:(len(v) if isinstance(v,(list,dict,set)) else v) for k,v in report.items()},ensure_ascii=False))
    return report
def validate_distinct(copy,fields):
    for lang,row in copy.items():
        vals=[normalized(row.get(k,'')) for k in fields]
        if any(not v for v in vals) or len(set(vals))!=len(vals):
            raise ValueError('Repeated or missing editorial field: '+lang)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--report');parser.add_argument('--rights-csv');args=parser.parse_args();run(args.report,args.rights_csv)
