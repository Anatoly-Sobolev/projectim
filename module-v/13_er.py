page("Модель данных   /   ER-диаграмма","Ключи и связи в реестре проектов",
     "Фрагмент схемы PostgreSQL. Уникальная пара project_id и student_id защищает от повторного зачисления в проект. У каждой защиты есть минимум одна версия. Поле current_rev указывает на единственную текущую версию.",
     "Нотация «воронья лапка». PK — первичный ключ, FK — внешний ключ, UQ — уникальность. Все 18 таблиц на с. 28.")

width=(U-112)/3
x0,x1,x2=L,L+width+56,R-width
y0,y1,y2=136,287,438
height=108
head=23
body=height-head
rows={}

def entity(x,y,name,title,fields,accent=False):
    """В одной строке ключа перечислены все его столбцы, включая составные FK."""
    color=TEAL if accent else NAVY
    rect(x,y,width,height,WHITE,GRAPH,.85)
    rect(x,y,width,head,color)
    text(x+9,y+6,title,11.4,"B",WHITE,maxw=width-24-pdfmetrics.stringWidth(name,"S",10.35))
    text(x+width-9,y+6.6,name,10.35,"S",MINT if accent else "#DBECF5","r")
    line(x+32,y+head,x+32,y+height,LINE,.85)
    unit=body/sum(len(lines) for tag,lines in fields)
    top=y+head
    rows[name]=[]
    for k,(tag,lines) in enumerate(fields):
        rh=len(lines)*unit
        rows[name].append(top+rh/2)
        if k:
            line(x,top,x+width,top,LINE,.75)
        text(x+16,top+rh/2-4.9,tag,9.7,"B",TEAL,"c")
        for i,s in enumerate(lines):
            ty=top+(i+.5)*unit-5.3
            style="S" if tag=="PK" else "R"
            text(x+40,ty,s,10.6,style,NAVY,maxw=width-45)
            if tag=="PK":
                line(x+40,ty+11.7,x+40+pdfmetrics.stringWidth(s,style,10.6),ty+11.7,NAVY,.55)
        top+=rh

entity(x0,y0,"student","Студент",[
    ("PK",["id"]),("FK",["university_id"]),("",["local_no"]),("UQ",["university_id, local_no"])])
entity(x1,y0,"participation","Участие",[
    ("PK",["id"]),("FK",["student_id, university_id"]),("FK",["project_id, term"]),
    ("FK",["cohort_id, university_id, term"]),("UQ",["project_id, student_id"])],True)
entity(x2,y0,"project","Проект",[
    ("PK",["id"]),("FK",["center_id"]),("FK",["company_id"]),("",["title, term, level, phase"])])
entity(x0,y1,"cohort","Учебная группа",[
    ("PK",["id"]),("FK",["department_id, university_id"]),
    ("FK",["policy_id, department_id"]),("UQ",["department_id, code, term"])])
entity(x1,y1,"notice","Оповещение",[
    ("PK",["project_id, event_id, rev,","participation_id, channel"]),
    ("FK",["participation_id, project_id"]),("FK",["project_id, event_id, rev"]),
    ("",["status, attempts, receipt, outcome_at","manual_by, manual_reason"])],True)
entity(x2,y1,"event","Защита",[
    ("PK",["project_id, id"]),("FK",["project_id"]),("FK",["project_id, id, current_rev"]),
    ("",["actual_at"])])
entity(x0,y2,"policy","Правила кафедры",[
    ("PK",["id"]),("FK",["department_id"]),("UQ",["department_id, revision"]),
    ("",["due_at, form, require_acceptance"])])
entity(x2,y2,"event_version","Версия защиты",[
    ("PK",["project_id, event_id, rev"]),("FK",["project_id, event_id"]),
    ("",["starts_at, reason"]),("",["actor, recorded_at"])])

def side_link(parent,child,fk,x,step):
    a=rows[parent][0]
    b=rows[child][fk]
    mid=x+step*28
    er_relation([(x,a),(mid,a),(mid,b),(x+step*56,b)])

def down(x,y,verb,start="1",end="0..*",color=NAVY):
    er_relation([(x,y+height),(x,y+151)],start,end,color)
    text(x+12,y+124,verb,10.6,"S",MUTE if color==NAVY else TEAL)

# Линии сбоку подходят к соответствующим ключам в обеих таблицах.
side_link("student","participation",1,x0+width,1)
side_link("project","participation",2,x2,-1)
side_link("cohort","participation",3,x0+width,1)
side_link("event_version","notice",2,x2,-1)
down(x1+72,y0,"оповещения")
down(x2+80,y0,"защиты")
down(x0+68,y1,"применяет","0..*","1")
# Отдельные связи для истории и для указателя на единственную текущую версию.
down(x2+27,y1,"история","1","1..*")
down(x2+128,y1,"текущая","0..1","1",TEAL)

rect(x1,y2,width,height,SOFT,LINE,.85,4)
text(x1+10,y2+6,"UML   →",10.7,"B",TEAL)
text(x1+width/2-5,y2+6,"Кратность",11.4,"B",NAVY,"c")
text(x1+width-10,y2+6,"Все 18   →",10.7,"B",TEAL,"r")
jump(x1+width-64,y2,64,head,28)
jump(x1,y2,57,head,11)
line(x1+9,y2+head,x1+width-9,y2+head,LINE,.8)
for i,(n,title) in enumerate([("1","ровно один"),("0..1","ноль или один"),
                              ("0..*","ноль или больше"),("1..*","один или больше")]):
    y=y2+head+(i+.5)*body/4
    a,b=(x1+10,y),(x1+53,y)
    line(*a,*b,NAVY,1.13)
    er_mark(b,a,n)
    text(x1+65,y-5.4,title,10.8,"S",NAVY)
    text(x1+width-11,y-5.4,n,10.9,"B",TEAL,"r")
