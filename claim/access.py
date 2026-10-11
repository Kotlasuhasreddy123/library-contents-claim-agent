"""Small access gate for a private hosted demonstration, with local defaults."""
import hashlib
import hmac
import os
import secrets
import time
from urllib.parse import urlsplit

COOKIE='library_access'
MAX_AGE=12*60*60


def hosted():
    return bool(os.getenv('APP_PUBLIC_URL') or os.getenv('RENDER_EXTERNAL_URL') or os.getenv('RENDER')=='true')


def public_origin():
    raw=(os.getenv('APP_PUBLIC_URL') or os.getenv('RENDER_EXTERNAL_URL') or '').rstrip('/')
    p=urlsplit(raw)
    if p.scheme!='https' or not p.hostname or p.username or p.password or p.path or p.query or p.fragment:
        return None
    return 'https://'+p.netloc.lower()


def valid_request(host,origin,method):
    host=host.lower()
    if hosted():
        expected=public_origin()
        if not expected: return False
        # Loopback is useful for platform readiness probes, but never bypasses auth.
        allowed=host==urlsplit(expected).netloc or host.split(':')[0] in ('localhost','127.0.0.1')
        return allowed and (not origin or origin==expected) and (method in ('GET','HEAD') or origin==expected)
    return host.split(':')[0] in ('localhost','127.0.0.1') and (
        not origin or origin in ('http://'+host,'https://'+host)) and (
        method in ('GET','HEAD') or bool(origin))


def access_ready():
    return len(os.getenv('APP_ACCESS_CODE',''))>=12


def authorized(cookie):
    if not hosted(): return True
    if not access_ready() or not cookie: return False
    try:
        stamp,nonce,signature=cookie.split('.')
        age=time.time()-int(stamp)
        if not 0<=age<=MAX_AGE or not nonce: return False
        expected=hmac.new(os.environ['APP_ACCESS_CODE'].encode(),(stamp+'.'+nonce).encode(),hashlib.sha256).hexdigest()
        return hmac.compare_digest(signature,expected)
    except (ValueError,TypeError): return False


def issue_cookie():
    if not access_ready(): raise ValueError('Hosted access must be configured')
    payload=str(int(time.time()))+'.'+secrets.token_urlsafe(18)
    signature=hmac.new(os.environ['APP_ACCESS_CODE'].encode(),payload.encode(),hashlib.sha256).hexdigest()
    return payload+'.'+signature
