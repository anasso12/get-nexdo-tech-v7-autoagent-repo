#!/usr/bin/env python3
"""Make all GET.NEXDO HTML pages use the same header menu and optional locker flow.

Idempotent by design. Run after each PC, mobile or games generator; content and
external app URLs stay untouched. The locker landing pages handle themselves.
"""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
ASSETS=('/assets/mobile-nav.js','/assets/download-gate.js')
SKIP={'locker.html'}
GTM_ID='GTM-WLFJN7N3'
GTM_SNIPPET='''<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-WLFJN7N3"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
</script>
'''

def inject_gtm(html):
    """Insert the user's Google Tag Manager snippet once, in every <head>."""
    marker='https://www.googletagmanager.com/gtm.js?id='+GTM_ID
    if marker in html:
        if html.count(marker)!=1 or "gtag('js', new Date());" not in html:
            raise RuntimeError('Incomplete or duplicate GTM snippet')
        return html
    matches=list(re.finditer(r'<head\b[^>]*>',html,re.I))
    if len(matches)!=1:
        raise RuntimeError('Expected exactly one <head> to insert GTM')
    return html[:matches[0].end()]+GTM_SNIPPET+html[matches[0].end():]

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
    print(f'NORMALIZED {len(changed)} of {count} HTML pages with GTM {GTM_ID}; locker pages included')
    return count,len(changed)

if __name__=='__main__':
    normalize()
