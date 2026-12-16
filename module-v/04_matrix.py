page("Аналоги   /   количественная оценка","Лучший ориентир для центра — кабинет МИЭМ",
     "Умножаем балл по каждому критерию на вес в процентах, складываем и делим на 2. У МИЭМ по одному баллу за передачу итогов и права доступа. Каждая из этих двух оценок снижает максимум на 5 пунктов.",
     "Метод оценки на с. 3. Все оценки получены по документации, без испытаний на стендах поставщиков.")
m=runpy.run_path(str(HERE/"score.py"))
base,equal,office=m["verify"]()
def fmt(v):return f"{v:g}".replace(".",",")
widths=[189]+[43]*8+[U-533]
xs=[L+sum(widths[:i]) for i in range(len(widths))]
for i,(x,w,s) in enumerate(zip(xs,widths,["Система"]+[f"К{k}" for k in range(1,9)]+["Оценка из 100"])):
    rect(x,142,w,29,NAVY)
    center(x+9,142,w-18,29,s,10.6,"S",WHITE,"l" if i in (0,9) else "c")
for i,(name,values) in enumerate(m["scores"].items()):
    y=172+41*i
    text(L+9,y+13,name,11.8,"B",NAVY)
    for x,v in zip(xs[1:],values):
        rect(x+1,y+1,41,38,[SOFT,ICE,TEAL][v])
        center(x,y,43,40,str(v),12,"B",WHITE if v==2 else NAVY)
    x=xs[-1]+10
    rect(x,y+15,162,10,SOFT)
    rect(x,y+15,1.62*base[name],10,TEAL if not i else GRAPH)
    text(R-9,y+12,fmt(base[name]),12,"B",NAVY,"r")
    line(L,y+40,R,y+40)
heading(L,396,"Изменится ли выбор при других приоритетах?")
count,margin=m["sensitivity"]()
detail(L,426,350,112,"Проверка устойчивости",
       f'При равных весах МИЭМ получает {fmt(equal["Кабинет МИЭМ"])}, Moodle — {fmt(equal["Moodle"])}. Меняли каждый вес на ±20 % и приводили сумму к 100 %. МИЭМ первый при всех {count} сочетаниях крайних значений. Минимальный отрыв — {fmt(margin)} пункта.',11.45)
detail(424,426,380,112,"Если вузу важнее ведомость и доступ",
       f'При весах К1–К8 в порядке 5, 10, 5, 30, 15, 20, 10, 5 % лидирует Moodle с {fmt(office["Moodle"])} против {fmt(office["Кабинет МИЭМ"])} у МИЭМ. Половину веса здесь дают выгрузка оценок и ограничение доступа по группам. В этом случае начнём с обмена с Moodle.',11.45)
