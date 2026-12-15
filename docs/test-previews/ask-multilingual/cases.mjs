// Public synthetic test prompts only. Frozen Kyiv-local date: 2026-12-15.
const total=(from,to,city='kyiv',metric='count')=>({op:'total',city,metric,from,to});
const clear=(ordinal,op='last_clear_day')=>({op,city:'kyiv',ordinal});
export const DATE='2026-12-15';
export const CASES=[
 ['uk','Коли був передостанній день в Києві без тривог?',clear(2)],
 ['en','How many alerts in Kyiv this month?',total('2026-12-01','2026-12-14')],
 ['pl','Kiedy był przedostatni dzień bez alarmów lotniczych w Kijowie?',clear(2)],
 ['pl','Ile alarmów lotniczych rozpoczęło się w Kijowie w grudniu 2026 roku?',total('2026-12-01','2026-12-14')],
 ['cs','Kdy byl předposlední den bez leteckého poplachu v Kyjevě?',clear(2)],
 ['cs','Kolik leteckých poplachů začalo v Kyjevě minulý týden?',total('2026-12-07','2026-12-13')],
 ['de','Wann war der drittletzte Tag ohne Luftalarm in Kiew?',clear(3)],
 ['de','Wie viele Luftalarme begannen in Kiew im letzten Monat?',total('2026-11-01','2026-11-30')],
 ['fr','Quand était l’avant-dernier week-end sans alerte aérienne à Kyiv ?',clear(2,'last_clear_weekend')],
 ['fr','Combien d’alertes aériennes ont commencé à Kyiv hier ?',total('2026-12-14','2026-12-14')],
 ['es','¿Cuándo fue el antepenúltimo día sin alertas aéreas en Kiev?',clear(3)],
 ['es','¿Cuántas alertas aéreas comenzaron en Kiev en diciembre de 2026?',total('2026-12-01','2026-12-14')],
 ['ru','Когда был предпоследний день без воздушных тревог в Киеве?',clear(2)],
 ['ru','Сколько воздушных тревог началось в Киеве вчера?',total('2026-12-14','2026-12-14')]
];
