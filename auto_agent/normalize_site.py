#!/usr/bin/env python3
"""Make all GET.NEXDO HTML pages share navigation and Smart Link integration.

Idempotent by design. Run after each PC, mobile or games generator; content and
external app URLs stay untouched. Only detail platform CTAs open the Smart Link.
"""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
ASSETS=('/assets/mobile-nav.js','/assets/download-gate.js')
SKIP={'locker.html'}
GTM_IDS=('GTM-WLFJN7N3','GTM-W49R76XL')
GTM_SNIPPETS={
    gtm_id: '''<script async src="https://www.googletagmanager.com/gtm.js?id='''+gtm_id+'''"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
</script>
'''
    for gtm_id in GTM_IDS
}

def inject_gtm(html):
    """Keep both requested GTM containers, once each, in every HTML <head>."""
    for gtm_id in GTM_IDS:
        marker='https://www.googletagmanager.com/gtm.js?id='+gtm_id
        count=html.count(marker)
        if count>1:
            raise RuntimeError('Duplicate Google Tag Manager container: '+gtm_id)
        if count==0:
            matches=list(re.finditer(r'<head\b[^>]*>',html,re.I))
            if len(matches)!=1:
                raise RuntimeError('Expected exactly one <head> to insert GTM')
            html=html[:matches[0].end()]+GTM_SNIPPETS[gtm_id]+html[matches[0].end():]
        if html.count(marker)!=1:
            raise RuntimeError('Google Tag Manager container missing: '+gtm_id)
    if html.count("gtag('js', new Date());")!=len(GTM_IDS):
        raise RuntimeError('GTM dataLayer initializers missing or duplicated')
    return html

def inject(html,src):
    check=re.compile(r'<script\b[^>]*\bsrc\s*=\s*["\']'+re.escape(src)+r'["\'][^>]*>',re.I)
    if check.search(html):
        return html
    tag='<script src="'+src+'" defer></script>'
    matches=list(re.finditer(r'</body\s*>',html,re.I))
    if len(matches)!=1:
        raise RuntimeError('Missing or multiple body end tags in HTML page')
    pos=matches[0].start()
    return html[:pos]+tag+html[pos:]

def normalize():
    changed=[]
    count=0
    for file in sorted(SITE.rglob('*.html')):
        count+=1
        old=file.read_text(encoding='utf-8')
        new=inject_gtm(old)
        if file.name not in SKIP:
            if not re.search(r'<header\b',new,re.I):
                raise RuntimeError('No header to normalize: '+str(file))
            # Repair historical PC detail locale labels accidentally rendered as {l.upper()}.
            new=re.sub(r'(<a[^>]+lang="(en|fr|ar)"[^>]*>)'+re.escape('{l.upper()}')+r'(</a>)',
                lambda m:m.group(1)+m.group(2).upper()+m.group(3),new)
            for src in ASSETS:
                new=inject(new,src)
        if new!=old:
            file.write_text(new,encoding='utf-8')
            changed.append(str(file.relative_to(ROOT)))
    from game_platforms import refresh
    refresh()
    from extra_logos import refresh
    refresh()
    from seo_enhance import run as enhance_seo
    enhance_seo()
    from detail_artwork import run as refresh_detail_artwork
    refresh_detail_artwork()
    from platform_downloads import run as build_platform_downloads
    build_platform_downloads()
    from related_apps import run as build_related_apps
    build_related_apps()
    print(f'NORMALIZED {len(changed)} of {count} HTML pages with GTM {", ".join(GTM_IDS)}; legacy locker routes excluded from app downloads')
    return count,len(changed)

if __name__=='__main__':
    normalize()
