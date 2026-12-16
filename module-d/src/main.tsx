import {createRoot} from 'react-dom/client'
import {useEffect,useState,type FormEvent} from 'react'
import {CalendarDays,ChartNoAxesColumn,LogIn,LogOut,UserRound,ShieldCheck,Check, X,Settings2,FileSpreadsheet,ChevronRight,MapPin,RefreshCw} from 'lucide-react'
import {Calendar} from './calendar'
import {Modal,Detail,CompanyInfo,Note} from './ui'
import {State,Company,Item,roles,Role} from './model'
import {api,Admin,Rating,Inbox,Editor,type Change} from './work'
import './style.css'
import {Center,Entrance} from './center'
import {PanelsTopLeft,House} from 'lucide-react'
import './desks.css'
import './campus.css'
import './panorama.css'

type Page='home'|'projects'|'calendar'|'ranking'|'work'
const accounts={university:'Uni21Demo!',coord:'Coord21!',student:'Student21!',chair:'Chair21!',customer:'Customer21!',partner:'Partner21!',moderator:'Moderator21!',admin:'Admin21!'}
const landing=new URLSearchParams(location.search).get('view')

function Login({s,enter}:{s:State;enter:(login:string,password:string)=>void}){
 function submit(e:FormEvent<HTMLFormElement>){e.preventDefault();const d=new FormData(e.currentTarget);enter(String(d.get('login')),String(d.get('password')))}
 return <>
 {s.login&&<button className="secondary full" onClick={()=>enter('','')}><LogOut size={17}/>Выйти из аккаунта {s.login}</button>}
 {!s.shared&&<><p>Выберите роль для проверки. При смене роли данные в этом браузере сохраняются.</p>
 {(Object.keys(accounts) as (keyof typeof accounts)[]).map(login=><button className="rowLink roleBtn" key={login} onClick={()=>enter(login,accounts[login])}><span>{roles[login]}<small>{{university:'Кафедры, проекты и сводка вуза',coord:'Реестр, защиты, решения и ведомости',student:'Проекты, портфолио и сертификаты',chair:'Документы, студенты и ведомости',customer:'Кейсы, отклики и приёмка проектов',partner:'Загрузить план мероприятий из CSV',moderator:'Добавить событие или проверить заявку',admin:'Назначения, рейтинг и реестр компаний'}[login]}</small></span><ChevronRight/></button>)}
 </>}
 <details open={s.shared}><summary>Войти по логину и паролю</summary><form onSubmit={submit}><label>Логин<input required name="login" autoComplete="username"/></label><label>Пароль<input required name="password" type="password" autoComplete="current-password"/></label><button className="primary full">Войти в аккаунт</button></form></details>
 <Note>Учебная среда. Новых пользователей регистрирует администратор. Не вводите личные данные и настоящие пароли.</Note></>
}

