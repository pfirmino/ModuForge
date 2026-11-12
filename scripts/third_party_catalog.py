#!/usr/bin/env python3
"""Deterministic, stdlib-only third-party inventory and review validation. No agent orchestration."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

CHUNK_SIZE = 10
CATALOG = Path('.artifacts/third-party-catalog')
SKIP_DIRS = {'Library', 'Temp', 'Obj', '.git', '.artifacts', '__pycache__'}

def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.tmp-', suffix='.json', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(obj, f, indent=2, ensure_ascii=False)
            f.write('\n')
            f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def load(p):
    with p.open(encoding='utf-8') as f: return json.load(f)

def digest(data): return hashlib.sha256(data).hexdigest()

def paths_from_markdown(content):
    result = []
    for raw in content.splitlines():
        line = raw.strip()
        if not line or line.startswith('<!--') or line.startswith('#') or line.startswith('```'): continue
        # Accept backticked paths in bullets, numbered lists, and markdown tables.
        tokens = re.findall(r'`([^`]+)`', line)
        if not tokens:
            candidate = re.sub(r'^[-*+]\s+|^\d+[.)]\s+', '', line).strip()
            if candidate.startswith('|'):
                candidate = candidate.strip('|').split('|')[0].strip()
            tokens = [candidate]
        for token in tokens:
            token = token.strip().strip('"\'')
            if token.startswith('./'): token = token[2:]
            if token.startswith(('Assets/', 'Packages/')) and token not in result:
                result.append(token.rstrip('/'))
    return result

def within(root, p):
    try: return p.resolve().is_relative_to(root.resolve())
    except (OSError, RuntimeError): return False

def inventory(root):
    root = root.resolve()
    if not (root/'Assets').is_dir() or not (root/'Packages/manifest.json').is_file():
        raise ValueError('Expected Unity project root (Assets/ and Packages/manifest.json)')
    source = root/'.artifacts/THIRD_PARTY_PACKAGES.md'
    if not source.is_file(): raise ValueError(f'Missing source list: {source}')
    source_bytes = source.read_bytes()
    names = paths_from_markdown(source_bytes.decode('utf-8'))
    if not names: raise ValueError('No explicit Assets/ or Packages/ package paths found in source list')
    catalog_root = root/CATALOG
    prior = {}
    old_manifest = catalog_root/'manifest.json'
    if old_manifest.exists():
        try:
            old = load(old_manifest)
            for pkg in old.get('packages', []):
                for rel in pkg.get('chunks', []):
                    for f in load(catalog_root/rel).get('files', []):
                        prior[f['path']] = f
        except (ValueError, OSError, KeyError): pass
    errors = []; packages = []; active_chunks = set(); all_paths = set()
    for idx, name in enumerate(names, 1):
        pkg_path = root/name
        pkg = {'name': Path(name).name, 'path': name, 'scanStatus': 'complete', 'chunks': [], 'discoveredFiles': 0, 'catalogedFiles': 0, 'discoveredCsFiles': 0, 'catalogedCsFiles': 0, 'errors': []}
        if not within(root, pkg_path) or not pkg_path.is_dir():
            pkg['scanStatus'] = 'blocked'
            pkg['errors'].append('Missing, inaccessible, or out-of-root package directory')
            errors.append(f'{name}: {pkg["errors"][0]}')
            packages.append(pkg); continue
        records = []
        def onerror(exc): pkg['errors'].append(str(exc))
        for current, dirs, files in os.walk(pkg_path, followlinks=False, onerror=onerror):
            safe_dirs=[]
            for d in sorted(dirs):
                full=Path(current)/d
                if d in SKIP_DIRS: continue
                if full.is_symlink():
                    pkg['errors'].append(f'Symlink directory not traversed: {full.relative_to(root)}')
                    continue
                safe_dirs.append(d)
            dirs[:] = safe_dirs
            for filename in sorted(files):
                if filename.endswith('.meta'): continue
                full = Path(current)/filename
                rel = full.relative_to(root).as_posix()
                if full.is_symlink():
                    pkg['errors'].append(f'Symlink file not cataloged: {rel}')
                    continue
                if not full.is_file(): continue
                if rel in all_paths:
                    pkg['errors'].append(f'Overlapping package paths: {rel}')
                    continue
                all_paths.add(rel)
                try:
                    content = full.read_bytes()
                    sha = digest(content)
                except OSError as exc:
                    sha = None
                    pkg['errors'].append(f'Unreadable file: {rel}: {exc}')
                ext = full.suffix.lower().lstrip('.') or 'extensionless'
                prev = prior.get(rel, {})
                unchanged = sha is not None and prev.get('sha256') == sha
                record = {'name': filename, 'path': rel, 'type': ext, 'sha256': sha,
                          'description': prev.get('description', 'Not analyzed') if unchanged else 'Not analyzed',
                          'analysisStatus': prev.get('analysisStatus', 'uninspected') if unchanged else 'uninspected'}
                if unchanged and prev.get('analysisStatus') == 'analyzed':
                    for k in ('classes', 'dependencies', 'evidence'):
                        if k in prev: record[k] = prev[k]
                records.append(record)
        records.sort(key=lambda r:r['path'])
        pkg['discoveredFiles'] = len(records)
        pkg['catalogedFiles'] = len(records)
        pkg['discoveredCsFiles'] = sum(r['type']=='cs' for r in records)
        pkg['catalogedCsFiles'] = pkg['discoveredCsFiles']
        slug = f'package-{idx:03d}'
        for i in range(0, len(records), CHUNK_SIZE):
            chunk_records = records[i:i+CHUNK_SIZE]
            rel = f'packages/{slug}/chunk-{i//CHUNK_SIZE+1:04d}.json'
            dump(catalog_root/rel, {'schemaVersion':'2.0', 'packagePath':name, 'chunkIndex':i//CHUNK_SIZE+1,
                                     'fileCount':len(chunk_records), 'files':chunk_records})
            pkg['chunks'].append(rel); active_chunks.add(rel)
        if pkg['errors']:
            pkg['scanStatus']='blocked'
            errors += [f'{name}: {err}' for err in pkg['errors']]
        packages.append(pkg)
    # Remove obsolete generated chunk files so stale data cannot be mistaken for current inventory.
    packages_dir = catalog_root/'packages'
    if packages_dir.exists():
        for f in packages_dir.rglob('chunk-*.json'):
            if f.relative_to(catalog_root).as_posix() not in active_chunks: f.unlink()
    totals = {'listedPackages':len(names), 'packagesScanned':sum(p['scanStatus']=='complete' for p in packages),
              'discoveredFiles':sum(p['discoveredFiles'] for p in packages),
              'catalogedFiles':sum(p['catalogedFiles'] for p in packages),
              'discoveredCsFiles':sum(p['discoveredCsFiles'] for p in packages),
              'catalogedCsFiles':sum(p['catalogedCsFiles'] for p in packages),
              'chunkCount':sum(len(p['chunks']) for p in packages)}
    manifest = {'schemaVersion':'2.0', 'chunkSize':CHUNK_SIZE,
                'sourceListPath':'.artifacts/THIRD_PARTY_PACKAGES.md',
                'sourceListSha256':digest(source_bytes),
                'scannedAt':datetime.now(timezone.utc).isoformat(),
                'scanStatus':'blocked' if errors else 'complete',
                'coverage':totals, 'packages':packages, 'errors':errors}
    dump(catalog_root/'manifest.json', manifest)
    return manifest

def verify(root, review=False):
    root = root.resolve(); catalog_root=root/CATALOG
    manifest=load(catalog_root/'manifest.json')
    problems=[]; seen=set(); actual=set(); all_chunks=[]
    if manifest.get('chunkSize')!=CHUNK_SIZE: problems.append('chunkSize must be 10')
    source=root/manifest['sourceListPath']
    if not source.is_file() or digest(source.read_bytes()) != manifest.get('sourceListSha256'):
        problems.append('Source package list missing or changed since inventory')
    expected_packages=paths_from_markdown(source.read_text(encoding='utf-8')) if source.is_file() else []
    if [p['path'] for p in manifest['packages']] != expected_packages:
        problems.append('Manifest package paths do not match source list')
    for pkg in manifest['packages']:
        p=root/pkg['path']; package_records=[]
        if not within(root,p) or not p.is_dir():
            problems.append(f'Missing/out-of-root package {pkg["path"]}');continue
        for current, dirs, files in os.walk(p, followlinks=False):
            dirs[:]=[d for d in dirs if d not in SKIP_DIRS and not (Path(current)/d).is_symlink()]
            for filename in files:
                full=Path(current)/filename
                if filename.endswith('.meta') or full.is_symlink() or not full.is_file():continue
                actual.add(full.relative_to(root).as_posix())
        for rel in pkg['chunks']:
            all_chunks.append(rel)
            try: chunk=load(catalog_root/rel)
            except (OSError, ValueError) as exc:
                problems.append(f'Invalid/missing chunk {rel}: {exc}');continue
            files=chunk.get('files',[])
            if not (1<=len(files)<=CHUNK_SIZE): problems.append(f'Invalid chunk size: {rel}')
            if chunk.get('fileCount')!=len(files) or chunk.get('packagePath')!=pkg['path']:
                problems.append(f'Chunk metadata mismatch: {rel}')
            for record in files:
                name=record.get('path','')
                if name in seen: problems.append(f'Duplicate file record: {name}')
                seen.add(name);package_records.append(record)
                full=root/name
                if not within(root,full) or not full.is_file():
                    problems.append(f'Missing catalog file: {name}');continue
                try: sha=digest(full.read_bytes())
                except OSError: problems.append(f'Unreadable catalog file: {name}');continue
                if sha != record.get('sha256'): problems.append(f'Stale file hash: {name}')
        if len(package_records)!=pkg['catalogedFiles']:
            problems.append(f'Package count mismatch: {pkg["path"]}')
        if sum(f.get('type')=='cs' for f in package_records)!=pkg['catalogedCsFiles']:
            problems.append(f'C# count mismatch: {pkg["path"]}')
    if actual!=seen:
        problems.append(f'File path set mismatch: missing={len(actual-seen)}, extra={len(seen-actual)}; examples missing={sorted(actual-seen)[:3]} extra={sorted(seen-actual)[:3]}')
    if manifest.get('scanStatus')!='complete' or manifest.get('errors'):
        problems.append('Inventory scan blocked or contains unresolved errors')
    coverage=manifest['coverage']
    if coverage.get('catalogedFiles')!=len(seen) or coverage.get('discoveredFiles')!=len(actual):
        problems.append('Global file coverage counts mismatch')
    if coverage.get('chunkCount')!=len(all_chunks): problems.append('Chunk count mismatch')
    if review:
        if not (catalog_root/'reuse-review.json').exists():
            problems.append('Missing reuse-review.json; run review-init')
        else:
            ledger=load(catalog_root/'reuse-review.json')
            if ledger.get('sourceListSha256')!=manifest.get('sourceListSha256'):
                problems.append('Review ledger source-list hash stale')
            for field, name in [('gddSha256','.artifacts/GDD.md'),('requirementsSha256','.artifacts/requirements.json')]:
                file=root/name
                if not file.is_file() or ledger.get(field)!=digest(file.read_bytes()):
                    problems.append(f'Review ledger stale relative to {name}')
            if set(ledger.get('chunks',{}))!=set(all_chunks): problems.append('Review ledger chunk coverage mismatch')
            for rel in all_chunks:
                status=ledger.get('chunks',{}).get(rel,{})
                if status.get('status')!='reviewed': problems.append(f'Chunk not reviewed: {rel}')
                entries=status.get('decisions',[])
                paths=[f['path'] for f in load(catalog_root/rel)['files']]
                if sorted(x.get('path') for x in entries)!=sorted(paths):
                    problems.append(f'Review decisions do not cover all paths: {rel}')
                for e in entries:
                    if e.get('decision') not in ('selected','rejected','deferred') or not e.get('reason'):
                        problems.append(f'Invalid reuse decision: {rel} {e.get("path")}')
                    if e.get('decision')=='selected' and not (e.get('requirementIds') and e.get('evidence') and e.get('intendedUse')):
                        problems.append(f'Selected file lacks requirement IDs/evidence/intendedUse: {e.get("path")}')
    return problems

def review_init(root):
    cat=root/CATALOG; manifest=load(cat/'manifest.json'); old={}
    ledger_path=cat/'reuse-review.json'
    if ledger_path.exists():
        previous=load(ledger_path)
        gdd=root/'.artifacts/GDD.md'; req=root/'.artifacts/requirements.json'
        if gdd.is_file() and req.is_file() and previous.get('gddSha256')==digest(gdd.read_bytes()) and previous.get('requirementsSha256')==digest(req.read_bytes()):
            old=previous.get('chunks',{})
    chunks={}
    for pkg in manifest['packages']:
        for rel in pkg['chunks']:
            files=load(cat/rel)['files']
            prev=old.get(rel,{})
            prior_by_path={d.get('path'):d for d in prev.get('decisions',[])}
            decisions=[]
            for f in files:
                prior=prior_by_path.get(f['path'],{})
                if prior.get('sha256')!=f.get('sha256'): prior={}
                decisions.append({'path':f['path'], 'sha256':f['sha256'], 'decision':prior.get('decision','pending'),
                                  'reason':prior.get('reason',''), 'requirementIds':prior.get('requirementIds',[]),
                                  'intendedUse':prior.get('intendedUse',''), 'evidence':prior.get('evidence',''),
                                  'dependencies':prior.get('dependencies',[]), 'integrationNotes':prior.get('integrationNotes','')})
            reviewed=all(d['decision'] in ('selected','rejected','deferred') and d['reason'] for d in decisions)
            chunks[rel]={'status':'reviewed' if reviewed else 'pending', 'decisions':decisions}
    dump(ledger_path,{'schemaVersion':'2.0','sourceListSha256':manifest['sourceListSha256'],
                      'GDDPath':'.artifacts/GDD.md','requirementsPath':'.artifacts/requirements.json',
                      'gddSha256':digest((root/'.artifacts/GDD.md').read_bytes()),
                      'requirementsSha256':digest((root/'.artifacts/requirements.json').read_bytes()),
                      'chunks':chunks})
    return len(chunks)

def validate_analysis(root):
    root=root.resolve();cat=root/CATALOG;manifest=load(cat/'manifest.json');issues=[];total=0
    for pkg in manifest['packages']:
        for rel in pkg['chunks']:
            for record in load(cat/rel)['files']:
                if record.get('type')=='cs':
                    total+=1
                    if record.get('analysisStatus')!='analyzed' or record.get('description') in ('Not analyzed',''):
                        issues.append(f'C# not analyzed: {record.get("path")}')
    if total!=manifest['coverage']['catalogedCsFiles']:
        issues.append('Analyzed C# total differs from catalog C# count')
    return issues

def validate_plan(root):
    root=root.resolve(); cat=root/CATALOG
    plan_path=root/'.artifacts/implementation-plan.json'
    if not plan_path.is_file(): return ['Missing .artifacts/implementation-plan.json']
    plan=load(plan_path)
    ledger=load(cat/'reuse-review.json')
    manifest=load(cat/'manifest.json')
    requirements=load(root/'.artifacts/requirements.json')
    issues=[]
    def extract_ids(obj):
        found=set()
        if isinstance(obj,list):
            for x in obj: found.update(extract_ids(x))
        elif isinstance(obj,dict):
            if isinstance(obj.get('id'),str) and ('description' in obj or 'title' in obj or 'text' in obj):
                found.add(obj['id'])
            for v in obj.values():
                if isinstance(v,(dict,list)): found.update(extract_ids(v))
        return found
    required=extract_ids(requirements)
    milestones=plan.get('milestones',[])
    if not milestones: issues.append('No milestones in implementation plan')
    covered=set(); assigned=set(); entries=[]
    for m in milestones:
        covered.update(m.get('requirementIds',[]))
        for k in ('id','title','requirementIds','dependsOn','sceneTargets','prefabTargets','tasks','acceptanceCriteria','tests','reuseAssets'):
            if k not in m: issues.append(f'Milestone {m.get("id")} missing {k}')
        for a in m.get('reuseAssets',[]):
            assigned.add(a.get('path'))
            for k in ('path','sha256','type','requirementIds','intendedUse','integrationStrategy','dependencies','integrationNotes','evidence','sourceChunk','verificationStatus','ownerAgent'):
                if k not in a: issues.append(f'Reuse asset {a.get("path")} missing {k}')
            entries.append(a)
    if required and not required.issubset(covered): issues.append(f'Uncovered requirement IDs: {sorted(required-covered)}')
    selected={}
    for chunk_path,chunk in ledger['chunks'].items():
        for decision in chunk['decisions']:
            if decision['decision']=='selected': selected[decision['path']]=(decision,chunk_path)
    exclusions={e.get('path') for e in plan.get('unassignedSelections',[]) if e.get('reason')}
    if set(selected)-assigned-exclusions: issues.append(f'Unassigned selected paths: {sorted(set(selected)-assigned-exclusions)}')
    if assigned-set(selected): issues.append(f'Implementation plan references unselected paths: {sorted(assigned-set(selected))}')
    for a in entries:
        path=a.get('path')
        if path not in selected: continue
        decision,chunk=selected[path]
        if a.get('sha256')!=decision.get('sha256') or a.get('sourceChunk')!=chunk:
            issues.append(f'Stale/wrong hash or chunk for {path}')
    if plan.get('catalogSourceListSha256')!=manifest['sourceListSha256']:
        issues.append('Implementation plan catalog source hash mismatch')
    return issues

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command',choices=['inventory','validate','review-init','review-validate','plan-validate','analysis-validate'])
    ap.add_argument('--project-root',default='.')
    args=ap.parse_args();root=Path(args.project_root)
    try:
        if args.command=='inventory':
            m=inventory(root);print(json.dumps({'scanStatus':m['scanStatus'],'coverage':m['coverage'],'errors':m['errors']},indent=2));sys.exit(0 if m['scanStatus']=='complete' else 2)
        if args.command=='review-init':
            print(f'Initialized/preserved review ledger for {review_init(root)} chunks');return
        issues=verify(root,args.command in ('review-validate','plan-validate'))
        if args.command=='analysis-validate' and not issues:
            issues += validate_analysis(root)
        if args.command=='plan-validate' and not issues:
            issues += validate_analysis(root)
            if not issues: issues += validate_plan(root)
        print(json.dumps({'status':'PASS' if not issues else 'BLOCKED','errors':issues[:40], 'errorCount':len(issues)},indent=2))
        sys.exit(0 if not issues else 2)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(f'BLOCKED: {exc}',file=sys.stderr);sys.exit(2)
if __name__=='__main__': main()
