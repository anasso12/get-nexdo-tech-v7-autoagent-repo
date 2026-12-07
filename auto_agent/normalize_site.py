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

def normalize(force_full=False):
    from incremental_cache import StageCache, script_version, text_sha256
    agent_dir=Path(__file__).resolve().parent
    ver=script_version(
        Path(__file__),
        *(agent_dir/name for name in ('seo_enhance.py','detail_artwork.py','platform_downloads.py','related_apps.py','site_policies.py','page_quality.py','catalog_reviews.py','adsense_compliance.py'))
    )
    norm_cache=StageCache('normalize_site_complete',ver)
    changed=[]
    dirty_paths=[]
    all_files=sorted(SITE.rglob('*.html'))
    count=len(all_files)
    valid_keys=set()
    cold=force_full or not norm_cache.entries or not norm_cache.enabled
    for file in all_files:
        rel=file.relative_to(SITE).as_posix()
        valid_keys.add(rel)
        is_detail=('/apps/' in '/'+rel or '/blog/' in '/'+rel) and file.name=='index.html'
        old=file.read_text(encoding='utf-8')
        in_digest=text_sha256(old)
        if not cold and is_detail and norm_cache.match(rel,in_digest)[0]:
            continue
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
        dirty_paths.append(file)
    dirty_details=[p for p in dirty_paths if ('/apps/' in '/'+p.relative_to(SITE).as_posix() or '/blog/' in '/'+p.relative_to(SITE).as_posix()) and p.name=='index.html']
    sub_paths=None if cold else dirty_paths
    detail_sub_paths=None if cold else [p for p in dirty_details if '/apps/' in '/'+p.relative_to(SITE).as_posix()]
    from game_platforms import refresh
    refresh()
    from extra_logos import refresh
    refresh()
    from seo_enhance import run as enhance_seo
    enhance_seo(paths=sub_paths)
    from detail_artwork import run as refresh_detail_artwork
    refresh_detail_artwork(paths=detail_sub_paths)
    from platform_downloads import run as build_platform_downloads
    build_platform_downloads(paths=detail_sub_paths)
    from related_apps import run as build_related_apps
    build_related_apps(paths=detail_sub_paths)
    for file in (all_files if cold else dirty_paths):
        rel=file.relative_to(SITE).as_posix()
        norm_cache.update(rel,text_sha256(file.read_text(encoding='utf-8')))
    norm_cache.prune(valid_keys)
    norm_cache.save()
    print(f'NORMALIZED {len(changed)} of {count} HTML pages ({len(dirty_paths)} processed, {count-len(dirty_paths)} unchanged skipped) with GTM {", ".join(GTM_IDS)}; legacy locker routes excluded from app downloads')
    return count,len(changed)

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('--full',action='store_true',help='Force full-site normalization across all HTML files')
    args=ap.parse_args()
    normalize(force_full=args.full)
