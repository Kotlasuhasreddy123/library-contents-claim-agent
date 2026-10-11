"""Free public search discovers links; only fetched structured offers establish money.

No model-generated price enters this module. Failed lookups remain unknown.
Retailer country mappings are source configuration, not a catalogue or price list.
"""
from __future__ import annotations
import asyncio
import hashlib
import html
import ipaddress
import json
import re
import socket
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote, urljoin
import httpx
from .domain import now, empty_price

SOURCES={
    'US':['barnesandnoble.com','walmart.com','target.com','thriftbooks.com','betterworldbooks.com','abebooks.com','bestbuy.com','ikea.com'],
    'GB':['waterstones.com','blackwells.co.uk','worldofbooks.com','abebooks.co.uk','johnlewis.com','ikea.com'],
    'CA':['indigo.ca','amazon.ca','bestbuy.ca','ikea.com'],
    'IN':['bookswagon.com','flipkart.com','amazon.in','ikea.com'],
}
DEFAULT_CURRENCIES={'US':'USD','GB':'GBP','CA':'CAD','IN':'INR'}


def words(s): return set(re.findall(r'[a-z0-9]+',str(s).lower()))


def jsonld_products(body):
    def descend(value):
        if isinstance(value,list):
            for v in value: yield from descend(v)
        elif isinstance(value,dict):
            typ=value.get('@type',[])
            if isinstance(typ,str): typ=[typ]
            if 'Product' in typ or 'Book' in typ: yield value
            for k,v in value.items():
                if k in ('@graph','mainEntity','itemListElement','item'): yield from descend(v)
    for raw in re.findall(r'<script\b[^>]*type=[\"\']application/ld\+json[\"\'][^>]*>(.*?)</script>',body,re.I|re.S):
        try: yield from descend(json.loads(html.unescape(raw)))
        except (ValueError,TypeError): continue


def match_product(product,title,isbn='',brand='',author=''):
    if isbn:
        candidate=re.sub(r'[^0-9X]','',str(product.get('isbn',product.get('gtin13',''))).upper())
        if candidate and candidate!=isbn: return False
        if not candidate and isbn not in json.dumps(product): return False
    expected=words(title)-{'the','a','an','and','of','by'}
    observed=words(product.get('name',''))
    if not expected or len(expected & observed)/len(expected)<0.85: return False
    if (observed & {'summary','summarized','workbook','analysis','ebook','audiobook'})-expected: return False
    if author:
        author_words=words(author)
        structured=product.get('author')
        if structured and not author_words.issubset(words(json.dumps(structured))): return False
        if not structured:
            source_identity=product.get('name','')+' '+product.get('@id','')+' '+product.get('url','')+' '+json.dumps(product.get('offers',{}))
            if not author_words.issubset(words(source_identity)): return False
    if brand:
        actual=json.dumps(product.get('brand',''))+' '+str(product.get('name',''))
        if not words(brand).issubset(words(actual)): return False
    return True


def extract_offers(body,url,currency,title,isbn='',brand='',author=''):
    results=[]
    for product in jsonld_products(body):
        if not match_product(product,title,isbn,brand,author): continue
        offers=product.get('offers',[])
        if isinstance(offers,dict): offers=[offers]
        for offer in offers:
            if not isinstance(offer,dict): continue
            if offer.get('priceCurrency')!=currency: continue
            availability=str(offer.get('availability',''))
            if not availability.endswith(('InStock','LimitedAvailability','OnlineOnly')): continue
            # AggregateOffer is a range; its low price alone is not a verified single-book quote.
            if 'price' not in offer: continue
            try: amount=Decimal(str(offer['price']))
            except InvalidOperation: continue
            if not amount.is_finite() or amount<=0: continue
            condition=str(offer.get('itemCondition',product.get('itemCondition','')))
            if condition.endswith('UsedCondition'): kind='used'; assumed='Used; seller condition not further specified'
            elif condition.endswith('NewCondition'): kind='replacement'; assumed='New'
            else: continue  # Unknown condition cannot establish new versus used valuation.
            results.append(dict(amount=float(amount),source=urlparse(url).hostname,url=url,
                retrieved_at=now(),converted=False,currency=currency,condition_assumed=assumed,
                verified=True,product_name=product.get('name',''),offer=offer,kind=kind))
    return results


