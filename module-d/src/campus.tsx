import {useState,type FormEvent,type ReactNode} from 'react'
import {ArrowRight,Award,BookOpen,Building2,Check,ChevronRight,ClipboardCheck,Clock3,Download,FileText,GraduationCap,Landmark,Mail,MapPin,Play,Search,Send,Star,Trophy,Users} from 'lucide-react'
import {Modal,Empty} from './ui'
import {type Props,FileLink} from './connections'
import {dt,last,type Case,type Member,type Project,type Placement,type Group,type Exchange} from './center-model'
import {type State,asLocal,dateText,norm} from './model'
import {downloadFile} from './work'

export function Stats({items}:{items:[string,string|number][]}){
 return <div className="statLine">{items.map(([t,v])=><div key={t}><b>{v}</b><span>{t}</span></div>)}</div>
}
export function Gallery({s,enter}:{s:State;enter:(role:'coord'|'student'|'chair'|'customer'|'university')=>void}){
 const [step,choose]=useState(0)
 const tour=s.centerOnly?[
 ['avenue','Компания','Сверить результат','Откройте «Проекты и приёмка». Сравните поставки П01 и замечания заказчика. Решение по документу вносит координатор.','customer'],
 ['library','Студент','Найти задание и куратора','В разделе «Проекты» откройте «Проект и ТЗ». Там есть задание, контакты, дата защиты и срок сдачи работы.','student'],
 ['theatre','Координатор','Перенести защиту','В «Проектах» выберите П01 и перенесите защиту. Новая дата появится в календаре и у семи участников.','coord'],
 ['omgu','Кафедра','Проверить ведомость','Откройте группу А. Проверьте готовность работ и скачайте ведомость после её выпуска координатором.','chair'],
 ['omgtu','Вуз','Сверить практику по группам','Выберите кафедру и группу. Посмотрите, над какими кейсами работают студенты и где задерживаются документы.','university'],
 ['omsk','Студент','Открыть портфолио','Сверьте свои проекты, оценки и сертификаты. Для добавления материалов и откликов администратор включает совместную работу.','student']
 ] as const:[
 ['avenue','Компания','Предложить задачу','Опишите результат, который нужен компании. После одобрения координатором студенты смогут откликнуться.','customer'],
 ['library','Студент','Выбрать кейс','В разделе «Кейсы» опишите свой опыт. Компания пригласит вас, а координатор назначит проект и куратора.','student'],
 ['theatre','Координатор','Сформировать команду','В «Кейсах» зачислите приглашённых студентов. Укажите сроки, техническое задание и контакт куратора.','coord'],
 ['omgu','Кафедра','Проверить работу','В разделе «Студенты» откройте результат, оставьте отзыв и выставьте оценку. Документы доступны по группам.','chair'],
 ['omgtu','Вуз','Увидеть результат','Выберите кафедру и группу. Посмотрите, над какими кейсами работают студенты и где задерживаются документы.','university'],
 ['omsk','Студент','Получить сертификат','Когда компания примет результат, а кафедра поставит зачёт, баллы и сертификат появятся в профиле.','student']
 ] as const
 const [pic,role,title,details,login]=tour[step]
 return <section className="guide pane"><div className="postcard"><img src={'/web/'+pic+'.svg?v=2.4'} alt=""/><span><MapPin size={14}/>{['Любинский проспект','Библиотека имени Пушкина','Музыкальный театр','ОмГУ им. Ф. М. Достоевского','Омский политех','Набережная Иртыша'][step]}</span></div>
 <div className="guideBody"><div className="apart"><small>Как работает центр</small><span className="badge">{step+1} из {tour.length}</span></div>
 <h2>{title}</h2><p>{details}</p><div className="actions"><button className="primary" onClick={()=>choose((step+1)%tour.length)}>{step===5?'Сначала':'Дальше'} <ArrowRight size={16}/></button>
 <button className="textBtn" onClick={()=>enter(login)}>Открыть кабинет · {role}</button></div>
 <div className="segments">{tour.map((x,i)=><button key={x[2]} aria-label={x[2]} aria-pressed={i===step} onClick={()=>choose(i)}/>)}</div></div></section>
}
export function StudentCover({s,profileEdit}:{s:State;profileEdit:()=>void}){
 const p=s.center!,f=p.portfolio,m=p.members[0]
 const who=f.name||(m.code==='С04'&&m.uni==='2'?'Анна Смирнова':'Студент '+m.code)
 return <><section className="deskHead studentHero"><div>
 <div className="identity"><div className="portrait" aria-hidden="true">{who.split(' ').map(x=>x[0]).join('').slice(0,2)}</div>
 <div><div className="deskId"><GraduationCap size={17}/>{m.uni==='2'?'ОмГТУ':'Вуз '+m.uni} · Группа {m.group} · {m.code}</div>
 <h1>{who}</h1></div></div>
 <p>{f.about||'Проектная практика · '+m.role}</p>
 <div className="actions">{!s.centerOnly&&<button className="lightAction" onClick={profileEdit}>Изменить профиль</button>}<small>Учебный профиль</small></div>
 </div></section>
 <Stats items={[[ "Баллы рейтинга",f.rating],['Кейсов с зачётом',f.completed],['Сертификаты',f.certificates.length],['Компании',f.companies]]}/></>
}
export function ProjectBrief({member:m,compact=false}:{member:Member;compact?:boolean}){
 const a=m.projectInfo
 return <><div className="briefInfo">
 <div><Building2/><span><small>{a.order?'Компания':'Организатор'}</small><b>{a.order?a.customer:'Проектный центр'}</b></span></div>
 <div><Users/><span><small>Куратор</small><b>{a.tutor}</b></span></div>
 <div><Mail/><span><small>Контакт куратора</small>{/^[\w.+-]+@[\w.-]+$/.test(a.contact)?<a href={'mailto:'+a.contact}>{a.contact}</a>:a.contact}</span></div>
 </div><div className="phaseBar"><div className="apart"><span>{a.phase}</span><b>{a.progress}%</b></div><div className="progress"><i style={{width:a.progress+'%'}}/></div></div>
 {!compact&&<><h3>Техническое задание</h3><p>{a.brief}</p><small>Критерий приёмки</small><p>{a.criterion}</p>
 <div className="tags">{a.skills.split(',').map((v,i)=><span className="badge" key={i}>{v.trim()}</span>)}</div>
 {a.delivery&&<p className="note">Результат компании · {a.delivery}<br/>{a.feedback}</p>}
 <details><summary>Моя команда · {a.size}</summary>{a.peers.map((x,i)=><div className="apart" key={i}><b>{x.code}</b>{x.role}</div>)}</details></>}
 </>
}
export function Campus({s}:{s:State}){
 const u=s.center!.university
 const [department,setDept]=useState(''),[group,pick]=useState(''),[project,select]=useState(''),[q,search]=useState(''),[phase,show]=useState('')
 const groups=u.groups.filter(g=>!department||g.dept===department)
 const rows=u.rows.filter(r=>(!department||r.dept===department)&&(!group||r.group===group))
 const results=rows.filter(r=>(!project||r.project===project)&&(!phase||(phase==='done'?r.complete:phase==='late'?r.deadline.slice(0,10)<s.today&&!r.complete:!r.complete))&&norm([r.student,r.title,r.project,r.company,r.skills,r.role].join(' ')).includes(norm(q)))
 const displayed=groups.filter(g=>!group||g.group===group)
 const names=[...new Set(rows.map(r=>r.project))]
 const clear=()=>{select('');search('');show('')}
 const filter=(g:string)=>{pick(g);clear()}
 const count=(arr:string[])=>new Set(arr).size
 const skills=new Map<string,number>()
 rows.forEach(r=>r.skills.split(',').forEach(t=>skills.set(t.trim(),(skills.get(t.trim())||0)+1)))
 return <div className="crm university"><section className="deskHead"><div><div className="deskId"><Landmark size={17}/>Кабинет университета</div>
 <h1>{u.code==='2'?'Омский политех':'Вуз '+u.code}</h1>
 <p>Практика по кафедрам, проектам и компаниям. Выберите группу, чтобы увидеть участников и сроки.</p></div></section>
 <Stats items={[[ "Студенты",count(rows.map(r=>r.student))],["Проекты",names.length],['Завершено участий',rows.filter(r=>r.complete).length+' / '+rows.length],['Файлы на проверке',displayed.reduce((n,g)=>n+g.pending,0)]]}/>
 <div className="actions campusFilters"><select aria-label="Кафедра" value={department} onChange={e=>{setDept(e.target.value);filter('')}}><option value="">Все кафедры</option>{[...new Set(u.groups.map(g=>g.dept))].map(d=><option key={d} value={d}>Кафедра {d}</option>)}</select>
 <select aria-label="Группа" value={group} onChange={e=>filter(e.target.value)}><option value="">Все группы</option>{groups.map(g=><option key={g.group} value={g.group}>Группа {g.group}</option>)}</select>
 <button className="textBtn" onClick={()=>{setDept('');filter('')}}>Сбросить</button></div>
 <div className="crmGrid"><section className="pane box"><h2>Готовность ведомостей</h2>
 {groups.map(g=><button className={'unibar '+(g.group===group?'selectedGroup':'')} key={g.group} onClick={()=>filter(group===g.group?'':g.group)}>
 <div className="apart"><b>Кафедра {g.dept} · {g.group}</b><b>{g.ready} из {g.total}</b></div><div className="progress"><i style={{width:100*g.ready/(g.total||1)+'%'}}/></div>
 <small>{g.received?'Получена':g.issued?'Передана':!g.due?'Срок не назначен':(g.due.slice(0,10)<s.today?'Просрочено · ':'Срок · ')+dt(g.due)} · На проверке файлов {g.pending}</small></button>)}</section>
 <section className="pane box"><h2>Участие в проектах</h2>
 <div className="skillLine">{[...skills].sort((a,b)=>b[1]-a[1]).slice(0,6).map(([v,n])=><button key={v} onClick={()=>{clear();search(v)}}>{v} · {n}</button>)}</div>
 {names.map(k=>({k,j:rows.filter(r=>r.project===k)})).sort((a,b)=>b.j.length-a.j.length).map(({k,j})=><button key={k} className={'projectPlot '+(project===k?'isActive':'')} onClick={()=>{clear();select(project===k?'':k)}}><span>{j[0].title}</span><div><i style={{width:100*j.length/Math.max(...names.map(a=>rows.filter(r=>r.project===a).length))+'%'}}/></div><b>{j.length}</b></button>)}</section></div>
 <section className="pane box campusList" id="list"><h2>{project?rows.find(r=>r.project===project)?.title:'Студенты и кейсы'} <span className="count">{results.length}</span></h2>
 <div className="actions"><input type="search" aria-label="Поиск по студентам" value={q} placeholder="Код студента, компания, навык или кейс" onChange={e=>search(e.target.value)}/>
 <select aria-label="Статус" value={phase} onChange={e=>show(e.target.value)}><option value="">Все статусы</option><option value="active">В работе</option><option value="done">Завершённые</option><option value="late">Срок прошёл</option></select></div>
 {results.map(r=><details key={r.uid} className="campusRow"><summary><b>{r.student} · {r.group}</b><span>{r.title}<small>{r.company}</small></span><span className={r.complete?'badge':'pendingTag'}>{r.phase}</span><ChevronRight size={17}/></summary><p>{r.role} · {r.term} · Кафедра {r.dept} · {r.project}</p><p>Работа до {dt(r.deadline)} · Защита {dt(r.defense)}</p><p>{r.skills}</p></details>)}
 {!results.length&&<Empty>По заданным условиям нет участий.</Empty>}</section></div>
}
export function ActionDialog({label,title,action,fields,children,change,style='secondary',submit='Сохранить'}:{label:string;title:string;action:string;fields:object;children:ReactNode;style?:string;submit?:string;change:Props['change']}){
 const [active,set]=useState(false)
 const send=(e:FormEvent<HTMLFormElement>)=>{
  e.preventDefault()
  const data=Object.fromEntries(new FormData(e.currentTarget))
  change('participation/'+action,{...fields,...data,...('score' in data?{score:Number(data.score)}:{})},()=>set(false))
 }
 return <><button className={style} onClick={()=>set(true)}>{label}</button>{active&&<Modal title={title} close={()=>set(false)}><form onSubmit={send}>{children}<footer><button type="button" className="secondary" onClick={()=>set(false)}>Отмена</button><button className="primary">{submit}</button></footer></form></Modal>}</>
}
export function Enrol({c,r,change,s}:{c:Case;r:Case['replies'][number]}&Props){
 const date=(n:number)=>new Date(Date.parse(s.today)+n*86400000).toISOString().slice(0,10)
 return <ActionDialog label="Зачислить в проект" title={'Зачисление · '+r.student} action="enrol" fields={{id:c.id,student:r.student}} change={change} style="primary" submit="Зачислить">
 <h3>{c.title}</h3>
 <div className="sides"><label>Группа<select name="group" required>{r.groups?.map(k=><option key={k}>{k}</option>)}</select></label><label>Роль<input required name="role" defaultValue="Разработчик" maxLength={80}/></label></div>
 {!c.project&&<><label>Куратор<input required maxLength={100} name="tutor" defaultValue={c.tutor||'Ирина Власова'}/></label>
 <label>Контакт куратора<input required name="contact" maxLength={150} defaultValue={c.contact||'practice@example.org'}/></label>
 <label>Техническое задание<textarea required name="brief" rows={4} defaultValue={c.goal} maxLength={1200}/></label>
 <label>Сдать работу до<input required type="datetime-local" name="deadline" defaultValue={date(28)+'T18:00'}/></label>
 <label>Защита по Омску<input required type="datetime-local" name="defense" defaultValue={date(30)+'T14:00'}/></label></>}
 </ActionDialog>
}
export function Placements({s,change}:Props){
 const list=s.center?.internships
 if(!list?.length)return null
 return <section className="pane box placements"><h2>Стажировки</h2>{list.map(o=><div key={o.id} className="crmLine">
 <div className="apart"><b>{o.company} · {o.project}</b><span className="badge">{{offered:'Предложена',accepted:'Ожидает подтверждения',confirmed:'Подтверждена',declined:'Отклонена'}[o.status]}</span></div>
 <small>Студент {o.student.split(':')[1]}</small><p>{o.terms}</p>
 {!s.centerOnly&&s.role==='student'&&o.status==='offered'&&<div className="actions"><button className="primary" onClick={()=>change('participation/intern',{id:o.id,yes:true})}>Принять предложение</button><button className="textBtn" onClick={()=>change('participation/intern',{id:o.id,yes:false})}>Отклонить</button></div>}
 {s.role==='coord'&&o.status==='accepted'&&<ActionDialog title="Подтверждение стажировки" label="Подтвердить стажировку" change={change} action="intern" fields={{id:o.id}}><label>Основание<input required maxLength={160} name="basis" placeholder="Например, договор № 15"/></label></ActionDialog>}
 </div>)}</section>
}
export function CompanyDecision({s,change,o}:{o:Project}&Props){
 const d=last(o.deliveries)
 return <section className="pane box decision">
 {d?.result==='На проверке'&&<><span className="badge">Нужно решение</span><h2>{d.title}</h2><p>{d.criterion}</p>{d.file&&<FileLink file={d.file}/>}<div className="actions">
 {[true,false].map(yes=><ActionDialog key={String(yes)} title={yes?'Принять результат':'Вернуть на доработку'} change={change} label={yes?'Принять':'Вернуть'} style={yes?'primary':'secondary'} action="acceptance" fields={{project:o.code,revision:d.v,approve:yes}}><label>Комментарий команде<textarea required maxLength={240} name="reason" defaultValue={yes?'Результат соответствует заданию':''}/></label></ActionDialog>)}</div></>}
 <details><summary>Команда и стажировки · {o.roster?.length||0}</summary>
 {o.roster?.map(a=><div className="apart crmLine" key={a.id}><span>{a.id.split(':')[1]} · {a.role}</span>{s.center?.internships.some(v=>v.student===a.id)?<small>Предложение отправлено</small>:
 <ActionDialog title={'Стажировка · '+a.id.split(':')[1]} label="Предложить стажировку" action="offer" change={change} fields={{project:o.code,student:a.id}} submit="Предложить"><label>Условия, срок и контакт<textarea name="terms" maxLength={400} rows={4} required/></label><small>После согласия студента координатор подтвердит стажировку. К рейтингу компании прибавится {s.bonuses.intern}.</small></ActionDialog>}</div>)}</details>
 </section>
}

