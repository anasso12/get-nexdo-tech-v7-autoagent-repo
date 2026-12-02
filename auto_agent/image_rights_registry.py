#!/usr/bin/env python3
"""Read-only asset inventory; persist snapshots only outside the served website."""
import argparse, collections, csv, hashlib, io, json, os, re, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from bs4 import BeautifulSoup
from image_rights_sources import source_lead

ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
BRANCH='image-rights-register'
IMAGE_EXT={'.png','.jpg','.jpeg','.gif','.webp','.svg','.ico','.avif','.bmp','.tif','.tiff','.apng','.jxl'}
INTERNAL={'nexdo.tech','get.nexdo.tech','www.nexdo.tech'}
CSS_URL=re.compile(r"""url\(\s*(['"]?)(.*?)\1\s*\)""",re.I|re.S)
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def dump(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n'
def git(*args, data=None, env=None, check=True):
    return subprocess.run(['git',*args],cwd=ROOT,input=data,text=True,capture_output=True,env=env,check=check)
def image_key(value,rel,typed=False):
    value=str(value or '').strip()
    if not value or value.startswith(('#','data:','blob:','javascript:','mailto:')):return None
    try:
        u=urlsplit(urljoin('https://nexdo.tech/'+rel,value))
        if u.scheme not in ('https','http') or not u.hostname:return None
        if not typed and Path(u.path).suffix.lower() not in IMAGE_EXT:return None
        if u.hostname.lower() in INTERNAL:
            return '/'+unquote(u.path).lstrip('/')
        return u.geturl()
    except (ValueError,UnicodeError):return None
def collect(site):
    refs=collections.defaultdict(set)
    def add(value,rel,typed=False):
        key=image_key(value,rel,typed)
        if key:refs[key].add(rel)
    def srcset(value,rel):
        # Inline data URIs are intentionally excluded; remote/local candidates are recorded.
        for v in re.split(r',\s*(?=(?:https?://|//|/|[^,\s]+))',str(value or '')):
            if v.strip() and not v.lstrip().startswith('data:'):
                add(v.strip().split()[0],rel,True)
    def css_urls(value,rel):
        for m in CSS_URL.finditer(value):add(m.group(2),rel)
    for p in sorted(site.rglob('*')):
        if not p.is_file():continue
        rel=p.relative_to(site).as_posix()
        ext=p.suffix.lower()
        if ext in IMAGE_EXT:
            refs['/'+rel] # Include local stored assets even if not statically referenced.
        if ext=='.html':
            s=BeautifulSoup(p.read_text(encoding='utf-8'),'html.parser')
            for el in s.select('img, picture source, video[poster]'):
                for a in ('src','data-src','data-original','data-lazy-src','poster'):
                    if el.get(a):add(el[a],rel,True)
                for a in ('srcset','data-srcset'):
                    if el.get(a):srcset(el[a],rel)
            for el in s.select('meta[content]'):
                k=(el.get('property') or el.get('name') or '').lower()
                if k in ('og:image','og:image:url','og:image:secure_url','twitter:image','twitter:image:src'):add(el['content'],rel,True)
            for el in s.select('link[href]'):
                if any('icon' in x for x in el.get('rel',[])):add(el['href'],rel,True)
            for el in s.select('[style]'):css_urls(el['style'],rel)
            for el in s.find_all('style'):css_urls(el.get_text(),rel)
        elif ext=='.css':css_urls(p.read_text(encoding='utf-8',errors='replace'),rel)
    return refs

def record_approved(rec,key,digest):
    # A source or project license alone is not approval. Local approvals bind to exact bytes.
    return (rec.get('status')=='approved' and all(rec.get(k) for k in ('license','reviewed_by','reviewed_at','evidence_url'))
        and urlsplit(rec['evidence_url']).scheme=='https'
        and bool(rec.get('conditions_satisfied'))
        and (not key.startswith('/') or (digest and rec.get('sha256')==digest)))

def reconcile(refs,old,manual,site,stamp):
    records={}
    for key,pages in sorted(refs.items()):
        local=key.startswith('/')
        p=site/key.lstrip('/') if local else None
        digest=''
        exists=bool(local and p.is_file() and p.resolve().is_relative_to(site.resolve()))
        if exists:
            with p.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        prior=old.get(key,{})
        # Preserve earlier policy notes if no new source rule applies; never inherit an approval automatically.
        lead=source_lead(key) if not local else {}
        evidence=manual.get(key,{})
        valid=record_approved(evidence,key,digest)
        records[key]={
          'image_url':key,'kind':'local' if local else 'remote','host':(urlsplit(key).hostname or 'nexdo.tech'),
          'active':True,'first_seen':prior.get('first_seen',stamp),'last_seen':stamp,
          'reference_count':len(pages),'example_references':sorted(pages)[:5],
          'local_exists':exists if local else None,'sha256':digest,
          'status':'documented_approval' if valid else 'needs_review',
          'source_evidence':lead or prior.get('source_evidence',{}),
          'manual_evidence':evidence,'final_clearance':'documented_approval' if valid else 'pending',
          'direct_permission_received':bool(valid and evidence.get('direct_permission_received')),
        }
    for key,prior in old.items():
        if key not in records:
            # Preserve history and evidence for removed/replaced URLs rather than silently deleting entries.
            records[key]=dict(prior,active=False)
    return records

def csv_text(records):
    fields=['image_url','kind','host','active','status','first_seen','last_seen','reference_count','example_references','local_exists','sha256','evidence_level','official_evidence_url','official_secondary_reference','verified_policy_or_license','conditions_remaining','license','attribution','reviewed_by','reviewed_at','evidence_url','direct_permission_received','final_clearance']
    buf=io.StringIO(newline='')
    w=csv.DictWriter(buf,fieldnames=fields,extrasaction='ignore')
    w.writeheader()
    for key,row in sorted(records.items()):
        out=dict(row)
        out['example_references']=' | '.join(row['example_references'])
        out.update(row.get('source_evidence',{}))
        out.update(row.get('manual_evidence',{}))
        # Do not allow manual/source fields to override reconciled status or identity.
        for k in ('image_url','status','active','kind','host','sha256','final_clearance','direct_permission_received'):out[k]=row[k]
        w.writerow(out)
    return buf.getvalue()

def fetch_register():
    ref='refs/heads/'+BRANCH
    r=git('ls-remote','--exit-code','origin',ref,check=False)
    if r.returncode==2:return None,{}
    if r.returncode:raise RuntimeError('Cannot inspect registry branch: '+r.stderr[-1000:])
    parent=r.stdout.split()[0]
    git('fetch','--no-tags','origin',ref)
    old=git('show',parent+':registry.json',check=False)
    if old.returncode:raise RuntimeError('Existing registry branch missing valid registry.json; refusing overwrite')
    return parent,json.loads(old.stdout)['records']

def persist(refs,mode,stamp,bootstrap=False):
    manual_path=ROOT/'auto_agent/image-rights-evidence.json'
    manual=json.loads(manual_path.read_text(encoding='utf-8')) if manual_path.exists() else {}
    if not isinstance(manual,dict):raise ValueError('Manual evidence ledger must map image URLs to records')
    # All production publishers already share a deployment concurrency group.
    # The isolated registry branch uses a non-forced push; retry only on a real competing update.
    for attempt in range(3):
        parent,old=fetch_register()
        if bootstrap and parent:
            print('Registry branch already exists; next successful production deployment refreshes it.',flush=True);return
        records=reconcile(refs,old,manual,SITE,stamp)
        active=[r for r in records.values() if r['active']]
        summary={'snapshot_kind':mode,'updated_at':stamp,'source_commit':git('rev-parse','HEAD').stdout.strip(),
          'workflow_run_id':os.getenv('GITHUB_RUN_ID',''),'workflow_run_attempt':os.getenv('GITHUB_RUN_ATTEMPT',''),
          'active_total':len(active),'historical_inactive':len(records)-len(active),
          'active_by_kind':dict(collections.Counter(r['kind'] for r in active)),
          'active_by_status':dict(collections.Counter(r['status'] for r in active)),
          'active_with_source_lead':sum(bool(r['source_evidence']) for r in active),
          'scope':'Static HTML image attributes, picture/srcset, video posters, social previews, icons, CSS image URLs, and stored local image assets. Dynamic JS-only URLs, embedded data URIs and remote byte changes are not guaranteed detected. Source leads are not clearance.'}
        body={'schema_version':1,'summary':summary,'records':records}
        readme="""# NEXDO image rights register

This branch is an audit-only history, not served by nexdo.tech. Every successful production Worker deploy refreshes the active inventory. The initial bootstrap is a source-only inventory. Removed assets remain in history. No images or website design are modified by this registry.

- registry.json: active and historical records, source leads, manual evidence
- registry.csv: spreadsheet-compatible view
- summary.json: counts and deployment/source provenance

A source policy or project license is not a blanket grant. Set approval only in auto_agent/image-rights-evidence.json on main after verifying exact rights, attribution, conditions and reviewer. Local approvals require the matching SHA-256. The new source-policy records reconstruct grouped leads from the December 1 review; new matching URLs are leads only, not individually verified. Runtime-only generated URLs are outside this static scanner.
"""
        blobs={'README.md':readme,'registry.json':dump(body),'registry.csv':csv_text(records),'summary.json':dump(summary)}
        lines=[]
        for filename,content in sorted(blobs.items()):
            sha=git('hash-object','-w','--stdin',data=content).stdout.strip()
            lines.append('100644 blob '+sha+'\t'+filename+'\n')
        tree=git('mktree',data=''.join(lines)).stdout.strip()
        args=['commit-tree',tree]+(['-p',parent] if parent else [])+['-m','Image rights inventory: '+mode+' '+stamp]
        env=dict(os.environ,GIT_AUTHOR_NAME='NEXDO Rights Audit',GIT_AUTHOR_EMAIL='41898282+github-actions[bot]@users.noreply.github.com',GIT_COMMITTER_NAME='NEXDO Rights Audit',GIT_COMMITTER_EMAIL='41898282+github-actions[bot]@users.noreply.github.com')
        commit=git(*args,env=env).stdout.strip()
        push=git('push','origin',commit+':refs/heads/'+BRANCH,check=False)
        if push.returncode==0:
            print('IMAGE RIGHTS REGISTER:',json.dumps(summary),flush=True)
            print('Registry commit: '+commit,flush=True);return
        if attempt==2:raise RuntimeError('Registry update failed after successful publish: '+push.stderr[-1500:])
        time.sleep(2)
def main():
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--deploy',action='store_true');g.add_argument('--bootstrap',action='store_true');g.add_argument('--scan-only',action='store_true')
    args=p.parse_args()
    refs=collect(SITE)
    if not refs:raise RuntimeError('No image inventory detected; refusing empty registry')
    print('Image inventory prepared:',len(refs),'unique local/remote references or stored assets',flush=True)
    if args.scan_only:return
    if args.deploy:
        subprocess.run(['npx','--yes','wrangler@4','deploy','--config','wrangler.jsonc'],cwd=ROOT,check=True)
    persist(refs,'production_deploy' if args.deploy else 'source_inventory',now(),bootstrap=args.bootstrap)
if __name__=='__main__':main()
