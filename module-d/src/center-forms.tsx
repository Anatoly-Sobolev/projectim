import {useState,type FormEvent} from 'react'
import {Upload,Download,Check,FileSpreadsheet} from 'lucide-react'
import {Modal,Note} from './ui'
import {api,type Change} from './work'
import {dt, last, type Project,type Member,type Group,type FormInfo,type FormName} from './center-model'
import type {State} from './model'

const captions:Record<FormName,string>={rules:'Правила кафедры',group:'Новая группа',project:'Новый проект',move:'Перенести защиту',
 reserve:'Резервная связь',actual:'Фактическое начало',practice:'Сроки практики',work:'Новая версия работы',request:'Запросить отзыв',
 grade:'Решение преподавателя',review:'Отзыв эксперта',delivery:'Новая версия поставки',issue:'Выпустить ведомость',
 receive:'Получение кафедрой',time:'Добавить замер',complete:'Заполнить учебный пример'}
type Props={data:FormInfo;group?:Group;member?:Member;project?:Project;change:Change;close:()=>void;version:number}
export function CenterForm({data,group:g,member:m,project:p,change,close,version}:Props){
 const n=data.name,plan=p&&last(p.schedule),rule=g&&last(g.rules)
 const field=(k:string,label:string,v?:string|number,type='text',max=180)=> <label>{label}<input required name={k} type={type} defaultValue={v} maxLength={max} min={type==='number'?(k==='n'?1:0):undefined} max={k==='score'?100:undefined}/></label>
 const date=(k:string,label:string,value?:string)=>field(k,label,value,'datetime-local')
 const select=(k:string,label:string,opts:string[])=><label>{label}<select name={k}>{opts.map(v=><option key={v}>{v}</option>)}</select></label>
 const source=(author:string)=><>{field('author','Автор решения',author)}{field('source','Основание или номер протокола')}</>
 function submit(e:FormEvent<HTMLFormElement>){
  e.preventDefault()
  const b:Record<string,unknown>=Object.fromEntries(new FormData(e.currentTarget))
  for (const k of ['active','wait','n','score'])if(k in b)b[k]=Number(b[k])
  for (const k of ['accept','order'])b[k]=b[k]==='on'
  const file=b.file
  delete b.file
  const values={project:p?.code,uid:data.row?.uid||m?.uid,group:g?.code,id:data.doc?.id,revision:plan?.v,...b}
  if(file instanceof File&&file.name){
   const payload=new FormData()
   payload.set('file',file);payload.set('payload',JSON.stringify({...values,version}))
   change('material/'+n,payload,close)
  }else change('center/'+n,values,close)
 }
 return <Modal title={captions[n]} close={close}><form onSubmit={submit}>
 {n==='group'&&<><div className="sides">{field('uni','Код вуза','2')}{field('dept','Кафедра','1')}</div>
 <div className="sides">{field('code','Код группы')}{field('term','Семестр','2027-1')}</div><Note>Группа откроется для импорта после согласования правил.</Note></>}
 {n==='rules'&&g&&<><b>Группа {g.code} · Кафедра {g.dept} · Редакция {g.rules.length+1}</b>
 {field('form','Форма ведомости',rule?.form||'Лист '+g.code)}{date('due','Срок по Омску',rule?.due||'2027-05-25T16:00')}
 {field('contact','Контакт кафедры',rule?.contact)}{field('basis','Основание согласования')}
 <label className="check"><input name="accept" type="checkbox" defaultChecked={rule?.accept??true}/>Обязательна приёмка заказчика</label></>}
 {n==='project'&&<><div className="sides">{field('code','Код проекта')}{field('term','Семестр','2027-1')}</div>
 {field('title','Название')}{field('customer','Заказчик или руководитель')}{field('goal','Задание и критерий')}
 <label className="check"><input type="checkbox" name="order"/>Заказ компании · нужен допуск</label>
 {date('deadline','Загрузить работу до','2027-05-17T09:00')}{date('at','Защита по Омску','2027-05-17T10:00')}</>}
 {n==='move'&&p&&plan&&<><div className="note">{p.code} · {p.title}<br/>Было · {dt(plan.at)} · v{plan.v}<br/>Адресатов · {p.team.length}</div>
 {date('at','Новая дата и время по Омску',plan.v===1&&p.code==='П01'?'2027-05-18T14:30':plan.at)}
 {field('reason','Причина переноса')}<small>Создадим новую версию и очередь оповещений. Практика и личные сроки сохранятся. Канал учебный.</small></>}
 {n==='actual'&&date('actual','Начало по факту',plan?.at)}
 {n==='reserve'&&<><b>{data.row?.code} · {data.row?.attempts} попытки без квитанции</b>
 {field('via','Канал связи')}{field('basis','Основание отметки')}{date('at','Когда оповестили','2027-05-18T14:20')}</>}
 {['practice','work','request','grade','review'].includes(n)&&m&&<b>{m.code} · {m.project} · {m.role}</b>}
 {n==='practice'&&<><div className="sides">{field('start','Начало',m?.practice?.start||'2027-05-01','date')}{field('end','Окончание',m?.practice?.end||'2027-05-28','date')}</div>
 {field('mentor','Руководитель',m?.practice?.mentor||m?.mentor)}{field('basis','Основание',m?.practice?.basis)}</>}
 {n==='work'&&<>{field('title','Личный вклад')}<label>Материал или проверка<textarea name="proof" maxLength={500} required/></label>
 <small>Для новой версии потребуются новый отзыв и решение преподавателя.</small></>}
 {n==='request'&&<>{field('expert','Кому','Эксперт проекта')}{date('due','Срок ответа','2027-05-24T11:00')}<small>Заявка на отзыв останется в журнале. Внешняя отправка в демоверсии отключена.</small></>}
 {n==='review'&&<>{field('score','Баллы от 0 до 100',undefined,'number')}{field('comment','Комментарий к проверке')}{source('Эксперт')}</>}
 {n==='grade'&&<>{select('decision','Решение',['Зачёт','Незачёт'])}{source('Преподаватель')}</>}
 {n==='delivery'&&<><b>{p?.code} · {p?.title}</b>{field('title','Что передано')}{field('criterion','Критерий проверки')}
 {select('result','Ответ заказчика',['На проверке','Принято','Возвращено'])}{source('Заказчик')}</>}
 {(n==='work'||n==='delivery')&&<><label>Материал версии · необязательно<input name="file" type="file" accept=".txt,.csv,.pdf,.xlsx"/></label>
 <small>Только учебные файлы без личных данных. PDF, TXT, CSV, XLSX до 5 МБ. Материал доступен координатору и {n==='work'?'автору работы':'заказчику проекта'}.</small></>}
 {n==='issue'&&<><b>{rule?.form} · редакция {rule?.v}</b>{date('sent','Учебная передача по Омску','2027-05-25T15:10')}
 {field('source','Основание передачи')}<small>Сохраним неизменяемую копию и время передачи. Файл XLSX будет доступен здесь и в кабинете кафедры.</small></>}
 {n==='receive'&&<><b>Комплект № {data.doc?.id} · {data.doc?.rule.form}</b><span>Передан {dt(data.doc!.sent)}</span>
 {date('received','Получен по Омску',data.doc!.sent==='2027-05-25T15:10'?'2027-05-25T15:25':data.doc!.sent)}
 {field('receipt','Квитанция или подтверждение')}</>}
 {n==='complete'&&<p>Для группы {g?.code} добавятся недостающие решения из учебного примера. Ручные оценки сохранятся. После заполнения проведите сверку.</p>}
 {n==='time'&&<><b>Группа {g?.code}</b>{field('n','Обработано строк',100,'number')}<div className="sides">{field('active','Работа, мин',60,'number')}{field('wait','Ожидание, мин',20,'number')}</div></>}
 <footer><button type="button" className="secondary" onClick={close}>Отмена</button><button className="primary"><Check size={16}/>{{move:'Сохранить дату и создать очередь',rules:'Согласовать и открыть поток',issue:'Выпустить и отметить передачу',request:'Зарегистрировать запрос',complete:'Добавить учебные решения'}[n as string]||'Сохранить'}</button></footer>
 </form></Modal>
}

