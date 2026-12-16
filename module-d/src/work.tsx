import {useState,type FormEvent} from 'react'
import {ArrowRight,Trophy,FileUp,Download,ChevronRight, Plus, Check, X, Pencil,RefreshCw,UserRoundPlus,Info} from 'lucide-react'
import {State,Company,Item,metrics,keys,points,roles,Weights,eventNumber,planLabel,asLocal,period,norm,Stats,weightValue} from './model'
import {Modal,Empty,Note} from './ui'
import {SearchBox} from './calendar'

const room=new URLSearchParams(location.search).get('room')
export async function downloadFile(path:string,name:string){
 const result=await fetch('/api/'+path,{headers:room?{'X-Projectim-Room':room}:{}})
 if(!result.ok)throw Error('Файл недоступен. Проверьте назначение и срок доступа.')
 const href=URL.createObjectURL(await result.blob())
 const a=document.createElement('a');a.href=href;a.download=name;a.click()
 setTimeout(()=>URL.revokeObjectURL(href),30000)
}
export async function api(path:string,body?:object){
 const isForm=body instanceof FormData
 const resp=await fetch('/api/'+path,{method:body?'POST':'GET',headers:{'X-Projectim':'1',...(room?{'X-Projectim-Room':room}:{}),...(!isForm&&body?{'Content-Type':'application/json'}:{})},body:isForm?body:body?JSON.stringify(body):undefined})
 const data=await resp.json().catch(()=>({detail:'Сервер не ответил. Обновите страницу.'}))
 if(!resp.ok)throw Error(typeof data.detail==='string'?data.detail:'Проверьте заполнение полей')
 return data
}
export type Change=(url:string,data:object,after?:()=>void)=>Promise<void>
type Context={s:State;change:Change}
export function Rating({s,open,admin}:{s:State;open:(c:Company)=>void;admin:()=>void}){
 const [q,setQ]=useState(''),[only,setOnly]=useState(false),[limit,setLimit]=useState(25),[help,setHelp]=useState(false),[byCases,sortCases]=useState(false)
 const subset=s.companies.filter(c=>(!only||c.rank<=10)&&norm(c.name+' '+c.inn+' '+c.ogrn).includes(norm(q)))
 if(byCases)subset.sort((a,b)=>b.caseCount-a.caseCount||a.rank-b.rank)
 return <section className="ratingPage"><div className="deskHead"><div><div className="deskId"><Trophy size={17}/>Омская область · {s.companies.length} компаний</div><h1>Рейтинг ИТ-компаний</h1><p>Кто предлагает студентам проекты, проводит события и приглашает на стажировки.</p></div></div>
 <div className="bar"><SearchBox value={q} change={setQ} hint="Найти компанию"/>
 <button className={'secondary '+(only?'chosen':'')} aria-pressed={only} onClick={()=>setOnly(!only)}><Trophy size={17}/>Топ-10</button>
 <button className={'secondary '+(byCases?'chosen':'')} aria-pressed={byCases} onClick={()=>sortCases(!byCases)}>По числу кейсов</button>
 <button className="secondary" onClick={()=>setHelp(true)}><Info size={17}/>Как считаем</button>
 {s.role==='admin'&&<button className="primary" onClick={admin}>Изменить веса</button>}</div>
 <div className="companyBoard pane">
 <div className="standLine standLabel"><span>№</span><span>Компания</span><span>Кейсы</span><span>Баллы</span><span/></div>
 {subset.slice(0,limit).map(c=><button key={c.inn} className={'standLine standItem'+(c.rank<=10?' best':'')} onClick={()=>open(c)}>
 <b className="standingPlace" data-rank={c.rank}>{c.rank}</b>
 <span className="standingName">{c.short}{c.rank<=10&&<Trophy aria-label="Топ-10" size={15}/>}</span>
 <span className="standingCases">{c.caseCount}</span>
 <strong className="standingPoints">{points(c.score)}</strong><ChevronRight size={17}/></button>)}
  {!subset.length&&<Empty>Таких компаний не нашли. Попробуйте другое название.</Empty>}</div>
 {limit<subset.length&&<button className="secondary full" onClick={()=>setLimit(limit+25)}>Ещё компании · {subset.length-limit}</button>}
 {help&&<Modal title="Как считаем баллы" close={()=>setHelp(false)}>
 <p className="small muted">Источник · {s.source.source} · проверка {new Date(s.source.checked).toLocaleString('ru-RU',{timeZone:'Asia/Omsk'})} по Омску. Кейсы и мероприятия учебные.</p>
 {s.source.error&&<p className="error">{s.source.error}</p>}
 <p><b>Кейсы.</b> Координатор проверяет задачи от компаний. За одобренный кейс начисляем +{s.caseValue}, за принятый результат один раз +{s.bonuses.closed}, за подтверждённую стажировку +{s.bonuses.intern}. Дубли, заявки на проверке и возвраты не учитываются. Итог может быть выше 100.</p>
 <p><b>Мероприятия.</b> Учитываем опубликованные мероприятия, которые уже начались. Связываем их с организациями по ИНН. Для каждого показателя делим значение компании на максимум по выборке и умножаем на вес. Сумму делим на сумму весов и умножаем на 100.</p>
 <p>Годовой период с {asLocal(s.since)} по {asLocal(s.today)}. Дни считаем включительно в пределах периода, по каждому событию отдельно. Месяц учитываем один раз, если в нём был хотя бы один день мероприятия в пределах периода.</p>
 {keys.map(k=><div key={k} className="apart metric"><span>{metrics[k]}</span><b>{s.weights[k]}</b></div>)}
 <Note>При равенстве баллов сравниваем число принятых кейсов, потом мероприятий за год, затем ИНН по возрастанию. Сортировка по кейсам сохраняет общее место слева. Нажмите на компанию, чтобы проверить вклад каждого показателя.</Note>
 </Modal>}
 </section>
}

