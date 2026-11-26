#!/usr/bin/env python3
"""Normalize first-party production URLs; preserve email and external publishers."""
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'
OLD = 'get.nexdo.tech'
NEW = 'nexdo.tech'
# Require an explicit URL prefix and a hostname boundary. Also cover URL-encoded social shares.
URL = re.compile(r'((?:https?:)?//|https?%3A%2F%2F)'+re.escape(OLD)+r'(?![A-Za-z0-9.-])', re.I)
def migrate():
    count = 0
    for p in SITE.rglob('*'):
        if not p.is_file() or p.suffix.lower() not in {'.html','.htm','.xml','.txt','.js','.json','.css'}:
            continue
        # The gateway deliberately denies both first-party hosts as external destinations.
        if p.name in ('download-gate.js','locker-continue.js'):
            continue
        old = p.read_bytes().decode('utf-8')
        new = URL.sub(lambda m: m[1]+NEW, old)
        if p.suffix.lower() in {'.html','.htm'}:
            new = new.replace('GET<span class="brand-hot">.NEXDO</span>', '<span class="brand-hot">NEXDO</span>')
            new = new.replace('GET.NEXDO.TECH', 'NEXDO.TECH').replace('GET.NEXDO', 'NEXDO')
        if new != old:
            p.write_bytes(new.encode('utf-8'))
            count += 1
    print(f'DOMAIN MIGRATION: updated {count} site files')
    sitemap = (SITE/'sitemap.xml').read_text(encoding='utf-8')
    robots = (SITE/'robots.txt').read_text(encoding='utf-8')
    assert 'https://'+OLD not in sitemap and 'https://'+OLD not in robots
    assert 'https://'+NEW in sitemap and 'https://'+NEW+'/sitemap.xml' in robots
if __name__ == '__main__':
    migrate()
