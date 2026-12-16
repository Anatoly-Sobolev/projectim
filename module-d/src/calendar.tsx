import {useState,useMemo, useEffect} from 'react'
import {ArrowRight,ChevronLeft, ChevronRight, Clock3, MapPin, Search,SlidersHorizontal, CalendarDays, Trophy, X, Users,Plus} from 'lucide-react'
import {eventNumber,planLabel,emptyFilter,Filter,Item,Company,State,select,asLocal,toDate,dateText,omskTime} from './model'
import {Top,Modal,Empty} from './ui'

const unique=(v:string[])=>[...new Set(v)].sort((a,b)=>a.localeCompare(b,'ru'))
const mon=(s:string)=>toDate(s).toLocaleDateString('ru-RU',{month:'short'}).replace('.','')
const dayName=(s:string)=>toDate(s).toLocaleDateString('ru-RU',{weekday:'short'})
const monthName=(s:string)=>toDate(s).toLocaleDateString('ru-RU',{month:'long',year:'numeric'}).replace(' г.','')
const num=(n:number)=>String(n).padStart(2,'0')
const iso=(d:Date)=>d.getFullYear()+'-'+num(d.getMonth()+1)+'-'+num(d.getDate())
function Month({s,choose,selected,focus}:{focus:string;s:State;choose:(d:string)=>void;selected:string}){
 const [first,set]=useState((selected||focus).slice(0,7)+'-01')
 useEffect(()=>{set((selected||focus).slice(0,7)+'-01')},[selected,focus])
 const dt=toDate(first),offset=(dt.getDay()+6)%7
 const change=(n:number)=>set(iso(new Date(dt.getFullYear(),dt.getMonth()+n,1)))
 const dates=Array.from({length:Math.ceil((offset+new Date(dt.getFullYear(),dt.getMonth()+1,0).getDate())/7)*7},(_,i)=>iso(new Date(dt.getFullYear(),dt.getMonth(),i-offset+1)))
 return <div className="month pane">
  <header><b>{monthName(first)}</b><div><button className="icon" aria-label="Предыдущий месяц" onClick={()=>change(-1)}><ChevronLeft/></button><button className="icon" aria-label="Следующий месяц" onClick={()=>change(1)}><ChevronRight/></button></div></header>
  <div className="days">{['Пн','Вт','Ср','Чт','Пт','Сб','Вс'].map(d=><span key={d}>{d}</span>)}
   {dates.map(d=>{const amount=s.events.filter(e=>e.status==='published'&&e.start<=d&&e.end>=d).length
   return <button key={d} title={dateText(d,true)+' · '+amount} aria-label={dateText(d,true)+' · событий '+amount}
     className={[d===s.today?'today':'',d===selected?'picked':'',amount?'hasEvents':'',d.slice(0,7)!==first.slice(0,7)?'outside':''].join(' ')}
     onClick={()=>choose(d)}>{Number(d.slice(8))}</button>})}
  </div>
  <div className="apart"><small><i className="point"/> Есть события</small><button className="textBtn" onClick={()=>{set(s.today.slice(0,7)+'-01');choose('')}}>К ближайшим</button></div>
 </div>
}

