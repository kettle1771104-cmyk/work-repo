"""Bounded direct HTTP diagnostic. CLI uses only the fixed public fixture."""
import hashlib
import http.client
import ipaddress
import json
import pathlib
import re
import socket
import ssl


def probe(host, port, path, *, local=False, https=True, timeout=5, max_bytes=1048576):
    # This callable is for trusted local callers; never expose it to Issue input.
    if not re.fullmatch(r'[A-Za-z0-9.-]+',host) or not path.startswith('/') or any(ord(c)<32 or ord(c)>126 for c in path) or not 1<=port<=65535 or not 0<timeout<=15 or not 1<=max_bytes<=1048576:
        raise ValueError('invalid diagnostic parameters')
    result={'schema_version':1,'route':'direct','dns':'not_checked','dns_error':None,'attempts':[]}
    try:
        addresses=socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)
    except OSError as exc:
        result.update(dns='error',dns_error=type(exc).__name__); return result
    result['dns']='ok' if addresses else 'no_address'
    # At most one candidate per family; not an exhaustive reachability test.
    families=set()
    for family,kind,proto,_,address in addresses:
        if family not in (socket.AF_INET,socket.AF_INET6) or family in families: continue
        families.add(family)
        a={'family':'ipv4' if family==socket.AF_INET else 'ipv6','tcp':'not_checked','tls':'not_checked' if https else 'not_applicable','http':'not_checked','status':None,'content_type':None,'redirect':False,'body_bytes':None,'sha256':None,'error':None}
        result['attempts'].append(a)
        ip=ipaddress.ip_address(address[0].split('%')[0]); ip=getattr(ip,'ipv4_mapped',None) or ip
        if not (ip.is_loopback if local else ip.is_global and not ip.is_multicast):
            a['tcp']='blocked_address'; continue
        stage='tcp'; sock=None; response=None; connection=None
        try:
            sock=socket.socket(family,kind,proto); sock.settimeout(timeout); sock.connect(address); a['tcp']='ok'
            if https:
                stage='tls'; sock=ssl.create_default_context().wrap_socket(sock,server_hostname=host); a['tls']='ok'
            stage='http'; connection=http.client.HTTPConnection(host,port,timeout=timeout); connection.sock=sock
            # No credentials, automatic redirects or proxy fallback.
            connection.request('GET',path,headers={'User-Agent':'work-repo-network-probe/1','Accept-Encoding':'identity','Connection':'close','Host':host if port==(443 if https else 80) else f'{host}:{port}'})
            response=connection.getresponse(); a['status']=response.status
            mime=(response.getheader('Content-Type') or '').split(';',1)[0].strip().lower()
            a['content_type']=mime if re.fullmatch(r'[a-z0-9!#$&^_.+-]+/[a-z0-9!#$&^_.+-]+',mime) and len(mime)<=100 else None
            a['redirect']=300<=response.status<400 and bool(response.getheader('Location'))
            declared=response.length
            data=response.read(max_bytes+1); a['body_bytes']=len(data)
            if len(data)>max_bytes: a['http']='body_limit'
            elif declared is not None and declared!=len(data): a['http']='incomplete_body'
            else: a['http']='ok'; a['sha256']=hashlib.sha256(data).hexdigest()
        except (OSError,http.client.HTTPException) as exc:
            a[stage]='error'; a['error']=type(exc).__name__
        finally:
            if response is not None: response.close()
            if connection is not None: connection.close()
            if sock is not None: sock.close()
    return result

if __name__=='__main__':
    import sys
    if len(sys.argv)!=1: raise SystemExit('No arguments accepted')
    result=probe('example.com',443,'/')
    result['fixture']='example-https-v1'
    output=json.dumps(result,sort_keys=True)
    pathlib.Path('network-result.json').write_text(output+'\n',encoding='utf-8'); print(output)
    # At least one direct family must return the expected complete response.
    raise SystemExit(0 if any(a['http']=='ok' and a['status']==200 for a in result['attempts']) else 1)
