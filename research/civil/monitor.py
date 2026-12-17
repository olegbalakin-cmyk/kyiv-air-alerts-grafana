import csv, json, os, re, sys, hashlib, time
from pathlib import Path
from datetime import datetime, timedelta, date
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
sys.path.insert(0,'kyiv-air-alerts-grafana/scripts')
from update_casualties import http_session, BeautifulSoup, normalize_url, TZ, MONTH_NAMES
from private_body_archive import PrivateBodyArchive

now=datetime.now(TZ)
today=now.date()
mode=os.getenv('MODE') or ('monthly' if today.day==1 else 'weekly' if today.weekday()==0 else 'daily')
start=today-timedelta(days=29 if mode=='weekly' else 1)
if mode=='monthly':
    start=(today.replace(day=1)-timedelta(days=1)).replace(day=1)
cities=[r for r in csv.DictReader(open('kyiv-air-alerts-grafana/data/city_source_audit.csv',encoding='utf-8-sig')) if r['city'] not in ('donetsk','luhansk')]
cities.append(dict(city='sevastopol',display_name='Севастополь'))
assert len(cities)==23
police='kyiv vn vl dp zt zk zp if kr lv mk od pl rv su tp hk hr hm ck cv cn cr'.split()
# Kyiv and 22 regional feeds
patterns='києві вінниці луцьку дніпрі житомирі ужгороді запоріжжі івано-франківську кропивницькому львові миколаєві одесі полтаві рівному сумах тернополі харкові херсоні хмельницькому черкасах чернівцях чернігові севастополі'.split()
print(len(cities),[r['city'] for r in cities])

feeds={}
for r,p,loc in zip(cities,police,patterns,strict=True):
    k=r['city']
    slug={'sevastopol':'crimea','kropyvnytskyi':'kropyvnytskiy','khmelnytskyi':'khmelnytskiy'}.get(k,k.replace('_','-'))
    feeds[k]=(f'https://{p}.npu.gov.ua',f'https://suspilne.media/{slug}/',loc)
