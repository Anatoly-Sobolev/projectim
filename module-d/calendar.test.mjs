import test from 'node:test'
import assert from 'node:assert/strict'
import {emptyFilter,select,omskTime,weightValue} from './src/model.ts'
test('Поле веса не допускает выхода за диапазон с клавиатуры',()=>{
 assert.deepEqual(['0','0000','-2','5','100','101','000000923333','1e1000',''].map(weightValue),[0,0,0,5,100,100,100,100,0])
})

const today='2027-03-19'
const event={id:1,title:'Практикум по проектированию интерфейсов',start:today,end:today,time:'15:00',
  kind:'Мастер-класс',place:'Омск',inn:'5500000001',organizer:'ОмГТУ',audience:['Студенты','Специалисты'],
  description:'Разберём пользовательское интервью',status:'published'}
const events=[{...event,id:8,time:'16:00',title:'Программирование',inn:'',organizer:'Центр',description:'Работа с данными',audience:['Студенты']},
 {...event,id:2,start:'2027-04-04',end:'2027-04-05',title:'Вечер открытых проектов',description:'Практика',audience:['Школьники'],inn:'',organizer:'Центр'},
 {...event,id:99,status:'pending'},event]
test('Поиск по номеру внутри месяца и исходному сроку приложения 1',()=>{
 const rows=[{...event,id:137,planNo:'2',planPeriod:'В течение месяца',planMonth:'Сентябрь 2027 г.',audience:['Обучающиеся 8-10 кл.']}]
 assert.deepEqual(ids({num:'2',q:'сентябрь в течение месяца',plan:true,audience:'Школьники'},rows),[137])
 assert.deepEqual(ids({num:'137'},rows),[])
})
const map=new Map([[event.inn,{rank:10,name:'Омский технический университет'}]])
const ids=(filter,list=events)=>select(list,map,today,{...emptyFilter,...filter},'15:30').map(x=>x.id)

test('Первое за день и ближайшее время по Омску',()=>{
 assert.equal(omskTime(Date.parse('2027-03-19T09:30:00Z')),'15:30')
 assert.deepEqual(ids({}),[1,8,2])
 assert.deepEqual(ids({next:true}),[8,2])
 assert.deepEqual(ids({},[events[1],events[2]]),[2])
 assert.deepEqual(ids({},[events[1],{...event,id:5,start:'2027-03-18'}]),[2,5])
 assert.deepEqual(ids({},[...events,{...event,id:5,start:'2027-03-18'}]),[1,8,5,2])
})
test('Шесть полей плана и свободный поиск',()=>{
 for (const f of [{num:'1'},{title:'ИНТЕРФЕЙСОВ'},{from:today,to:today,org:'ОмГТУ'},{audience:'Специалисты'},
  {description:'разберем'}, {org:'ОмГТУ'}, {q:'интервью 19.03.2027 ОмГТУ'}, {q:'омский технический'}]) {
  assert.deepEqual(ids(f),[1])
 }
})
test('Период включает последнюю дату, заявки скрыты, рекомендации только для топ-10',()=>{
 assert.deepEqual(ids({from:'2027-04-05',to:'2027-04-05'}),[2])
 assert.deepEqual(ids({num:'99',archive:true}),[])
 assert.deepEqual(ids({top:true}),[1])
 assert.deepEqual(ids({audience:'Школьники'}),[2])
})
