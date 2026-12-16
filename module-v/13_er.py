page("Модель данных   /   связи и ключи","Как сохранить историю без дублей",
     "Фрагмент ER-модели PostgreSQL. Стрелка идёт от внешнего ключа к родительской строке. На стороне начала каждой стрелки допускается от нуля до многих записей. Родитель один. Ключ студента в вузе стабилен.",
     "PK — первичный ключ, FK — внешний, UQ — уникальность. Словарь и воспроизводимый тест в материалах команды.")
def entity(x,y,title,fields,accent=False):
    rect(x,y,222,102,WHITE,GRAPH,.85)
    rect(x,y,222,24,TEAL if accent else NAVY)
    text(x+9,y+6,title,11.5,"S",WHITE,maxw=205)
    for i,(tag,s) in enumerate(fields):
        text(x+9,y+29+i*17.4,tag,9.3,"B",TEAL)
        text(x+41,y+28+i*17.4,s,10.4,"S",BODY,maxw=178)
X=[36,310,584]
Y=[140,276,412]
for j,(title,fields) in enumerate([
 ("student   Студент",[("PK","id"),("FK","university_id → организация"),("UQ","university_id, local_no"),("","Код внутри вуза")]),
 ("cohort   Учебная группа",[("PK","id"),("FK","policy_id, department_id"),("UQ","department_id, code, term"),("","Фиксируется на семестр")]),
 ("policy   Правила кафедры",[("PK","id"),("FK","department_id → кафедра"),("UQ","department_id, revision"),("","Срок, форма, приёмка")]),
 ("participation   Участие",[("PK","id"),("FK","student_id, cohort_id¹"),("FK","project_id, term"),("UQ","project_id, student_id")]),
 ("project   Проект",[("PK","id"),("FK","center_id → организация"),("FK","company_id → заказчик²"),("","Уровень, семестр, стадия")]),
 ("event   Защита",[("PK","project_id, id"),("FK","project_id"),("","current_rev → номер версии"),("","actual_at → факт старта")]),
 ("notice   Оповещение",[("PK","Ключ версии + участие + канал"),("FK","participation_id, project_id"),("FK","project_id, event_id, rev"),("","Статус, попытки, квитанция")]),
 ("event_version   Версия защиты",[("PK","project_id, event_id, rev"),("FK","project_id, event_id"),("","Дата и причина переноса"),("","Кто и когда записал")]),
 ]):
    entity(X[j%3],Y[j//3],title,fields,j in (3,6))
arrow(532,191,584,191)
arrow(138,276,138,242)
path([(207,276),(207,259),(416,259),(416,242)],GRAPH,1.1,5,False,True)
arrow(258,327,310,327)
arrow(584,327,532,327)
arrow(138,412,138,378)
arrow(258,463,310,463)
path([(532,463),(694,463),(694,378)],GRAPH,1.1,5,False,True)
text(695,482,"Версия относится",10.3,"S",MUTE,"c")
text(695,496,"к одной защите",10.3,"S",MUTE,"c")
text(L,529,"¹ Два отдельных FK дополнительно сверяют вуз, а для группы ещё и семестр.     ² У учебного проекта уровня 0 заказчика нет.",10.55,"S",MUTE,maxw=U)
