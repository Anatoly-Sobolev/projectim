import {useState,type ReactNode} from 'react'
import {ArrowRight,ArrowUpRight,BookOpen,CalendarDays,ChartNoAxesColumn,Check,ChevronRight,Clock3,Download,FileText,FolderOpen,GraduationCap,Landmark,Plus,Users,Building2,Send,BriefcaseBusiness,ClipboardCheck} from 'lucide-react'
import {Note,Empty} from './ui'
import {SearchBox} from './calendar'
import {roles,norm,points,type Company,dateText,asLocal,type State,type Role,type Item} from './model'
import {type Change,downloadFile} from './work'
import type {Material} from './center-model'
import {CenterForm,RosterImport} from './center-forms'
import {last,desc,dt,type Group,type CenterData,type Project,type Member,type Doc,type Section,type FormName,type FormInfo} from './center-model'
import './center.css'
import {ProjectBrief,Campus,Gallery,Stats,CompanyDecision,ReviewQueue,Placements} from './campus'
import {Student} from './student'
import {Documents,CaseList,Tabs} from './connections'

type SelectRole='university'|'coord'|'student'|'chair'|'customer'
const roleCards=[
 ['student','Студент','Проекты, кураторы, сертификаты и портфолио',GraduationCap],
 ['chair','Кафедра','Отправить документы, проверить группу и скачать ведомость',Landmark],
 ['customer','Компания','Кейсы, приёмка работ и предложения стажировок',BriefcaseBusiness],
 ['university','Университет','Кафедры, компании и ход практики по группам',BookOpen]
] as const
const sections=[['home','Обзор',FolderOpen],['cases','Кейсы',BriefcaseBusiness],['groups','Организации',Landmark],['import','Импорт',FileText],['project','Проекты',BriefcaseBusiness],['people','Студенты',Users],['documents','Документы',FileText],['sheet','Ведомости',ClipboardCheck],['stats','Аналитика',ChartNoAxesColumn]] as const
type Prompt=(name:FormName,more?:Partial<FormInfo>)=>void
type Base={p:CenterData;prompt:Prompt;change:Change}
export function Entrance({s,enter,open,calendar,rank,inspect}:{s:State;inspect:(c:Company)=>void;enter:(role:SelectRole)=>void;open:(e:Item)=>void;calendar:()=>void;rank:()=>void}){
 const defense=s.events.find(e=>e.project==='П01')
 const near=s.events.filter(e=>e.status==='published'&&e.start>=s.today).sort((a,b)=>a.start.localeCompare(b.start)||a.time.localeCompare(b.time))[0]
 return <div className="crm startPage">
 <section className="cityCover"><div>
 <h1>Проекты и практика<br/>в Омске</h1>
 <p>Компании предлагают задачи, студенты решают их в командах, а кафедры следят за практикой и получают результаты.</p>
 <button className="lightAction" onClick={()=>document.getElementById('tour')?.scrollIntoView({behavior:'smooth'})}><BookOpen size={17}/>Как работает центр</button>
 </div></section>
 <div className="chooseHead apart"><h2>{s.shared?'Вход в центр':'Выберите кабинет'}</h2>
 <button className="textBtn" onClick={()=>enter('coord')}>Кабинет координатора <ArrowUpRight size={17}/></button></div>
 <div className="entryList">{roleCards.map(([role,name,hint,Icon])=>
 <button key={role} className={'door '+role} onClick={()=>enter(role)}><span className="doorSky"><img alt="" src={'/web/'+({student:'library',chair:'omgu',customer:'avenue',university:'omgtu'}[role])+'.svg?v=2.4'}/></span><span className="doorTop"><span className="pict"><Icon size={28}/></span><ArrowUpRight size={21}/></span><strong>{name}</strong><span>{hint}</span></button>)}</div>
 <div id="tour"><Gallery s={s} enter={enter}/></div>
 <div className="regionGrid">
 <section><div className="apart"><h2>Ближайшие события</h2><button className="textBtn" onClick={calendar}>Календарь <ArrowRight size={16}/></button></div>
 {[near,defense].filter((e,i,a):e is Item=>!!e&&a.indexOf(e)===i).map(e=><button className="rowLink localEvent" key={e.id} onClick={()=>open(e)}><time>{e.start.slice(8)}<small>{dateText(e.start).split(' ')[1].slice(0,3)}</small></time><span>{e.title}<small>{dateText(e.start,true)} · {e.time||'Весь день'} · {e.place}</small></span><ChevronRight size={17}/></button>)}</section>
 <section><div className="apart"><h2>Компании Омска</h2><button className="textBtn" onClick={rank}>Рейтинг <ArrowRight size={16}/></button></div>
 {s.companies.slice(0,3).map(c=><button className="rowLink localLeader" key={c.inn} onClick={()=>inspect(c)}><b className="standingPlace" data-rank={c.rank}>{c.rank}</b><span>{c.short}<small>Принято кейсов · {c.caseCount}</small></span><strong className="standingPoints">{points(c.score)}</strong></button>)}</section></div></div>
}

