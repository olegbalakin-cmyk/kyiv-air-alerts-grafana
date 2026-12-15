// Normalize only recognized calendar/rank cues; the original question still
// goes to the model. This is shared by the Worker and browser validators.
// The lexicon is deliberately bounded, not a general translation system.
const HINT_ALIASES = [
 // Specific ordinal phrases must precede shorter word substitutions.
 ['third-to-last','предпредпоследн\\p{L}*|przedprzedostatn\\p{L}*|předpředposledn\\p{L}*|drittletzt\\p{L}*|antépénultième\\p{L}*|antepenúltim\\p{L}*'],
 ['second-to-last','предпоследн\\p{L}*|przedostatn\\p{L}*|předposledn\\p{L}*|vorletzt\\p{L}*|avant[- ]dern(?:ier|ière)s?|pénultième\\p{L}*|penúltim\\p{L}*'],
 ['oldest','сам\\p{L}*\\s+(?:перв\\p{L}*|ранн\\p{L}*|давн\\p{L}*)|najwcześniejsz\\p{L}*|najstarsz\\p{L}*|nejstarš\\p{L}*|nejranějš\\p{L}*|frühest\\p{L}*|ältest\\p{L}*|le plus ancien|la plus ancienne|más antigu\\p{L}*'],
 ['first','перв(?:ый|ая|ое|ые|ого|ой|ых|ую)|pierwsz\\p{L}*|prvn\\p{L}*|erst(?:e|en|er|es|em)|premi(?:er|ère)s?|primer(?:o|a|os|as)?'],
 ['second','втор(?:ой|ая|ое|ые|ого|ых|ую)|drug\\p{L}*|druh(?:ý|á|é|ého|ém|ou|é)|zweit(?:e|en|er|es|em)|deuxième|segund\\p{L}*'],
 ['third','трет(?:ий|ья|ье|ьи|ьего|ьей|ьих|ью)|trzec\\p{L}*|třet\\p{L}*|dritt(?:e|en|er|es|em)|troisième|tercer(?:o|a|os|as)?'],
 ['fourth','четв[её]рт\\p{L}*|czwart\\p{L}*|čtvrt\\p{L}*|viert(?:e|en|er|es|em)|quatrième|cuart\\p{L}*'],
 ['from the end','с конца|от конца|od końca|od konce|von hinten|vom ende|à partir de la fin|depuis la fin|desde el final|por la cola'],
 ['most recent','сам\\p{L}*\\s+недавн\\p{L}*|najświeższ\\p{L}*|nejnovějš\\p{L}*|zuletzt|jüngst\\p{L}*|les? plus récent\\p{L}*|la plus récente|más reciente\\p{L}*'],
 ['last two days','(?:два|две|три|четыре|пять)\\s+последн\\p{L}*\\s+(?:дн\\p{L}*|сут\\p{L}*)|(?:dwa|trzy|cztery|pięć)\\s+ostatni\\p{L}*\\s+dn\\p{L}*|posledn\\p{L}*\\s+(?:dva|tři|čtyři|pět)\\s+d\\p{L}*|letzten\\s+(?:zwei|drei|vier|fünf)\\s+tage|(?:deux|trois|quatre|cinq)\\s+derniers\\s+jours|(?:dos|tres|cuatro|cinco)\\s+últimos\\s+días'],
 // Relative periods. Do not equate rolling 30 days with a calendar month.
 ['through yesterday','до вчера|по вчерашний день|do wczoraj|do včerejška|bis gestern|jusqu[’\\x27]à hier|hasta ayer'],
 ['this year','в этом году|в текущем году|этот год|текущего года|w tym roku|bieżąc\\p{L}* roku|letos|v tomto roce|tento rok|dieses jahr|in diesem jahr|laufenden jahr|cette année|année en cours|este año|año en curso'],
 ['last year','в прошлом году|прошлого года|прошлый год|w zeszłym roku|w ubiegłym roku|poprzedni\\p{L}* rok\\p{L}*|loni|minul\\p{L}* rok\\p{L}*|v minulém roce|letztes jahr|im letzten jahr|vorigen jahr|l[’\\x27]année dernière|année dernière|el año pasado|año anterior'],
 ['this month','в этом месяце|этого месяца|текущего месяца|этот месяц|текущий месяц|w tym miesiącu|bieżąc\\p{L}* miesiąc\\p{L}*|tento měsíc|v tomto měsíci|diesen monat|dieser monat|in diesem monat|laufenden monat|ce mois[- ]ci|ce mois|mois en cours|este mes|mes actual|mes en curso'],
 ['last month','в прошлом месяце|за прошлый месяц|прошлого месяца|прошлый месяц|предыдущего месяца|предыдущий месяц|w zeszłym miesiącu|w ubiegłym miesiącu|poprzedni\\p{L}* miesiąc\\p{L}*|minulý měsíc|minulého měsíce|v minulém měsíci|minulém měsíci|letzten monat|letzter monat|im letzten monat|vorigen monat|le mois dernier|mois dernier|mois précédent|el mes pasado|mes pasado|mes anterior'],
 ['last week','на прошлой неделе|прошлой недели|прошлую неделю|прошлая неделя|w zeszłym tygodniu|w ubiegłym tygodniu|poprzedni\\p{L}* tydzień|minulý týden|minulého týdne|v minulém týdnu|letzte woche|letzten woche|la semaine dernière|semaine dernière|semaine précédente|la semana pasada|semana pasada|semana anterior'],
 ['yesterday','вчера|вчерашн\\p{L}*|wczoraj|včera|gestern|hier|ayer'],
 ['today','сегодня|dzisiaj|dziś|dnes|heute|aujourd[’\\x27]hui|hoy'],
 ['tomorrow','завтра|jutro|zítra|morgen|demain|mañana'],
 ['next month','в следующем месяце|следующ\\p{L}* месяц\\p{L}*|w przyszłym miesiącu|następn\\p{L}* miesiąc\\p{L}*|příšt\\p{L}* měsíc\\p{L}*|v příštím měsíci|nächsten monat|nächster monat|mois prochain|próximo mes|mes que viene'],
 ['forecast','прогноз\\p{L}*|prognoz\\p{L}*|předpověď|prognose\\p{L}*|prévision\\p{L}*|pronóstico\\p{L}*'],
 // Alert-free phrases must be normalized before day/weekend nouns.
 ['without alerts','без\\s+(?:един\\p{L}*\\s+|каких-либо\\s+|воздушн\\p{L}*\\s+)*тревог\\p{L}*|bez\\s+(?:żadn\\p{L}*\\s+|lotnicz\\p{L}*\\s+)*alarm\\p{L}*(?:\\s+lotnicz\\p{L}*)?|bez\\s+(?:jakýchkoli\\s+|leteck\\p{L}*\\s+)*(?:poplach\\p{L}*|alarm\\p{L}*)|ohne\\s+(?:jeglich\\p{L}*\\s+|einen?\\s+)*(?:luftalarm\\p{L}*|alarme?\\p{L}*)|(?:luftalarm|alarm)frei\\p{L}*|sans\\s+(?:aucun\\p{L}*\\s+|la moindre\\s+)?(?:alerte\\p{L}*|alarme\\p{L}*)(?:\\s+aérien\\p{L}*)?|sin\\s+(?:ningun\\p{L}*\\s+)?(?:alerta\\p{L}*|alarma\\p{L}*)(?:\\s+aérea\\p{L}*)?'],
 ['weekend','выходн\\p{L}*|weekend\\p{L}*|víkend\\p{L}*|wochenend\\p{L}*|week[- ]end\\p{L}*|fin(?:es)? de semana'],
 ['day','день|дня|дней|дни|сутки|суток|dzień|dnia|dni|den|dne|dny|dnů|tag|tage|tagen|tages|jour|jours|día|días'],
 // Common month names and grammatical cases; shared spellings map identically.
 ['january','январ\\p{L}*|stycze\\p{L}*|styczni\\p{L}*|leden|ledna|lednu|januar\\p{L}*|janvier|enero'],
 ['february','феврал\\p{L}*|luty|lutego|lutym|únor\\p{L}*|februar\\p{L}*|février|febrero'],
 ['march','март\\p{L}*|marzec|marca|marcu|březen|března|březnu|märz|mars|marzo'],
 ['april','апрел\\p{L}*|kwiecień|kwietni\\p{L}*|duben|dubna|dubnu|april\\p{L}*|avril|abril'],
 ['may','май|мая|мае|maja|maju|květen|května|květnu|mai|mayo'],
 ['june','июн\\p{L}*|czerwiec|czerwca|czerwcu|červen|června|červnu|juni|juin|junio'],
 ['july','июл\\p{L}*|lipiec|lipca|lipcu|červenec|července|červenci|juli|juillet|julio'],
 ['august','август\\p{L}*|sierpień|sierpni\\p{L}*|srpen|srpna|srpnu|august\\p{L}*|août|agosto'],
 ['september','сентябр\\p{L}*|wrzesień|wrześni\\p{L}*|září|september\\p{L}*|septembre|septiembre|setiembre'],
 ['october','октябр\\p{L}*|październik\\p{L}*|říjen|října|říjnu|oktober\\p{L}*|octobre|octubre'],
 ['november','ноябр\\p{L}*|listopad\\p{L}*|november\\p{L}*|novembre|noviembre'],
 ['december','декабр\\p{L}*|grudzień|grudni\\p{L}*|prosinec|prosince|prosinci|dezember\\p{L}*|décembre|diciembre']
];
const HINT_RULES=HINT_ALIASES.map(([word,forms])=>[word,new RegExp('(?<![\\p{L}\\p{N}])(?:'+forms+')(?![\\p{L}\\p{N}])','giu')]);
const HINT_MONTH='(?:january|february|march|april|may|june|july|august|september|october|november|december)';
export function normalizeQueryHints(question){
 let q=String(question||'').normalize('NFC').replace(/[’‘ʼ]/g,"'");
 // "third-to-last" and "second-to-last" emitted by the rules are
 // consumed by the existing rank guard. Keep the underlying text intact.
 for(const [word,re] of HINT_RULES)q=q.replace(re,word);
 // French/Spanish prepositions between date parts and Central European
 // day-dot notation. Retain the day so it cannot become a whole month.
 q=q.replace(new RegExp('(\\b\\d{1,2})\\s*(?:\\.\\s*|de\\s+)('+HINT_MONTH+')\\b','giu'),'$1 $2')
    .replace(new RegExp('('+HINT_MONTH+')\\s+de\\s+(20\\d{2})\\b','giu'),'$1 $2');
 // The rank parser recognizes numeric positions from the end.
 q=q.replace(/(\b\d{1,3})\.\s+from the end\b/giu,'$1 from the end');
 return q;
}