async def safe_fetch(client,url,limit=2_000_000):
    """Check each redirect; disallow local and private-network source URLs."""
    for _ in range(5):
        p=urlparse(url)
        if p.scheme!='https' or not p.hostname or p.username or p.password or p.port not in (None,443):
            raise ValueError('Only public HTTPS sources are allowed')
        addresses=await asyncio.to_thread(socket.getaddrinfo,p.hostname,443)
        if any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
            raise ValueError('Non-public price source rejected')
        async with client.stream('GET',url,follow_redirects=False) as r:
            if r.status_code in (301,302,303,307,308):
                url=urljoin(url,r.headers['location']); continue
            r.raise_for_status()
            chunks=[]; size=0
            async for chunk in r.aiter_bytes():
                size+=len(chunk)
                if size>limit: raise ValueError('Source exceeds size limit')
                chunks.append(chunk)
            return b''.join(chunks).decode('utf-8',errors='replace'),url
    raise ValueError('Too many redirects')


async def candidate_urls(client,query,domains):
    sites=' OR '.join('site:'+d for d in domains)
    r=await client.get('https://html.duckduckgo.com/html/',params={'q':query+' ('+sites+')'})
    r.raise_for_status()
    if any(token in r.text.lower() for token in ['anomaly.js','challenge-form','captcha']):
        raise ValueError('Public search requires a human challenge; automatic lookup skipped')
    links=re.findall(r'<a[^>]+class=[\"\'][^\"\']*result__a[^\"\']*[\"\'][^>]+href=[\"\']([^\"\']+)',r.text,re.I)
    # Some result pages put href before class.
    if not links:
        links=[href for tag,href in re.findall(r'(<a[^>]+href=[\"\']([^\"\']+)[\"\'][^>]*>)',r.text,re.I) if 'result__a' in tag]
    out=[]
    for link in links:
        link=html.unescape(link)
        p=urlparse(link)
        if 'duckduckgo.com' in (p.hostname or ''):
            link=parse_qs(p.query).get('uddg',[''])[0]
        host=urlparse(link).hostname or ''
        if link.startswith('https://') and any(host==d or host.endswith('.'+d) for d in domains) and link not in out:
            out.append(link)
    return out[:5]


def converted_offer(offer,rate_record,currency,country,fx_url,fx_snapshot):
    rate=Decimal(str(rate_record['rate']))
    if not rate.is_finite() or rate<=0: raise ValueError('Invalid exchange rate')
    amount=(Decimal(str(offer['amount']))*rate).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)
    return dict(offer,amount=float(amount),currency=currency,country=country,converted=True,
        original_amount=offer['amount'],original_currency=offer['currency'],original_country=offer['country'],
        fx_rate=float(rate),fx_date=rate_record['date'],fx_source=fx_url,fx_snapshot_ref=fx_snapshot,
        country_basis='Converted foreign-market quote; local availability not established')


