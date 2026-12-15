// Shared typed clarifications and in-memory follow-up context.
export const CLARIFICATION_FIELDS=Object.freeze(['city','cities','other_city','metric','period']);
export const CLARIFICATION_TTL=10*60*1000;
export const MAX_CLARIFICATION_ROUNDS=3;
const CITY_ALIASES={
 kyiv:'київ|києв(?:і|а|у|ом)|киев(?:е|а|у|ом)?|kyiv|kiev|kiew|kyjev(?:ě|a|u)?|kij(?:ów|owie|owa|ow)',
 kharkiv:'харків|харков(?:і|а|у|ом|е)?|kharkiv|kharkov|chark(?:ów|owie|ov|ow|iv)',
 zaporizhzhia:'запоріжж(?:я|і|ю|ям)|запорожь(?:е|я|ю|ем)|zaporizhzhia|zaporizhia|zaporozhye|zaporischschja|zaporoże|záporoží',
 cherkasy:'черкас(?:и|ах|ам|ами)|черкассы|cherkasy|cherkassy|czerkasy|čerkasy',
 zhytomyr:'житомир(?:і|а|у|ом|е)?|zhytomyr|zhitomir|żytomierz|žytomyr',
 dnipro:'дніпр(?:о|і|а|у|ом)|днепр(?:е|а|у|ом)?|dnipro|dnepr|dnipró|dniepr|dniprovi|dnipru',
 khmelnytskyi:'хмельницьк(?:ий|ому|ого|им)|хмельницк(?:ий|ом|ого|им)|khmelnytskyi|khmelnytsky|khmelnitsky|chmielnicki|chmelnyckyj',
 poltava:'полтав(?:а|і|и|у|ою|е|ой)|poltava|połtawa',
 rivne:'рівн(?:е|ому|ого|им)|ровно|ровне|rivne|rovno|równe',
 sumy:'сум(?:и|ах|ам|ами|ы)|sumy',
 vinnytsia:'вінниц(?:я|і|ю|ею)|винниц(?:а|е|ы|у|ей)|vinnytsia|vinnitsa|winnica|vinnycja',
 kropyvnytskyi:'кропивницьк(?:ий|ому|ого|им)|кропивницк(?:ий|ом|ого|им)|kropyvnytskyi|kropyvnytsky|kropiwnicki',
 lviv:'львів|львов(?:і|а|у|ом|е)?|lviv|lvov|lwiw|lwów|lwowie|lvov(?:ě|a)|lemberg',
 chernihiv:'чернігів|чернігов(?:і|а|у|ом)|чернигов(?:е|а|у|ом)?|chernihiv|chernigov|czernihów|černihiv',
 odesa:'одес(?:а|і|и|у|ою|са|се|сы|су|сой)|odesa|odessa',
 kherson:'херсон(?:і|а|у|ом|е)?|kherson|cherson',
 mykolaiv:'миколаїв|миколаєв(?:і|а|у|ом)|николаев(?:е|а|у|ом)?|mykolaiv|nikolaev|mykolajiw|mikołajów',
 lutsk:'луцьк(?:у|а|ом)?|луцк(?:е|а|у|ом)?|lutsk|luck|łuck|luc[ck]',
 uzhhorod:'ужгород(?:і|а|у|ом|е)?|uzhhorod|uzhgorod|użhorod|užhorod',
 ivano_frankivsk:'івано[- ]франківськ(?:у|а|ом)?|ивано[- ]франковск(?:е|а|у|ом)?|ivano[- ]frankivsk|iwanofrankiwsk|iwan[oó][- ]frankiwsk',
 ternopil:'тернопіль|тернопол(?:і|я|ю|ем|ь|е)|ternopil|ternopol|tarnopol',
 chernivtsi:'чернівц(?:і|ях|ям|ями|ів)|черновц(?:ы|ах|ам|ами|ов)|chernivtsi|chernovtsy|czerniowce|černivci|czernowitz',
 sevastopol:'севастопол(?:ь|і|я|ю|ем|е)|sevastopol|sebastopol|sewastopol'
};
const CITY_PATTERNS=Object.keys(CITIES).map(k=>[k,new RegExp('(?<![\\p{L}\\p{N}])(?:'+CITY_ALIASES[k]+'|'+k+')(?![\\p{L}\\p{N}])','giu')]);
export function detectedCities(question){
 const q=String(question||'').normalize('NFC');
 return CITY_PATTERNS.flatMap(([k,r])=>{r.lastIndex=0;const m=r.exec(q);return m?[[k,m.index]]:[]}).sort((a,b)=>a[1]-b[1]).map(x=>x[0]);
}
export function metricHint(question){
 const q=String(question||'').normalize('NFC');
 const duration=/(?:час\s+під\s+тривог|скільки\s+часу|триваліст|тривалістю|годин|хвилин|длительност|время\s+под|часов|минут|duration|time\s+under|time\s+spent|hours?|minutes?|czas\s+pod|czas\s+trwania|godzin|doba\s+trvání|délk|hodin|dauer|stunden|durée|heures|duración|horas)/iu.test(q);
 const count=/(?:кількіст|кількістю|кількість|число\s+тривог|скільки\s+(?:повітряних\s+)?тривог|частіш|найчаст|частот|(?:найбільше|найменше|більше|менше)\s+(?:повітряних\s+)?тривог|количеств|сколько\s+(?:воздушных\s+)?тревог|число\s+тревог|частот|(?:больше|меньше)\s+(?:всего\s+)?(?:воздушных\s+)?тревог|(?:alert\s+count|count\s+of|number\s+of|how\s+many|more\s+alerts|most\s+alerts|fewer\s+alerts|fewest\s+alerts|frequen)|liczb|ile\s+alarm|najwięcej\s+alarm|najmniej\s+alarm|počet|kolik\s+poplach|nejvíce\s+poplach|anzahl|wie\s+viele|meisten\s+luftalarm|nombre|combien|plus\s+d[’']alert|cantidad|cuántas?\s+alert|más\s+alert)/iu.test(q);
 return duration&&count?'both':duration?'seconds':count?'count':null;
}
const CLARIFICATION_COPY={
 city:['Для якого міста? Наприклад, Київ.','Which city? For example, Kyiv.','Наприклад, Київ','For example, Kyiv'],
 cities:['Які два міста потрібно порівняти? Наприклад, Київ і Львів.','Which two cities should be compared? For example, Kyiv and Lviv.','Наприклад, Київ і Львів','For example, Kyiv and Lviv'],
 other_city:['З яким містом порівняти?','Which other city should be compared?','Наприклад, Львів','For example, Lviv'],
 metric:['За яким показником: кількістю тривог чи часом під тривогою?','Which metric: alert count or time under alert?','Наприклад, за кількістю тривог','For example, alert count'],
 period:['За який період? Наприклад, листопад 2026 або минулий місяць.','Which period? For example, November 2026 or last month.','Наприклад, листопад 2026','For example, November 2026']
};
export function formatClarification(field,lang='uk',placeholder=false){
 const copy=CLARIFICATION_COPY[field];
 if(!CLARIFICATION_FIELDS.includes(field)||!copy)throw Error('invalid_plan');
 return copy[(placeholder?2:0)+(lang==='en'?1:0)];
}
export function makeClarificationContext(question,field,rounds=0,now=Date.now()){
 if(!CLARIFICATION_FIELDS.includes(field)||!Number.isInteger(rounds)||rounds<0||rounds>=MAX_CLARIFICATION_ROUNDS)return null;
 return {question,field,rounds,expiresAt:now+CLARIFICATION_TTL};
}
export function resolveClarificationInput(input,pending,now=Date.now()){
 const text=String(input||'').trim();
 const fresh={question:text,rounds:0,followup:false,tooLong:text.length>500};
 if(!pending||now>=pending.expiresAt||pending.rounds>=MAX_CLARIFICATION_ROUNDS||text.length>120)return fresh;
 // An independently phrased question starts a new conversation; the explicit
 // New question control and examples do so even for short fragments.
 const startsQuestion=/^(?:[¿¡]\s*)?(?:скільки|коли|чому|наскільки|де|чи|яке|який|яка|які|у\s+який|в\s+який|порівняй|порівняйте|сколько|когда|где|какой|сравни|what|when|where|which|how|why|compare|ile|kiedy|gdzie|który|porównaj|kdy|kolik|kde|který|wann|wo|welch|wie|vergleiche|quand|où|quel|combien|comparez|cuándo|dónde|qué|cuánt|compara)(?![\p{L}])/iu.test(text);
 const simpleCity=['city','cities','other_city'].includes(pending.field)&&detectedCities(text).length&&text.length<=65&&!startsQuestion;
 const simpleMetric=pending.field==='metric'&&metricHint(text)&&!detectedCities(text).length&&text.length<=45;
 if((startsQuestion||/[?？]/u.test(text))&&!simpleMetric&&!simpleCity)return fresh;
 if(!text)return fresh;
 const question=pending.question+'\n[Clarification: '+pending.field+'] '+text;
 return {question,rounds:pending.rounds+1,followup:true,tooLong:question.length>500};
}