function Period({value}:{value:string}){return <>{dateText(value.slice(0,10),true)} · {value.slice(11,16)}</>}
function Attachment({file}:{file?:Material}){
 const [msg,warn]=useState('')
 if(!file)return null
 return <><button className="textBtn" onClick={()=>downloadFile('material/'+file.id,file.name).catch(e=>warn(e.message))}><Download size={15}/>{file.name} · {Math.ceil(file.size/1024)} КБ</button>
 <small>SHA-256 · {file.sha}</small>{msg&&<p className="error">{msg}</p>}</>
}
function ActionTitle({title,extra}:{title:string;extra?:ReactNode}){return <div className="apart crmTitle"><h2>{title}</h2>{extra}</div>}
function GroupSelect({groups,value,set}:{groups:Group[];value:string;set:(g:string)=>void}){
 return <div className="groupPick">{groups.map(g=><button key={g.code} className={'secondary '+(value===g.code?'chosen':'')} onClick={()=>set(g.code)}>Группа {g.code}</button>)}</div>
}
function Deliveries({project,prompt}:{project:Project;prompt?:Prompt}){
 return <section className="pane box"><ActionTitle title="Версии поставки" extra={prompt&&<button className="secondary" onClick={()=>prompt('delivery')}><Plus size={16}/>Поставка</button>}/>
 {!project.deliveries.length&&<p>Поставки пока не зарегистрированы.</p>}
 {desc(project.deliveries).map(d=><div className="crmLine" key={d.v}><div className="apart"><strong>v{d.v} · {d.title}</strong><span className={d.result==='Принято'?'badge':'pendingTag'}>{d.result}</span></div>
 <span>{d.criterion}</span><small>{d.author} · {d.source} · {dt(d.at)}</small><Attachment file={d.file}/></div>)}</section>
}
function Works({m,prompt}:{m:Member;prompt?:Prompt}){
 return <section className="pane box"><ActionTitle title="Вклад и решения" extra={prompt&&<button className="secondary" onClick={()=>prompt('work')}><Plus size={16}/>Версия работы</button>}/>
 {prompt&&m.work.length>0&&<div className="actions"><button className="primary" onClick={()=>prompt('review')}>Внести отзыв</button>
 <button className="secondary" disabled={!last(m.work).reviews.length} onClick={()=>prompt('grade')}>Решение преподавателя</button>
 <button className="textBtn" onClick={()=>prompt('request')}>Запросить отзыв</button></div>}
 {m.requests.map(r=><p className="small" key={r.v}>{r.expert} · до {dt(r.due)} · {r.done?'Отзыв получен':'Запрос зарегистрирован'}</p>)}
 {!m.work.length&&<p>Пока нет версий работы.</p>}
 {desc(m.work).map(w=><div className="crmLine" key={w.v}><h3>v{w.v} · {w.title}</h3><span><b>Контрольный пример</b> · {w.proof}</span><small>{dt(w.at)} · внёс {w.by}</small>
 <Attachment file={w.file}/>{!w.reviews.length&&<span className="pendingTag">Нужен отзыв эксперта</span>}
 {desc(w.reviews).map(r=><div className="response" key={r.v}>
 <b>{r.score} / 100 · {r.author}</b><p>{r.comment}</p><small>Отзыв v{r.v} · {r.source} · {dt(r.at)} · внёс {r.by}</small>
 {desc(w.grades).filter(g=>g.review===r.v).map(g=><p key={g.v}><strong>{g.decision}</strong> · {g.author}<small>Редакция {g.v} · {g.source} · {dt(g.at)} · внёс {g.by}</small></p>)}
 </div>)}</div>)}</section>
}
function Profile({p,m,prompt,related}:{p:CenterData;m:Member;prompt?:Prompt;related?:()=>void}){
 const info=m.projectInfo||p.projects?.find(x=>x.code===m.project)
 const practice=m.practice
 const date=m.projectInfo?.date||(info&&last(info.schedule).at)
 const archives=p.archives.filter(a=>a.uni===m.uni&&a.code===m.code)
 return <><section className="pane box cover">
 <span className="brow">Вуз {m.uni} · {m.code} · Группа {m.group} · {m.term}</span>
 <h2>{m.project} · {info?.title}</h2>
 {date&&<p><b>Защита · <Period value={date}/></b> по Омску · v{m.projectInfo?.version||last(info.schedule).v}</p>}
 <small>Загрузить работу до {dt(info?.deadline)} · {m.role} · {m.projectInfo?.size||info?.team.length} в команде</small>
 {related&&<button className="textBtn" onClick={related}>Перейти в проект <ArrowRight size={15}/></button>}
 </section><div className="crmGrid">
 <div className="crmStack"><section className="pane box"><ActionTitle title="Практика" extra={prompt&&<button className="textBtn" onClick={()=>prompt('practice')}>Изменить</button>}/>
 {practice?<><h3>{asLocal(practice.start)} — {asLocal(practice.end)}</h3><p>{practice.mentor} · {practice.basis}</p></>:<p>Сроки ещё не назначены.</p>}
 <small>Практика сохраняет свои сроки при переносе защиты.</small></section>
 <section className="pane box"><h2>История по семестрам</h2>
 {p.members.filter(x=>x.code===m.code&&x.uni===m.uni).concat(archives).map((a,i)=><div className="crmLine" key={i}><strong>{a.term} · {a.project} · Группа {a.group}</strong>{a.role}<small>{a.title||a.basis}</small></div>)}
 {!prompt&&<Note>Заметили ошибку? Обратитесь к координатору центра и укажите вуз, код студента и семестр. Подтверждать перенос защиты не нужно.</Note>}</section>
 </div><Works m={m} prompt={prompt}/></div></>
}

