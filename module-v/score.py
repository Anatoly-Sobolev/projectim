"""Воспроизводимая экспертная оценка. Критерии и границы шкалы — с. 3."""
from itertools import product

weights = (20, 15, 15, 10, 10, 10, 10, 10)
# Сценарий кафедры при повышенном приоритете выгрузки и изоляции данных
office = (5, 10, 5, 30, 15, 20, 10, 5)
scores = {
    "Кабинет МИЭМ":     (2,2,2,1,2,1,2,2),
    "Moodle":            (1,1,1,2,2,2,2,1),
    "1С:Университет ПРОФ": (1,2,0,2,1,1,2,1),
    "Битрикс24":         (1,0,1,1,1,2,2,1),
    "Яндекс Трекер":     (1,0,1,1,1,2,2,1),
}

def evaluate(w=weights):
    assert len(w)==8 and all(x>0 for x in w)
    return {name: round(50*sum(x*y for x,y in zip(w,row))/sum(w),2)
            for name,row in scores.items()}

def best(w):
    result=evaluate(w)
    return [k for k,v in result.items() if v==max(result.values())]

def sensitivity():
    # Углы диапазона ±20 % с нормировкой. Сравнение первого и второго мест.
    margins=[]
    for factors in product((4,6),repeat=8):
        result=evaluate(tuple(a*b for a,b in zip(weights,factors)))
        leader=result.pop("Кабинет МИЭМ")
        margins.append(leader-max(result.values()))
    return len(margins),round(min(margins),2)

def verify():
    assert sum(weights)==sum(office)==100
    assert all(len(r)==8 and set(r)<={0,1,2} for r in scores.values())
    assert evaluate()["Кабинет МИЭМ"]==90
    assert evaluate()["Moodle"]==70 and evaluate((1,)*8)["Moodle"]==75
    assert best(office)==["Moodle"] and evaluate(office)["Moodle"]==87.5
    assert sensitivity()==(256,12.5)
    return evaluate(),evaluate((1,)*8),evaluate(office)

if __name__=="__main__":
    for r in verify():
        print(r)
    print("Число комбинаций и минимальный отрыв",sensitivity())
