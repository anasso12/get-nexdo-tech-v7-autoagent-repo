"""Discover new catalog tools from WordPress.org and GitHub, not invented listings."""
import json, math, re, html, argparse
from urllib.parse import urlencode, urlparse
from pathlib import Path
import verticals as v
TOPICS={'ai-tools':['ai-tools','llm','generative-ai'],'mcp':['mcp-server','model-context-protocol'],'browser-extensions':['browser-extension','chrome-extension','firefox-addon'],'tv-apps':['android-tv','tvos','smart-tv','fire-tv','kodi-addon']}
def candidates(kind,existing):
    out=[];seen=set(existing)
    if kind=='wordpress-plugins':
        def wp_batches():
            for browse,page in [(b,p) for b in ('popular','updated','new') for p in range(1,5)]:
                params={'action':'query_plugins','request[browse]':browse,'request[page]':page,'request[per_page]':50,'request[fields][icons]':'true','request[fields][short_description]':'true'}
                try:yield 'WordPress.org',v.jget('https://api.wordpress.org/plugins/info/1.2/?'+urlencode(params))
                except Exception as ex:print('WARN WordPress discovery',browse,page,str(ex)[:150])
            from source_discovery import wordpress_seeds
            for provider,slug in wordpress_seeds():
                if 'wp-'+slug in seen:continue
                try:
                    params={'action':'plugin_information','request[slug]':slug,'request[fields][icons]':'true','request[fields][short_description]':'true'}
                    row=v.jget('https://api.wordpress.org/plugins/info/1.2/?'+urlencode(params))
                    if row.get('slug')==slug:yield provider,{'plugins':[row]}
                except Exception as ex:print('SOURCE FAILED WordPress',provider,slug,str(ex)[:140],flush=True)
        for provider,data in wp_batches():
            for r in data.get('plugins',[]):
                slug=r.get('slug','');name=html.unescape(r.get('name',''));desc=html.unescape(re.sub('<[^>]+>','',r.get('short_description','')))
                if not re.fullmatch('[a-z0-9-]+',slug) or not name or len(desc)<35 or v.BLOCK.search(name+' '+desc):continue
                aid='wp-'+slug
                if aid in seen:continue
                icons=r.get('icons') or {};image=next((x for x in icons.values() if isinstance(x,str) and urlparse(x).hostname=='ps.w.org'),'')
                if not image:continue
                seen.add(aid);url='https://wordpress.org/plugins/'+slug+'/'
                out.append(dict(id=aid,slug=slug,name=name,description=desc,publisher=html.unescape(re.sub('<[^>]+>','',r.get('author',''))),platform='WordPress',source='WordPress.org',discovery_source=provider,source_url=url,url=url,source_type='wordpress_directory',image=image,category='WordPress plugin',discovered_at=v.DATE,kind=kind,score=r.get('active_installs',0)))
    else:
        terms=TOPICS[kind]
        queries=[('topic:'+t,sort) for t in terms for sort in ('updated','stars')]
        queries += [(t+' in:name,description','updated') for t in terms]
        def batches():
            for query,sort in queries:
                try:yield 'GitHub',v.jget('https://api.github.com/search/repositories?'+urlencode({'q':query+' archived:false fork:false stars:>=10','sort':sort,'order':'desc','per_page':50}),v.GHHEAD).get('items',[])
                except Exception as ex:print('WARN GitHub discovery',kind,query,str(ex)[:150])
            if kind=='mcp':
                from source_discovery import npm_repositories,run
                for repo in list(dict.fromkeys(run('npm MCP discovery',npm_repositories)))[:60]:
                    try:yield 'npm',[v.jget('https://api.github.com/repos/'+repo,v.GHHEAD)]
                    except Exception as ex:print('SOURCE FAILED npm',repo,str(ex)[:140],flush=True)
        for provider,rows in batches():
            for r in rows:
                full=r.get('full_name','');name=r.get('name','');desc=r.get('description') or '';aid='github-'+str(r.get('id'))
                if r.get('archived') or r.get('fork') or r.get('disabled') or int(r.get('stargazers_count') or 0)<10 or aid in seen or not re.fullmatch(r'[\w.-]+/[\w.-]+',full) or len(desc)<35 or v.BLOCK.search(name+' '+desc):continue
                if kind=='mcp' and not re.search(r'mcp|model context protocol',name+' '+desc,re.I):continue
                if kind=='browser-extensions' and not re.search(r'extension|add.?on',name+' '+desc,re.I):continue
                if kind=='tv-apps':
                    evidence=name+' '+desc+' '+' '.join(r.get('topics') or [])
                    if not re.search(r'android[ -]?tv|google tv|smart[ -]?tv|tvos|apple tv|fire[ -]?tv|kodi',evidence,re.I):continue
                    if not re.search(r'player|stream|media|app|client|remote|launcher| television|tv',name+' '+desc,re.I):continue
                    if re.search(r'pirat|crack|free paid|unlicensed|iptv.*(?:playlist|m3u)|(?:playlist|m3u).*iptv',evidence,re.I):continue
                seen.add(aid);url='https://github.com/'+full
                out.append(dict(id=aid,slug=v.slug(full)+'-'+str(r['id']),name=name,description=desc,publisher=full.split('/')[0],platform={'ai-tools':'Project / see requirements','mcp':'MCP / see setup','browser-extensions':'Browser / see compatibility','tv-apps':'TV / see publisher compatibility'}[kind],source='GitHub',discovery_source=provider,source_url=url,url=url,source_type='github_project',image=(r.get('owner') or {}).get('avatar_url',''),homepage=r.get('homepage') or '',image_kind='publisher_avatar',category=kind,discovered_at=v.DATE,kind=kind,stars=int(r.get('stargazers_count') or 0),score=math.log10(1+int(r.get('stargazers_count') or 0))))
    from category_sources import firefox,registry,huggingface,apple_tv_apps,google_tv_apps
    alternate={'browser-extensions':firefox,'mcp':registry,'ai-tools':huggingface,'tv-apps':apple_tv_apps}.get(kind)
    if alternate:
        try:out.extend(alternate(seen))
        except Exception as ex:print('WARN independent source',kind,str(ex)[:150])
    if kind=='tv-apps':
        try:out.extend(google_tv_apps(seen|{a['id'] for a in out}))
        except Exception as ex:print('WARN Google TV fallback',str(ex)[:150])
        from independent_sources import apkpure_candidates
        try:out.extend(apkpure_candidates(seen|{a['id'] for a in out},kind='tv-apps',tv=True))
        except Exception as ex:print('WARN APKPure TV fallback',str(ex)[:150])
        if len(out)<60:
            from source_discovery import android_candidates,run
            out.extend(run('TV app catalog fallback',lambda:android_candidates(seen|{a['id'] for a in out},kind='tv-apps',tv=True)))
    return sorted(out,key=lambda a:a['score'],reverse=True)
def quota():
    from tv_quota import counts,app_limit
    tv_games,tv_apps=counts(v.STATE,v.DATE)
    for kind in v.EXTRA_KINDS:
        p=v.queue_path(kind);data=json.loads(p.read_text()) if p.exists() else {}
        target=app_limit(tv_games) if kind=='tv-apps' else 10
        n=tv_apps if kind=='tv-apps' else len(data.get('published',[]))
        print(f'QUOTA {kind}: {n}/{target}')
        if n<target:print(f'::warning::{kind} daily target incomplete; retry on next scheduled run')
    print(f'TV COMBINED: {tv_games} games + {tv_apps} apps = {tv_games+tv_apps}/20')
if __name__=='__main__':quota()