function Defense({p,project,change,prompt,person}:Base&{project:Project;person:(uid:string)=>void}){
 const [fault,fail]=useState(false)
 const item=last(project.schedule),q=item.queue,team=p.members.filter(m=>m.project===project.code)
 const groups=[...new Set(team.map(m=>m.group))]
 const received=q.filter(x=>x.receipt).length
 const count=(until:string)=>q.filter(x=>x.receipt&&x.receipt.slice(0,19)<until+':00').length
 const [showHistory,expand]=useState(false)
 return <><section className="pane box cover"><span className="brow">{project.order?'Заказ компании':'Учебный проект'} · Уровень {project.level} · {project.term}</span>
 <div className="apart"><h2>{project.code} · {project.title}</h2><span className="badge">{team.length} в команде</span></div>
 <p>{project.goal}</p><small>Заказчик · {project.customer} · Загрузить работу до {dt(project.deadline)}</small></section>
 <div className="crmGrid"><div className="crmStack">
 <section className="pane box"><ActionTitle title={'Защита · v'+item.v} extra={project.writable&&!item.actual&&<button className="primary" onClick={()=>prompt('move')}>Перенести защиту</button>}/>
 <h3><Period value={item.at}/></h3><p>{item.reason} · Омск, UTC+6</p>
 {item.actual?<p>Фактическое начало · {dt(item.actual)}</p>:project.writable&&<button className="textBtn" onClick={()=>prompt('actual')}>Указать фактическое начало</button>}
 <div><button className="textBtn" onClick={()=>expand(!showHistory)}>{showHistory?'Скрыть историю':'История версий'} · {project.schedule.length}</button></div>
 {showHistory&&desc(project.schedule).map(r=><div className="crmLine" key={r.v}><strong>v{r.v} · {dt(r.at)}</strong><small>{r.reason} · {r.who} · квитанций {r.queue.filter(x=>x.receipt).length} из {r.queue.length} · снято {r.queue.filter(x=>x.status==='Снято').length}</small></div>)}</section>
 <section className="pane box"><h2>Состав команды</h2><p className="muted">{groups.map(g=>g+' · '+team.filter(m=>m.group===g).length).join('   /   ')}</p>
 {team.map(m=><button key={m.uid} className="rowLink" onClick={()=>person(m.uid)}><b>{m.code}</b><span>{m.role}<small>Группа {m.group} · {m.mentor} · {m.basis}</small></span><ChevronRight size={17}/></button>)}</section>
 </div><div className="crmStack">{project.writable?<><section className="pane box">
 <ActionTitle title="Оповещения" extra={<span className="badge">{received} из {q.length}</span>}/>
 {!q.length?<p>При переносе создадим очередь только для участников проекта. Ответ студентов не требуется.</p>:<>
 <p className="small">До планового старта · {count(item.at)} из {q.length}{item.actual&&<> · До фактического · {count(item.actual)} из {q.length}</>}</p>
 {q.some(x=>x.attempts<3&&!x.receipt)&&<><button className="primary" onClick={()=>change('center/dispatch',{project:project.code,revision:item.v,failure:fault})}><Send size={15}/>{q.some(x=>x.attempts)?'Повторить отправку':'Запустить учебный канал'}</button>
 <label className="check"><input type="checkbox" checked={fault} onChange={e=>fail(e.target.checked)}/>Имитировать сбой С07 при повторах</label></>}
 {q.map(r=><div className="crmLine" key={r.uid}><div className="apart"><b>{r.code} · {r.group}</b><span className={r.receipt?'badge':'pendingTag'}>{r.status}</span></div>
 <small>Попыток · {r.attempts}{r.receipt&&' · '+dt(r.receipt)+' · '+r.via+' · '+r.basis+' · '+r.actor}</small>
 {!r.receipt&&r.attempts>=3&&<button className="textBtn" onClick={()=>prompt('reserve',{row:r})}>Внести резервную связь</button>}</div>)}
 <small>Имитатор канала. У С07 первая отправка без квитанции. Реальных сообщений нет.</small></>}
 </section><Deliveries project={project} prompt={prompt}/></>:<Note>Для переноса и поставок нужен доступ ко всем кафедрам проекта.</Note>}</div></div></>
}

