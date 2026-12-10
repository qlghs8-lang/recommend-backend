"""Fresh, bounded file identity proof. No cached hashes, activation or key lookup.

A trusted digest binds the full index before any indexed file is opened. Every
unique path component is checked at the beginning and end of this invocation;
every file is hashed anew; exact directory sets are enumerated twice. An index
is produced only after the inherited validator has passed, never as a repin.
The two exact already-pinned application.properties files are opaque SHA inputs;
their settings are never parsed or returned. Other private configuration is denied.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time
import math

ROOT = Path('C:/Users/jaehyeon/recommend-backend')
ECLIPSE = Path('C:/Users/jaehyeon/eclipse-workspace/recommend')
JARS = Path('C:/Users/jaehyeon/.m2/repository')
MAX_FILES = 16_000
MAX_GROUPS = 32


class ProofError(Exception):
    pass


def require(value, code):
    if not value:raise ProofError(code)


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def sha(path, check=None):
    try:
        with path.open('rb') as source:
            value=hashlib.sha256()
            while block:=source.read(1024*1024):
                if check:check()
                value.update(block)
        return value.hexdigest()
    except OSError:
        raise ProofError('PROOF_FILE_UNAVAILABLE') from None


def _path(value):
    require(type(value) is str and 0<len(value)<=512 and '\x00' not in value,'PROOF_PATH')
    path=Path(value)
    require(path.is_absolute() and str(path)==value and '..' not in path.parts,'PROOF_PATH')
    require(any(path.is_relative_to(base) for base in (ROOT,ECLIPSE,JARS)),'PROOF_ROOT')
    opaque = path in tuple(base/'src/main/resources/application.properties' for base in (ROOT,ECLIPSE))
    require(not any(part.lower() in ('.git','.aws','.codex','.env','.local-db-backups') for part in path.parts)
            and (opaque or path.suffix.lower() not in ('.properties','.env','.pem','.key','.pfx')), 'PROOF_PUBLIC_ONLY')
    if path.is_relative_to(JARS):require(path.suffix=='.jar','PROOF_JAR_ONLY')
    return path


def _groups(index):
    require(type(index['groups']) is list and len(index['groups'])<=MAX_GROUPS,'PROOF_GROUPS')
    result=[];seen=set()
    for row in index['groups']:
        require(type(row) is dict and set(row)=={'directory','pattern','members'},'PROOF_GROUP_SCHEMA')
        path=_path(row['directory']);pattern=row['pattern']
        require(pattern in ('*','*.class') and type(row['members']) is list and len(row['members'])<=MAX_FILES,'PROOF_GROUP_FIELDS')
        require(all(type(name) is str for name in row['members']),'PROOF_MEMBER')
        require(len(set(row['members']))==len(row['members']) and (str(path),pattern) not in seen,'PROOF_GROUP_DUPLICATE')
        seen.add((str(path),pattern));members=set()
        for rel in row['members']:
            require(type(rel) is str and rel and '\\' not in rel and ':' not in rel
                    and all(v not in ('','.','..') for v in rel.split('/')),'PROOF_MEMBER')
            p=_path(str(path/rel));require(str(p) in index['files'],'PROOF_MEMBER_NOT_PINNED');members.add(rel)
        result.append((path,pattern,members))
    return result


def _scan(path,pattern,check):
    found=set();pending=[path];visited=0
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                check()
                visited+=1;require(visited<=MAX_FILES*2,'PROOF_DIRECTORY_BOUND')
                info=entry.stat(follow_symlinks=False);_no_link(info)
                item=Path(entry.path)
                if stat.S_ISDIR(info.st_mode):pending.append(item)
                elif stat.S_ISREG(info.st_mode) and (pattern=='*' or item.suffix=='.class'):
                    found.add(item.relative_to(path).as_posix())
                    require(len(found)<=MAX_FILES,'PROOF_DIRECTORY_BOUND')
    return found


def _status(path):
    try:return path.lstat()
    except OSError:raise ProofError('PROOF_PATH_UNAVAILABLE') from None


def _no_link(info):
    # Windows lstat returns attributes and reparse tag in one fresh OS query.
    # Reject all reparse points, including symlinks and directory junctions.
    require(not stat.S_ISLNK(info.st_mode)
            and not getattr(info,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0x400),'PROOF_LINK')


def _canonical_names(directory):
    try:
        names=set()
        with os.scandir(directory) as entries:
            for entry in entries:
                names.add(os.path.normcase(entry.name))
                require(len(names)<=MAX_FILES*2,'PROOF_DIRECTORY_BOUND')
        return names
    except OSError:raise ProofError('PROOF_DIRECTORY_UNAVAILABLE') from None


def verify(index, *, expected_digest, deadline=None, clock=time.monotonic):
    def check():
        if deadline is None:return
        now=clock()
        require(type(deadline) in (int,float) and math.isfinite(deadline)
                and type(now) in (int,float) and math.isfinite(now) and now<deadline,'PROOF_DEADLINE')
    check()
    require(type(expected_digest) is str and re.fullmatch('[a-f0-9]{64}',expected_digest),'PROOF_DIGEST')
    require(type(index) is dict and set(index)=={'schemaVersion','files','groups'}
            and type(index['schemaVersion']) is int and index['schemaVersion']==1,'PROOF_SCHEMA')
    require(digest(index)==expected_digest,'PROOF_INDEX_CHANGED')
    require(type(index['files']) is dict and 0<len(index['files'])<=MAX_FILES,'PROOF_FILES_BOUND')
    paths=[]
    for name,value in index['files'].items():
        require(type(value) is str and re.fullmatch('[a-f0-9]{64}',value),'PROOF_HASH')
        paths.append(_path(name))
    groups=_groups(index)
    components=set()
    for path in paths+[row[0] for row in groups]:components.update((path,*path.parents))
    def check_components():
        for path in sorted(components,key=lambda p:(len(p.parts),str(p))):
            check()
            _no_link(_status(path))
    check_components()
    for path,pattern,members in groups:require(_scan(path,pattern,check)==members,'PROOF_EXACT_SET')
    for path in paths:
        check();require(sha(path,check=check)==index['files'][str(path)],'PROOF_FILE_CHANGED')
    for path,pattern,members in groups:require(_scan(path,pattern,check)==members,'PROOF_EXACT_SET')
    check_components()
    # A canonical parent plus its actual directory-entry name proves the same
    # canonical leaf identity. Resolve each shared parent once in this call;
    # never use Windows short-name aliases as a substitute for the pinned name.
    parents={path.parent for path in paths}
    names={}
    for parent in parents:
        check()
        require(parent==parent.resolve(),'PROOF_REDIRECT')
        names[parent]=_canonical_names(parent)
    for path in paths:require(os.path.normcase(path.name) in names[path.parent],'PROOF_LEAF_ALIAS')
    check()
    return dict(files=len(paths),groups=len(groups),components=len(components),hashesCachedAcrossCalls=False)
