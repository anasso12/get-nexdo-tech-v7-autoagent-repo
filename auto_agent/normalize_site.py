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
        if file.name in SKIP:
            continue
        old=file.read_text(encoding='utf-8')
        if not re.search(r'<header\b',old,re.I):
            raise RuntimeError('No header to normalize: '+str(file))
        new=old
        # Repair historical PC detail locale labels accidentally rendered as {l.upper()}.
        new=re.sub(r'(<a\\b[^>]*\\blang=["\\\'](en|fr|ar)["\\\'][^>]*>)\\{l\\.upper\\(\\)\\}(</a>)',
            lambda m:m.group(1)+m.group(2).upper()+m.group(3),new)
        for src in ASSETS:
            new=inject(new,src)
        if new!=old:
            file.write_text(new,encoding='utf-8')
            changed.append(str(file.relative_to(ROOT)))
    print(f'NORMALIZED {len(changed)} of {count} HTML pages; locker pages use their own header/continuation')
    return count,len(changed)

if __name__=='__main__':
    normalize()