function SheetView({p,g,change,prompt,person,readOnly=false}:Base&{g:Group;person:(id:string)=>void;readOnly?:boolean}){
 const sh=p.sheets[g.code],rule=last(g.rules)
 const [filter,set]=useState(false),[error,alert]=useState('')
 const docs=p.docs.filter(d=>d.group===g.code)
 async function download(d:Doc){try{await downloadFile('document/'+d.id,'sheet-'+d.id+'.xlsx')}catch(e){alert((e as Error).message)}}
 return <div className="crmGrid sheetLayout"><section className="pane box"><ActionTitle title={rule?.form||'Нет правил'} extra={<span className="badge">Готово {sh.ready} из {sh.total}</span>}/>
 {rule&&<small>Кафедра {g.dept} · v{rule.v} · до {dt(rule.due)}</small>}
 <div className="progress"><i style={{width:(sh.total?100*sh.ready/sh.total:0)+'%'}}/></div>
 <label className="check"><input type="checkbox" checked={filter} onChange={e=>set(e.target.checked)}/>Только спорные строки</label>
 {sh.rows.filter(r=>!filter||r.reason).map(r=><button key={r.uid} className="rowLink" disabled={readOnly} onClick={()=>person(r.uid)}>
 <b>{r.code}</b><span>{r.project} · работа {r.work?'v'+r.work:'—'}<small>{r.reason||r.score+' баллов · '+r.decision}</small></span>{r.reason?<Clock3 size={17}/>:<Check size={18}/>}</button>)}
 </section><div className="crmStack">{!readOnly&&<section className="pane box"><h2>Сверка версий · {sh.ready} из {sh.total}</h2>
 <p>{sh.ready<sh.total?'Для выпуска нужны все строки. Откройте студента, чтобы внести недостающее решение.':sh.verified?'Состав и редакции проверены. Можно выпускать комплект.':'Сверьте состав и актуальные версии решений.'}</p>
 <div className="actions"><button className="secondary" disabled={!sh.total} onClick={()=>change('center/verify',{group:g.code})}>Проверить комплект</button>
 <button className="primary" disabled={!sh.verified||!sh.total||sh.ready!==sh.total} onClick={()=>prompt('issue')}>Выпустить полный комплект</button></div>
 {sh.draft&&<p className="small">Сверка от {dt(sh.draft.at)} · {sh.verified?'актуальна':'нужна повторная проверка'}</p>}
 {p.full&&sh.ready<sh.total&&<button className="textBtn" onClick={()=>prompt('complete')}>Добавить недостающие решения из примера</button>}</section>}
 <section className="pane box"><h2>{readOnly?'Выпущенные ведомости':'Передача и получение'}</h2>
 {!docs.length&&<p>У группы ещё нет выпущенной ведомости.</p>}
 {error&&<p className="error">{error}</p>}
 {docs.map(d=><div className="crmLine" key={d.id}><div className="apart"><b>Комплект № {d.id}</b><span className="badge">{d.received?'Получено':'Передано'}</span></div>
 <small>{dt(d.sent)} · {d.source} · правила v{d.rule.v}</small>
 {d.file&&<small>SHA-256 · {d.file.sha}</small>}
 {d.received&&<span>{dt(d.received)} · {d.receipt}<small>Запас до срока · {(Date.parse(d.rule.due+'+06:00')-Date.parse(d.received+'+06:00'))/60000} мин</small></span>}
 <div className="actions"><button className="secondary" onClick={()=>download(d)}><Download size={16}/>Скачать XLSX</button>
 {!readOnly&&!d.received&&<button className="textBtn" onClick={()=>prompt('receive',{doc:d})}>Отметить получение</button>}</div></div>)}</section>
 </div></div>
}

