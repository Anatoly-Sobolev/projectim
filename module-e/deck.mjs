// Из каталога проекта запустить node module-e/deck.mjs <временный_каталог>.
// Требуются @oai/artifact-tool и sharp. Все снимки сделаны на учебных данных.
import {createRequire} from 'node:module';
import {randomUUID} from 'node:crypto';
import {fileURLToPath,pathToFileURL} from 'node:url';
import path from 'node:path';
import fs from 'node:fs/promises';
const dir=path.dirname(fileURLToPath(import.meta.url));
const build=path.resolve(process.argv[2]||'tmp/e');
await fs.mkdir(build,{recursive:true});
const req=createRequire(path.join(build,'make.cjs'));
const {Presentation,PresentationFile}=await import(pathToFileURL(req.resolve('@oai/artifact-tool')).href);
const sharp=req('sharp');
const doc=Presentation.create({slideSize:{width:1280,height:720}});
const ink='#102E46', sea='#006D65', bg='#F3F7FA', dim='#425F74', mint='#A0EFDC', sun='#FFCD75', white='#FFFFFF';
const speech=(await fs.readFile(path.join(dir,'speech.md'),'utf8')).replaceAll('\r','');
const turns=[...speech.matchAll(/^## (\d+)\. (.*?) +· +(\d+:\d+)–(\d+:\d+)\n([^\n]+)/gm)];
const notes=turns.map(m=>m[5]);
if(turns.some((t,i)=>+t[1]!==i+1))throw Error('Проверьте порядок реплик в докладе');
if(notes.length!==10)throw Error('Нужны десять реплик');
let s,pg=0,seq=0;
const darkSlides=new Set();
const family='Segoe UI';
const points=px=>(Math.round(px*1.5)/2)+'pt';
const page=(c=bg)=>{
  s=doc.slides.add();s.background.fill=c;
  s.speakerNotes.textFrame.setText(notes[pg++]);
  if(c===ink)darkSlides.add(pg);
};
const txt=(t,left,top,width,fsz,bold=false,col=ink,ld=1.22,align='left',role='')=>{
  t.split('\n').forEach((line,i)=>{
    const y=top+i*ld*fsz;
    const pos={left,top:y,width,height:fsz*1.35};
    if(left<0||left+width>1281||y+fsz*1.2>720)throw Error('Вне страницы '+pg+' '+line);
    const a=s.shapes.add({name:role||pg+'-'+(++seq)+' '+line.slice(0,20),geometry:'textbox',position:pos,fill:'none',line:{fill:'none',style:'solid',width:0}});
    a.text=line;
    a.text.style={typeface:family,fontSize:points(fsz),bold,color:col,alignment:align,verticalAlignment:'top',autoFit:'none',wrap:'none',insets:{left:0,right:0,top:0,bottom:0}};
  });
};
const shot=async(n,x,y,w,alt)=>{
 const blob=await fs.readFile(path.join(dir,'screens',n+'.png'));
 const m=await sharp(blob).metadata();
 const h=m.height*w/m.width;
 if(x+w>1281||y+h>721)throw Error('Снимок вне страницы '+n);
 s.images.add({name:n,alt,blob,contentType:'image/png',fit:'contain',position:{left:x,top:y,width:w,height:h}});
};
const art=async(n,x,y,w,h,colour)=>{
 let img=sharp(path.join(dir,'../module-d/web',n+'.svg'),{density:360}).resize({height:h*2});
 if(n!=='omsk'){
   const center=n==='omgtu'?534:518;
   img=img.extract({top:0,left:Math.round(2*center*h/360-w),width:w*2,height:h*2});
 }
 const blob=await img.flatten({background:colour}).png().toBuffer();
 s.images.add({name:n,alt:'Омск. Иллюстрация из приложения',blob,contentType:'image/png',fit:'contain',position:{left:x,top:y,width:w,height:h}});
};
const title=(t,sz=47)=>{
  if(t.endsWith('.'))throw Error('Проверьте заголовок '+pg);
  txt(t,60,37,1160,sz,true,ink,1.22,'left','Title');
};
const foot=t=>txt(t,62,619,1156,14.67,false,darkSlides.has(pg)?'#C6DCE5':dim,1.2,'left','Source');
function addFooter(slide,number){
  const dark=darkSlides.has(number), main=dark?white:ink, minor=dark?'#C6DCE5':dim, accent=dark?mint:sea;
  const speaker=turns[number-1][2], baseline=665;
  const style={typeface:family,fontSize:'14pt',bold:true,color:main,alignment:'left',verticalAlignment:'top',
    autoFit:'none',wrap:'none',insets:{left:0,right:0,top:0,bottom:0}};
  const label=(name,text,left,width,opts)=>{
    const a=slide.shapes.add({name,geometry:'textbox',position:{left,top:baseline,width,height:32},
      fill:'none',line:{fill:'none',style:'solid',width:0}});
    a.text=text;
    a.text.style={...style,...opts};
  };
  label('Project','Единый проектный центр',62,328,{color:accent});
  label('Team','Команда № 21 «ПИН-код»',400,344,{color:minor,bold:false});
  label('Speaker',speaker,760,318,{alignment:'right'});
  // В поле номера хранится номер текущего слайда. Формат счётчика совпадает с паспортом.
  const runs=[...(number<10?[{text:'0'}]:[]),{text:String(number),fieldType:'slidenum'},{text:' / '+turns.length}];
  const field=slide.shapes.add({proto:{id:randomUUID(),type:1,name:'Page number',
    paragraphs:[{runs}],children:[],levelsStyles:[],effects:[],citations:[]}});
  field.position={left:1090,top:660,width:128,height:38};
  field.text.style={...style,alignment:'right',fontSize:'17pt',color:dark?sun:sea};
}

page(ink);
await art('omsk',364,335,916,315,ink);
txt('iТИгры 2026     /     Цифровая трансформация',64,48,1100,26,true,mint);
txt('Почему одной летней\nпрактики мало?',60,105,1130,77,true,white,1.09,'left','Title');
txt('Если компания меняет технологию осенью,\nстуденту нужен проект в этом же семестре.',64,300,920,30,false,white,1.28);
txt('Стратегия цифровой трансформации Омской области,\nраздел 4.1 о новых требованиях к навыкам',64,551,555,16,false,'#CBDEE9',1.22);

txt('Приложение «Единый проектный центр»',64,431,700,25,true,sun);

page(white);
title('Почему СибАДИ ждёт подключения?',49);
txt('7 из 11',55,146,535,126,true,sea);
txt('проектов в ОмГТУ объединяют\nстудентов из разных групп',63,326,557,31,true,ink,1.24);
txt('На эти команды приходится\n31 из 39 записей об участии.',64,454,550,26,false,dim,1.32);
txt('Списки лежат в таблицах, сроки\nобсуждают в чатах, результаты\nхранятся в разных базах и CRM.\nВсё сверяет координатор.',635,149,590,30,false,ink,1.26);
txt('Проектный центр «Проектим»\nуже работает с ОмГТУ. В новом\nсеместре присоединится ОмГУ.',635,340,593,28,true,ink,1.24);
txt('На третий вуз у центра пока\nне хватает координаторов.',635,482,577,30,true,sea,1.2);
foot('Реестр проектного центра от 14 декабря 2026 года. В расчёт вошли проекты уровней 1 и 2. Один студент может участвовать несколько раз.');

page();
title('Цифровая трансформация ИТ-образования',47);
txt('Задача чемпионата «iТИгры» — подготовить ИТ-специалистов для предприятий Омской области.',62,111,1160,24);
await shot('overview',544,175,676,'Кабинет координатора. В команде проекта П01 семь участников.');
txt('Одна карточка проекта',62,178,465,28,true,sea);
txt('Здесь координатор видит\nзадачу компании, команду,\nсроки, работы и отзывы.',62,220,468,26,false,ink,1.23);
txt('Что требует внимания',62,350,469,28,true,sea);
txt('Приложение показывает,\nкто остался без уведомления\nи чьего отзыва не хватает.',62,392,475,26,false,ink,1.22);
txt('Указ губернатора № 283 поручает Миннауки области содействовать инновациям в высшем образовании.',62,538,1165,21,true,ink);
txt('Одна карточка заменяет сверку списков, чатов и CRM. Центр ведёт проекты нескольких вузов весь семестр.',62,573,1165,21,false,ink);
foot('Указ Губернатора Омской области от 27.12.2024 № 283, прил. 1, подп. 5 п. 12. Стратегия до 2030 года, № 543-п, § 4.3, п. 10.');

page(ink);
txt('Команду собирает\nкоординатор центра',60,52,735,58,true,white,1.12,'left','Title');
txt('Компания предлагает задачу',62,250,689,30,true,mint);
txt('Составить карту доступных маршрутов\nпо Омску для маломобильных горожан.',62,301,680,27,false,white,1.32);
txt('Студент откликается',62,419,690,30,true,mint);
txt('Координатор проверяет допуск, указывает\nроль, куратора и сроки. После зачисления\nстудент появляется в составе команды.',62,472,704,27,false,white,1.32);
foot('Учебный пример в режиме совместной работы. Состав команды утверждает проектный центр.');
await shot('admission',820,34,381,'Форма зачисления в кабинете координатора. Кейс «Карта доступных маршрутов».');

page();
title('За семестр команда успевает исправить ошибку',44);
txt('Заказчик проверяет, можно ли загрузить один список дважды без дублей.',62,131,1160,28);
await shot('review',529,220,697,'История версий в проекте «Сервис импорта». Первую вернули, вторую приняли.');
txt('Первая версия',62,219,450,31,true,ink);
txt('При повторной загрузке\nпоявились дубли. Заказчик\nвернул работу команде.',62,270,451,26,false,ink,1.29);
txt('Вторая версия',62,432,450,31,true,sea);
txt('Команда добавила проверку.\nВ списке осталось 39 строк.\nЗаказчик принял работу.',62,483,452,26,false,ink,1.29);
foot('Учебный проект П01 «Сервис импорта». Координатор видит обе версии и замечание заказчика.');

page();
title('Защиту переносят сразу для всей команды',46);
txt('7 человек',59,157,610,78,true,sea);
txt('из трёх групп защищают проект\n18 мая вместо 17 мая.',62,272,595,31,true,ink,1.22);
txt('Координатор меняет дату один раз.\nКанал принял 6 из 7 сообщений.\nПовтор нужен одному адресату.',62,374,600,27,false,ink,1.31);
txt('Сроки практики и расписание\nостальных 32 записей не меняются.',62,513,582,26,true,sea,1.22);
await shot('defence',739,119,447,'Две даты защиты П01. Запланированный перенос на 18 мая в 14:30.');
await shot('alerts',739,447,447,'Очередь учебного канала. Принято шесть сообщений из семи.');
foot('В учебном примере канал имитирует отправку. Квитанция подтверждает приём сообщения каналом. Прочтение студентом остаётся неизвестным.');

page();
title('Как кафедра получает ведомость группы',45);
txt('Анна меняет роль',62,150,546,29,true,sea);
txt('Осенью она тестировала сервис,\nвесной работала разработчиком.',62,197,570,25);
txt('Приложение собирает ведомость',650,150,610,29,true,sea);
txt('С одной готовой строкой выдача закрыта.\nКафедра получит файл после проверки всех 27.',650,197,612,24);
await shot('autumn',60,300,528,'Первый семестр студентки С04, тестирование.');
await shot('spring',60,471,528,'Второй семестр студентки С04, разработка.');
await shot('result',650,278,382,'Комплект из 27 строк и квитанция о получении ведомости кафедрой.');
foot('Стратегия цифровой трансформации Омской области, с. 43. В проекте можно проверить личный результат студента.');

page(white);
title('Пилот в ОмГТУ и ОмГУ с января по июнь 2027 года',43);
txt('Январь',61,148,580,29,true,sea);
txt('Настроить закрытый доступ, резервные\nкопии и формы кафедр ОмГТУ и ОмГУ.',61,193,612,26);
txt('Февраль',61,300,605,29,true,sea);
txt('Обучить четырёх сотрудников за два часа.\nСверить первый список с ручным учётом.',61,345,613,26);
txt('Март — июнь',61,452,611,29,true,sea);
txt('Проверить доработки и выдать ведомости.\nИзмерить нагрузку в неделю защит.',61,497,635,26);
txt('17 000 ₽',732,154,484,87,true,ink);
txt('на пилот приложения',739,274,470,32,true,ink);
txt('10 000 ₽ на разработку\n2 000 ₽ на хостинг\n5 000 ₽ на поддержку\nи исправление ошибок',739,353,481,28,false,sea,1.34);
foot('В расчёте на один семестр центр отводит 22 человеко-часа на согласование и обучение. Учебная версия 2.5.1 прошла 38 автоматических проверок.');

page();
title('Как подключить СибАДИ без расширения штата',45);
txt('Цель проектного центра',62,147,524,29,true,ink);
txt('3 вуза',54,187,520,110,true,sea);
txt('с теми же координаторами\nбез переработок в неделю защит',62,339,558,30,true,ink,1.22);
txt('ОмГТУ, ОмГУ и СибАДИ',62,455,540,27,false,dim);
txt('Пример расчёта на семестр',634,147,586,29,true,sea);
txt('Допустим, у центра есть 120 часов\nна 360 записей об участии. На запуск\nтретьего вуза уйдут 10 из этих часов.',634,197,590,25,false,ink,1.26);
txt('15 минут на запись',634,330,585,27,true,sea);
txt('Нужно 100 часов. Остаётся 20 часов.',634,374,590,25);
txt('22,5 минуты на запись',634,441,585,27,true,ink);
txt('Нужно 145 часов. Не хватает 25 часов.',634,485,590,25);
txt('Стратегия цифровой трансформации области призывает сократить затраты времени на управление проектами.',62,565,1160,20,true,ink);
foot('Стратегия Омской области, раздел 3.2, задача 7. Расчёт на следующий семестр условный. Для решения нужны заявка СибАДИ и график защит.');

page(ink);
await art('omgtu',754,0,526,325,ink);
await art('omgu',754,325,526,325,ink);
txt('Один центр для трёх вузов',60,55,686,46,true,white,1.22,'left','Title');
txt('Просим 17 000 ₽ на пилот\nв ОмГТУ и ОмГУ весной 2027 года',62,160,675,34,true,sun,1.22);
txt('До защиты студенты доработают проекты.\nНаша цель — повторная проверка не менее\n80% работ, по которым были замечания.',62,313,676,28,false,white,1.29);
txt('К 30 июня центр определит, сколько\nкоманд СибАДИ он сможет принять\nбез найма новых координаторов.',62,478,685,28,true,mint,1.26);


if(pg!==10)throw Error('Нарушена разбивка по докладчикам');
doc.slides.items.forEach((slide,i)=>addFooter(slide,i+1));
await (await PresentationFile.exportPptx(doc)).save(path.join(build,'21-PRESENTATION.pptx'));
