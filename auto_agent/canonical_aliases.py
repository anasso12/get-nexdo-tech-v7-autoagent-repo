"""Permanent redirects for known Search Console HTML aliases, never unknown URLs."""
HTML_ALIASES=["/developer-tools.html","/ar/developer-tools.html","/ar/security-tools.html","/disclosure.html","/security-tools.html"]
def permanent_html_aliases(site):
    rules=[]
    for alias in HTML_ALIASES:
        source=site/alias.lstrip('/')
        target=alias.removesuffix('.html')
        if not source.is_file():
            raise RuntimeError('Missing confirmed HTML source: '+alias)
        if (site/target.lstrip('/')).exists():
            raise RuntimeError('Ambiguous HTML alias destination: '+target)
        rules.append(f'{alias} {target} 301')
    return rules
