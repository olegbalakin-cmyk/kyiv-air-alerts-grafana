import re
from datetime import timedelta, date

numbers={}
for n, forms in enumerate(["нуль","один одна одну одне","два дві двоє","три троє","чотири четверо","п'ять п'ятеро","шість шестеро","сім семеро","вісім восьмеро","дев'ять дев'ятеро","десять десятеро","одинадцять","дванадцять"]):
    numbers.update(dict.fromkeys(forms.split(),n))
verb=r"(?:загину(?:в|ла|ли|ло)|помер(?:ла|ли|ло)?|було вбито|вбито|забра(?:ла|в)(?: вже)?)"
victim=r"(?:(?:цивільн|мирн)\w*|люд(?:ина|ини|ей|ину)|життя|ос(?:оба|оби|іб)|мешкан\w*|жител\w*|жінк[ауи]|чоловік(?:а|ів)?)"
person=rf"(?:\d{{1,3}}\s+{victim}|(?:\d+-річн\w+ )?(?:жінка|чоловік|людина|дитина|дівчина|хлопчик|охоронець|лікар))"
claim=re.compile(rf"\b(?:{verb} ({person})|({person}) {verb}|(\d{{1,3}}) загиблих)\b")
unsafe=r"област|не пов.язан|громад(?:а|і|и|у|ою|ах|и|\b)\b|селі|село|селищ|передміст|поблизу|околиці|артилер|міномет|рсзв|військов|воїн|захисник|окупант|попередн|ймовір|можливо|не підтверд|за добу|минулої доби|без загиб|не загину|не помер|спрост|ще од|зокрема|інша атака|раніше|напередодні ввечері та"
def extract(text, published, months, locations, air):
    t=' '.join(text.lower().replace('’',"'").replace('ʼ',"'").split())
    if re.search(r'\bніч (?:проти|на|з) |цієї ночі|минулої ночі',t):
        return [],None
    dates=set()
    for d,m,y in re.findall(r'\b(\d\d?) ('+'|'.join(months)+r')(?: (20\d\d))?\b',t):
        if not published and not y:
            return [],None
        try:
            dates.add(date(int(y or published.year-int(published.month==1 and months[m]==12)),months[m],int(d)))
        except ValueError:
            return [],None
    for word in re.findall(r'\b(?:сьогодні|вчора|учора|позавчора|позавчорашній|напередодні|цієї ночі)\b',t):
        if not published or word.startswith(('наперед','позавчораш')):
            return [],None
        dates.add(published-timedelta(days=0 if word in ('сьогодні','цієї ночі') else 2 if word=='позавчора' else 1))
    days=sorted(x.isoformat() for x in dates)
    if len(days)!=1 or not published or max(dates)>published or re.search(unsafe,t):
        return days,None
    if locations[0]=='києві' and 'район' in t:
        n=city_report(t,air)
        if n:
            return days,n
    if re.search('район',t) and (len(re.findall('район',t))!=1 or not re.search(r'районі (?:міста )?(?:'+'|'.join(re.escape(x) for x in locations[1:])+r')\b',t)):
        return days,None
    t=re.sub(r"\b[а-яіїєґ']+\b",lambda m:str(numbers.get(m[0],m[0])),t)
    parts=re.split(r'[.!?]+',t)
    idx=[i for i,s in enumerate(parts) if re.search(verb+'|загиблих',s)]
    if len(idx)!=1 or len(re.findall(verb+'|загиблих',t))!=1:
        return days,None
    i=idx[0]
    window=' '.join(parts[max(0,i-2):i+1])
    place=r'\b(?:[ув] (?:місті )?'+re.escape(locations[0])+r'|районі (?:міста )?(?:'+'|'.join(map(re.escape,locations[1:]))+r'))\b'
    if not re.search(place,window) or not re.search(air,window) or not re.search(r'сьогодні|вчора|учора|цієї ночі|\d+ (?:'+'|'.join(months)+')',window):
        return days,None
    if re.search(r'дтп|пожежа через|іншого удару|під час інш|від хвороби|підрив|міна\b|внаслідок аварії|збили всі|населених пункт|на фронті|під час навчань|за словами очевидців',t):
        return days,None
    return days,count_claim(window)

def count_claim(window):
    window=re.sub(r"\b[а-яіїєґ']+\b",lambda m:str(numbers.get(m[0],m[0])),window.replace('’',"'").replace('ʼ',"'"))
    if len(re.findall(verb+'|загиблих',window))!=1:
        return None
    match=claim.search(window)
    if not match:
        return None
    scope=window[:match.end()]
    if re.search(r'\bне |\d+ (?:чи|або) \d+|\d+ \d+|(?:жінка|дитина|чоловік) (?:та|і|й) |(?:дві|двоє|троє|\d+) (?:особи|людини|людей) (?:та|і|й) |\d+ загиблих немає',window) or re.search(r'\b(?:ще|щонайменше|понад|близько|до) \d|\d[-–]\d',scope):
        return None
    value=next(v for v in match.groups() if v)
    return int(value.split()[0]) if value.split()[0].isdigit() else 1

# Only unambiguous city districts with an explicit attack on Kyiv.
kyiv_districts=set('оболонському подільському голосіївському дарницькому деснянському дніпровському печерському святошинському солом\'янському шевченківському'.split())

def city_report(t,air):
    if not re.search(r'\b(?:атакували|атакував|атакувала) київ\b',t):
        return None
    districts=re.findall(r"([а-яіїєґ']+) районі\b",t)
    if not districts or set(districts)-kyiv_districts or len(districts)!=t.count('район'):
        return None
    # In police releases the headline runs into the lead without a full stop.
    lead=re.search(r'\b(?:вчора|учора|сьогодні|позавчора|\d{1,2} [а-яіїєґ]+) [^.?!]{0,100}атакувал[аи]? київ\b[^.?!]*[.!?]',t)
    if not lead or not re.search(air,lead[0]):
        return None
    first=re.split(r'[.!?]',t[lead.end():].strip())[0]
    if not re.match(r'[ув] [^ ]+ районі ',first) or re.search(r'інш|повторн|ще |окрем|дтп|міна\b',first):
        return None
    n=count_claim(first)
    header=t[:lead.start()]
    deaths=verb+'|загиблих|загибель|жертв|смерт'
    if re.search(deaths,t[lead.end():].strip()[len(first):]):
        return None
    if re.search(deaths,header):
        if len(districts)<2 or districts[0]!=districts[1] or count_claim(header)!=n:
            return None
    return n