function Groups({g,prompt}:{g:Group;prompt:Prompt}){
 return <section className="pane box"><ActionTitle title={'Кафедра '+g.dept+' · Группа '+g.code} extra={<button className="primary" onClick={()=>prompt('rules')}>{g.open?'Новая редакция':'Согласовать правила'}</button>}/>
 <p>Вуз {g.uni} · {g.term} · {g.open?'Поток открыт':'Черновик'}</p>
 {!g.open&&<Note>До импорта укажите форму, срок, контакт и основание согласования.</Note>}
 {desc(g.rules).map(r=><div className="crmLine" key={r.v}><h3>v{r.v} · {r.form}</h3>
 <span>Срок · {dt(r.due)} · {r.accept?'С приёмкой заказчика':'Приёмка не обязательна'}</span>
 <small>{r.contact} · {r.basis} · {r.by} · {dt(r.at)}</small></div>)}</section>
}

function Metrics({p,g,prompt}:{p:CenterData;g:Group;prompt:Prompt}){
 const a=p.metrics
 return <div className="crmGrid"><section className="pane box"><h2>Трудозатраты центра</h2>
 <strong className="bigNumber">{a.per100===null?'Нет данных':a.per100+' мин'}</strong>
 <p>На 100 записей · {a.entries} строк. В работе {a.active} мин, ожидание {a.waiting} мин. В расчёт входит только активная работа.</p>
 <button className="primary" onClick={()=>prompt('time')}>Добавить замер · Группа {g.code}</button>
 {desc(p.measurements).map((x,i)=><div className="crmLine" key={i}><b>{x.group} · {x.n} строк</b><small>Работа {x.active} мин · ожидание {x.wait} мин · {dt(x.at)}</small></div>)}</section>
 <section className="pane box"><h2>Комплекты в срок</h2>
 <strong className="bigNumber">{a.onTime===null?'Нет данных':a.onTime+' %'}</strong>
 <p>Кафедра получила до срока {a.timely} из {a.issued} выданных комплектов.</p>
 <h3>По группам</h3>{Object.entries(p.sheets).map(([k,v])=><div key={k} className="crmLine apart"><span>Группа {k}</span><b>Готово {v.ready} из {v.total}</b></div>)}</section></div>
}

