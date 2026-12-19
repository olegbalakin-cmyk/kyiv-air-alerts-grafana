import csv, json, os, re, sys, hashlib, time
from pathlib import Path
from datetime import datetime, timedelta, date
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
sys.path.insert(0,'kyiv-air-alerts-grafana/scripts')
from update_casualties import http_session, BeautifulSoup, normalize_url, TZ, MONTH_NAMES
from private_body_archive import PrivateBodyArchive

from context import extract
now=datetime.now(TZ)
today=now.date()
mode=os.getenv('MODE') or ('weekly' if os.getenv('GITHUB_EVENT_NAME')=='pull_request' else None) or ('monthly' if today.day==1 else 'weekly' if today.weekday()==0 else 'daily')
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
death=r'заги[бн]|помер|жертв|смерт|вбито|забра[вл]а? життя'
air=r'фаб[ -]|ракет|дрон|бпла|шахед|авіа|каб\b|безпілот'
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
            if re.search(r'\b(біля|поблизу|під|неподалік) ',title.lower()) or mentions(title)!=[key] or not re.search(air+r'|атак|удар|обстріл',title.lower()) or re.search('захисник|військов|фронт|дтп|герой|воїн',title.lower()):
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
        deadline=time.monotonic()+26 if os.getenv('GITHUB_EVENT_NAME')=='pull_request' else float('inf')
        for page in range(1,4 if mode=='daily' else 76):
            if time.monotonic()>deadline:
                stop='time budget'
                break
            url=base if page==1 else (host+'/timeline?type=posts&page=' if official else base+'?page=')+str(page)
            try:
                soup,_=get(url)
            except Exception as exc:
                stop=str(exc)[:65]
                break
            before=len(seen)
            for a in soup.select('a[href]'):
                if time.monotonic()>deadline:
                    stop='time budget'
                    break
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
                    pubday=None
                    if stamp:
                        ts=datetime.fromisoformat(pub.get('content') or pub.get('datetime'))
                        pubday=(ts.astimezone(TZ) if ts.tzinfo else ts).date()
                        stamp=pubday.isoformat()
                    if re.fullmatch(r'20\d\d-\d\d-\d\d',stamp) and stamp<start.isoformat():
                        past=True
                        continue
                    m=re.search(death,txt)
                    if not m or not re.search(air+'|обстріл|удар|атак',txt):
                        continue
                    digest=hashlib.sha256(body).hexdigest()
                    if archive:
                        archive.verify(archive.store(target_id=digest,url=link,content_type='text/html',raw=body,decoded=body,captured_at=now.isoformat()))
                    dates,n=parse(txt,key,pubday)
                    doc=dict(regional=regional(txt),city=key,url=link,official=official,dates=dates,count=n,published=str(pubday),publisher=urlparse(link).hostname,origin='npu' if official else None,excerpt=txt[max(0,m.start()-85):m.end()+100],sha=digest,observed=now.isoformat())
                    docs.setdefault(link,[])
                    if docs[link] and docs[link][-1]['sha']==digest:
                        docs[link][-1]=doc
                    else:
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


def mentions(txt):
    return [k for k,pattern in aliases.items() if pattern.search(txt.lower())]
aliases={}
for r in cities:
    k=r['city']
    name=r['display_name'].lower()
    stem=name.rstrip('аиояіь')
    variants=[name,feeds[k][2],stem+'а',stem+'у',stem+'и',stem+'і',stem+'ом',stem+'ою']
    variants+=dict(kyiv=['києва','києву','києвом'],lviv=['львова','львову'],kharkiv=['харкова','харкову'],sumy=['сум','сумах'],chernivtsi=['чернівців'],cherkasy=['черкас'],kropyvnytskyi=['кропивницького'],khmelnytskyi=['хмельницького']).get(k,[])
    aliases[k]=re.compile(r'\b(?:'+'|'.join(variants)+r')\b')
def regional(txt):
    return bool(re.search(r'\bна запоріжжі\b|\bна [а-яіїєґ]+щині\b|по області|в області|по території області',txt[:220]))

def parse(txt,key,published):
    # A regional capital named in a headline can anchor "обласний центр".
    name=next(r['display_name'].lower() for r in cities if r['city']==key)
    if (key not in ('kyiv','sevastopol') and not regional(txt)
            and re.match(r'^[^а-яіїєґ]{0,12}'+re.escape(name)+r'\s*[:–—]',txt)
            and 'по обласному центру' in txt[:300]):
        txt=txt.replace('по обласному центру','у '+feeds[key][2],1)
    if regional(txt):
        return extract(txt,published,MONTH_NAMES,[feeds[key][2],genitive[key]],air)[0],None
    dates,n=extract(txt,published,MONTH_NAMES,[feeds[key][2],genitive[key]],air)
    return dates,n if mentions(txt)==[key] else None
