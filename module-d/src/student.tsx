import {useState,type FormEvent,type ReactNode} from 'react'
import {Award,ArrowRight,Plus,ChevronRight,GraduationCap,Check,Printer,FolderOpen,CalendarDays,PenLine,FileUp,Bookmark,BookmarkCheck,CalendarCheck2} from 'lucide-react'
import {StudentCover,ProjectBrief,Placements} from './campus'
import {Modal,Empty} from './ui'
import {type Member,type Certificate,dt,last} from './center-model'
import {dateText,asLocal} from './model'
import {FileForm,FileLink,Documents,CaseList,Tabs,type Props} from './connections'

type ProjectLine={key:string;code:string;title:string;role:string;semester:string;group:string;result:string;current?:Member}
type Dialog={name:'project'|'entry'|'upload'|'certificate'|'add'|'profile';project?:ProjectLine;cert?:Certificate}
export function Student({s,change,works}:{works:(m:Member)=>ReactNode}&Props){
 const p=s.center!, profile=p.portfolio, certs=profile.certificates
 const [tab,set]=useState('projects'),[dialog,open]=useState<Dialog>(),[group,pick]=useState('')
 const m=p.members[0],close=()=>open(undefined),groups=Array.from(new Set(p.members.map(x=>x.group)))
 const projects:ProjectLine[]=[
  ...[...p.members].sort((a,b)=>Number(!!last(a.work))-Number(!!last(b.work))).map(x=>({key:x.uid,code:x.project,title:x.projectInfo.title,role:x.role,semester:x.term,group:x.group,
   result:last(x.work)?.proof||x.projectInfo.goal,current:x})),
  ...p.archives.map(a=>({key:'archive:'+a.term+':'+a.project,code:a.project,title:a.title,role:a.role,semester:a.term,group:a.group,result:a.project==='У00'?'Проверка сценариев учебного сервиса и описание найденных ошибок.':a.title}))]
 const entry=(x:ProjectLine)=>profile.entries[x.key]??{included:!x.current,text:x.result}
 const included=projects.filter(x=>entry(x).included),selected=certs.filter(c=>c.included)
 const x=dialog?.project,member=x?.current,cert=dialog?.cert
 const identity=profile.name||(m?.uni==='2'&&m.code==='С04'?'Анна Смирнова':'Студент '+(m?.code||''))
 const notice=p.exchange.filter(d=>d.sender!=='student'&&!d.received).length
 const jump=(t:string)=>{set(t);close();window.scrollTo(0,0)}
 const edit=(x:ProjectLine)=>open({name:'entry',project:x})
 function save(e:FormEvent<HTMLFormElement>){
  e.preventDefault()
  const data=Object.fromEntries(new FormData(e.currentTarget))
  if(dialog?.name==='profile')change('participation/portfolio',data,close)
  else change('participation/entry',{key:x!.key,text:data.text,included:true},()=>jump('portfolio'))
 }
 if(!m)return <Empty>Сейчас у вас нет назначенных проектов. Обратитесь к координатору.</Empty>
 
 return <div className="crm studentDesk">
 <StudentCover s={s} profileEdit={()=>open({name:'profile'})}/>
 <Tabs value={tab} onChange={jump} tabs={[[ "projects","Проекты",projects.length],['portfolio','Портфолио'],['certs','Сертификаты',certs.length],['cases','Кейсы'],['docs','Документы',notice||undefined]]}/>
 {tab==='projects'&&<><Placements s={s} change={change}/><div className="twoDesk"><div className="crmStack">
 {projects.map(x=>{
  const work=x.current&&last(x.current.work),review=work&&last(work.reviews),grade=work&&last(work.grades)
  const saved=entry(x).included
  return <section className={'pane box projectCard '+(!x.current?'archived':'')} key={x.key}>
   <div className="apart"><span className="inline small"><FolderOpen size={17}/>{x.code} · {x.semester} · Группа {x.group}</span><span className="badge">{x.current?'Текущий семестр':'Завершён'}</span></div>
   <button className="projectTitle" onClick={()=>open({name:'project',project:x})}>{x.title}<ChevronRight size={20}/></button>
   <div className="tags"><b>{x.role}</b>{review&&<span>{review.score} из 100</span>}{grade&&grade.review===review?.v&&<span className="inline"><Check size={16}/>{grade.decision}</span>}{work&&!review&&<span>На проверке</span>}</div>
   {x.current?<ProjectBrief member={x.current} compact/>:<p>{x.result}</p>}
   {x.current&&<small>Защита · {dt(x.current.projectInfo.date)} по Омску · v{x.current.projectInfo.version}</small>}
   <div className="actions"><button className={x.current?'primary':'secondary'} onClick={()=>open({name:'project',project:x})}>{x.current?'Проект и ТЗ':'Подробнее'}</button>
   {!s.centerOnly&&<button className="textBtn" onClick={()=>edit(x)}>{saved?<BookmarkCheck size={17}/>:<Bookmark size={17}/>}{saved?'В портфолио':'Добавить в портфолио'}</button>}</div>
  </section>
 })}</div>
 <div className="crmStack"><section className="pane box deadlines"><h2>Мои сроки</h2>
 {p.members.flatMap(a=>[
 {label:'Сдать работу · '+a.project,when:a.projectInfo.deadline,submission:true,a},
 {label:'Защита · '+a.project,when:a.projectInfo.date,submission:false,a}]).sort((a,b)=>a.when.localeCompare(b.when)).map(row=>
 <button key={row.label} className="rowLink" onClick={()=>open({name:row.submission&&!s.centerOnly?'upload':'project',project:projects.find(j=>j.current===row.a)})}>
 {row.submission?<FileUp/>:<CalendarDays/>}<span>{row.label}<small>{dateText(row.when.slice(0,10),true)} · {row.when.slice(11,16)}</small></span><ChevronRight size={17}/></button>)}
 {m.practice&&<div className="rowLink"><CalendarCheck2/><span>Практика<small>{asLocal(m.practice.start)} — {asLocal(m.practice.end)}</small></span></div>}
 </section><section className="pane box"><div className="apart"><h3>Моё портфолио</h3><Award/></div><p>Проектов выбрано — {included.length}. Сертификатов — {selected.length}.</p>
 <button className="textBtn" onClick={()=>jump('portfolio')}>Открыть портфолио <ArrowRight size={17}/></button></section>
 <details className="pane scoreHelp"><summary>Как растёт рейтинг</summary><p>За каждую зачтённую работу начисляется её оценка из 100. В кейсе компании также нужна приёмка результата. Оценка новой версии заменяет предыдущую. Архив без оценок и загруженные файлы не дают баллов.</p></details><button className="rowLink findCase" onClick={()=>jump('cases')}>Найти новый кейс <ChevronRight size={16}/></button></div></div></>}
 {tab==='cases'&&<CaseList s={s} change={change}/>}
 {tab==='docs'&&<>{groups.length>1&&<div className="groupPick">{groups.map(k=><button key={k} className={'secondary '+((group||m.group)===k?'chosen':'')} onClick={()=>pick(k)}>Группа {k}</button>)}</div>}<Documents key={group} group={group||m.group} s={s} change={change}/></>}
 {tab==='portfolio'&&<div className="twoDesk portfolioDesk"><section className="pane box printTarget dossier">
 <div className="apart"><div><small>Портфолио · Единый проектный центр</small><h2>{identity}</h2></div>{!s.centerOnly&&<button className="textBtn" onClick={()=>open({name:'profile'})}><PenLine size={16}/>Изменить</button>}</div>
 {profile.about&&<p>{profile.about}</p>}
 {profile.skills&&<div className="tags">{profile.skills.split(',').map((sk,i)=><span className="badge" key={i}>{sk.trim()}</span>)}</div>}
 <h3>Проекты</h3>
 {included.map(y=><div key={y.key} className="crmLine"><strong>{y.title}</strong><small>{y.role} · {y.semester}</small><p>{entry(y).text}</p>
 {!s.centerOnly&&<div className="actions"><button className="textBtn" onClick={()=>edit(y)}>Изменить вклад</button>
 <button className="textBtn muted" onClick={()=>change('participation/entry',{key:y.key,text:entry(y).text,included:false})}>Убрать</button></div>}</div>)}
 {!included.length&&<p className="muted">Проектов в подборке пока нет.</p>}
 <h3>Сертификаты</h3>{selected.map(c=><div className="crmLine" key={c.id}><strong>{c.title}</strong><small>{c.issuer} · {asLocal(c.date)}{c.sample?' · Учебный образец':''}</small></div>)}
 {!selected.length&&<p className="muted">Сертификатов в подборке пока нет.</p>}</section>
 <div className="crmStack"><section className="pane box"><h3>Состав портфолио</h3><p className="small muted">Сведения о группе, оценках и контактах останутся в личном кабинете.</p>
 {!s.centerOnly&&projects.map(y=><button key={y.key} className="rowLink" onClick={()=>edit(y)}>{entry(y).included?<BookmarkCheck/>:<Plus/>}<span>{y.title}<small>{entry(y).included?'В подборке':'Добавить в подборку'}</small></span></button>)}
 <button className="rowLink" onClick={()=>jump('certs')}><Award/><span>Список сертификатов</span><ChevronRight size={17}/></button>
 <button className="primary full" disabled={!selected.length&&!included.length} onClick={()=>window.print()}><Printer size={16}/>Печать или сохранение в PDF</button></section></div></div>}
 {tab==='certs'&&<><div className="apart certHead"><h2>Мои сертификаты</h2>{!s.centerOnly&&<button className="primary" onClick={()=>open({name:'add'})}><Plus size={18}/>Добавить сертификат</button>}</div>
 <div className="caseList">{certs.map(c=><section className="pane box certificate" key={c.id}>
 <div className="apart"><Award size={32}/><small>{c.auto?'За зачтённый проект':c.sample?'Учебный образец':'Загружен студентом'}</small></div><h3>{c.title}</h3>
 <p>{c.issuer} · {asLocal(c.date)}</p>
 {c.file?<FileLink file={c.file}/>:<button className="textBtn" onClick={()=>open({name:'certificate',cert:c})}>Открыть сертификат <ChevronRight size={16}/></button>}
 <label className="check"><input type="checkbox" disabled={s.centerOnly} checked={c.included} onChange={()=>change(c.auto?'participation/award':'participation/entry',{id:c.id,key:'cert:'+c.id,included:!c.included})}/>Показывать в портфолио</label></section>)}</div>
 {!certs.length&&<Empty>Сертификатов пока нет.</Empty>}</>}
 {dialog?.name==='project'&&x&&<Modal title={x.title} close={close}><div className="tags"><span className="badge">{x.role}</span>{x.semester} · {x.code}</div>
 {member?<><ProjectBrief member={member}/>
 <p>Защита · {dt(member.projectInfo.date)} по Омску · v{member.projectInfo.version}<br/>Работа до {dt(member.projectInfo.deadline)}</p>
 {member.practice&&<p>Практика · {asLocal(member.practice.start)} — {asLocal(member.practice.end)}<br/>{member.practice.mentor} · {member.practice.basis}</p>}
 {!s.centerOnly&&<div className="actions"><button className="primary" onClick={()=>open({name:'upload',project:x})}><FileUp size={16}/>Сдать работу</button><button className="textBtn" onClick={()=>edit(x)}>В портфолио</button></div>}
 <div className="crm inDialog">{works(member)}</div>
 <details className="pane scoreHelp"><summary>Как исправить дату или оценку?</summary>
 <p>Передайте координатору центра описание расхождения по согласованному с вузом каналу. Для пересмотра оценки приложите пример проверки. Подтверждать перенос защиты не требуется.</p>
 <label>Данные для обращения<textarea rows={3} readOnly onFocus={e=>e.target.select()} value={['Вуз '+member.uni,member.code,member.term,member.project,'защита v'+member.projectInfo.version+' на '+dt(member.projectInfo.date),member.work.length?'работа v'+last(member.work).v:''].filter(Boolean).join(' · ')}/></label>
 </details></>:<><p>{entry(x).text||x.result}</p>{!s.centerOnly&&<button className="primary" onClick={()=>edit(x)}>Оформить для портфолио</button>}</>}</Modal>}
 {dialog?.name==='profile'&&<Modal title="О себе" close={close}><form onSubmit={save}>
 <label>Имя или псевдоним<input name="name" defaultValue={profile.name} placeholder={identity} maxLength={90}/></label>
 <label>Чем вы занимаетесь<textarea name="about" rows={4} defaultValue={profile.about} maxLength={600}/></label>
 <label>Навыки через запятую<input name="skills" defaultValue={profile.skills} placeholder="Python, SQL, тестирование" maxLength={200}/></label>
 <button className="primary">Сохранить</button></form></Modal>}
 {dialog?.name==='entry'&&x&&<Modal title="Проект в портфолио" close={close}><form onSubmit={save}>
 <h3>{x.title}</h3><span>{x.role} · {x.semester}</span>
 <label>Что вы сделали и какой получили результат<textarea name="text" required maxLength={600} rows={5} defaultValue={entry(x).text||x.result}/></label>
 <button className="primary">{entry(x).included?'Сохранить вклад':'Добавить в портфолио'}</button></form></Modal>}
 {dialog?.name==='upload'&&member&&<Modal title="Сдать работу" close={close}><FileForm s={s} change={change} kind="submission" fields={{uid:member.uid}} close={close} submit="На проверку">
 <strong>{member.projectInfo.title}</strong>
 <label>Название работы<input name="title" required maxLength={140}/></label><label>Что сделано<textarea required name="proof" maxLength={500} rows={3}/></label>
 {member.projectInfo.order&&<label className="check"><input type="checkbox" name="share"/>Передать результат и файл компании на приёмку. Не указывайте личные данные.</label>}
 {!!member.work.length&&<p className="small">Новая версия потребует нового отзыва и решения преподавателя. Предыдущая сохранится в истории.</p>}</FileForm></Modal>}
 {dialog?.name==='add'&&<Modal title="Новый сертификат" close={close}><FileForm s={s} change={change} kind="certificate" close={close} submit="Добавить">
 <label>Название<input name="title" required maxLength={140}/></label><label>Кто выдал<input name="issuer" required maxLength={130}/></label><label>Дата выдачи<input type="date" name="date" required max={s.today}/></label>
 </FileForm></Modal>}
 {cert&&<Modal title="Сертификат" close={close}><div className="printTarget diploma"><Award size={48}/><div>Учебный образец · {cert.id}</div><h2>{cert.title}</h2>
 <p>{identity} · {m.code}</p><p>{cert.issuer}<br/>{dateText(cert.date,true)}</p></div><button className="primary full" onClick={()=>window.print()}><Printer size={17}/>Печать или сохранение в PDF</button></Modal>}
 </div>
}
