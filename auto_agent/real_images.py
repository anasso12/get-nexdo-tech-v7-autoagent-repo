#!/usr/bin/env python3
"""Backfill REAL application screenshots into legacy GitHub project listings.

Only an upstream repository README with a screen/demo image counts as proof.
Never swap a missing screenshot for an unrelated local preview, icon, or logo.
This is deliberately idempotent and respects upstream links.
"""
import argparse
import html
from pathlib import Path
import re
from urllib.parse import unquote
from agent import SITE, official_readme_screenshot

OG=re.compile(r'https://opengraph\.githubassets\.com/1/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)')
IMG=re.compile(r'<img\b[^>]*>',re.I)
SRC=re.compile(r'\bsrc=(["\'])(.*?)\1',re.I|re.S)
ALT=re.compile(r'\balt=(["\'])(.*?)\1',re.I|re.S)
FALLBACK=re.compile(r'\sdata-fallback=(["\']).*?\1',re.I|re.S)

def run(limit=120):
    source_map={}
    files=list(SITE.rglob('*.html'))
    for file in files:
        source=file.read_text(encoding='utf-8')
        for owner,name in OG.findall(source):
            source_map.setdefault(owner+'/'+name,None)
    print('LEGACY SCREENSHOT SOURCES:',len(source_map),flush=True)
    for idx,repo in enumerate(source_map):
        if idx>=limit:break
        try:
            source_map[repo]=official_readme_screenshot({'id':repo,'default_branch':'main'})
        except Exception as e:
            print('WARN image evidence for',repo,str(e)[:160])
    succeeded={k:v for k,v in source_map.items() if v}
    files_changed=images_changed=0
    for file in files:
        source=file.read_text(encoding='utf-8')
        if 'opengraph.githubassets.com/1/' not in source:continue
        replaced=[0]
        def rewrite(m):
            tag=m.group(0)
            src=SRC.search(tag)
            if not src:return tag
            repo_match=OG.fullmatch(html.unescape(src.group(2)))
            if not repo_match:return tag
            rid=repo_match.group(1)+'/'+repo_match.group(2)
            image=succeeded.get(rid)
            if not image:return tag
            tag=tag[:src.start(2)]+html.escape(image,quote=True)+tag[src.end(2):]
            tag=FALLBACK.sub('',tag)
            alt=ALT.search(tag)
            if alt and 'GitHub repository preview' in alt.group(2):
                tag=tag[:alt.start(2)]+alt.group(2).replace('GitHub repository preview, not an app screenshot','verified software interface screenshot')+tag[alt.end(2):]
            replaced[0]+=1
            return tag
        updated=IMG.sub(rewrite,source)
        if updated!=source:
            file.write_text(updated,encoding='utf-8')
            files_changed+=1;images_changed+=replaced[0]
    print('SCREENSHOT BACKFILL:',images_changed,'image occurrences,',files_changed,'pages changed; verified project screenshots:',len(succeeded),'of',len(source_map),flush=True)
    print('MISSING screenshots:',', '.join(k for k,v in source_map.items() if not v)[:1500],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--max-projects',type=int,default=120);args=p.parse_args()
    run(args.max_projects)