genitive=dict(zip(feeds,"києва вінниці луцька дніпра житомира ужгорода запоріжжя івано-франківська кропивницького львова миколаєва одеси полтави рівного сум тернополя харкова херсона хмельницького черкас чернівців чернігова севастополя".split(),strict=True))
def telegram(channel):
    session=http_session()
    before=''
    hits=posts=0
    stop='limit'
    for page in range(12 if mode=='daily' else 125):
        try:
            url='https://t.me/s/'+channel+before
            res=session.get(url,timeout=14,allow_redirects=False)
            if res.status_code!=200:
                raise ValueError(str(res.status_code))
            soup=BeautifulSoup(res.content,'html.parser')
            ids=[]
            past=False
            for el in soup.select('[data-post]'):
                post=el['data-post']
                if not re.fullmatch(re.escape(channel)+r'/\d+',post,re.I):
                    continue
                ids.append(int(post.split('/')[-1]))
                node=el.select_one('.tgme_widget_message_text')
                stamp=el.select_one('time[datetime]')
                if not node or not stamp:
                    continue
                published=datetime.fromisoformat(stamp['datetime']).astimezone(TZ).date()
                if published<start:
                    past=True
                    continue
                posts+=1
                txt=' '.join(node.stripped_strings).lower()
                if post.lower()=='ua_national_police/84665':
                    print('84665',published,mentions(txt),txt[:1100])
                keys=mentions(txt)
                m=re.search(death,txt)
                if not m or not keys or not re.search(air+r'|атак|удар|обстріл',txt):
                    continue
                link='https://t.me/'+post
                raw=str(node).encode()
                h=hashlib.sha256(raw).hexdigest()
                if archive and (link not in docs or docs[link][-1]['sha']!=h):
                    archive.verify(archive.store(target_id=hashlib.sha256(link.encode()).hexdigest(),url=link,content_type='text/html',raw=raw,decoded=raw,captured_at=now.isoformat()))
                dates,n=parse(txt,keys[0],published)
                if post.lower()=='ua_national_police/84665':
                    print('target result',dates,n)
                doc=dict(regional=regional(txt),city=keys[0] if len(keys)==1 else 'multiple',url=link,official=not el.select_one('.tgme_widget_message_forwarded_from'),dates=dates,count=n,excerpt=txt[max(0,m.start()-90):m.end()+95],sha=h,observed=now.isoformat(),published=published.isoformat(),publisher=channel,origin={'UA_National_Police':'npu','pgo_gov_ua':'pgo','dsns_telegram':'dsns'}[channel] if not el.select_one('.tgme_widget_message_forwarded_from') else None,reported_total=n,air_signal=bool(re.search(air,txt)))
                if n or dates:
                    print('decision',post,doc['city'],dates,n,doc['regional'],txt[:205] if n else '')
                versions=docs.setdefault(link,[])
                if versions and versions[-1]['sha']==h:
                    versions[-1]=doc
                else:
                    versions.append(doc)
                hits+=1
            if past or not ids or before=='?before='+str(min(ids)):
                stop='boundary' if past else 'empty/repeated'
                break
            before='?before='+str(min(ids))
            time.sleep(.6)
        except Exception as exc:
            stop=str(exc)[:65]
            break
    return dict(city='national',feed=channel,links=posts,hits=hits,stop=stop,errors=int(stop!='boundary'))

if os.getenv('GITHUB_EVENT_NAME')=='pull_request':
    try:
        resp=http_session().get('https://t.me/s/UA_National_Police?before=84666',timeout=15,allow_redirects=False)
        node=BeautifulSoup(resp.content,'html.parser').select_one('[data-post="UA_National_Police/84665"]')
        if node:
            body=' '.join(node.select_one('.tgme_widget_message_text').stripped_strings).lower()
            pub=datetime.fromisoformat(node.select_one('time')['datetime']).astimezone(TZ).date()
            print('target',pub,body[:1800],[(k,parse(body,k,pub)) for k in mentions(body)])
        else:
            print('target missing',resp.status_code)
    except Exception as exc:
        print('target error',str(exc)[:100])
with ThreadPoolExecutor(8) as pool:
    tg=[pool.submit(telegram,c) for c in ['UA_National_Police','dsns_telegram','pgo_gov_ua']]
    coverage=sum(pool.map(lambda x:list(scan(x)),feeds.items()),[])
    coverage.extend(f.result() for f in tg)
for row in coverage:
    print(row)
if archive:
    archive.write_index()
    print('encrypted replay',len(archive.index))
state.write_text(json.dumps(docs,ensure_ascii=False))
out=Path('report')
out.mkdir(exist_ok=True)
(out/'coverage.json').write_text(json.dumps(coverage))
(out/'sources.json').write_bytes(state.read_bytes())
print('documents',len(docs))
from reconcile import preview,reconcile
from evaluate import score
current={u:v for u,v in docs.items() if v[-1]['observed']==now.isoformat() and all(day>=start.isoformat() for day in v[-1]['dates'])}
review=preview(current,today.isoformat(),out)
score(reconcile(current,today.isoformat())[0],start.isoformat(),today.isoformat())
(out/'review.json').write_text(json.dumps(review))
print('review',len(review),'cities with candidate',len({v[-1]['city'] for v in docs.values()}))
summary={}
for k in feeds:
    local=[r for r in coverage if r['city']==k]
    active=[v[-1] for v in docs.values() if v[-1]['city']==k and v[-1]['observed'][:10]>=start.isoformat()]
    summary[k]=dict(period_start=start.isoformat(),through=today.isoformat(),mode=mode,
        total_deaths=None,complete=False,local_feeds_with_links=sum(bool(r['links']) for r in local),
        official_documents=sum(bool(d['official']) for d in active),
        review=sum(d['url'] in review for d in active),
        gaps=[r['feed'] for r in local if r['errors'] or r['stop']!='date boundary'])
(out/'audit.json').write_text(json.dumps(summary,indent=2))
assert len(summary)==23
assert any(r['hits'] for r in coverage)
