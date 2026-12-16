import {useState,type FormEvent,type ReactNode} from 'react'
import {ArrowUpRight,ArrowDownLeft,Check,Plus,Download,FileUp,Inbox,Send,BriefcaseBusiness,MessagesSquare} from 'lucide-react'
import {ActionDialog,Enrol,Templates} from './campus'
import {type Exchange} from './center-model'
import {Modal,Empty} from './ui'
import {downloadFile,type Change} from './work'
import {type State} from './model'
import {dt,type Case,type Material} from './center-model'

export type Props={s:State;change:Change}
export function FileLink({file}:{file:Material}){
 const [msg,warn]=useState('')
 return <><button className="textBtn download" onClick={()=>downloadFile('material/'+file.id,file.name).catch(e=>warn(e.message))}><Download size={16}/><span>{file.name} · {Math.ceil(file.size/1024)} КБ</span></button>{msg&&<p className="error">{msg}</p>}</>
}
export function FileForm({s,change,kind,close,fields,children,submit}:{kind:'exchange'|'certificate'|'submission';fields?:object;close:()=>void;children:ReactNode;submit:string}&Props){
 const [name,set]=useState('')
 const cert=kind==='certificate',optional=kind==='submission'
 function send(e:FormEvent<HTMLFormElement>){
  e.preventDefault()
  const form=new FormData(e.currentTarget),files=form.getAll('file'),payload=new FormData()
  form.delete('file')
  payload.set('payload',JSON.stringify({...Object.fromEntries(form),...fields,share:form.has('share'),version:s.version}))
  files.forEach((f,i)=>{if(f instanceof File&&f.name)payload.append(i?'extra':'file',f)})
  change('material/'+kind,payload,close)
 }
 return <form onSubmit={send}>{children}
 <label className="file pickFile"><FileUp/><span>{name||('Прикрепить файл'+(optional?' · по желанию':''))}<small>{cert?'PDF':'PDF, XLSX, CSV или TXT'} до 5 МБ</small></span><input aria-label="Прикрепить файл" required={!optional} type="file" multiple={kind==='exchange'&&!(fields&&'previous' in fields)} name="file" accept={cert?'.pdf':'.pdf,.xlsx,.csv,.txt'} onChange={e=>set(Array.from(e.target.files||[]).map(f=>f.name).join(', '))}/></label>
 <small>В учебной версии используйте файлы без персональных данных.</small>
 <footer><button type="button" className="secondary" onClick={close}>Отмена</button><button className="primary">{submit}</button></footer></form>
}
export function Documents({s,change,group}:{group:string}&Props){
 const p=s.center!,chair=s.role==='chair',student=s.role==='student'
 const [prev,version]=useState<Exchange>(),[q,search]=useState(''),[compose,show]=useState(false),[recipient,to]=useState(''),[mode,filter]=useState('all')
 const items=p.exchange.filter(d=>d.group===group)
 const names=chair?[...new Set(p.sheets[group].rows.map(r=>p.groups[group].uni+':'+r.code))]:[]
 const visible=items.filter(d=>(mode==='history'||!d.next&&(mode==='all'||(mode==='out')===(d.sender===s.role)))&&[d.title,d.student,d.file.name].join(' ').toLowerCase().includes(q.trim().toLowerCase()))

 const start=(id='',doc?:Exchange)=>{version(doc);to(id);show(true)}
 const close=()=>show(false)
 return <section className="pane box flowBox">
 <div className="apart"><h2>Обмен документами</h2>{!s.centerOnly&&<button className="primary" onClick={()=>start()}><FileUp size={17}/>Отправить документ</button>}</div>
 <p className="muted">{s.centerOnly?'Документы и история версий.':chair?'Передавайте документы координатору или отдельному студенту.':'Отправляйте документы на кафедру и получайте ответы.'} Группа {group}.</p>
 <Templates group={group} available={!!items.length}/>
 {items.length>0&&<input type="search" value={q} aria-label="Поиск документов" placeholder="Документ, файл или код студента" onChange={e=>search(e.target.value)}/>}
 <div className="chips">{[['all','Все'],['in','Входящие'],['out','Отправленные'],['history','История']].map(([k,t])=><button key={k} className={mode===k?'chosen':''} onClick={()=>filter(k)}>{t}</button>)}</div>
 {!visible.length&&<div className="quiet"><Inbox/><span>{mode==='out'?'Здесь будут отправленные документы.':'Новых документов пока нет.'}</span></div>}
 {visible.map(d=>{
  const own=d.sender===s.role,other=chair?d.student?'Студент '+d.student.split(':')[1]:'Координатор':'Кафедра'
  return <article className="crmLine" key={d.id}>
   <div className="apart"><small className="inline">{own?<ArrowUpRight size={16}/>:<ArrowDownLeft size={16}/>} {other} · {dt(d.at)}</small>
   <span className={d.received?'badge':'pendingTag'}>{d.received?'Получено · '+dt(d.received):own?'Отправлено':'Новое'}</span></div>
   <strong>{d.title} · v{d.v||1}</strong><FileLink file={d.file}/>
   {d.due&&<small className={!d.received&&d.due<s.today?'late':''}>{d.due<s.today&&!d.received?'Просрочено · ':'Срок · '}{d.due.split('-').reverse().join('.')}</small>}
   {d.resolution&&<div className="reply">{d.resolution} {d.comment&&' · '+d.comment}</div>}
   {d.next?<small>Есть более новая версия</small>:s.centerOnly?null:own?<button className="textBtn" onClick={()=>start(d.student,d)}>Загрузить новую версию</button>:chair&&!d.resolution&&<div className="actions"><button className="secondary" onClick={()=>change('participation/resolve',{id:d.id,approve:true})}>Принять документ</button>
   <ActionDialog title="Вернуть документ" label="Вернуть на доработку" action="resolve" fields={{id:d.id,approve:false}} change={change}><label>Что исправить<textarea name="comment" maxLength={300} required/></label></ActionDialog></div>}
   {!s.centerOnly&&!own&&!d.next&&<div className="actions">{!d.received&&<button className="secondary" onClick={()=>change('participation/received',{id:d.id})}><Check size={16}/>Подтвердить получение</button>}<button className="textBtn" onClick={()=>start(d.student)}>Ответить файлом</button></div>}
  </article>
 })}
 {compose&&<Modal title="Отправить документ" close={close}><FileForm s={s} change={change} close={()=>{close();filter('all')}} kind="exchange" fields={prev?{group,previous:prev.id}:{group}} submit="Отправить">
 {prev?<strong>{prev.title} · v{(prev.v||1)+1}</strong>:chair?<label>Получатель · группа {group}<select name="student" defaultValue={recipient}><option value="">Координатор центра</option>{names.map(n=><option key={n} value={n}>Студент {n.split(':')[1]}</option>)}</select></label>:<div className="badge">На кафедру · группа {group}</div>}
 {!prev&&<small>Можно прикрепить до 10 файлов одновременно. Каждый файл появится отдельной строкой.</small>}
 <label>Срок получения · по желанию<input name="due" type="date" defaultValue={prev?.due}/></label>
 <label>Название документа<input name="title" defaultValue={prev?.title} readOnly={!!prev} placeholder={student?'Отчёт по практике':'Направление на практику'} required maxLength={140}/></label>
 </FileForm></Modal>}
 </section>
}