function Filters({events,f,done,cancel}:{events:Item[];f:Filter;done:(x:Filter)=>void;cancel:()=>void}){
 const [v,set]=useState(f)
 const field=(k:keyof Filter,label:string,type='text',list?:string[])=><label>{label}
 {list?<select value={String(v[k])} onChange={e=>set({...v,[k]:e.target.value})}><option value="">Все</option>{unique(list).map(x=><option key={x}>{x}</option>)}</select>:
 <input type={type} value={String(v[k])} onChange={e=>set({...v,[k]:e.target.value})}/>}</label>
 return <Modal title="Фильтры календаря" close={cancel}><form onSubmit={e=>{e.preventDefault();done(v)}}>
 <div className="sides">{field('from','Начало периода','date')}{field('to','Конец периода','date')}</div>
 {v.from&&v.to&&v.from>v.to&&<p className="error">Конец периода раньше начала</p>}
 {field('audience','Участники','',events.flatMap(e=>e.audience))}
 {field('kind','Формат','',events.map(e=>e.kind))}
 {field('org','Ответственные за реализацию','',events.map(e=>e.organizer))}
 <div className="sides short">{field('num','№ п/п','number')}{field('title','Наименование')}</div>
 {field('description','Краткое описание')}
 <label className="check"><input type="checkbox" checked={v.top} onChange={e=>set({...v,top:e.target.checked})}/>Только организаторы из топ-10</label>
 <label className="check"><input type="checkbox" checked={v.next} onChange={e=>set({...v,next:e.target.checked,archive:false})}/>Только предстоящие старты по Омску</label>
 <label className="check"><input type="checkbox" checked={v.archive} onChange={e=>set({...v,archive:e.target.checked,next:false})}/>Включить прошедшие события</label>
 <footer><button type="button" className="secondary" onClick={()=>set(emptyFilter)}>Сбросить</button><button className="primary" disabled={!!(v.from&&v.to&&v.from>v.to)}>Применить</button></footer></form></Modal>
}
export function SearchBox({value,change,hint}:{value:string;change:(v:string)=>void;hint:string}){
 return <div className="search"><Search size={20}/><input aria-label={hint} placeholder={hint} value={value} onChange={e=>change(e.target.value)}/>{value&&<button className="icon" aria-label="Очистить поиск" onClick={()=>change('')}><X/></button>}</div>
}
import {points} from './model'
export function Calendar({s,open,company,ranking,create}:{s:State;open:(e:Item)=>void;company:(c:Company)=>void;ranking:()=>void;create:()=>void}){
 const [f,set]=useState(emptyFilter),[filters,toggle]=useState(false),[month,setMonth]=useState(false),[limit,more]=useState(12)
 const companies=useMemo(()=>new Map(s.companies.map(c=>[c.inn,c])),[s])
 const [clock,setClock]=useState(omskTime())
 useEffect(()=>{const tick=setInterval(()=>setClock(omskTime()),15000);return()=>clearInterval(tick)},[])
 const results=useMemo(()=>select(s.events,companies,s.today,f,clock),[s,f,companies,clock])
 const isDay=f.to===f.from&&f.from
 const focus=results[0]?.start||s.today
 const apply=(x:Filter)=>{set(x);more(12);toggle(false)}
 const datePick=(d:string)=>{apply({...emptyFilter,from:d,to:d});setMonth(false)}
 const active=Object.entries(f).filter(([k,v])=>v&&k!=='q').length
 const audiences=['Школьники','Студенты','Специалисты']
 return <>
 <section className="hero"><div><h1>Календарь событий</h1><p>ИТ-образование в Омской области</p>
  <div className="heroActions"><SearchBox value={f.q} change={q=>apply({...f,q})} hint="Поиск по всем полям"/><button className="filter" onClick={()=>toggle(true)} aria-label="Фильтры"><SlidersHorizontal size={19}/><span>Фильтры</span>{active>0&&<b>{active}</b>}</button></div>
 </div></section>
 <div className="columns"><section>
 <div className="chips"><button className={!f.audience?'chosen':''} onClick={()=>apply({...f,audience:''})}>Все</button>
 {audiences.map(a=><button key={a} className={a===f.audience?'chosen':''} onClick={()=>apply({...f,audience:a===f.audience?'':a})}>{a}</button>)}
 <button className={'rec '+(f.top?'chosen':'')} onClick={()=>apply({...f,top:!f.top})}><Trophy size={15}/>Топ-10</button>
 {s.events.some(e=>e.status==='published'&&e.planMonth)&&<button className={f.plan?'chosen':''} onClick={()=>apply({...f,plan:!f.plan})}>Из плана</button>}</div>
 <div className="apart resultTitle"><h2>{isDay?dateText(isDay,true):active||f.q?'Найдено':'Ближайшие события'} <span className="count">{results.length}</span></h2>
 <div className="actions">{!!(active||f.q)&&<button className="textBtn" onClick={()=>apply(emptyFilter)}>Сбросить</button>}
 <button className="mobileMonth secondary" aria-label="Выбрать дату" onClick={()=>setMonth(true)}><CalendarDays size={18}/></button>
 {s.role==='moderator'&&<button className="primary" onClick={create}><Plus size={16}/> <span>Создать</span></button>}</div></div>
 {active>0&&<div className="conditions">{[!isDay&&f.from&&'с '+asLocal(f.from),!isDay&&f.to&&'по '+asLocal(f.to),f.kind,f.org,f.title,f.description,f.num&&'№ '+f.num,f.archive&&'С архивом',f.next&&'Предстоящие старты · сейчас '+clock+' в Омске',f.audience&&!audiences.includes(f.audience)&&f.audience].filter(Boolean).join(' · ')}</div>}
 {results.length===0&&<Empty>По заданным условиям событий нет.<br/><button className="textBtn" onClick={()=>apply(emptyFilter)}>Показать ближайшие</button></Empty>}
 <div className="eventList">{results.slice(0,limit).map(e=>{
 const co=companies.get(e.inn)
 return <button className={'event pane'+(co&&co.rank<=10?' recommended':'')} key={e.id} onClick={()=>open(e)}>
 <div className={'when '+(e.start===s.today?'current':'')}><b>{e.start.slice(-2)}</b><span>{mon(e.start)} · {dayName(e.start)}</span><small>{e.start===s.today?'Сегодня':e.start.slice(0,4)}</small></div>
 <div className="eventBody"><div className="tags"><span className="type">{e.kind}</span><Top co={co}/><small>№ {eventNumber(e)}</small></div>
 <h3>{e.title}</h3>
 {planLabel(e)&&<p className="planInfo">{planLabel(e)}</p>}
 <div className="meta">{e.time&&<span><Clock3/>{e.time}</span>}{e.end!==e.start&&<span>по {dateText(e.end)}</span>}{e.place&&<span><MapPin/>{e.place}</span>}<span><Users/>{e.audience.join(', ')}</span></div>
 <p className="companyName">{e.organizer}</p></div><ChevronRight className="edge"/></button>})}</div>
 {results.length>limit&&<button className="secondary full" onClick={()=>more(limit+12)}>Показать ещё · осталось {results.length-limit}</button>}
 {!(active||f.q)&&<button className="textBtn full" onClick={()=>apply({...f,archive:true})}>Включить прошедшие события</button>}
 </section>
 <aside><div className="desktopMonth"><Month s={s} focus={focus} choose={datePick} selected={isDay||''}/></div>
 <section className="leaders pane"><h3><Trophy/>Лидеры рейтинга</h3>
 {s.companies.slice(0,3).map(c=><button className="rowLink" key={c.inn} onClick={()=>company(c)}><strong>{c.rank}</strong><span>{c.short}</span><b>{points(c.score)}</b></button>)}
 <button className="textBtn" onClick={ranking}>Весь рейтинг <ArrowRight size={16}/></button></section>
 </aside></div>
 {filters&&<Filters events={s.events.filter(x=>x.status==='published')} f={f} cancel={()=>toggle(false)} done={apply}/>}
 {month&&<Modal title="Выберите день" close={()=>setMonth(false)}><Month s={s} focus={focus} choose={datePick} selected={isDay||''}/></Modal>}
 </>
}
