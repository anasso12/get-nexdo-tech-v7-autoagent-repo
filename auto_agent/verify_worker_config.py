#!/usr/bin/env python3
"""Shared fail-closed Worker deployment preflight for all catalog publishers."""
import json
from pathlib import Path
from canonical_aliases import HTML_ALIASES
from public_urls import RedirectBuildResult, validate as validate_redirect_map

ROOT = Path(__file__).resolve().parents[1]

D1_DETAIL_PREFIXES = [
    '/apps/*', '/fr/apps/*', '/ar/apps/*',
    '/mobile/apps/*', '/fr/mobile/apps/*', '/ar/mobile/apps/*',
    '/games/apps/*', '/fr/games/apps/*', '/ar/games/apps/*',
    '/wordpress-plugins/apps/*', '/fr/wordpress-plugins/apps/*', '/ar/wordpress-plugins/apps/*',
    '/ai-tools/apps/*', '/fr/ai-tools/apps/*', '/ar/ai-tools/apps/*',
    '/mcp/apps/*', '/fr/mcp/apps/*', '/ar/mcp/apps/*',
    '/browser-extensions/apps/*', '/fr/browser-extensions/apps/*', '/ar/browser-extensions/apps/*',
    '/tv-apps/apps/*', '/fr/tv-apps/apps/*', '/ar/tv-apps/apps/*',
    '/blog/*', '/fr/blog/*', '/ar/blog/*',
]


def _validate_d1_binding(cfg: dict) -> bool:
    dbs = cfg.get('d1_databases')
    if not dbs:
        return False
    assert isinstance(dbs, list) and len(dbs) == 1, 'Expected single DB binding in d1_databases'
    db = dbs[0]
    assert db.get('binding') == 'DB', 'D1 binding name must be DB'
    assert db.get('database_name') == 'nexdo-catalog', 'D1 database_name must be nexdo-catalog'
    assert db.get('database_id') == '8161d7f1-96de-4770-a583-40c1081200ff', 'Unexpected D1 database_id'
    assert db.get('migrations_dir') == 'worker/migrations', 'D1 migrations_dir must be worker/migrations'
    return True


def validate(cfg, root=ROOT):
    assert cfg.get('name') == 'nexdo', 'Refusing to deploy to another Worker'
    assert cfg.get('workers_dev') is False, 'Public routing is managed in dashboard'
    assert not any(key in cfg for key in ('route', 'routes', 'env')), 'Unexpected route or environment override'
    assert cfg.get('main') == 'worker/redirects.mjs', 'Only the approved scalable redirect handler may run'
    assets = cfg.get('assets', {})
    assert assets.get('directory') == './site', 'Unexpected asset directory'
    assert assets.get('binding') == 'ASSETS', 'Missing approved asset binding'
    assert assets.get('html_handling') == 'auto-trailing-slash', 'Unexpected HTML routing'
    # Unmatched legacy URLs rely on not_found_handling="none" so the Worker
    # executes redirect-map lookups while existing static assets bypass Worker.
    assert assets.get('not_found_handling') == 'none', 'not_found_handling must be "none" so unmatched paths reach Worker redirects'
    d1_enabled = _validate_d1_binding(cfg)
    expected_rwf = list(HTML_ALIASES) + (D1_DETAIL_PREFIXES if d1_enabled else [])
    assert assets.get('run_worker_first') == expected_rwf, (
        f'Worker execution must match exact selective patterns ({len(expected_rwf)} expected)'
    )
    for path in ('worker/redirects.mjs', 'worker/redirect-map.json', 'site/index.html', 'site/sitemap.xml'):
        assert (root / path).is_file(), 'Missing required file: ' + path
    for alias in HTML_ALIASES:
        assert (root / 'site' / alias.lstrip('/')).is_file(), 'Missing HTML alias: ' + alias
    raw_map = json.loads((root / 'worker/redirect-map.json').read_text(encoding='utf-8'))
    assert isinstance(raw_map, dict) and len(raw_map) > 0, 'Redirect map must be a non-empty JSON object'
    problems = validate_redirect_map(
        RedirectBuildResult(
            mapping=raw_map,
            source_rules=len(raw_map),
            collapsed_loops=0,
            dropped_self=0,
            dropped_slash_variants=0,
        )
    )
    assert not problems, 'Invalid redirect map: ' + '; '.join(problems[:5])
    return True


if __name__ == '__main__':
    validate(json.loads((ROOT / 'wrangler.jsonc').read_text(encoding='utf-8')))
    print('Worker preflight PASS: nexdo, worker/redirects.mjs, scalable redirect-map.json, five aliases, asset fallback, no route overrides.')