function CompanyDesk({s,change,rank}:{s:State;change:Change;rank:()=>void}){
 const p=s.center!,co=s.companies.find(c=>c.inn===p.inn),[tab,set]=useState('cases')
 return <div className="crm"><section className="deskHead partnerDesk"><div><div className="deskId"><Building2 size={17}/>Кабинет компании</div><h1>{co?.short||p.orders[0]?.customer||'Моя компания'}</h1>
 <p>Предложите задачу и пригласите студентов в команду. Приёмка результата и подтверждённая стажировка добавляют баллы к рейтингу.</p></div></section>
 {co&&<button className="standings" onClick={rank}><span>Место в рейтинге <b>№ {co.rank}</b></span><span>Принято кейсов <b>{co.caseCount}</b></span><span>Завершено <b>{co.closed}</b></span><span>Стажировки <b>{co.interns}</b></span><span>Бонусы <b>+{co.casePoints+co.extra}</b></span><span>Всего баллов <b>{points(co.score)}</b></span><ArrowUpRight size={19}/></button>}
 {tab==='cases'&&p.orders.some(o=>last(o.deliveries)?.result==='На проверке')&&<button className="primary full" onClick={()=>set('orders')}>Проверить новую поставку <ChevronRight size={17}/></button>}
 <Tabs value={tab} onChange={set} tabs={[['cases','Мои кейсы',p.cases?.length],['orders','Проекты и приёмка',p.orders.length]]}/>
 <Placements s={s} change={change}/>
 {tab==='cases'?<CaseList s={s} change={change}/>:p.orders.length?p.orders.slice().reverse().map(o=><div key={o.code}><section className="pane box cover"><h2>{o.code} · {o.title}</h2><p>{o.goal}</p></section><CompanyDecision o={o} s={s} change={change}/><Deliveries project={o}/></div>):<Empty>После назначения проекта здесь появятся поставки команды.</Empty>}
 </div>
}

function Department({s,base,g,pick}:{s:State;base:Base;g:Group;pick:ReactNode}){
 const p=base.p,[tab,select]=useState('docs'),sh=p.sheets[g.code],rule=last(g.rules)
 const unread=p.exchange.filter(d=>d.group===g.code&&d.sender!=='chair'&&!d.received)
 const docs=p.docs.filter(d=>d.group===g.code)
 return <div className="crm">
 <section className="deskHead"><div><div className="deskId"><Landmark size={17}/>Вуз {g.uni} · Группа {g.code}</div>
 <h1>Кафедра {g.dept}</h1><p>Обменивайтесь документами со студентами и координатором. После проверки результатов скачайте ведомость группы.</p></div></section>
 <Stats items={[[ "Студенты",new Set(sh.rows.map(r=>r.code)).size],['Готово строк',sh.ready+' / '+sh.total],['Новые файлы',unread.length],['Срок ведомости',rule?asLocal(rule.due.slice(0,10)):'—']]}/>
 {Object.keys(p.groups).length>1&&pick}
 <Tabs value={tab} onChange={select} tabs={[[ "docs","Документы",unread.length||undefined],['sheet','Ведомость',docs.length||undefined],['people','Студенты',sh.total]]}/>
 {tab==='docs'?<div className="twoDesk"><Documents key={g.code} s={s} change={base.change} group={g.code}/>
 <section className="pane box"><div className="apart"><h2>Ведомость группы {g.code}</h2><ClipboardCheck/></div>
 <p>Готово {sh.ready} из {sh.total} строк</p><div className="progress"><i style={{width:100*sh.ready/(sh.total||1)+'%'}}/></div>
 <small>{rule?rule.form+' · срок '+dt(rule.due):'Ожидает согласования правил'}</small>
 <p>{docs.length?'Выпущено комплектов — '+docs.length:'Координатор выпустит ведомость, когда будут готовы все решения.'}</p>
 <button className="secondary full" onClick={()=>select('sheet')}>{docs.length?'Открыть и скачать':'Посмотреть готовность'} <ArrowRight size={16}/></button></section></div>:
 tab==='people'?<ReviewQueue key={g.code} s={s} change={base.change} g={g}/>:<div className="issuedView"><SheetView key={g.code} {...base} g={g} person={()=>{}} readOnly/></div>}
 </div>
}