async def price_line(line,country,currency,source_dir,threshold=300,urls=None,discover=None,allow_conversion=True):
    """Called per inventory line. Searches are bounded; retries never fabricate money."""
    title=line.get('title') or line.get('description','')
    if line['status']=='needs_appraisal' or line.get('excluded') or not title:
        return [],['Appraisal, exclusion or missing identity']
    domains=SOURCES.get(country,[])
    if not domains: return [],['No retailer adapter configured for '+country]
    notes=[]; offers=[]
    async with httpx.AsyncClient(timeout=12,headers={'User-Agent':'LibraryClaimResearch/0.1'},trust_env=False) as client:
        if urls is None:
            try:
                query=title+' '+line.get('author','')+' '+line.get('isbn','')+' price '+country
                if 'title' in line:
                    selected=[domains[0],next((d for d in domains if any(w in d for w in ['thriftbooks','worldofbooks','abebooks'])),domains[1])]
                else:
                    selected=[d for d in domains if any(w in d for w in ['target','walmart','bestbuy','johnlewis','ikea'])][:2] or domains[:2]
                searches=await asyncio.gather(*(candidate_urls(client,query,[d]) for d in selected),return_exceptions=True)
                urls=[]
                for result in searches:
                    if isinstance(result,Exception): notes.append('Search unavailable: '+str(result))
                    else: urls.extend(result)
                urls=list(dict.fromkeys(urls))[:5]
                if not urls and discover is not None:
                    urls=await discover(query,domains)
                    notes.append('Live grounded URL discovery used; offers still require fetched page verification')
                if not urls: notes.append('No retrievable matching source links discovered')
            except Exception as e: return [],['Search unavailable: '+type(e).__name__]
        for url in urls[:5]:
            host=urlparse(url).hostname or ''
            if not any(host==d or host.endswith('.'+d) for d in domains):
                notes.append('Source outside selected country retailer configuration'); continue
            try:
                body,final_url=await safe_fetch(client,url)
                final_host=urlparse(final_url).hostname or ''
                if not any(final_host==d or final_host.endswith('.'+d) for d in domains):
                    notes.append('Retailer redirect outside country configuration'); continue
                found=extract_offers(body,final_url,currency,title,line.get('isbn',''),line.get('brand_model',''),line.get('author',''))
                if not found: notes.append('No matching in-stock structured offer with currency and condition: '+final_url)
                digest=hashlib.sha256(body.encode()).hexdigest()
                source_dir=Path(source_dir); source_dir.mkdir(parents=True,exist_ok=True)
                (source_dir/(digest+'.html')).write_text(body,encoding='utf-8')
                (source_dir/(digest+'.json')).write_text(json.dumps(dict(url=final_url,retrieved_at=now(),sha256=digest),indent=2),encoding='utf-8')
                for offer in found:
                    offer.update(snapshot_ref='sources/'+digest+'.html',country=country,
                        country_basis='Retailer configured for selected market; delivery address not verified')
                offers+=found
            except Exception as e: notes.append('Source retrieval failed: '+type(e).__name__+' '+url)
    if allow_conversion:
        need={'replacement','used'}-{p['kind'] for p in offers}
        if need and 'title' in line:
            foreign_country='GB' if country=='US' else 'US'
            foreign_currency=DEFAULT_CURRENCIES[foreign_country]
            foreign,foreign_notes=await price_line(line,foreign_country,foreign_currency,source_dir,
                threshold=float('inf'),discover=discover,allow_conversion=False)
            foreign=[p for p in foreign if p['kind'] in need]
            if foreign:
                try:
                    fx_url=f'https://api.frankfurter.dev/v2/providers/ecb/rate/{foreign_currency.lower()}/{currency.lower()}'
                    async with httpx.AsyncClient(timeout=12,trust_env=False) as client:
                        body,actual=await safe_fetch(client,fx_url)
                    rec=json.loads(body)
                    if str(rec.get('base','')).upper()!=foreign_currency or str(rec.get('quote','')).upper()!=currency:
                        raise ValueError('Exchange rate currency mismatch')
                    digest=hashlib.sha256(body.encode()).hexdigest();source_dir=Path(source_dir)
                    source_dir.mkdir(parents=True,exist_ok=True);(source_dir/(digest+'.json')).write_text(body,encoding='utf-8')
                    offers.extend(converted_offer(p,rec,currency,country,actual,'sources/'+digest+'.json') for p in foreign)
                    notes.append('Missing local quote replaced by explicitly converted foreign-market quote')
                except Exception as e: notes.append('Foreign quote conversion unavailable: '+type(e).__name__)
            notes.extend('Foreign fallback: '+n for n in foreign_notes)
    if any(p['amount']>=threshold for p in offers):
        line['status']='needs_appraisal'; line['rare_reason']='Retrieved value meets appraisal threshold '+str(threshold)+' '+currency
        return [],notes+['High value requires appraisal']
    return offers,notes


def apply_prices(line,offers,notes,currency):
    line['pricing_notes']=notes
    if 'title' in line:
        for field,kind in [('replacement_cost','replacement'),('used_value','used')]:
            matches=[p for p in offers if p['kind']==kind]
            if matches:
                line[field]=min(matches,key=lambda p:p['amount'])
    else:
        candidates=[p for p in offers if p['kind']=='replacement']
        if candidates:
            low=min(candidates,key=lambda p:p['amount']); high=max(candidates,key=lambda p:p['amount'])
            line['replacement_cost']=dict(low,low=low['amount'],high=high['amount'],
                comparable_sources=candidates,high_source=high['url'])
            line['status']='priced' if low['amount']==high['amount'] else 'range'
    return line
