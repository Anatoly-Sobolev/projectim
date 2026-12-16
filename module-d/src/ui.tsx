import {useEffect,useRef,type ReactNode} from 'react'
import {X, Trophy, ChevronRight, CalendarDays, MapPin, Clock3, Users, Building2, CircleCheck} from 'lucide-react'
import {Item,Company,eventNumber,planLabel,period,State,points,metrics,keys} from './model'

export function Modal({title,close,children}:{title:string;close:()=>void;children:ReactNode}){
 const ref=useRef<HTMLDialogElement>(null)
 useEffect(()=>{const el=ref.current!;el.showModal();return ()=>el.close()},[])
 return <dialog ref={ref} aria-label={title} onCancel={e=>{e.preventDefault();close()}} onClick={e=>{if(e.target===ref.current)close()}}>
  <article><header><h2>{title}</h2><button className="icon" aria-label="Закрыть" onClick={close}><X/></button></header>{children}</article>
 </dialog>
}
export function Top({co}:{co?:Company}){
 return co && co.rank<=10?<span className="top"><Trophy size={14}/>Топ-10</span>:null
}
export function Empty({children}:{children:ReactNode}){return <div className="empty">{children}</div>}
export function Note({children}:{children:ReactNode}){return <div className="note">{children}</div>}
export function CompanyInfo({co,s,open}:{co:Company;s:State;open:(e:Item)=>void}){
 const upcoming=s.events.filter(e=>e.status==='published'&&e.inn===co.inn).sort((a,b)=>a.start.localeCompare(b.start))
 const sum=keys.reduce((n,k)=>n+s.weights[k],0)
 return <>
 <p className="kicker">№ {co.rank} в рейтинге <Top co={co}/></p>
 <h3>{co.short}</h3>
 <div className="profileStats"><span><b>{points(co.score)}</b>Баллы</span><span><b>{co.closed}</b>Принятые работы</span><span><b>{co.interns}</b>Стажировки</span></div>
 <h3>Принятые кейсы · {co.caseCount}</h3>
 {co.caseTitles.map(t=><div key={t} className="metric">{t}</div>)}
 {!co.caseCount&&<p>Пока нет принятых кейсов.</p>}
 <details className="companyDetails"><summary>Расчёт баллов и реквизиты</summary>
 <p className="muted small">{co.name}</p><p className="small">ИНН {co.inn} {co.ogrn&&' · ОГРН '+co.ogrn}</p>
 <p className="verified"><CircleCheck size={16}/> Аккредитация действует по данным среза</p>
 <div className="apart metric"><span>Одобренные кейсы · {co.caseCount}</span><b>+{co.casePoints}</b></div>
 <div className="apart metric"><span>Принятые результаты · {co.closed}</span><b>+{s.bonuses.closed*co.closed}</b></div>
 <div className="apart metric"><span>Стажировки · {co.interns}</span><b>+{s.bonuses.intern*co.interns}</b></div>
 <h3 className="apart">Мероприятия <b>{points(co.activity)} / 100</b></h3>
 <div className="formula"><div><span>Показатель</span><span>Знач. / макс.</span><span>Вес</span><span>Баллы</span></div>
 {keys.map(k=><div key={k}><span>{metrics[k]}</span><span>{co.metrics[k]} / {s.maxima[k]}</span><span>{s.weights[k]}</span><b>{points(100*s.weights[k]*co.metrics[k]/(s.maxima[k]||1)/sum)}</b></div>)}</div>
 <p className="small muted">События и кейсы учебные. Итог округляется после сложения. В расчёт входят только опубликованные события, которые уже начались.</p>
 </details>
 <h3>Мероприятия организации</h3>
 {upcoming.length===0&&<p>Пока нет опубликованных событий.</p>}
 {upcoming.map(e=><button key={e.id} className="rowLink" onClick={()=>open(e)}><span>{e.title}<small>{period(e)}</small></span><ChevronRight/></button>)}
 </>
}
export function Detail({event:e,co,open,edit}:{event:Item;co?:Company;open:(c:Company)=>void;edit?:()=>void}){
 return <><div className="tags"><span className="badge">{e.kind}</span><Top co={co}/><small>№ {eventNumber(e)} · версия {e.version}</small></div>
 <h3 className="detailTitle">{e.title}</h3>
 {planLabel(e)&&<p className="planInfo">Сроки по плану · {planLabel(e)}</p>}
 <div className="facts">
 <div><CalendarDays/>{period(e)}</div>
 {e.time&&<div><Clock3/>{e.time} по Омску (UTC+6)</div>}
 {e.place&&<div><MapPin/>{e.place}</div>}
 <div><Users/>{e.audience.join(', ')}</div>
 </div>
 <h4>Краткое описание</h4><p>{e.description}</p>
 <h4>Ответственные за реализацию</h4>
 {co?<button className="rowLink orgLink" onClick={()=>open(co)}><Building2/><span>{e.organizer}<small>ИНН {co.inn} · № {co.rank} в рейтинге</small></span><ChevronRight/></button>:<p>{e.organizer}{e.inn?' · ИНН '+e.inn:''}</p>}
 {edit&&<button className="primary full" onClick={edit}>Редактировать мероприятие</button>}
 </>
}
