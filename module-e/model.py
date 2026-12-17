"""Оценка пилота. Все параметры заданы для сценария, не для отчёта о факте."""
from dataclasses import dataclass, asdict, replace
from math import floor, ceil
from argparse import ArgumentParser
import json

# Количество часов и полная цена часа, рубли. Позиции не пересекаются.
SETUP = {
    "Настройка, импорт, проверки доступа и восстановления": (20, 1000),
    "Согласование процесса и двух профилей": (10, 600),
    "Подготовка занятия, проведение, проверка": (4, 700),
    "Четыре сотрудника по два часа": (8, 600),
}
LAUNCH = sum(h * rate for h, rate in SETUP.values())


@dataclass(frozen=True)
class Pilot:
    entries: int = 240  # Участия за один семестр по двум вузам вместе
    manual: float = 30  # Минуты координатора на одно участие
    app: float = 15
    wage: float = 600
    onboarding: float = 10  # Разовая работа координатора по третьему вузу, ч
    support_hours: float = 4  # Работа инженера за семестр
    support_rate: float = 800
    hosting: float = 800  # Рублей в месяц
    launch: float = LAUNCH
    target: int = 120  # Контрольный объём третьего вуза

    def calculate(self):
        if self.entries <= 0 or self.app <= 0 or self.wage <= 0 or min(asdict(self).values()) < 0:
            raise ValueError("Проверьте объём, ставки и время")
        diff = (self.manual - self.app) / 60
        hours = self.entries * diff
        operating = self.support_hours * self.support_rate + 6 * self.hosting
        value = hours * self.wage
        net = value - operating
        annual_cost = self.launch + 2 * operating
        annual_net = 2 * value - annual_cost
        need = self.onboarding + self.target * self.app / 60
        return dict(saved_hours=hours, added_capacity=max(0, floor((hours-self.onboarding)*60/self.app)),
                    target_hours=need, balance_hours=hours-need,
                    operating_cost=operating, semester_value=value, semester_net=net,
                    first_year_cost=annual_cost, first_year_net=annual_net,
                    net_by_semester=[k*net-self.launch for k in range(5)],
                    first_year_roi_pct=100*annual_net/annual_cost if annual_cost else None,
                    months=6*self.launch/net if net > 0 else None,
                    break_even_entries=ceil(annual_cost/(2*diff*self.wage)) if diff > 0 else None,
                    old_unit=self.manual*self.wage/60,
                    new_unit=self.app*self.wage/60+annual_cost/(2*self.entries))


def check():
    base = Pilot()
    r = base.calculate()
    assert LAUNCH == 33600 and r['operating_cost'] == 8000
    assert (r['first_year_net'], r['months'],r['break_even_entries']) == (22400, 7.2, 166)
    assert r['net_by_semester'] == [-33600, -5600, 22400, 50400, 78400]
    assert (r['added_capacity'],r['target_hours'],r['balance_hours']) == (200, 40, 20)
    for count, sign in ((165, -1), (166, 1)):
        assert sign*replace(base,entries=count).calculate()['first_year_net']>0
    half = replace(base, app=22.5).calculate()
    assert (half['first_year_net'],half['added_capacity'],half['balance_hours']) == (-13600,53,-25)
    assert replace(base, app=30).calculate()['months'] is None
    assert replace(base, app=35).calculate()['added_capacity']==0
    assert replace(base, entries=120).calculate()['first_year_net']==-13600


if __name__ == '__main__':
    check()
    p=ArgumentParser(description=__doc__)
    for key,value in asdict(Pilot()).items():
        p.add_argument('--'+key.replace('_','-'),type=int if key in ['entries','target'] else float,default=value)
    input_data=Pilot(**vars(p.parse_args()))
    print(json.dumps({'inputs':asdict(input_data), 'scenario':input_data.calculate()}, indent=2))
