"""Prepare the final UI for every production page, without a network waterfall.
The source HTML stays accessible; a bounded, JS-only visibility guard covers
only legacy elements that the existing synchronous UI renderers replace.
"""
from pathlib import Path
from hashlib import sha256
import re
from bs4 import BeautifulSoup
SITE=Path(__file__).resolve().parents[1]/'site'
ASSETS=SITE/'assets'
PARTS=('mobile-nav.js','nexdo-experience.js','brand-flip-cards.js')
GUARD="""(function(){var d=document.documentElement;d.classList.add('nexdo-ui-pending');var timer;window.__nexdoReveal=function(){clearTimeout(timer);d.classList.remove('nexdo-ui-pending');};timer=setTimeout(window.__nexdoReveal,15000);})();"""
CSS="""html.nexdo-ui-pending .header :is(.nav,.v-head){visibility:hidden!important}
html.nexdo-ui-pending :is(#toolsGrid,#v-grid,.nexdo-category-shell,.metrics){visibility:hidden!important}
html.nexdo-ui-pending body.nexdo-home-sliders main .hero ~ :not(.nexdo-platform-marquee){visibility:hidden!important}
html.nexdo-ui-pending .nexdo-detail-layout .detail-aside{visibility:hidden!important}
@media(prefers-reduced-motion:reduce){html.nexdo-ui-pending *{animation-play-state:paused!important}}"""
def run(paths=None):
    search=(ASSETS/'catalog-search.js').read_text(encoding='utf-8')
    if 'export function mountCatalogSearch(' not in search:raise RuntimeError('Catalog search export changed')
    search=search.replace('export function mountCatalogSearch(','function mountCatalogSearch(',1)
    chunks=['/* NEXDO first-paint UI: ordered, same-origin, one request */',
            '(()=>{'+search+'\nwindow.__nexdoMountCatalogSearch=mountCatalogSearch;})();']
    for name in PARTS:
        chunks.append('try {\n'+(ASSETS/name).read_text(encoding='utf-8')+'\n} catch(error){console.error("NEXDO UI: '+name+'",error);}')
    chunks.append('window.__nexdoReveal?.();')
    bundle='\n;\n'.join(chunks)
    digest=sha256(bundle.encode()).hexdigest()[:16]
    name='nexdo-critical-ui-'+digest+'.js'
    for stale in ASSETS.glob('nexdo-critical-ui-*.js'):
        if stale.name!=name:stale.unlink()
    (ASSETS/name).write_text(bundle,encoding='utf-8')
    changed=total=0
    targets=sorted(paths) if paths is not None else sorted(SITE.rglob('*.html'))
    for idx,path in enumerate(targets,1):
        old=path.read_text(encoding='utf-8')
        soup=BeautifulSoup(old,'html.parser')
        if not soup.head or not soup.select_one('.header :is(.nav,.v-head)'):continue
        total+=1
        for n in soup.select('[data-nexdo-critical-ui],[data-nexdo-paint-guard]'):n.decompose()
        # Keep existing CSS order and URLs. Ensure essential sheets exist before
        # script execution rather than injecting styles after the initial paint.
        sheets=('nexdo-design-system.css','nexdo-flat-glass.css','brand-flip-cards.css','detail-artwork.css','site-detail.css','platform-downloads.css','page-quality.css')
        for sheet in sheets:
            href='/assets/'+sheet
            if not soup.head.select_one('link[href="'+href+'"]'):
                soup.head.append(soup.new_tag('link',rel='stylesheet',href=href))
            if sheet==sheets[0]:soup.head.select_one('link[href="'+href+'"]')['data-nexdo-design']='1'
        # The first-paint theme already comes from page_quality.py; ensure
        # untouched or future-generated pages receive it too.
        theme=soup.select_one('script[data-nexdo-first-paint]')
        if not theme:
            theme=soup.new_tag('script',attrs={'data-nexdo-first-paint':'1'})
            theme.string="try{var t=localStorage.getItem('nexdo-theme');t=t==='system'?(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'):t==='dark'?'dark':'light';document.documentElement.dataset.theme=t;document.documentElement.style.colorScheme=t}catch(e){}"
            soup.head.insert(0,theme)
        style=soup.new_tag('style',attrs={'data-nexdo-paint-guard':'1'});style.string=CSS
        boot=soup.new_tag('script',attrs={'data-nexdo-paint-guard':'1'});boot.string=GUARD
        # Install the visibility rule and theme before any external stylesheet or script.
        # No late stylesheet may reveal legacy navigation while the bundle is pending.
        theme.extract()
        legal_init=soup.head.select_one('script[src="/assets/legal-page-init.js"]')
        if legal_init:
            legal_init.extract()
        soup.head.insert(0,style)
        soup.head.insert(1,theme)
        soup.head.insert(2,boot)
        if legal_init:
            soup.head.insert(3,legal_init)
        # Filters must initialize on the original cards before the UI transforms
        # them; deferred scripts execute in document order, but fetch in parallel.
        for script in list(soup.select('script[src]')):
            src=script['src'].split('?')[0].rsplit('/',1)[-1]
            if src in PARTS or src=='catalog-search.js':
                script.decompose()
            elif src in ('site.js','verticals.js'):
                script.extract();script['src']='/assets/'+src;script['defer']='';soup.head.append(script)
        script=soup.new_tag('script',src='/assets/'+name,attrs={'defer':'','data-nexdo-critical-ui':'1','onerror':'window.__nexdoReveal?.()'})
        soup.head.append(script)
        new=str(soup)
        if old!=new:path.write_text(new,encoding='utf-8');changed+=1
        if idx % 500 == 0 or idx == len(targets):
            print(f'FIRST PAINT PROGRESS: {idx}/{len(targets)}',flush=True)
    print(f'FIRST PAINT: {changed}/{total} pages; {name}; {len(bundle.encode())} bytes; ordered deferred UI',flush=True)
    assert total>0
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('--only-policies',action='store_true')
    args=ap.parse_args()
    if args.only_policies:
        from site_policies import policy_files
        run(paths=policy_files())
    else:
        run()