export function ReviewQueue({s,change,g}:{g:Group}&Props){
 const p=s.center!,sh=p.sheets[g.code]
 const [q,set]=useState(''),[mode,filter]=useState('all')
 const pending=sh.rows.filter(r=>!!r.work&&(!r.review||r.reason==='Нужно решение преподавателя'))
 const results=(mode==='todo'?pending:mode==='ready'?sh.rows.filter(r=>!r.reason):sh.rows).filter(r=>norm(r.code+' '+r.project+' '+p.reviews[r.uid].title).includes(norm(q)))
 return <section className="pane box reviewList"><h2>Студенты группы {g.code}</h2><div className="actions">
 <input aria-label="Поиск работ" type="search" placeholder="Код студента или название проекта" value={q} onChange={e=>set(e.target.value)}/>
 <select aria-label="Статус проверки" value={mode} onChange={e=>filter(e.target.value)}><option value="all">Все работы · {sh.total}</option><option value="todo">Требуют проверки · {pending.length}</option><option value="ready">Для ведомости · {sh.ready}</option></select></div>
 {results.map(r=>{
 const info=p.reviews[r.uid],w=info.work
 return <details key={r.uid} className="campusRow"><summary><b>{r.code}</b><span>{info.title}<small>{info.company}</small></span><span className={r.reason?'pendingTag':'badge'}>{r.reason||r.score+' · '+r.decision}</span><ChevronRight size={17}/></summary>
 <p>Работа до {dt(info.deadline)} · Защита {dt(info.defense)}</p>
 {w?<><b>{w.title} · v{w.v}</b><p>{w.proof}</p>{w.file&&<FileLink file={w.file}/>}
 {w.reviews.length>0&&<p className="note">{last(w.reviews).score} баллов · {last(w.reviews).comment}</p>}
 {!s.centerOnly&&<ActionDialog label={r.review?'Пересмотреть решение':'Оценить работу'} title={'Оценка · '+r.code+' · '+r.project} action="evaluate" fields={{uid:r.uid,revision:w.v}} change={change}>
 <p>{w.title} · {w.proof}</p>
 <div className="sides"><label>Баллы из 100<input required name="score" type="number" min="0" max="100"/></label><label>Решение<select name="decision" required><option>Зачёт</option><option>Незачёт</option></select></label></div>
 <label>Отзыв<textarea name="comment" rows={3} maxLength={500} required/></label></ActionDialog>}</>:<p>Студент ещё не сдал работу.</p>}</details>})}
 {!results.length&&<Empty>Нет работ с такими условиями.</Empty>}</section>
}
export function Templates({group,available}:{group:string;available:boolean}){
 const [error,warn]=useState('')
 const load=(path:string,name:string)=>downloadFile(path,name).catch(e=>warn(e.message))
 return <details className="templateList"><summary>Шаблоны и выгрузка</summary><div className="actions">
 {[['assignment','Направление'],['report','Отчёт'],['diary','Дневник']].map(([key,label])=><button key={key} className="secondary" onClick={()=>load('templates/'+key,label+'.xlsx')}><Download size={15}/>{label}</button>)}
 <button className="primary" disabled={!available} onClick={()=>load('bundle/'+encodeURIComponent(group),'Группа-'+group+'.zip')}>Скачать актуальные файлы ZIP</button></div>{error&&<p className="error">{error}</p>}</details>
}