type Preview={valid:number;duplicates:number;errors:string[];preview:any[];sha?:string}&Stats
function Summary({stats}:{stats:Stats}){
 return <div className="summary">{[['Строк',stats.total],['Омск · действуют',stats.active],['Другой регион',stats.outside],['Не действуют',stats.inactive],['Повторы',stats.duplicates],['Ошибки',stats.invalid]].map(([label,n])=><div key={label}><small>{label}</small><b>{n}</b></div>)}</div>
}
export function Upload({s,change,registry=false}:Context&{registry?:boolean}){
 const [file,setFile]=useState<File|null>(null),[preview,setPreview]=useState<Preview>(),[error,setError]=useState(''),[busy,setBusy]=useState(false)
 const path='import/'+(registry?'registry':'events')
 const [demo,example]=useState<false|true|"plan">(false)
 const upload=async(confirm:boolean,sample:boolean|"plan"=false)=>{
  if(!file&&!sample)return
  const body=new FormData()
  if(sample)body.set(sample==='plan'?'plan':'example','true')
  else if(file)body.set('file',file)
  example(sample)
  body.set('version',String(s.version));body.set('confirm',String(confirm))
  setError('');setBusy(true)
  try{
   if(confirm)await change(path,body,()=>{setPreview(undefined);setFile(null);example(false)})
   else setPreview(await api(path,body))
  }catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 return <div className="upload">
 {!registry&&<div className="apart"><a className="textBtn" href="/template.csv" download><Download size={17}/>Шаблон CSV</a><a className="textBtn" href="/plan.csv" download><Download size={17}/>План 2027/28</a></div>}
 <p className="muted small">{registry?'ИНН, наименование, статус. До 32 МБ. Загруженный срез действует только в этом учебном пространстве.':'До 300 строк, 1 МБ. Даты в формате ГГГГ-ММ-ДД. Публикация только после одобрения модератора.'} UTF-8 или Windows-1251.</p>
 <label className="file"><FileUp/><span>{file?.name||'Выберите файл CSV'}</span><input type="file" key={file?'picked':'empty'} accept=".csv,text/csv" onChange={e=>{setFile(e.target.files?.[0]||null);setPreview(undefined);example(false);setError('')}}/></label>
 {!registry&&!file&&!preview&&<button className="secondary full" disabled={busy} onClick={()=>upload(false,'plan')}>Проверить приложение 1 · 17 событий</button>}
 {!registry&&!file&&!preview&&<button className="secondary full" disabled={busy} onClick={()=>upload(false,true)}>Проверить на примере · 2 события</button>}
 {error&&<p className="error" role="alert">{error}</p>}
 {preview?(<><h4>{demo==='plan'?'Приложение 1 · план 2027/28':demo?'Встроенный пример · events.csv':'Проверка файла'}</h4>
 {demo==='plan'&&<Note>Сохраняем сроки из плана. Для поиска по датам берём полные указанные месяцы, а для «в течение года» — с 1 сентября 2027 по 31 августа 2028 года.</Note>}
 {registry?<Summary stats={preview}/>:<p>Новых — {preview.valid}, повторов — {preview.duplicates}, ошибок — {preview.errors.length}</p>}
 {preview.preview.map((x,i)=><div className="sample" key={i}>{x.title||x.short} · {x.planPeriod||x.start||x.inn}</div>)}
 {preview.errors?.slice(0,12).map(x=><p className="error small" key={x}>{x}</p>)}
 <button className="primary full" disabled={busy||(!registry&&!preview.valid)} onClick={()=>upload(true,demo)}>{registry?'Применить реестр':'Передать на модерацию · '+preview.valid}</button><button className="textBtn full" disabled={busy} onClick={()=>{setPreview(undefined);example(false);setFile(null)}}>Выбрать другой файл</button></>):file&&<button className="primary full" disabled={busy} onClick={()=>upload(false)}>{busy?'Проверяем…':'Проверить файл'}</button>}</div>
}

export function Editor({s,change,item,close}:{item?:Item;close:()=>void}&Context){
 const [inn,setInn]=useState(item?.inn||'')
 const [start,date]=useState(item?.start||s.today)
 const [end,until]=useState(item?.end||s.today)
 const [company,search]=useState('')
 function submit(e:FormEvent<HTMLFormElement>){
  e.preventDefault()
  const data=Object.fromEntries(new FormData(e.currentTarget))
  change('event',{event:{...data,inn},id:item?.id},close)
 }
 return <Modal title={item?'Правка события № '+eventNumber(item):'Новое мероприятие'} close={close}><form onSubmit={submit}>
 <label>Наименование мероприятия<input required name="title" defaultValue={item?.title} maxLength={350}/></label>
 <label>№ п/п в плане<input name="planNo" inputMode="numeric" pattern="[1-9][0-9]{0,8}" placeholder="Назначить автоматически" defaultValue={item?.planNo}/></label>
 {item&&planLabel(item)&&<Note>{planLabel(item)}. При переносе события в календаре останутся уточнённые даты.</Note>}
 {item?.project&&<Note>Дату защиты меняет координатор в паспорте проекта. Остальные поля можно уточнить здесь.</Note>}
 <div className="sides"><label>Начало<input required readOnly={!!item?.project} type="date" name="start" value={start} onChange={e=>{date(e.target.value);if(end<e.target.value)until(e.target.value)}}/></label><label>Окончание<input required readOnly={!!item?.project} type="date" min={start} name="end" value={end} onChange={e=>until(e.target.value)}/></label></div>
 <div className="sides"><label>Время в Омске<input type="time" name="time" readOnly={!!item?.project} defaultValue={item?.time??'10:00'}/></label><label>Формат<input name="kind" required defaultValue={item?.kind||'Встреча'} list="kinds"/></label></div>
 <datalist id="kinds">{[...new Set(s.events.map(e=>e.kind))].map(k=><option key={k}>{k}</option>)}</datalist>
 <label>Место<input name="place" defaultValue={item?.place} placeholder="Площадка или онлайн"/></label>
 <label>Участники через запятую<input required name="audience" defaultValue={item?.audience.join(', ')} placeholder="Школьники, Студенты, Специалисты"/></label>
 <label>Краткое описание<textarea name="description" rows={3} required defaultValue={item?.description} maxLength={1800}/></label>
 <label>Поиск компании в реестре<input placeholder="Название или ИНН" value={company} onChange={e=>search(e.target.value)}/></label>
 <label>Ответственные за реализацию<select value={inn} onChange={e=>setInn(e.target.value)}><option value="">Другая организация</option>
 {s.companies.filter(c=>c.inn===inn||norm(c.name+c.inn).includes(norm(company))).map(c=><option key={c.inn} value={c.inn}>{c.short} · {c.inn}</option>)}</select></label>
 {!inn&&<label>Название организации<input required name="organizer" defaultValue={item?.organizer}/></label>}
 <footer><button type="button" className="secondary" onClick={close}>Отмена</button><button className="primary">{item?'Сохранить изменения':'Опубликовать'}</button></footer>
 </form></Modal>
}

export function Inbox({s,change,edit}:{edit:(e?:Item)=>void}&Context){
 const mod=s.role==='moderator'
 const list=s.events.filter(e=>mod?e.status==='pending':e.author===s.login)
 const [reject,set]=useState<Item>(),[reason,comment]=useState('')
 return <>
 <div className="pageHead apart"><div><h1>{mod?'Модерация':'Заявки партнёра'}</h1><p>{mod?'Одобренные мероприятия появятся в открытом календаре.':'Импортируйте план мероприятий и следите за решением модератора.'}</p></div>{mod&&<button className="primary" onClick={()=>edit()}><Plus size={18}/>Создать</button>}</div>
 <div className={mod?'':'columns work'}>
 {!mod&&<section className="pane box"><h2>Импорт мероприятий</h2><Upload s={s} change={change}/></section>}
 <section><h2>{mod?'На проверке':'Мои мероприятия'} <span className="count">{list.length}</span></h2>
 {!list.length&&<Empty>{mod?'Новых заявок нет. Войдите как партнёр и загрузите шаблон CSV.':'Здесь появятся мероприятия, переданные на проверку.'}</Empty>}
 {list.map(e=><article key={e.id} className="pane box request"><div className="tags"><span className="badge">{{pending:'На проверке',rejected:'Возвращено',published:'Опубликовано'}[e.status]}</span><small>№ {eventNumber(e)} · {e.author}</small></div>
 <h3>{e.title}</h3>{planLabel(e)&&<p className="planInfo">{planLabel(e)}</p>}<b className="small">{[period(e),e.time,e.kind].filter(Boolean).join(' · ')}</b><p>{e.description}</p>
 <p className="small muted">{e.organizer} · {e.inn} {e.place}<br/>{e.audience.join(', ')}</p>
 {e.reason&&<p className="error">{e.reason}</p>}
 {mod&&<div className="actions"><button className="primary" onClick={()=>change('event',{id:e.id,action:'approve'})}><Check size={17}/>Одобрить</button><button className="secondary" onClick={()=>edit(e)}><Pencil size={16}/>Изменить</button><button className="textBtn" onClick={()=>{set(e);comment('')}}>Вернуть</button></div>}</article>)}</section>
 </div>
 {reject&&<Modal title="Вернуть заявку" close={()=>set(undefined)}><label>Что исправить<textarea value={reason} onChange={e=>comment(e.target.value)}/></label><button className="primary full" disabled={!reason.trim()} onClick={()=>change('event',{action:'reject',id:reject.id,reason},()=>set(undefined))}>Вернуть партнёру</button></Modal>}
 </>
}

function Share({s,change}:Context){
 const [status,feedback]=useState('')
 const link=location.origin+'/?room='+s.shareCode
 return <><h2>Общее пространство</h2>
 <p>Откройте ссылку на другом устройстве. Гости видят публикации и рейтинг. Для работы по ролям создайте учётные записи ниже. Быстрый вход по общей ссылке отключён.</p>
 {s.shareCode?<><label>Ссылка для просмотра<input readOnly value={link} onFocus={e=>e.target.select()}/></label>
 <div className="actions"><button className="secondary" onClick={async()=>{try{await navigator.clipboard.writeText(link);feedback('Скопировано')}catch{feedback('Выделите ссылку и скопируйте вручную')}}}>Копировать ссылку</button>
 <button className="textBtn" onClick={()=>{feedback('');change('admin/share',{enable:false})}}>Отключить ссылку</button></div>
 <small role="status">{status}</small></>:<button className="secondary" onClick={()=>change('admin/share',{enable:true})}>Создать ссылку</button>}<hr/></>
}

export function Admin({s,change}:Context){
 const [tab,go]=useState(0),[weights,set]=useState<Weights>(s.weights),[reset,ask]=useState(false)
 const [role,assign]=useState<keyof typeof roles>('partner'),[blank,empty]=useState(false)
 const [bonuses,setBonuses]=useState(s.bonuses)
 const labels={case:'Одобренный кейс',closed:'Принятый результат',intern:'Подтверждённая стажировка'}
 const sum=keys.reduce((a,k)=>a+weights[k],0)
 function user(e:FormEvent<HTMLFormElement>){
  e.preventDefault()
  const form=e.currentTarget
  change('admin/user',Object.fromEntries(new FormData(form)),()=>form.reset())
 }
 return <>
 <div className="pageHead"><h1>Управление</h1><p>Настройки этого демонстрационного пространства</p></div>
 <div className="chips adminTabs">{['Веса рейтинга','Реестр','Пользователи','Журнал'].map((l,i)=><button className={tab===i?'chosen':''} key={i} onClick={()=>go(i)}>{l}</button>)}</div>
 <div className="pane box settings">
 {tab===0&&<><h2>Веса рейтинга</h2><p className="muted">Целые числа от 0 до 100. Значения за пределами диапазона заменяются ближайшей границей. Сумма нормируется автоматически.</p>
 {keys.map(k=><div className="weight" key={k}><label htmlFor={k}>{metrics[k]}</label><input aria-label={metrics[k]+' ползунок'} type="range" min="0" max="100" value={weights[k]} onChange={e=>set({...weights,[k]:+e.target.value})}/><input id={k} type="number" inputMode="numeric" min="0" max="100" value={weights[k]} onFocus={e=>e.target.select()} onBlur={e=>{e.target.value=String(weights[k])}} onChange={e=>{const v=weightValue(e.target.value);if(e.target.value)e.target.value=String(v);set({...weights,[k]:v})}}/></div>)}
 <h3>Баллы за работу со студентами</h3>
 <p className="muted small">Прибавляются к оценке за мероприятия. Ноль отключает начисление по выбранному показателю.</p>
 {(Object.keys(labels) as (keyof typeof labels)[]).map(k=><div className="weight" key={k}><label htmlFor={'bonus-'+k}>{labels[k]}</label><input aria-label={labels[k]+' ползунок'} type="range" min="0" max="100" value={bonuses[k]} onChange={e=>setBonuses({...bonuses,[k]:+e.target.value})}/><input id={'bonus-'+k} type="number" inputMode="numeric" min="0" max="100" value={bonuses[k]} onFocus={e=>e.target.select()} onBlur={e=>{e.target.value=String(bonuses[k])}} onChange={e=>setBonuses({...bonuses,[k]:weightValue(e.target.value)})}/></div>)}
 {!sum&&<p className="error">Задайте положительный вес хотя бы одному показателю.</p>}
 <footer><span>Сумма весов · {sum}</span><button className="primary" disabled={!sum} onClick={()=>change('admin/weights',{weights,bonuses})}>Сохранить веса</button></footer></>}
 {tab===1&&<><h2>Федеральный реестр</h2><p>{s.source.source}</p><p className="small muted">Проверка источника каждые 60 секунд. Выборка по префиксу ИНН 55 и статусу «Действует». Загруженный вручную срез заменяет её до возврата к автообновлению.</p>
 {s.source.error&&<p role="alert" className="error">{s.source.error}</p>}
 <Summary stats={s.source.stats}/><p className="small hash">SHA-256 · {s.source.sha}</p>
 <button className="secondary" onClick={()=>change('admin/refresh',{})}><RefreshCw size={17}/>Обновить из источника</button><hr/><h3>Другой снимок реестра</h3><Upload s={s} change={change} registry/></>}
 {tab===2&&<><h2>Права внешних кабинетов</h2>
 <p>{s.centerOnly?'Режим центра. Студент, кафедра и компания могут только просматривать свои данные. Изменения вносит координатор.':'Совместная работа. Студент сдаёт работу, компания принимает результат, кафедра проверяет документы.'}</p>
 <button className="secondary" onClick={()=>change('admin/mode',{centerOnly:!s.centerOnly})}>{s.centerOnly?'Включить совместную работу':'Включить режим центра'}</button><hr/>{!s.shared&&<Share s={s} change={change}/>}<h2>Регистрация пользователя</h2><p className="muted small">Используйте только учебные данные. Вход доступен здесь и по общей ссылке этого календаря.</p>
 <form onSubmit={user}><label>Логин<input required name="login" autoComplete="off" minLength={3} maxLength={32}/></label><label>Пароль<input required minLength={8} maxLength={128} type="password" autoComplete="new-password" name="password" placeholder="От 8 символов"/></label>
 <label>Роль<select name="role" value={role} onChange={e=>assign(e.target.value as keyof typeof roles)}>{(['partner','moderator','admin','coord','student','chair','customer','university'] as const).map(k=><option key={k} value={k}>{roles[k]}</option>)}</select></label>
 {s.scopes?.[role]&&<label>Область доступа<select name="scope" required key={role}>{s.scopes[role].map(k=><option key={k} value={k}>{k==='all'?'Весь центр':role==='coord'||role==='chair'?'Кафедра '+k:role==='university'?'Вуз '+k:role==='student'?'Вуз '+k.replace(':',' · '):k.startsWith('inn:')?s.companies.find(c=>c.inn===k.slice(4))?.short+' · '+k.slice(4):k==='П01'?'П01 · Севен битс':k}</option>)}</select></label>}
 <div className="sides"><label>Срок назначения<input name="until" type="date" min={s.today}/></label><label>Основание<input name="basis" required defaultValue="Учебный доступ"/></label></div>
 <button className="primary"><UserRoundPlus size={17}/>Создать пользователя</button></form>
 {s.users?.map(u=><div key={u.login} className="rowLink"><span><b>{u.login}</b> · {roles[u.role]} {u.scope}<small>{u.basis} {u.until&&u.until!=='9999-12-31'&&'до '+asLocal(u.until)}</small></span>{u.revoked?'Отозван':u.login!==s.login&&<button className="textBtn" onClick={()=>change('admin/revoke',{login:u.login})}>Отозвать</button>}</div>)}</>}
 {tab===3&&<><h2>Последние действия</h2>{s.audit?.map((e,i)=><p key={i}><small>{e.at} · {e.who}</small><br/>{e.what}</p>)}{!s.audit?.length&&<p>Изменений ещё не было.</p>}
 {!!s.denials?.length&&<><hr/><h3>Отказы в доступе</h3>{s.denials.map((x,i)=><p key={i}><small>{x.at} · {x.who}</small><br/>Раздел API · {x.what}</p>)}</>}
 {!s.shared&&<><hr/><div className="actions"><button className="secondary" onClick={()=>{empty(false);ask(true)}}>Восстановить демоданные</button><button className="secondary" onClick={()=>{empty(true);ask(true)}}>Начать с пустого реестра</button></div></>}</>}
 </div>
 {reset&&<Modal title={blank?'Начать без участников?':'Вернуть исходный пример?'} close={()=>ask(false)}><p>Все изменения центра, пользователи, общая ссылка и журнал этого пространства будут удалены. {blank&&'Для загрузки списка сначала согласуйте правила группы А.'}</p><button className="primary" onClick={()=>change('admin/reset',{confirm:'reset',blank},()=>location.reload())}>Подтвердить сброс</button></Modal>}
 </>
}