type Preview={added:number;duplicates:number;errors:string[];preview:string[]}
export function RosterImport({s,change}:{s:State;change:Change}){
 const [file,pick]=useState<File>(),[demo,choose]=useState(''),[preview,show]=useState<Preview>(),[error,warn]=useState(''),[busy,wait]=useState(false)
 const upload=async(ext:string,commit=false)=>{
  const body=new FormData()
  if(ext)body.set('example',ext)
  else if(file)body.set('file',file)
  else return
  body.set('version',String(s.version));body.set('confirm',String(commit))
  choose(ext);wait(true);warn('');if(!commit)show(undefined)
  try{
   if(commit)await change('roster',body,()=>{show(undefined);pick(undefined)})
   else show(await api('roster',body))
  }catch(e){warn((e as Error).message)}finally{wait(false)}
 }
 return <div className="crmGrid"><section className="pane box"><h2>Импорт участников</h2>
 <p className="muted">До 1000 строк, 2 МБ. Ключ участия — вуз, код студента и проект. После повтора состав сохраняется.</p>
 <div className="actions">{['csv','xlsx'].map(x=><a key={x} className="textBtn" href={'/examples/roster.'+x} download><Download size={16}/>Шаблон {x.toUpperCase()}</a>)}</div>
 <label className="file"><Upload/><span>{file?.name||'Открыть файл CSV или XLSX'}</span><input type="file" key={file?'file':'none'} accept=".csv,.xlsx" onChange={e=>{pick(e.target.files?.[0]);show(undefined);warn('')}}/></label>
 <div className="actions">{file?<button className="secondary" disabled={busy} onClick={()=>upload('')}>Проверить файл</button>:['csv','xlsx'].map(x=><button key={x} className="secondary" disabled={busy} onClick={()=>upload(x)}><FileSpreadsheet size={16}/>Пример {x.toUpperCase()}</button>)}</div>
 {error&&<p className="error">{error}</p>}
 {preview&&<><h4>{demo?'Учебный пример · '+demo.toUpperCase():'Результат проверки'}</h4>
 <p>Новых {preview.added} · Повторов {preview.duplicates} · Спорных {preview.errors.length}</p>
 <small>{preview.preview.join(' · ')}</small>
 {preview.errors.slice(0,20).map(x=><p className="error small" key={x}>{x}</p>)}
 <button className="primary full" disabled={busy||!!preview.errors.length} onClick={()=>upload(demo,true)}>Подтвердить загрузку</button></>}
 </section><section className="pane box"><h2>История импорта</h2>
 {s.center!.imports.map((x,i)=><div className="crmLine" key={i}><strong>{dt(x.at)}</strong><small>Добавлено {x.added} · Повторов {x.duplicates} · Всего {x.total}</small></div>)}
 <Note>Начальный пример содержит 39 участий. Для проверки с нуля в личной демоверсии выберите «Администратор» → «Журнал» → «Начать с пустого реестра».</Note>
 </section></div>
}
