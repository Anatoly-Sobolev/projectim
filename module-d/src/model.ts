import type {CenterData} from './center-model'
export type Role='university'|'guest'|'partner'|'moderator'|'admin'|'coord'|'student'|'chair'|'customer'
export const roles:Record<Role,string>={university:'Вуз',guest:'Гость',partner:'Партнёр',moderator:'Модератор',admin:'Администратор',coord:'Координатор',student:'Студент',chair:'Кафедра',customer:'Компания'}
export const metrics={
 events:'Мероприятия за всё время',recent:'Мероприятия за год',days:'Дни за всё время',
 recentDays:'Дни за год',groups:'Целевые аудитории',formats:'Форматы',months:'Месяцы активности за год'
}
export type Metric=keyof typeof metrics
export type Weights=Record<Metric,number>
export const keys=Object.keys(metrics) as Metric[]
export const weightValue=(raw:string)=>Math.min(100,Math.max(0,Math.round(Number(raw)||0)))
export type Company={name:string;short:string;inn:string;ogrn:string;score:number;rank:number;metrics:Weights;caseCount:number;extra:number;closed:number;interns:number;caseTitles:string[];casePoints:number;activity:number}
export type Item={id:number;planNo?:string;planMonth?:string;planPeriod?:string;title:string;kind:string;start:string;end:string;time:string;audience:string[];description:string;project?:string;
 organizer:string;inn:string;place:string;status:'pending'|'published'|'rejected';version:number;author:string;reason:string}
export type Stats={total:number;active:number;outside:number;inactive:number;duplicates:number;invalid:number}
export type State={events:Item[];companies:Company[];login:string;role:Role;weights:Weights;maxima:Weights;shared:boolean;centerOnly:boolean;shareCode?:string;denials?:{at:string;who:string;what:string}[];
 today:string;since:string;version:number;release:string;caseValue:number;bonuses:{case:number;closed:number;intern:number};center?:CenterData;scopes?:Record<string,string[]>;users?:{role:Role;login:string;revoked:boolean;scope:string;until:string;basis:string}[];audit?:{at:string;who:string;what:string}[];
 source:{sha:string;source:string;checked:string;stats:Stats;error?:string}}
export const toDate=(iso:string)=>new Date(iso+'T12:00:00')
export const dateText=(iso:string,year=false)=>toDate(iso).toLocaleDateString('ru-RU',{day:'numeric',month:'long',year:year?'numeric':undefined}).replace(' г.','')
export const period=(e:Item)=>e.start===e.end?dateText(e.start,true):dateText(e.start,e.start.slice(0,4)!==e.end.slice(0,4))+' – '+dateText(e.end,true)
const decimals=new Intl.NumberFormat('ru-RU',{minimumFractionDigits:2,maximumFractionDigits:2})
export const points=(value:number)=>decimals.format(value)
export const norm=(x:string)=>x.toLowerCase().replaceAll('ё','е').trim()
export const asLocal=(s:string)=>s.split('-').reverse().join('.')
export const emptyFilter={q:'',audience:'',kind:'',org:'',from:'',to:'',num:'',title:'',description:'',plan:false,top:false,archive:false,next:false}
export type Filter=typeof emptyFilter
export const omskTime=(ms=Date.now())=>new Date(ms+6*3600000).toISOString().slice(11,16)
export const eventNumber=(e:Item)=>e.planNo||String(e.id)
export const planLabel=(e:Item)=>[e.planMonth,e.planPeriod].filter(Boolean).join(' · ')
function audienceMatch(e:Item,value:string){
 if(!value||e.audience.includes(value))return true
 const all=norm(e.audience.join(' '))
 if(value==='Школьники')return /школьник|общеобразовательн|\d\s*кл\./.test(all)
 if(value==='Студенты')return /студент|обучающиеся поо|профессиональных образовательных/.test(all)
 if(value==='Специалисты')return /учителя|преподавател|специалист/.test(all)
 return false
}
export function select(items:Item[], companies:Map<string,Company>, today:string, f:Filter, time=omskTime()){
 const defaultOrder=!f.from&&!f.to&&!f.archive&&!f.q
 const startsToday=(e:Item)=>defaultOrder&&e.start===today

 const selected=items.filter(e=>{
  const c=companies.get(e.inn)
  const text=norm([eventNumber(e),planLabel(e),e.title,e.start,e.end,asLocal(e.start),asLocal(e.end),period(e),e.time,e.audience.join(' '),
   e.description,e.organizer,e.inn,c?.name,e.place,e.kind].join(' '))
  return e.status==='published' && (!f.top || (c?.rank??11)<=10)
   && (!f.num||eventNumber(e)===f.num) && audienceMatch(e,f.audience)
   && (!f.plan||!!e.planMonth)
   && (!f.kind||f.kind===e.kind) && (!f.org||f.org===e.organizer)
   && norm(e.title).includes(norm(f.title)) && norm(e.description).includes(norm(f.description))
   && norm(f.q).split(/\s+/).every(t=>text.includes(t))
   && (f.from?e.end>=f.from:f.archive||!!f.to||!!f.num||!!f.q||!!f.title||!!f.description||!!f.plan||e.end>=today)
   && (!f.to||e.start<=f.to)
   && (!f.next||e.start>today||(e.start===today&&e.time>=time))
 })
 const futureFirst=defaultOrder&&!selected.some(startsToday)
 return selected.sort((a,b)=>Number(startsToday(b))-Number(startsToday(a))||(futureFirst?Number(a.start<today)-Number(b.start<today):0)||a.start.localeCompare(b.start)||a.time.localeCompare(b.time)||a.id-b.id)
}