archive=PrivateBodyArchive(Path(os.environ['RUNNER_TEMP'])/'encrypted',os.environ['ARCHIVE'],checkout_root=Path.cwd()) if os.getenv('ARCHIVE') else None
state=Path('state.json')
docs=json.loads(state.read_text()) if state.exists() else {}
death=r'заги[бн]|помер|жертв|смерт'
air=r'ракет|дрон|бпла|шахед|авіа|каб\b|безпілот'
def scan(item):
    key,(host,section,loc)=item
    session=http_session()
    session.headers['Accept-Encoding']='identity'
    def get(url):
        with session.get(url,timeout=12,stream=True,allow_redirects=False) as res:
            if res.status_code!=200:
                raise ValueError(str(res.status_code))
            body=res.raw.read(2097153)
            if len(body)>2097152 or res.headers.get('Content-Encoding','identity')!='identity':
                raise ValueError('size/encoding')
            return BeautifulSoup(body,'html.parser'),body
    from urllib.parse import quote
    import xml.etree.ElementTree as ET
    name=next(r['display_name'] for r in cities if r['city']==key)
    q=quote(f'("{name}" OR "{loc}") (загинули OR загинув OR загинула OR помер OR загиблих) (атака OR удар OR обстріл OR дрон OR ракета) after:{start-timedelta(days=1)}')
    rss='https://news.google.com/rss/search?q='+q+'&hl=uk&gl=UA&ceid=UA:uk'
    hits=0
    try:
        res=session.get(rss,timeout=15,allow_redirects=False)
        items=ET.fromstring(res.content).findall('.//item')
        for it in items:
            title=it.findtext('title','')
            link=it.findtext('link','')
            if not link.startswith('https://news.google.com/') or not re.search(death,title.lower()):
                continue
            h=hashlib.sha256(title.encode()).hexdigest()
            docs.setdefault(link,[dict(city=key,url=link,official=False,dates=[],count=None,excerpt=title[:180],publisher=it.findtext('source'),sha=h,observed=now.isoformat())])
            hits+=1
        stop='capped' if len(items)>=100 else 'search only'
    except Exception as e:
        items=[]
        stop=type(e).__name__
    yield dict(city=key,feed='Google News',links=len(items),hits=hits,errors=int(not items),stop=stop)
    for official,base in enumerate([section,host+'/']):
        seen=set()
        past=False
        found=errors=0
        stop='limit'
        for page in range(1,4 if mode=='daily' else 76):
            url=base if page==1 else (host+'/timeline?type=posts&page=' if official else base+'?page=')+str(page)
            try:
                soup,_=get(url)
            except Exception as exc:
                stop=str(exc)[:65]
                break
            before=len(seen)
            for a in soup.select('a[href]'):
                link=normalize_url(base,a['href'])
                if not link or link in seen or not (link.startswith(host+'/news/') if official else re.match(re.escape(section)+r'\d+-',link)):
                    continue
                title=' '.join(a.stripped_strings)
                title=title or link.split('/')[-1]
                if not title:
                    continue
                seen.add(link)
                if not re.search(death+'|'+air+'|обстріл|атак',title.lower()):
                    continue
                try:
                    article,body=get(link)
                    block=article.find('article') or article.find('main') or article
                    txt=' '.join(' '.join(t.stripped_strings) for t in block.select('h1,p'))
                    txt=' '.join(txt.split()).lower()
                    if not txt:
                        raise ValueError('empty')
                    pub=article.select_one('meta[property="article:published_time"],time[datetime]')
                    stamp=(pub.get('content') or pub.get('datetime') or '')[:10] if pub else ''
                    if re.fullmatch(r'20\d\d-\d\d-\d\d',stamp) and stamp<start.isoformat():
                        past=True
                        continue
                    m=re.search(death,txt)
                    if not m or not re.search(air+'|обстріл|удар|атак',txt):
                        continue
                    digest=hashlib.sha256(body).hexdigest()
                    if archive:
                        archive.store(target_id=digest,url=link,content_type='text/html',raw=body,decoded=body,captured_at=now.isoformat())
                    dates=set()
                    for d,month,y in re.findall(r'\b(\d\d?) ('+'|'.join(MONTH_NAMES)+r')(?: (20\d\d))?\b',txt):
                        year=int(y or today.year)
                        dt=date(year,MONTH_NAMES[month],int(d))
                        if not y and dt>today and today.month==1 and dt.month==12:
                            dt=dt.replace(year=year-1)
                        dates.add(dt.isoformat())
                    lines=[s for s in re.split(r'[.!?]',txt) if re.search(death,s)]
                    counts=re.findall(r'\bзагинул[ои] (\d{1,3}) (?:цивільн|мирн)',lines[0]) if len(lines)==1 else []
                    ok=bool(counts and len(counts)==1 and len(dates)==1 and re.search(r'\b[ув] '+loc+r'\b',lines[0]) and re.search(air,lines[0]) and not re.search(r'област|громад|селі|селищ|артилер|міномет|військов|схоже|попередн|не підтверд|за добу',txt))
                    doc=dict(city=key,url=link,official=official,dates=sorted(dates),count=int(counts[0]) if ok else None,excerpt=txt[max(0,m.start()-85):m.end()+100],sha=digest,observed=now.isoformat())
                    docs.setdefault(link,[])
                    if not docs[link] or docs[link][-1]['sha']!=digest:
                        docs[link].append(doc)
                    found+=1
                except Exception:
                    errors+=1
            if past and page>1:
                stop='date boundary'
                break
            if len(seen)==before:
                stop='empty/repeated'
                break
            time.sleep(.4)
        yield dict(city=key,feed=base,links=len(seen),hits=found,errors=errors,stop=stop)

with ThreadPoolExecutor(5) as pool:
    coverage=sum(pool.map(lambda x:list(scan(x)),feeds.items()),[])
for row in coverage:
    print(row)
if archive:
    archive.write_index()
state.write_text(json.dumps(docs,ensure_ascii=False))
out=Path('report')
out.mkdir(exist_ok=True)
(out/'coverage.json').write_text(json.dumps(coverage))
(out/'sources.json').write_bytes(state.read_bytes())
print('documents',len(docs))
from reconcile import preview
review=preview(docs,today.isoformat(),out)
(out/'review.json').write_text(json.dumps(review))
print('review',len(review),'cities with candidate',len({v[-1]['city'] for v in docs.values()}))
assert any(r['hits'] for r in coverage)