function App(){
 const [s,set]=useState<State>(),[page,go]=useState<Page>(landing==='calendar'||landing==='ranking'||landing==='home'||landing==='work'?landing:'projects'),[login,ask]=useState(false)
 const [event,detail]=useState<Item>(),[co,company]=useState<Company>(),[editing,edit]=useState<Item|null>(),[busy,wait]=useState(false)
 const [error,warn]=useState(''),[msg,notify]=useState('')
 const reload=async()=>{const state:State=await api('state');set(state);return state}
 useEffect(()=>{reload().catch(err=>warn(err.message))},[])
 useEffect(()=>{
  if(!s||busy||login||event||co||editing!==undefined||!['home','calendar','ranking'].includes(page))return
  let active=true,loading=false
  const refresh=async()=>{
   if(document.hidden||loading)return
   loading=true
   try{
    const next:State=await api('state')
    if(active)set(next)
   }catch{/* При временном обрыве связи сохраняем открытый список. */}
   finally{loading=false}
  }
  const timer=setInterval(refresh,60000)
  document.addEventListener('visibilitychange',refresh)
  return()=>{active=false;clearInterval(timer);document.removeEventListener('visibilitychange',refresh)}
 },[s,page,busy,login,event,co,editing])
 useEffect(()=>{if(!msg)return;const t=setTimeout(()=>notify(''),4500);return()=>clearTimeout(t)},[msg])
 const close=()=>{detail(undefined);company(undefined);edit(undefined);ask(false)}
 const navigate=(p:Page)=>{go(p);close();window.scrollTo(0,0);const url=new URL(location.href);url.searchParams.set('view',p);history.replaceState(null,'',url)}
 const change:Change=async(url,data,after)=>{
  if(busy)return
  wait(true);warn('');notify('')
  try{
   const res=await api(url,data instanceof FormData?data:{...data,version:s?.version})
   const next=await reload()
   if(url==='login')navigate(next.center?'projects':next.role==='guest'?(page==='work'?'home':page):'work')
   after?.()
   if(url!=='login')notify(res.message||'Сохранено')
  }catch(err){warn((err as Error).message)}finally{wait(false)}
 }
 const alerts=error?<Modal title="Не удалось выполнить действие" close={()=>warn('')}><p role="alert">{error}</p><button className="primary full" onClick={()=>{warn('');if(!s||error.includes('Обновите'))location.reload()}}>{!s||error.includes('Обновите')?'Обновить страницу':'Понятно'}</button></Modal>:null
 if(!s)return <main aria-live="polite"><div className="empty">{error?<><p>{error}</p><a href="/">Открыть личную демоверсию</a></>:'Открываем Единый проектный центр…'}</div></main>
 const workName=s.role==='partner'?'Импорт':s.role==='moderator'?'Модерация':s.role==='admin'?'Управление':''
 const WorkIcon=s.role==='partner'?FileSpreadsheet:s.role==='moderator'?ShieldCheck:Settings2
 const atHome=page==='home'||(page==='projects'&&!s.center)||(page==='work'&&!workName)
 const pending=s.events.filter(e=>e.status==='pending').length
 const open=(e:Item)=>{company(undefined);detail(e)}
 const inspect=(c:Company)=>{detail(undefined);company(c)}
 const editor=(e?:Item)=>{detail(undefined);edit(e||null)}
 return <>
 <header className="site"><div className="wrap">
 <button className="brand" onClick={()=>navigate('home')}><img src="/web/mark.svg" width="38" height="38" alt=""/><span>Единый<br/>проектный центр</span></button>
 <nav aria-label="Разделы" className="mainNav"><button aria-current={atHome?'page':undefined} onClick={()=>navigate('home')}><House/>Главная</button>
 {s.center&&<button aria-current={page==='projects'?'page':undefined} onClick={()=>navigate('projects')}><PanelsTopLeft/>Кабинет</button>}
 <button aria-current={page==='calendar'?'page':undefined} onClick={()=>navigate('calendar')}><CalendarDays/>Календарь</button>
 <button aria-current={page==='ranking'?'page':undefined} onClick={()=>navigate('ranking')}><ChartNoAxesColumn/>Рейтинг</button>
 {workName&&<button aria-current={page==='work'?'page':undefined} onClick={()=>navigate('work')}><WorkIcon/>{workName}{pending>0&&s.role==='moderator'&&<i>{pending}</i>}</button>}</nav>
 <div className="loginGroup"><span className="place"><MapPin size={16}/>Омск</span><button className="login" onClick={()=>ask(true)}>{s.login?<UserRound/>:<LogIn/>}{s.login?roles[s.role]:'Войти'}</button></div>
 </div></header>
 <main className="wrap" aria-busy={busy} data-page={page} data-role={s.role}>
 {s.shared&&<div className="sharedInfo"><span>Общее пространство · {roles[s.role]}</span><a href="/">Личная демоверсия</a></div>}
 {atHome&&<Entrance inspect={inspect} s={s} enter={login=>s.role===login?navigate('projects'):s.shared?ask(true):change('login',{login,password:accounts[login]})} open={open} calendar={()=>navigate('calendar')} rank={()=>navigate('ranking')}/>}
 {page==='projects'&&s.center&&s.centerOnly&&['student','customer','chair'].includes(s.role)&&<Note>Режим центра · Для исправления данных обратитесь к координатору. {!s.shared&&'Для обмена файлами и работы с кейсами администратор может включить совместную работу в разделе «Пользователи».'}</Note>}
 {page==='projects'&&s.center&&<Center key={s.role+s.login} s={s} change={change} rank={()=>navigate('ranking')}/>}
 {page==='calendar'&&<Calendar s={s} open={open} company={inspect} ranking={()=>navigate('ranking')} create={()=>editor()}/>}
 {page==='ranking'&&<Rating s={s} open={inspect} admin={()=>navigate('work')}/>}
 {page==='work'&&workName&&(s.role==='admin'?<Admin s={s} change={change}/>:<Inbox s={s} change={change} edit={editor}/>)}
 <footer className="end"><span>Единый проектный центр · ПИН-код · {s.release}</span><span>Учебные данные · Время омское (UTC+6)</span><button className="textBtn" onClick={()=>location.reload()}><RefreshCw size={14}/>Обновить</button></footer>
 </main>
 {login&&<Modal title={s.login?'Сменить роль':'Вход в Единый проектный центр'} close={close}><Login s={s} enter={(login,password)=>change('login',{login,password})}/></Modal>}
 {event&&<Modal title="Мероприятие" close={close}><Detail event={event} co={s.companies.find(c=>c.inn===event.inn)} open={inspect} edit={s.role==='moderator'?()=>editor(event):undefined}/></Modal>}
 {co&&<Modal title="Карточка компании" close={close}><CompanyInfo co={co} s={s} open={open}/></Modal>}
 {editing!==undefined&&<Editor s={s} change={change} item={editing||undefined} close={close}/>}
 {msg&&<div className="toast" role="status"><Check size={18}/>{msg}<button className="icon" aria-label="Закрыть уведомление" onClick={()=>notify('')}><X/></button></div>}
 {alerts}
 </>
}
createRoot(document.getElementById('root')!).render(<App/>)
