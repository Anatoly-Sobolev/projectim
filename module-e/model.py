"""Может ли центр подключить СибАДИ при том же составе и графике сотрудников?"""
from dataclasses import dataclass, asdict, replace
from math import floor, ceil, isfinite
from argparse import ArgumentParser
import json


def peak_check(weekly_hours):
    """По неделям сравнить часы по графику с работой по двум вузам и новому набору."""
    data=list(weekly_hours)
    if not data:
        return None
    balances=[]
    for available,existing,added in data:
        if not all(isfinite(x) and x >= 0 for x in (available,existing,added)):
            raise ValueError("Нужны неотрицательные часы по каждой неделе")
        balances.append(available-existing-added)
    return dict(fits=all(x>=0 for x in balances), minimum_spare_hours=min(balances),
                overload_weeks=[i for i,x in enumerate(balances,1) if x<0])


@dataclass(frozen=True)
class Pilot:
    # План расходов на один пилот, рубли. Продление не предполагается автоматически.
    development: float = 10000
    hosting: float = 2000
    support: float = 5000
    # Внутренние часы сверх обычной обработки, без дополнительных выплат
    coordination: float = 10
    instruction: float = 4
    staff: int = 4
    lesson: float = 2
    # Условные параметры, подлежат замеру
    entries: int = 240
    manual: float = 30
    app: float = 15
    wage: float = 600
    # Возможный новый поток в следующем семестре, не входит в смету пилота
    onboarding: float = 10
    target: int = 120

    def calculate(self, weekly_hours=()):
        if min(self.entries,self.app,self.wage)<=0 or not all(
                isfinite(x) and x >= 0 for x in asdict(self).values()):
            raise ValueError("Проверьте объём, ставки и время")
        budget = self.development+self.hosting+self.support
        internal = self.coordination+self.instruction+self.staff*self.lesson
        saving = (self.manual-self.app)/60
        hours = self.entries*saving
        resources = budget+internal*self.wage
        net = hours*self.wage-resources
        need = self.onboarding+self.target*self.app/60
        available = self.entries*self.manual/60
        total = self.entries*self.app/60+need
        return dict(capacity=dict(available_hours=available,three_university_hours=total,
                                  within_semester_hours=total<=available,
                                  weekly_check=peak_check(weekly_hours)),
                    cash_budget=budget, cash_per_entry=budget/self.entries,
                    internal_setup_hours=internal, saved_processing_hours=hours,
                    net_team_hours=hours-internal, gross_time_value=hours*self.wage,
                    pilot_effect=net, equivalent_return_pct=100*net/resources if resources else None,
                    break_even_entries=ceil(resources/(saving*self.wage)) if saving>0 else None,
                    break_even_minutes=60*resources/(self.entries*self.wage),
                    old_unit=self.manual*self.wage/60,
                    new_unit=self.app*self.wage/60+resources/self.entries,
                    next_term=dict(max_additional_entries=max(0,floor((hours-self.onboarding)*60/self.app)),
                                   target_hours=need, balance_hours=hours-need))


def check():
    p=Pilot()
    r=p.calculate()
    assert r['capacity']==dict(available_hours=120,three_university_hours=100,
                                within_semester_hours=True,weekly_check=None)
    assert peak_check([(8,3,2),(8,6,3)])['overload_weeks']==[2]
    assert peak_check([(8,3,2),(8,6,2)])['fits']
    assert r['cash_budget']==17000 and r['internal_setup_hours']==22
    assert (r['saved_processing_hours'], r['net_team_hours'], r['pilot_effect'])==(60,38,5800)
    assert replace(p,entries=116).calculate()['pilot_effect']==-12800
    assert r['break_even_entries']==202 and round(r['new_unit'],2)==275.83
    assert r['next_term']==dict(max_additional_entries=200,target_hours=40,balance_hours=20)
    for count,sign in ((201,-1),(202,1)):
        assert sign*replace(p,entries=count).calculate()['pilot_effect']>0
    half=replace(p,app=22.5).calculate()
    assert half['capacity']['three_university_hours']==145
    assert not half['capacity']['within_semester_hours']
    assert half['pilot_effect']==-12200 and half['net_team_hours']==8
    assert half['next_term']==dict(max_additional_entries=53,target_hours=55,balance_hours=-25)
    assert replace(p,app=30).calculate()['break_even_entries'] is None
    assert replace(p,app=35).calculate()['next_term']['max_additional_entries']==0
    assert replace(p,support=6000).calculate()['pilot_effect']==4800


if __name__=='__main__':
    check()
    cli=ArgumentParser(description=__doc__)
    for key,value in asdict(Pilot()).items():
        cli.add_argument('--'+key.replace('_','-'),type=int if key in ['entries','target','staff'] else float,default=value)
    cli.add_argument('--week',nargs=3,action='append',type=float,metavar=('LIMIT','EXISTING','NEW'),
                     help='Часы на неделю по графику, по прежним вузам и по новому набору с подключением')
    params=vars(cli.parse_args())
    weeks=params.pop('week') or []
    p=Pilot(**params)
    print(json.dumps({'inputs':asdict(p),'weeks':weeks,'scenario':p.calculate(weeks)},indent=2))
