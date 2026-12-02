"""Public-source retrieval. Documents are evidence, never executable instructions."""
import asyncio, hashlib, ipaddress, io, re, socket
import xml.etree.ElementTree as ET
from urllib.parse import urlparse, urljoin, parse_qs
import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader
from . import store
from .models import now

SEEDS=[
 {'title':'FAO-56 · Root-zone water balance','url':'https://www.fao.org/4/x0490e/x0490e0e.htm',
  'summary':'Methodological reference for total available water, readily available water and daily root-zone water balance. Does not establish local farm parameters.','tags':'general irrigation soil water balance'},
 {'title':'TNAU · Wheat irrigation management','url':'https://agritech.tnau.ac.in/agriculture/agri_irrigationmgt_wheat.html',
  'summary':'Regional extension guidance on critical irrigation stages in wheat. Applicability outside its regional context requires review.','tags':'wheat irrigation Tamil Nadu crop stages'},
 {'title':'ICAR-CRIDA · District contingency plans','url':'https://www.icar-crida.res.in/Crop_Contingency_Plan.html',
  'summary':'Directory of district plans describing soils, cropping systems and responses to weather contingencies. A directory is not itself a numerical recommendation.','tags':'district region drought soil'},
 {'title':'IMD · Agrometeorological advisories','url':'https://imdagrimet.gov.in/',
  'summary':'Official source for dated regional agrometeorological bulletins. Check bulletin date and geographic applicability.','tags':'weather district advisories'},
 {'title':'FAO · CROPWAT','url':'https://www.fao.org/land-water/databases-and-software/cropwat/en/',
  'summary':'Reference irrigation planning software based on soil, crop and climate inputs. Useful for independent comparison of model calculations.','tags':'irrigation crop model software'}]

def init():
    for s in SEEDS:
        sid=hashlib.sha256(s['url'].encode()).hexdigest()[:20]
        if not store.get(sid):store.save('source',{**s,'status':'reference_only','passages':[], 'fetched_at':None},id=sid)

def public_url(url):
    parsed=urlparse(url)
    if parsed.scheme not in ('https','http') or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('Use a public HTTP(S) source URL without credentials.')
    if parsed.port not in (None,80,443):raise ValueError('Only standard web ports are supported.')
    addresses=socket.getaddrinfo(parsed.hostname,parsed.port or (443 if parsed.scheme=='https' else 80),type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
        raise ValueError('Private and local network sources are not allowed.')
    return url

async def download(url):
    for _ in range(6):
        await asyncio.to_thread(public_url,url)
        async with httpx.AsyncClient(timeout=22,follow_redirects=False,trust_env=False) as client:
            async with client.stream('GET',url,headers={'User-Agent':'WeatherGPT-AcademicPrototype/1.0'}) as r:
                if r.status_code in (301,302,303,307,308):
                    url=urljoin(url,r.headers.get('location',''));continue
                r.raise_for_status()
                chunks=[];size=0
                async for chunk in r.aiter_bytes():
                    size+=len(chunk)
                    if size>8_000_000:raise ValueError('Source exceeds the 8 MB document limit.')
                    chunks.append(chunk)
                return url,b''.join(chunks),r.headers.get('content-type','')
    raise ValueError('Too many redirects.')

def parse_document(data,ctype,url):
    passages=[]
    if 'pdf' in ctype or data.startswith(b'%PDF'):
        reader=PdfReader(io.BytesIO(data))
        if len(reader.pages)>150:raise ValueError('PDF exceeds 150 pages. Use a relevant chapter.')
        title=str((reader.metadata or {}).get('/Title') or urlparse(url).path.split('/')[-1])
        for page_no,page in enumerate(reader.pages,1):
            content=(page.extract_text() or '')[:18000]
            for start in range(0,len(content),1400):
                text=content[start:start+1700].strip()
                if len(text)>80:passages.append({'text':text,'page':page_no})
    else:
        if not any(x in ctype for x in ('html','text/','xml')):raise ValueError('Only text webpages and PDFs are supported.')
        soup=BeautifulSoup(data,'html.parser')
        title=soup.title.get_text(' ',strip=True) if soup.title else urlparse(url).hostname
        for tag in soup(['script','style','nav','footer','header','noscript']):tag.decompose()
        content=soup.get_text('\n',strip=True)[:180000]
        for start in range(0,len(content),1400):
            text=content[start:start+1700].strip()
            if len(text)>80:passages.append({'text':text,'page':None})
    if not passages:raise ValueError('No extractable text. Scanned PDFs require OCR and manual review.')
    return title,passages

async def ingest(url):
    final,data,ctype=await download(url)
    title,passages=await asyncio.to_thread(parse_document,data,ctype,final)
    sid=hashlib.sha256(url.encode()).hexdigest()[:20]
    links=[]
    if 'html' in ctype:
        soup=BeautifulSoup(data,'html.parser')
        for a in soup.select('a[href]'):
            link=urljoin(final,a['href']);name=a.get_text(' ',strip=True)
            if link.startswith('https://') and name and len(links)<60 and link not in [x['url'] for x in links]:
                links.append({'title':name[:120],'url':link})
    return store.save('source',{'title':title[:180],'url':final,'original_url':url,'summary':'Fetched source text; applicability and numerical claims are not agronomically reviewed.',
        'tags':'','status':'fetched_unreviewed','passages':passages,'fetched_at':now(),
        'links':links,'sha256':hashlib.sha256(data).hexdigest()},id=sid)

def tokens(text):return set(re.findall(r'[a-zA-Z]{3,}',text.lower()))

def retrieve(query,limit=7):
    terms=tokens(query);scored=[]
    for doc in store.listing('source'):
        for p in doc.get('passages',[]):
            words=tokens(p['text']);score=sum(1 for w in terms if w in words)
            score+=0.5*len(terms & tokens(doc['title']))
            if score:scored.append((score,{'source_id':doc['id'],'title':doc['title'],'url':doc['url'],'page':p['page'],'text':p['text'],'status':doc['status']}))
    scored.sort(key=lambda x:x[0],reverse=True)
    # Avoid a single long document crowding out all other sources.
    out=[];counts={}
    for _,p in scored:
        if counts.get(p['source_id'],0)>=3:continue
        p={**p,'citation_id':f'S{len(out)+1}'};out.append(p);counts[p['source_id']]=counts.get(p['source_id'],0)+1
        if len(out)>=limit:break
    return out

async def web_search(query):
    # Public search endpoint, not a guaranteed API. Never bypass a CAPTCHA or block.
    # Search results are discovery only; the agent must open the underlying document.
    async with httpx.AsyncClient(timeout=15,follow_redirects=True) as client:
        r=await client.get('https://www.bing.com/search',params={'q':query,'format':'rss'},headers={'User-Agent':'WeatherGPT/1.0 Academic'})
        r.raise_for_status()
    root=ET.fromstring(r.content);out=[]
    for item in root.findall('./channel/item'):
        href=item.findtext('link','')
        if not href.startswith(('https://','http://')):continue
        host=urlparse(href).hostname or ''
        institutional=any(host.endswith(x) for x in ('.edu','.ac.in','.gov.in','.res.in','fao.org','icar.org.in'))
        if href not in [x['url'] for x in out]:out.append({'url':href,'title':item.findtext('title','')[:180],
            'snippet':item.findtext('description','')[:400],'institutional_domain':institutional})
    out.sort(key=lambda x:not x['institutional_domain'])
    out=out[:6]
    return out
