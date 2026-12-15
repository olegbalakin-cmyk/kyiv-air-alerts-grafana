// A date-free weekday comparison uses the full verified history of the city.
// For unfamiliar language/ambiguous period or any partial date, fail closed.
const WEEKDAY_QUESTION=/(?<![\p{L}])(?:день|дня|дні|днів|днями|днях|днем|дню)\s+(?:\p{L}+\s+)?(?:тижн|недел)\p{L}*|day(?:s)?\s+of\s+(?:the\s+)?week|weekdays?|dzień\s+tygodnia|dni\s+tygodnia|den\s+(?:v\s+)?týdnu|dny\s+(?:v\s+)?týdnu|wochentag\p{L}*|jours?\s+de\s+la\s+semaine|días?\s+de\s+la\s+semana/iu;
const FULL_HISTORY=/(?<![\p{L}])(?:за\s+весь\s+час|за\s+всі\s+роки|за\s+всю\s+історію|з\s+початку\s+спостережень|за\s+все\s+время|за\s+всю\s+историю|с\s+начала\s+наблюдений|(?:across|over|for)\s+(?:the\s+)?(?:entire|full|available)\s+(?:history|period)|all[- ]time|ever|od\s+początku\s+obserwacji|od\s+začátku\s+pozorování|seit\s+beginn\s+der\s+aufzeichnungen|depuis\s+le\s+début\s+des\s+observations|desde\s+el\s+inicio\s+de\s+las\s+observaciones)(?![\p{L}])/giu;
const PERIOD_CUE=/(?:\d|\b(?:january|february|march|april|may|june|july|august|september|october|november|december|today|yesterday|tomorrow|recent|recently|since|between|before|after|during|last|previous|current|next|this|past|spring|summer|autumn|fall|winter|month|year|forecast|predict|will)\b|(?<![\p{L}])(?:січ|лют|берез|квіт|трав|черв|лип|серп|верес|жовт|листопад|груд|вчора|учора|сьогодні|завтра|минул|попередн|останн|цього|цей|поточн|наступн|протягом|упродовж|після|перед|відтоді|нещодавно|нещодавн|від\s+початку|з\s+початку|місяц|року|років|рік|влітку|взимку|восени|навесні|літн|зимов|осінн|веснян|прогноз|буде|будуть|месяц|год|недавн|прошл|после|перед|весной|летом|осенью|зимой|за\s+(?:тижн|декілька|кілька|більше|менше)|(?:od|po|przed|w\s+ciągu|przez|během|před|po|seit|nach|vor|während|depuis|avant|après|pendant|durante|desde|antes|después)\s+)\p{L}*)/iu;
export function guardWeekdayRange(plan,question,asOf){
 if(plan.op!=='weekday_average')return plan;
 const raw=String(question||'').normalize('NFC');
 const normalized=normalizeQueryHints(raw).replace(FULL_HISTORY,' ');
 // Calendar hints are checked before permitting the all-history default.
 const hasPeriod=calendarPeriods(raw,asOf).length>0||PERIOD_CUE.test(normalized);
 if(WEEKDAY_QUESTION.test(raw)&&!hasPeriod){
  const {from,to,...p}=plan;return p;
 }
 if(plan.from===undefined||plan.to===undefined)throw Error('weekday_period_required');
 return plan;
}
