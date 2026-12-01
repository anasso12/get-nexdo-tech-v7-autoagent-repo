#!/usr/bin/env bash
set -Eeuo pipefail
trap 'echo "Live SEO check failed at line ${LINENO}: ${BASH_COMMAND}" >&2' ERR
curl -fsSL --max-time 35 -o /tmp/nexdo-seo-category.html 'https://nexdo.tech/security-tools.html'
grep -q 'application/ld+json' /tmp/nexdo-seo-category.html
grep -q 'data-getnexdo-seo="v1"' /tmp/nexdo-seo-category.html
curl -fsSL --max-time 35 -o /tmp/nexdo-seo-home.html 'https://nexdo.tech/'
grep -q 'data-getnexdo-seo="v1"' /tmp/nexdo-seo-home.html
grep -q 'nexdo-hero-wall' /tmp/nexdo-seo-home.html
curl -fsSL --max-time 35 -o /tmp/nexdo-hero-motion.css 'https://nexdo.tech/assets/page-quality.css'
grep -q 'V24: animated perspective app icon wall' /tmp/nexdo-hero-motion.css
grep -q 'V25: edge-to-edge motion hero' /tmp/nexdo-hero-motion.css
grep -q 'nexdo-platform-marquee' /tmp/nexdo-seo-home.html
grep -q 'V27: seamless platform marquee' /tmp/nexdo-hero-motion.css
grep -q 'V28: hero' /tmp/nexdo-hero-motion.css
curl -fsSL --max-time 35 -o /tmp/nexdo-experience-live.js 'https://nexdo.tech/assets/nexdo-experience.js'
grep -Fq 'section.append(heading,grid,explore)' /tmp/nexdo-experience-live.js
curl -fsSL --max-time 35 -o /tmp/nexdo-gate-live.js 'https://nexdo.tech/assets/download-gate.js'
grep -Fq "cta.target='_blank'" /tmp/nexdo-gate-live.js
grep -Fq 'data-nexdo-sponsored' /tmp/nexdo-gate-live.js
if grep -Fq 'window.open(' /tmp/nexdo-gate-live.js; then echo 'Unexpected automatic offer opening' >&2; exit 1; fi
grep -Fq 'nexdo-footer-trust' /tmp/nexdo-seo-home.html
grep -Fq 'nexdo-footer-trust' /tmp/nexdo-seo-category.html
grep -Fq 'V30: split digit odometer' /tmp/nexdo-hero-motion.css
grep -q 'nexdo-latest-data' /tmp/nexdo-seo-home.html
grep -q 'V36: three independent' /tmp/nexdo-hero-motion.css
grep -q 'V37: full-bleed animated signal strips' /tmp/nexdo-hero-motion.css
grep -q 'nexdo-signal-strip' /tmp/nexdo-experience-live.js
grep -q 'nexdo-featured-rails' /tmp/nexdo-experience-live.js
grep -q 'bindFeaturedRail' /tmp/nexdo-experience-live.js
grep -q 'V40: native swipe/drag' /tmp/nexdo-hero-motion.css
grep -q 'nexdo-pro-footer' /tmp/nexdo-seo-home.html
grep -q 'nexdo-faq-grid' /tmp/nexdo-seo-home.html
grep -q 'V38: nine homepage FAQs' /tmp/nexdo-hero-motion.css
grep -q 'V50: homepage motion wall in compact category heroes' /tmp/nexdo-hero-motion.css
grep -q 'V51: illustrated editorial guides' /tmp/nexdo-hero-motion.css
grep -q 'V52: shared full-width animated benefits' /tmp/nexdo-hero-motion.css
grep -q 'V53: identical nine-question public FAQ' /tmp/nexdo-hero-motion.css
grep -q 'V54: recent published apps' /tmp/nexdo-hero-motion.css
python - <<'PY'
from bs4 import BeautifulSoup
import subprocess
from pathlib import Path
for route in ('/','/security-tools','/mobile/','/games/','/latest/','/about.html','/apps/avast-free-antivirus/','/fr/security-tools','/ar/security-tools'):
    print('Checking live FAQ:',route,flush=True)
    body=subprocess.check_output(['curl','--fail','--silent','--show-error','--location','--retry','3','--retry-all-errors','--connect-timeout','10','--max-time','35','https://nexdo.tech'+route])
    soup=BeautifulSoup(body,'html.parser')
    faq=soup.select('section.nexdo-prefooter-faq')
    assert len(faq)==1 and len(faq[0].select('.nexdo-faq-grid > details'))==9,route
    strip=faq[0].find_next_sibling()
    assert strip and 'nexdo-footer-trust' in strip.get('class',[]),route
    assert strip.find_next_sibling().name=='footer',route
    print('Live FAQ and footer strip verified:',route)
PY
for p in privacy-policy terms cookie-policy contact editorial-policy copyright help; do
  curl -fsSL --max-time 25 "https://nexdo.tech/$p" -o "/tmp/nexdo-policy-$p.html"
  grep -q 'nexdo-policy' "/tmp/nexdo-policy-$p.html"
done
echo 'Live SEO, hero, marquee, counter, latest apps and policy pages verified'

curl -fsSL --max-time 30 https://nexdo.tech/ads.txt -o /tmp/nexdo-live-ads.txt
python - <<'PY'
from pathlib import Path
from bs4 import BeautifulSoup
import subprocess
expected='google.com, pub-7645163064869213, DIRECT, f08c47fec0942fa0'
assert expected in Path('/tmp/nexdo-live-ads.txt').read_text().splitlines(), 'Live ads.txt seller mismatch'
for path in ('/','/fr/','/ar/'):
    body=subprocess.check_output(['curl','-fsSL','--max-time','30','https://nexdo.tech'+path])
    soup=BeautifulSoup(body,'html.parser')
    tags=soup.select('head meta[name="google-adsense-account"]')
    assert len(tags)==1 and tags[0].get('content')=='ca-pub-7645163064869213',path
print('LIVE ADS.TXT + EN/FR/AR ADSENSE OWNERSHIP VERIFIED')
PY
