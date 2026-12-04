"""Offline check of trusted build directory; no network or JS execution."""
import argparse
from collections import Counter
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import urlsplit, urljoin

ORIGIN='https://fixture.invalid'
MAX_TEXT=2*1024*1024
MAX_FILE=256*1024*1024
MAX_REFS=512

class References(HTMLParser):
    CDATA_CONTENT_ELEMENTS = HTMLParser.CDATA_CONTENT_ELEMENTS + ('textarea', 'title', 'xmp', 'iframe', 'noembed', 'noframes')
    def __init__(self):
        super().__init__(); self.refs=[]; self.base=False; self.ambiguous=False; self.opaque=False
    def handle_starttag(self,tag,attrs):
        if self.opaque: return
        if tag=='plaintext': self.opaque=True; return
        a=dict(attrs)
        if tag in ('script','link','base') and len(a)!=len(attrs):
            self.ambiguous=True; return
        if tag=='base' and 'href' in a: self.base=True
        if tag=='script' and 'src' in a: self.refs.append((a['src'],'script'))
        if tag=='link' and set((a.get('rel') or '').lower().split()) & {'stylesheet','modulepreload','preload'} and 'href' in a:
            self.refs.append((a['href'],'asset'))

    def handle_startendtag(self,tag,attrs):
        if tag in self.CDATA_CONTENT_ELEMENTS or tag=='plaintext':
            self.opaque=True; return
        super().handle_startendtag(tag,attrs)


def unique_pairs(pairs):
    result={}
    for key,value in pairs:
        if key in result: raise ValueError('duplicate JSON key')
        result[key]=value
    return result


def inspect(root, entry, manifests):
    root=Path(root).resolve(strict=True)
    findings=Counter(); records=[]; seen=set(); attempts=0
    def resolve(ref, source):
        if not isinstance(ref,str) or not ref or len(ref)>2048 or re.search(r'[\x00-\x20\x7f\\%]',ref):
            findings['unsafe_path']+=1; return None
        try:
            p=urlsplit(ref)
            if p.scheme or p.netloc:
                findings['external']+=1; return None
            if any(x=='..' for x in p.path.split('/')):
                findings['unsafe_path']+=1; return None
            path=urlsplit(urljoin(ORIGIN+'/'+source,ref)).path.lstrip('/')
            if path.endswith('/'): raise ValueError()
            parts=PurePosixPath(path).parts
            if not parts or any(x in ('.','..') or ':' in x for x in parts): raise ValueError()
            return path
        except ValueError:
            findings['unsafe_path']+=1; return None
    def read(ref,source,kind):
        nonlocal attempts
        attempts+=1
        if attempts>MAX_REFS:
            findings['reference_limit']+=1; return None
        path=resolve(ref,source)
        if path is None: return None
        key=(path,kind)
        if key in seen: return None
        seen.add(key)
        target=root/path
        try:
            if any(p.is_symlink() for p in [target,*target.parents] if p!=root and p.is_relative_to(root)) or not target.resolve().is_relative_to(root):
                findings['unsafe_path']+=1; return None
            if not target.is_file(): findings['missing']+=1; return None
            cap=MAX_TEXT if kind in ('html','manifest') else MAX_FILE
            if target.stat().st_size>cap: findings['file_limit']+=1; return None
            digest=hashlib.sha256(); size=0; data=bytearray(); head=b''
            with target.open('rb') as f:
                while chunk:=f.read(65536):
                    size+=len(chunk)
                    if size>cap: findings['file_limit']+=1; return None
                    if len(head)<512: head=(head+chunk)[:512]
                    digest.update(chunk)
                    if kind in ('html','manifest'): data.extend(chunk)
            if not size: findings['empty']+=1; return None
            if kind!='html' and re.match(rb'\s*(?:<!doctype\s+html|<html\b)',head.removeprefix(b'\xef\xbb\xbf').lower()):
                findings['invalid_manifest' if kind=='manifest' else 'html_fallback']+=1; return None
            records.append({'path':path,'kind':kind,'bytes':size,'sha256':digest.hexdigest()})
            return path,bytes(data)
        except (OSError,RuntimeError,ValueError):
            findings['read_error']+=1; return None
    page=read('/'+entry,'','html')
    if page:
        try:
            parser=References(); parser.feed(page[1].decode('utf-8-sig')); parser.close()
            if parser.ambiguous: findings['ambiguous_attributes']+=1
            if parser.opaque: findings['unsupported_context']+=1
            if parser.base: findings['unsupported_base']+=1
            else:
                for ref,kind in parser.refs[:MAX_REFS]: read(ref,page[0],kind)
                if len(parser.refs)>MAX_REFS: findings['reference_limit']+=1
        except (UnicodeError,ValueError): findings['invalid_html']+=1
    for ref in manifests[:MAX_REFS]:
        item=read('/'+ref,'','manifest')
        if not item: continue
        try:
            groups=json.loads(item[1].decode('utf-8-sig'),object_pairs_hook=unique_pairs)['weightsManifest']
            if not isinstance(groups,list) or not groups: raise ValueError()
            for group in groups:
                paths=group['paths']
                if not isinstance(paths,list) or not paths or not all(isinstance(x,str) and x for x in paths): raise ValueError()
                for weight in paths[:MAX_REFS]: read(weight,item[0],'weight')
                if len(paths)>MAX_REFS: findings['reference_limit']+=1
        except (UnicodeError,ValueError,TypeError,KeyError,RecursionError): findings['invalid_manifest']+=1
    if len(manifests)>MAX_REFS: findings['reference_limit']+=1
    hard=set(findings)-{'external','unsupported_base','unsupported_context'}
    return {'schema_version':1,'status':'error' if hard else 'review' if findings else 'ok','checked':len(records),'findings':dict(sorted(findings.items())),'files':records,'runtime':'not_checked','http':'not_checked'}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('root'); p.add_argument('--entry',default='index.html'); p.add_argument('--manifest',action='append',default=[]); a=p.parse_args()
    try: r=inspect(a.root,a.entry,a.manifest)
    except (OSError,ValueError,RuntimeError): print(json.dumps({'status':'input_error'})); return 2
    print(json.dumps(r,sort_keys=True)); return 0 if r['status']=='ok' else 1

if __name__=='__main__': raise SystemExit(main())
