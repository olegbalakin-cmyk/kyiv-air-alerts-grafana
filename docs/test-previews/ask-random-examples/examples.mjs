const october={from:'2026-10-01',to:'2026-10-31'},november={from:'2026-11-01',to:'2026-11-30'};
export const EXAMPLES=[
 {id:'count',uk:'Скільки повітряних тривог почалося в Києві у жовтні 2026 року?',en:'How many air raid alerts started in Kyiv in October 2026?',plan:{op:'total',city:'kyiv',metric:'count',...october}},
 {id:'clear-day',uk:'Коли у Києві востаннє був день без тривог?',en:'When was the last day without air raid alerts in Kyiv?',plan:{op:'last_clear_day',city:'kyiv'}},
 {id:'duration',uk:'Скільки часу Харків провів під тривогою в листопаді 2026 року?',en:'How much time did Kharkiv spend under air raid alerts in November 2026?',plan:{op:'total',city:'kharkiv',metric:'seconds',...november}},
 {id:'comparison',uk:'Порівняй кількість початків тривог у Львові й Одесі за жовтень 2026 року.',en:'Compare the number of air raid alert starts in Lviv and Odesa in October 2026.',plan:{op:'compare',city:'lviv',metric:'count',...october,other_city:'odesa',other_from:october.from,other_to:october.to}},
 {id:'rank',uk:'У якому з усіх 23 міст у листопаді 2026 року було найбільше часу під тривогою?',en:'Which of all 23 cities spent the most time under air raid alerts in November 2026?',plan:{op:'rank',city:'all',metric:'seconds',direction:'max',...november}},
 {id:'extreme-day',uk:'У який день жовтня 2026 року у Дніпрі почалося найбільше тривог?',en:'On which day in October 2026 did the most air raid alerts start in Dnipro?',plan:{op:'extreme_day',city:'dnipro',metric:'count',direction:'max',...october}},
 {id:'longest-alert',uk:'Якою була найдовша тривога в Києві з початку спостережень?',en:'How long was the longest single air raid alert in Kyiv since records began?',plan:{op:'longest_alert',city:'kyiv'}},
 {id:'clear-weekend',uk:'Коли в Києві востаннє були вихідні без тривог?',en:'When was the last alert-free weekend in Kyiv?',plan:{op:'last_clear_weekend',city:'kyiv'}},
 {id:'weekdays',uk:'Покажи середній час під тривогою за днями тижня у Львові за жовтень 2026 року.',en:'Show the average daily time under air raid alerts by weekday in Lviv in October 2026.',plan:{op:'weekday_average',city:'lviv',metric:'seconds',...october}},
 {id:'penultimate',uk:'Коли у Дніпрі був передостанній день без тривог?',en:'When was the second-to-last alert-free day in Dnipro?',plan:{op:'last_clear_day',city:'dnipro',ordinal:2}}
];
export function pickTwo(pool,random=Math.random){
 if(pool.length<2)throw new Error('need two examples');
 const first=Math.floor(random()*pool.length);
 const slot=Math.floor(random()*(pool.length-1));
 const second=slot>=first?slot+1:slot;
 return [pool[first],pool[second]];
}
