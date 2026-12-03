"""Read-only ZIP inspection; no extraction or execution of members."""
import argparse
import hashlib
import json
import pathlib
import re
import stat
import unicodedata
import zipfile

class VerifyError(ValueError): pass

RESERVED={'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}

def path_parts(name):
    parts=name.rstrip('/').split('/') if name.endswith('/') else name.split('/')
    if name.endswith('//') or len(name)>1024 or any(not p or p in ('.','..') or p.endswith(('.', ' ')) or p.split('.')[0].upper() in RESERVED or any(ord(c)<32 or ord(c)==127 or c in '\\:<>"|?*' for c in p) for p in parts):
        raise VerifyError('unsafe member path')
    return parts

def inspect_zip(path, *, expected=None, max_bytes=512*1024*1024, max_files=10000, max_archive_bytes=256*1024*1024):
    path=pathlib.Path(path)
    if min(max_bytes,max_files,max_archive_bytes)<1: raise VerifyError('invalid limit')
    try:
        with path.open('rb') as source:
            source.seek(0,2); archive_bytes=source.tell(); source.seek(0)
            if archive_bytes>max_archive_bytes: raise VerifyError('archive size limit')
            with zipfile.ZipFile(source) as z:
                entries=z.infolist()
                if len(entries)>max_files: raise VerifyError('entry count limit')
                if sum(e.file_size for e in entries)>max_bytes: raise VerifyError('uncompressed size limit')
                nodes={}; seen=set(); files=[]; total=0
                for e in entries:
                    name=e.orig_filename
                    if name!=e.filename: raise VerifyError('ambiguous member name')
                    parts=path_parts(name)
                    isdir=e.is_dir(); mode=stat.S_IFMT(e.external_attr>>16)
                    if mode not in (0,stat.S_IFDIR if isdir else stat.S_IFREG) or (isdir and e.file_size): raise VerifyError('nonregular member')
                    if e.flag_bits&1 or e.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED): raise VerifyError('unsupported member encoding')
                    normalized=tuple(unicodedata.normalize('NFC',p).casefold() for p in parts)
                    if normalized in seen: raise VerifyError('duplicate member')
                    seen.add(normalized)
                    for i in range(1,len(parts)+1):
                        key=normalized[:i]; original=tuple(parts[:i]); directory=i<len(parts) or isdir
                        if key in nodes and nodes[key]!=(original,directory): raise VerifyError('path collision')
                        nodes[key]=(original,directory)
                    digest=hashlib.sha256(); size=0
                    with z.open(e) as data:
                        while chunk:=data.read(65536):
                            size+=len(chunk); total+=len(chunk)
                            if size>e.file_size or total>max_bytes: raise VerifyError('stream size limit')
                            digest.update(chunk)
                    if size!=e.file_size: raise VerifyError('size mismatch')
                    if isdir: continue
                    files.append({'path':name,'size':size,'sha256':digest.hexdigest()})
                files.sort(key=lambda x:x['path'])
            if expected is not None:
                if not isinstance(expected,list) or any(not isinstance(x,dict) or set(x)!={'path','size','sha256'} or not isinstance(x['path'],str) or type(x['size']) is not int or x['size']<0 or not isinstance(x['sha256'],str) or not re.fullmatch('[0-9a-f]{64}',x['sha256']) for x in expected): raise VerifyError('invalid expected manifest')
                if sorted(expected,key=lambda x:x['path'])!=files: raise VerifyError('manifest mismatch')
            source.seek(0); digest=hashlib.sha256()
            while chunk:=source.read(65536): digest.update(chunk)
            return {'schema_version':1,'archive_bytes':archive_bytes,'archive_sha256':digest.hexdigest(),'file_count':len(files),'total_bytes':total,'manifest_verified':expected is not None,'files':files}
    except (OSError,zipfile.BadZipFile,RuntimeError,NotImplementedError,EOFError) as exc:
        raise VerifyError('archive read failed') from exc

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive'); parser.add_argument('--manifest',help='independent expected JSON list of path,size,sha256')
    args=parser.parse_args()
    try:
        expected=None
        if args.manifest:
            p=pathlib.Path(args.manifest)
            if p.stat().st_size>4*1024*1024: raise VerifyError('manifest size limit')
            expected=json.loads(p.read_text(encoding='utf-8'))
            if expected is None: raise VerifyError('invalid expected manifest')
        print(json.dumps(inspect_zip(args.archive,expected=expected),ensure_ascii=True,indent=2))
        return 0
    except (VerifyError,OSError,json.JSONDecodeError,UnicodeError) as exc:
        print(json.dumps({'ok':False,'error':str(exc) if isinstance(exc,VerifyError) else type(exc).__name__})); return 1

if __name__=='__main__': raise SystemExit(main())