export function Center({s,change,rank}:{s:State;change:Change;rank:()=>void}){
 const p=s.center!,groups=Object.values(p.groups||{})
 const [section,go]=useState<Section>('home'),[gc,group]=useState('А'),[pc,project]=useState('П01'),[uid,select]=useState('2:С04:П01')
 const [f,form]=useState<FormInfo>(),[q,query]=useState('')
 const g=p.groups?.[gc]||groups[0]
 const m=p.members?.find(x=>x.uid===uid)||p.members?.[0]
 const obj=p.projects?.find(x=>x.code===pc)||p.projects?.[0]
 const prompt:Prompt=(name,more)=>form({name,...more})
 const base={p,prompt,change}
 const jump=(k:Section)=>{go(k);query('');window.scrollTo(0,0)}
 const person=(code:string)=>{select(code);jump('people')}
 const passport=(code:string)=>{project(code);jump('project')}
 const pick=<GroupSelect groups={groups} value={g?.code} set={group}/>
 if(s.role==='university')return <Campus s={s}/>
 if(s.centerOnly&&s.role!=='coord')return <div className="crm issuedView">
 <Note>Режим центра · Только просмотр. Для изменений обратитесь к координатору.</Note>
 {s.role==='student'&&(m?<><select aria-label="Выбрать проект" value={m.uid} onChange={e=>select(e.target.value)}>
 {p.members.map(item=><option key={item.uid} value={item.uid}>{item.project} · {item.projectInfo.title}</option>)}</select>
 <Profile p={p} m={m}/><section className="pane box"><ProjectBrief member={m}/></section>
 <section className="pane box"><h2>Сертификаты</h2>{p.portfolio.certificates.map(c=><div key={c.id} className="crmLine">{c.title}<Attachment file={c.file}/></div>)}</section></>:<Empty>Нет назначенных проектов.</Empty>)}
 {s.role==='customer'&&(p.orders.length?p.orders.map(o=><section className="pane box" key={o.code}><h2>{o.code} · {o.title}</h2><p>{o.goal}</p><Deliveries project={o}/></section>):<Empty>Нет назначенных проектов.</Empty>)}
 {s.role==='chair'&&(g?<>{pick}<SheetView key={g.code} {...base} g={g} person={()=>{}} readOnly/></>:<Empty>Нет назначенных групп.</Empty>)}
 {p.exchange?.filter(d=>s.role!=='chair'||d.group===g?.code).map(d=><section key={d.id} className="pane box"><h3>{d.title}</h3><Attachment file={d.file}/></section>)}
 </div>
 if(s.role==='student')return <Student s={s} change={change} works={m=><Works m={m}/>}/>
 if(s.role==='customer')return <CompanyDesk s={s} change={change} rank={rank}/>
 if(!g)return <Empty>Для этого назначения нет доступных групп.</Empty>
 if(s.role==='chair')return <Department s={s} base={base} g={g} pick={pick}/>
 const pending=(p.cases?.filter(c=>c.status==='pending'||c.replies.some(r=>r.status==='invited')).length||0)+(p.internships?.filter(x=>x.status==='accepted').length||0)
 const inbox=p.exchange.filter(d=>d.sender==='chair'&&!d.received)
 const a=p.sheets[g.code],plan=obj&&last(obj.schedule)
 const found=p.members.filter(x=>norm([x.code,x.uni,x.group,x.role,x.project].join(' ')).includes(norm(q)))
 return <div className="crm"><div className="crmHeader"><h1>Проектный центр</h1><span>Учебная среда · {s.login} · Омск</span></div>
 <div className="sectionBar">{sections.filter(([k])=>p.full||k!=='cases').map(([key,title,Icon])=><button key={key} className={section===key?'current':''} onClick={()=>jump(key)}><Icon size={16}/>{title}{key==='cases'&&pending>0&&<b>{pending}</b>}{key==='documents'&&inbox.length>0&&<b>{inbox.length}</b>}</button>)}</div>
 {section==='cases'&&<><Placements s={s} change={change}/><CaseList s={s} change={change}/></>}
 {section==='documents'&&<>{pick}<Documents key={g.code} s={s} change={change} group={g.code}/></>}
 {section==='home'&&<>
 {(pending>0||inbox.length>0)&&<div className="actions attention">
 {pending>0&&<button className="secondary" onClick={()=>jump('cases')}>Кейсы и приглашения · {pending}<ChevronRight size={16}/></button>}
 {inbox.length>0&&<button className="secondary" onClick={()=>{group(inbox[0].group);jump('documents')}}>Входящие документы · {inbox.length}<ChevronRight size={16}/></button>}</div>}
 {obj&&plan&&<section className="hero gateway console"><div><span className="brow">{obj.code} · {obj.term} · Защита v{plan.v}</span>
 <h1>{obj.title}</h1><p><Period value={plan.at}/> по Омску</p>
 <button className="primary" onClick={()=>passport(obj.code)}>Паспорт проекта <ArrowRight size={17}/></button></div></section>}
 <div className="crmGrid"><section className="pane box"><ActionTitle title="Мои действия"/>
 <button className="rowLink" onClick={()=>jump('import')}><Users/><span>Реестр · {p.members.length} участий<small>Проектов {p.projects.length} · Группы {groups.map(x=>x.code+' '+p.sheets[x.code].total).join(', ')}</small></span><ChevronRight/></button>
 {m&&<button className="rowLink" onClick={()=>person(m.uid)}><BookOpen/><span>Карточка {m.code}<small>История, практика и решения</small></span><ChevronRight/></button>}
 <button className="rowLink" onClick={()=>jump('sheet')}><ClipboardCheck/><span>Ведомость · Группа {g.code}<small>Готово {a.ready} из {a.total} · {g.open?'до '+dt(last(g.rules).due):'Согласуйте правила'}</small></span><ChevronRight/></button>
 </section><section className="pane box"><ActionTitle title={'Команда '+(obj?.code||'')} extra={<button className="textBtn" onClick={()=>jump('project')}>Все проекты</button>}/>
 {obj&&<><p>В проекте {obj.team.length} из {p.members.length} участий. Перенос создаст оповещения только для этой команды.</p>
 <div className="memberGrid">{obj.team.map(uid=><button className="secondary" key={uid} onClick={()=>person(uid)}>{uid.split(':')[1]}</button>)}</div>
 <small>Остальные {p.members.length-obj.team.length} сохранят своё расписание.</small></>}</section></div></>}
 {section==='groups'&&<><ActionTitle title="Организации и правила" extra={p.full&&<button className="secondary" onClick={()=>prompt('group')}><Plus size={15}/>Группа</button>}/>{pick}<Groups g={g} prompt={prompt}/></>}
 {section==='import'&&<RosterImport s={s} change={change}/>}
 {section==='project'&&<><div className="actions crmTitle"><label className="projectSelect">Проект<select value={obj?.code} onChange={e=>project(e.target.value)}>{p.projects.map(o=><option key={o.code} value={o.code}>{o.code} · {o.title}</option>)}</select></label>
 {p.full&&<button className="secondary" onClick={()=>prompt('project')}><Plus size={16}/>Новый проект</button>}</div>
 {obj&&<Defense key={obj.code} {...base} project={obj} person={person}/>}</>}
 {section==='people'&&<><div className="peopleBar"><SearchBox value={q} change={query} hint="Код, вуз, группа или проект"/>
 <select aria-label="Выбрать участие" value={m?.uid} onChange={e=>select(e.target.value)}>{p.members.map(a=><option key={a.uid} value={a.uid}>Вуз {a.uni} · {a.code} · {a.project}</option>)}</select>
 <button className="secondary" onClick={()=>{if(m)group(m.group);jump('sheet')}}>Ведомость <ArrowUpRight size={16}/></button></div>
 {q&&<section className="pane box findList">{found.map(a=><button key={a.uid} className="rowLink" onClick={()=>person(a.uid)}>{a.code} · Вуз {a.uni} · {a.group} · {a.project} · {a.role}</button>)}{!found.length&&'Участий не найдено'}</section>}
 {m?<Profile p={p} m={m} prompt={prompt} related={()=>passport(m.project)}/>:<Empty>Сначала импортируйте участников.</Empty>}</>}
 {section==='sheet'&&<>{pick}<SheetView key={g.code} {...base} g={g} person={person}/></>}
 {section==='stats'&&<>{pick}<Metrics p={p} g={g} prompt={prompt}/></>}
 {f&&<CenterForm data={f} version={s.version} group={g} project={obj} member={m} change={change} close={()=>form(undefined)}/>}
 </div>
}
