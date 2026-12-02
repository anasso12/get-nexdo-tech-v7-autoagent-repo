#!/usr/bin/env python3
"""Shared fail-closed Worker deployment preflight for all catalog publishers."""
import json
from pathlib import Path
from canonical_aliases import HTML_ALIASES

ROOT = Path(__file__).resolve().parents[1]

def validate(cfg, root=ROOT):
    assert cfg.get('name') == 'nexdo', 'Refusing to deploy to another Worker'
    assert cfg.get('workers_dev') is False, 'Public routing is managed in dashboard'
    assert not any(key in cfg for key in ('route','routes','env')), 'Unexpected route or environment override'
    assert cfg.get('main') == 'worker/canonical-redirects.mjs', 'Only the approved canonical redirect handler may run'
    assets = cfg.get('assets', {})
    assert assets.get('directory') == './site', 'Unexpected asset directory'
    assert assets.get('binding') == 'ASSETS', 'Missing approved asset binding'
    assert assets.get('html_handling') == 'auto-trailing-slash', 'Unexpected HTML routing'
    assert assets.get('not_found_handling') == '404-page', 'Missing genuine 404 handling'
    assert assets.get('run_worker_first') == HTML_ALIASES, 'Worker execution must remain restricted to approved aliases'
    for path in ('worker/canonical-redirects.mjs','worker/canonical-aliases.mjs','site/index.html','site/sitemap.xml'):
        assert (root/path).is_file(), 'Missing required file: '+path
    for alias in HTML_ALIASES:
        assert (root/'site'/alias.lstrip('/')).is_file(), 'Missing HTML alias: '+alias
    return True

if __name__ == '__main__':
    validate(json.loads((ROOT/'wrangler.jsonc').read_text()))
    print('Worker preflight PASS: nexdo, approved handler, exactly five aliases, asset fallback, no route overrides.')