export function Tabs({tabs,value,onChange}:{tabs:[string,string,number?][];value:string;onChange:(k:string)=>void}){
 return <div className="deskTabs">{tabs.map(([k,t,n])=><button key={k} onClick={()=>onChange(k)} aria-pressed={value===k}>{t}{n!==undefined&&<span>{n}</span>}</button>)}</div>
}

const labels={approved:'Набор открыт',pending:'На проверке',returned:'На доработке'}
const outcomes={pending:'Отклик отправлен',invited:'Компания приглашает в команду',declined:'Компания отклонила отклик',enrolled:'Студент зачислен'}
export function CaseList({s,change}:Props){
 const p=s.center!, student=s.role==='student', coord=s.role==='coord', company=s.role==='customer'
 const [modal,open]=useState<{action:string;row?:Case}>(),[filter,setFilter]=useState('all')
 const list=p.cases||[], pending=list.filter(x=>x.status==='pending').length
 const co=s.companies.find(c=>c.inn===p.inn)
 const priority=(c:Case)=>coord&&c.replies.some(r=>r.status==='invited')?3:
  (coord&&c.status==='pending')||(company&&c.replies.some(r=>r.status==='pending'))?2:
  student&&c.replies.length?1:0
 const show=list.filter(c=>filter==='all'||(filter==='mine'?c.replies.length>0:c.status===filter)).sort((a,b)=>priority(b)-priority(a))
 const close=()=>open(undefined)
 function send(e:FormEvent<HTMLFormElement>){
  e.preventDefault()
  change('participation/'+modal!.action,{id:modal!.row?.id,...Object.fromEntries(new FormData(e.currentTarget))},()=>{close();setFilter('all')})
 }
 return <>
 <div className="caseIntro apart"><div><h2>{student?'Кейсы компаний':coord?'Кейсы от компаний':'Кейсы компании'}</h2>
 <p className="muted">{s.centerOnly&&!coord?'Здесь видны задачи, требования и статусы откликов.':student?'Выберите задачу и расскажите, чем вы можете помочь команде.':coord?'Одобренные задачи увидят студенты. За каждый принятый кейс компания получает '+s.caseValue+' баллов.':'Опишите задачу для студентов. После проверки координатором она появится в списке кейсов.'}</p></div>
 {!s.centerOnly&&company&&co&&<button className="primary" onClick={()=>open({action:'propose'})}><Plus size={18}/>Предложить кейс</button>}</div>
 {company&&!co&&<p className="note">Для подачи кейсов администратор должен связать аккаунт с действующей компанией по ИНН.</p>}
 <div className="chips caseFilters"><button className={filter==='all'?'chosen':''} onClick={()=>setFilter('all')}>Все · {list.length}</button>
 {student||company?<button className={filter==='mine'?'chosen':''} onClick={()=>setFilter('mine')}>{student?'Мои отклики':'С откликами'}</button>:null}
 {!student&&<button className={filter==='pending'?'chosen':''} onClick={()=>setFilter('pending')}>На проверке · {pending}</button>}</div>
 <div className="caseList">{show.map(c=>{
 const org=s.companies.find(x=>x.inn===c.inn)
 return <article key={c.id} className="pane box caseCard">
 <div className="apart"><small className="inline"><BriefcaseBusiness size={15}/>{company?'Кейс № '+c.id:org?.short||c.inn}</small>
 <span className={c.status==='approved'?'badge':'pendingTag'}>{c.project?'В проекте '+c.project:labels[c.status]}{company&&c.status==='approved'?' · +'+s.caseValue:''}</span></div>
 <h3>{c.title}</h3><p>{c.goal}</p><small>{c.skills}</small>
 {c.reason&&<p className="error">{c.reason}</p>}
 {coord&&c.status==='pending'&&<div className="actions"><button className="primary" onClick={()=>change('participation/decide',{id:c.id,approve:true})}><Check size={16}/>Одобрить</button><button className="textBtn" onClick={()=>open({action:'decide',row:c})}>Вернуть</button></div>}
 {!s.centerOnly&&company&&c.status==='returned'&&<button className="textBtn" onClick={()=>open({action:'propose',row:c})}>Исправить и отправить заново</button>}
 {!s.centerOnly&&student&&!c.replies.length&&<div className="actions"><button className="secondary" onClick={()=>open({action:'apply',row:c})}><Send size={16}/>Откликнуться</button></div>}
 {c.replies.map(r=><div key={r.student} className="reply"><strong className="inline"><MessagesSquare size={16}/>{student?'Мой отклик':'Студент '+r.student.replace(':',' / ')}</strong><p>{r.note}</p>
 {!s.centerOnly&&company&&r.status==='pending'?<div className="actions"><button className="primary" onClick={()=>change('participation/invite',{id:c.id,student:r.student,accept:true})}>Пригласить</button><button className="textBtn" onClick={()=>change('participation/invite',{id:c.id,student:r.student,accept:false})}>Отклонить</button></div>:<b className="small">{outcomes[r.status]}</b>}
 {coord&&r.status==='invited'&&<Enrol c={c} r={r} s={s} change={change}/>}
 {student&&r.status==='invited'&&<small>Координатор видит приглашение. После зачисления задание появится в «Проектах».</small>}</div>)}
 </article>
 })}</div>
 {!show.length&&<Empty>{filter==='mine'?'Здесь будут кейсы с откликами.':filter==='pending'?'Все заявки рассмотрены.':'Кейсов пока нет.'}</Empty>}
 {modal&&<Modal title={modal.action==='propose'?'Предложить кейс':modal.action==='apply'?'Отклик на кейс':'Вернуть на доработку'} close={close}>
 <form onSubmit={send}>{modal.action==='propose'?<>
 <span className="badge">{co?.short} · +{s.caseValue} баллов после одобрения</span>
 <label>Название кейса<input name="title" required minLength={3} maxLength={120} defaultValue={modal.row?.title} placeholder="Например, карта веломаршрутов Омска"/></label>
 <label>Задача и ожидаемый результат<textarea name="goal" rows={4} required maxLength={700} defaultValue={modal.row?.goal} placeholder="Что нужно разработать и как вы оцените результат?"/></label>
 <label>Какие навыки нужны<input name="skills" required maxLength={150} defaultValue={modal.row?.skills} placeholder="Дизайн, Python, аналитика"/></label>
 <div className="sides"><label>Куратор<input name="tutor" maxLength={100} defaultValue={modal.row?.tutor} placeholder="Имя наставника"/></label><label>Контакт<input name="contact" maxLength={150} defaultValue={modal.row?.contact} placeholder="Почта или телефон"/></label></div>
 <small>После проверки название и описание увидят студенты. Название появится в открытом рейтинге.</small></>:<>
 <h3>{modal.row?.title}</h3><label>{modal.action==='apply'?'Что вы умеете и чем хотите заняться?':'Что нужно исправить?'}<textarea rows={4} name={modal.action==='apply'?'note':'reason'} required maxLength={400}/></label></>}
 <footer><button className="secondary" type="button" onClick={close}>Отмена</button><button className="primary">{modal.action==='propose'?'Отправить на проверку':modal.action==='apply'?'Отправить отклик':'Вернуть компании'}</button></footer>
 </form></Modal>}
 </>
}
