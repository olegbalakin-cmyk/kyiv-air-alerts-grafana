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
                        archive.verify(archive.store(target_id=digest,url=link,content_type='text/html',raw=body,decoded=body,captured_at=now.isoformat()))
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
def telegram(channel):
    session=http_session()
    before=''
    hits=posts=0
    stop='limit'
    for page in range(12 if mode=='daily' else 65):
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
                keys=mentions(txt)
                m=re.search(death,txt)
                if not m or not keys or not re.search(air+r'|атак|удар|обстріл',txt):
                    continue
                link='https://t.me/'+post
                raw=str(node).encode()
                h=hashlib.sha256(raw).hexdigest()
                if archive and link not in docs:
                    archive.verify(archive.store(target_id=hashlib.sha256(link.encode()).hexdigest(),url=link,content_type='text/html',raw=raw,decoded=raw,captured_at=now.isoformat()))
                dates=[]
                for d,month in re.findall(r'\b(\d\d?) ('+'|'.join(MONTH_NAMES)+r')\b',txt):
                    dt=date(published.year-int(published.month==1 and MONTH_NAMES[month]==12),MONTH_NAMES[month],int(d))
                    dates.append(dt.isoformat())
                if not dates and 'сьогодні' in txt and 'вчора' not in txt:
                    dates=[published.isoformat()]
                if not dates and re.search(r'\bвчора\b|минулої доби',txt):
                    dates=[(published-timedelta(days=1)).isoformat()]
                if re.search(r'загиблих.{0,25}немає',txt) and len(re.findall(death,txt))==1:
                    continue
                words='нуль одна двоє троє четверо п’ятеро шестеро семеро восьмеро дев’ятеро десятеро'.split()
                numbers={w:i for i,w in enumerate(words)}
                numbers.update({'один':1,'дві':2,'три':3,'чотири':4})
                normalized=txt.replace("'",'’')
                for w,n in numbers.items():
                    normalized=re.sub(r'\b'+w+r'\b',str(n),normalized)
                reported=re.findall(r'загинул[аои]?\s+(\d{1,3})\s+(?:люд|ос[іо]б|мирн|цивільн)',normalized)
                loc=feeds[keys[0]][2]
                lines=[s for s in re.split(r'[.!?\n]',normalized) if re.search(death,s)]
                line=lines[0] if len(lines)==1 else ''
                count=re.findall(r'загинул[ои] (\d{1,3}) (?:цивільн|мирн)',line)
                ok=len(keys)==1 and len(count)==1 and re.search(r'\b[ув] '+loc+r'\b',line) and re.search(air,line) and re.search(r'сьогодні|\d+ (?:'+'|'.join(MONTH_NAMES)+')',line) and not re.search('област|селі|громад|військов|попередн|артилер|не підтверд|за добу|районі',txt)
                doc=dict(city=keys[0] if len(keys)==1 else 'multiple',url=link,official=True,dates=sorted(set(dates)),count=int(count[0]) if ok else None,excerpt=txt[max(0,m.start()-90):m.end()+95],sha=h,observed=now.isoformat(),published=published.isoformat(),publisher=channel,reported_total=int(reported[0]) if len(reported)==1 and len(keys)==1 else None,air_signal=bool(re.search(air,txt)))
                versions=docs.setdefault(link,[])
                if not versions or versions[-1]['sha']!=h:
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

with ThreadPoolExecutor(5) as pool:
    coverage=sum(pool.map(lambda x:list(scan(x)),feeds.items()),[])
    coverage.extend(pool.map(telegram,['UA_National_Police','dsns_telegram','pgo_gov_ua']))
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
from reconcile import preview
review=preview(docs,today.isoformat(),out)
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
