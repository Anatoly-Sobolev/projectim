import io
import csv
import tempfile
import unittest
from unittest.mock import patch
from datetime import date
from pathlib import Path
from fastapi.testclient import TestClient

import server
from registry import DEFAULT_WEIGHTS, ROOT, parse_registry, ranking, Source


class TestPortal(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        server.DATA=Path(self.temp.name)
        self.client=TestClient(server.app)
        self.client.__enter__()
        self.client.headers["X-Projectim"]="1"
        self.state()

    def tearDown(self):
        self.client.__exit__(None,None,None)
        self.temp.cleanup()

    def state(self):
        return self.client.get("/api/state").json()

    def post(self,path,**data):
        return self.client.post("/api/"+path,json={"version":self.state()["version"],**data})

    def login(self,name="",password=None):
        r=self.post("login",login=name,password=server.DEMO.get(name,"") if password is None else password)
        self.assertEqual(r.status_code,200,r.text)

    def upload(self,kind="events",confirm=False,raw=None):
        return self.client.post("/api/import/"+kind,files={"file":("test.csv",raw or (ROOT/"examples/events.csv").read_bytes())},
            data={"confirm":str(confirm).lower(),"version":self.state()["version"]})

    def test_guest_and_privileges(self):
        s=self.state()
        self.assertEqual(s["role"],"guest")
        self.assertNotIn("users",s)
        self.assertEqual(len([c for c in s["companies"] if c["rank"]<=10]),10)
        self.assertTrue(all(c["inn"].startswith("55") for c in s["companies"]))
        self.assertEqual(self.post("login",login="admin",password="wrong").status_code,401)
        for role in ["","moderator","partner","admin"]:
            self.login(role)
            if role!="partner":self.assertEqual(self.upload().status_code,403)
            if role!="moderator":self.assertEqual(self.post("event").status_code,403)
            if role!="admin":self.assertEqual(self.post("admin/weights").status_code,403)

    def test_appendix_calendar(self):
        def plan(confirm=False):
            return self.client.post("/api/import/events",data=dict(plan=True,confirm=confirm,version=self.state()["version"]))
        self.assertEqual(plan().status_code,403)
        self.login("partner")
        self.assertEqual(plan().json()["valid"],17)
        self.assertTrue(plan(True).is_success)
        self.assertEqual(self.upload(raw=(ROOT/"examples/plan.csv").read_bytes()).json()["duplicates"],17)
        self.login()
        self.assertFalse(any(e.get("planMonth") for e in self.state()["events"]))
        self.login("moderator")
        row=next(e for e in self.state()["events"] if e.get("planPeriod")=="В течение месяца")
        self.assertEqual((row["planNo"],row["start"],row["end"]),("2","2027-09-01","2027-09-30"))
        self.assertTrue(self.post("event",id=row["id"],event={"description":"Проверено",**{k:v for k,v in row.items() if not k.startswith("plan") and k!="description"}}).is_success)
        self.assertTrue(self.post("event",id=row["id"],action="approve").is_success)
        self.login()
        public=[e for e in self.state()["events"] if e.get("planMonth")]
        self.assertEqual(len(public),1)
        self.assertEqual(public[0]["planPeriod"],"В течение месяца")
        self.assertEqual(public[0]["description"],"Проверено")

    def test_custom_ranking(self):
        self.login("admin")
        values={"case":0,"closed":0,"intern":0}
        self.assertEqual(self.post("admin/weights",weights=DEFAULT_WEIGHTS,bonuses={**values,"case":101}).status_code,400)
        self.assertTrue(self.post("admin/weights",weights=DEFAULT_WEIGHTS,bonuses=values).is_success)
        self.login()
        companies=self.state()["companies"]
        self.assertTrue(any(c["caseCount"] for c in companies))
        self.assertTrue(all(c["score"]==c["activity"] for c in companies))
        self.assertEqual([x["rank"] for x in companies],list(range(1,len(companies)+1)))

    def test_missing_external_registry(self):
        source=Source(server.DATA/"unavailable.csv",server.DATA)
        self.assertTrue(source.snapshot["error"])
        self.assertEqual(source.snapshot["stats"]["active"],127)

    def test_moderation(self):
        n=len(self.state()["events"])
        self.login("partner")
        self.assertEqual(self.upload().json()["valid"],2)
        self.assertEqual(len(self.state()["events"]),n)
        self.assertTrue(self.upload(confirm=True).is_success)
        self.assertEqual(self.upload().json()["duplicates"],2)
        self.login()
        self.assertEqual(len(self.state()["events"]),n)
        self.login("moderator")
        a,b=self.state()["events"][-2:]
        self.assertEqual(a["status"],"pending")
        self.assertTrue(self.post("event",id=a["id"],action="approve").is_success)
        self.assertEqual(self.post("event",id=a["id"],action="approve").status_code,409)
        self.assertTrue(self.post("event",id=b["id"],action="reject",reason="Уточните место").is_success)
        self.login()
        self.assertEqual(len(self.state()["events"]),n+1)
        self.login("partner")
        self.assertIn("Уточните",self.state()["events"][-1]["reason"])

    def test_create_edit_and_stale(self):
        self.login("moderator")
        e=self.state()["events"][0]
        self.assertEqual(self.post("event",event=e).status_code,409)
        e["title"]="Новый курс"
        self.assertTrue(self.post("event",event=e).is_success)
        i=self.state()["events"][-1]["id"]
        e["time"]="17:00"
        self.assertTrue(self.post("event",event=e,id=i).is_success)
        self.assertEqual(self.post("event",event=e,id=i,version=1).status_code,409)
        e["end"]="2000-01-01"
        self.assertEqual(self.post("event",event=e,id=i).status_code,422)
        self.login()
        self.assertEqual(self.state()["events"][-1]["time"],"17:00")

    def test_manual_registration_and_weights(self):
        self.login("admin")
        original=self.state()
        self.assertTrue(self.post("admin/user",login="tester",password="sample-pass",role="partner").is_success)
        self.assertEqual(self.post("admin/user",login="tester",password="sample-pass",role="admin").status_code,400)
        weights=dict.fromkeys(DEFAULT_WEIGHTS,0)
        self.assertEqual(self.post("admin/weights",weights=weights).status_code,400)
        weights["groups"]=100
        self.assertTrue(self.post("admin/weights",weights=weights).is_success)
        self.login("tester","sample-pass")
        self.assertEqual(self.state()["role"],"partner")
        self.assertNotEqual(self.state()["companies"],original["companies"])
        other=TestClient(server.app)
        self.assertEqual(other.get("/api/state").json()["weights"],DEFAULT_WEIGHTS)
        other.close()

    def test_registry(self):
        data="ИНН;Наименование;Статус\n5500000001;А;Действует\n5500000001;А;Действует\n5500000002;Б;Аннулирована\n7700000001;В;Действует\n55;Г;Действует"
        raw=data.encode("cp1251")
        stats=parse_registry(raw)["stats"]
        self.assertEqual(stats,dict(total=5,active=1,outside=1,inactive=1,invalid=1,duplicates=1))
        self.login("admin")
        self.assertTrue(self.upload("registry",True,raw).is_success)
        self.assertEqual(len(self.state()["companies"]),1)
        self.assertEqual(self.upload("registry",True,b"bad").status_code,422)
        self.assertEqual(len(self.state()["companies"]),1)
        self.assertTrue(self.post("admin/refresh").is_success)
        path=server.DATA/"input.csv"
        source=Source(path)
        path.write_bytes(data.rsplit("\n",1)[0].encode("cp1251"))
        self.assertEqual(source.refresh()["stats"]["active"],1)
        path.write_bytes(b"bad")
        self.assertTrue(source.refresh()["error"])
        self.assertEqual(source.snapshot["stats"]["active"],1)

    def test_registry_partial_update(self):
        path = server.DATA / "registry.csv"
        valid = "ИНН;Наименование;Статус\n5500000001;А;Действует\n"
        path.write_text(valid + "5500000002;Б;Действует", encoding="utf-8")
        source = Source(path, server.DATA)
        original = source.snapshot["sha"]
        for line in ("5500000002", "5500000002;Б;Действует;лишнее", "55;Б;Действует", "5500000002;Б;"):
            with self.subTest(line=line):
                path.write_text(valid + line, encoding="utf-8")
                current = source.refresh()
                self.assertTrue(current["error"])
                self.assertEqual(current["sha"], original)
                self.assertEqual(Source(path, server.DATA).snapshot["sha"], original)
        self.login("admin")
        before = self.state()["source"]["sha"]
        self.assertEqual(self.upload("registry", True, (valid + "5500000002").encode()).status_code, 422)
        self.assertEqual(self.state()["source"]["sha"], before)

    def test_registry_cold_start(self):
        path = server.DATA / "missing.csv"
        with patch("registry.DEFAULT_SOURCE", path):
            source = Source(path, server.DATA)
            self.assertTrue(source.snapshot["error"])
            path.write_bytes(b"bad")
            source = Source(path, server.DATA)
            with patch.object(server, "registry", source), TestClient(server.app) as client:
                state = client.get("/api/state").json()
                self.assertTrue(state["source"]["error"])
                self.assertEqual(state["companies"], [])
                path.write_bytes((ROOT / "examples/registry.csv").read_bytes())
                good = source.refresh()
                self.assertFalse(good["error"])
                self.assertGreater(len(client.get("/api/state").json()["companies"]), 0)
                path.write_bytes(b"bad")
                restored = Source(path, server.DATA).snapshot
                self.assertTrue(restored["error"])
                self.assertEqual(restored["companies"], good["companies"])

    def test_organizers_export(self):
        data = ("id;Name_Organization;OGRN;INN;Status;Name_INN\r\n"
                "1;Омск;1,054E+12;5501246942;Действует;Омск 5501246942\r\n"
                "2;Другое;1,023E+12;554005451;Действует;Другое 0554005451\r\n"
                "3;Короткий;;554005451;Действует;Без подтверждения\r\n")
        source=parse_registry(data.encode("cp1251"))
        self.assertEqual(list(source["companies"]),["5501246942"])
        self.assertEqual(source["companies"]["5501246942"]["ogrn"],"")
        self.assertEqual(source["stats"]["outside"],1)
        self.assertEqual(source["stats"]["invalid"],1)

    def test_registry_headers(self):
        for header in ("Статус договора", "Состояние счёта", "StatusCode"):
            with self.subTest(header=header), self.assertRaises(ValueError):
                parse_registry(f"ИНН;Название;{header}\n5500000001;А;Действует".encode())
        raw = "ИНН;Наименование организации;Статус аккредитации\n5500000001;А;Действует"
        self.assertEqual(parse_registry(raw.encode())["stats"]["active"], 1)

    def test_example(self):
        body={"example":"true","version":1}
        self.assertEqual(self.client.post("/api/import/events",data=body).status_code,403)
        self.login("partner")
        self.assertEqual(self.client.post("/api/import/events",data=body).json()["valid"],2)
        self.assertTrue(self.client.post("/api/import/events",data={**body,"confirm":"true"}).is_success)
        self.assertEqual(len([e for e in self.state()["events"] if e["status"]=="pending"]),2)

    def test_year_boundary(self):
        ev=dict(status="published",inn="55",start="2025-12-15",end="2025-12-18",kind="Курс",audience=["Дети","Дети"])
        items=[ev,dict(ev,status="pending"),dict(ev,start="2027-01-01",end="2027-01-02")]
        regular,_,_=ranking({"55":{"inn":"55"}},items,DEFAULT_WEIGHTS,date(2026,12,16))
        self.assertEqual(regular[0]["metrics"],dict(events=1,recent=1,days=4,recentDays=2,groups=1,formats=1,months=1))
        cross=dict(ev,start="2025-11-28",end="2025-12-20")
        result,_,start=ranking({"55":{"inn":"55"}},[cross],DEFAULT_WEIGHTS,date(2026,12,16))
        self.assertEqual(start,"2025-12-17")
        self.assertEqual(result[0]["metrics"],dict(events=1,recent=1,days=23,recentDays=4,groups=1,formats=1,months=1))
        self.assertEqual(result[0]["score"],100)

    def test_activity_months_in_year(self):
        ev=dict(status="published",inn="55",start="2025-11-28",end="2025-12-20",kind="Курс",audience=["Дети"])
        overlap=dict(ev,start="2025-12-17",end="2025-12-17")
        for items, expected in [([ev,overlap],1), ([dict(ev,end="2026-02-01"),overlap],3)]:
            result,_,_=ranking({"55":{"inn":"55"}},items,DEFAULT_WEIGHTS,date(2026,12,16))
            self.assertEqual(result[0]["metrics"]["months"],expected)

    def test_rating_across_roles(self):
        original=self.state()
        self.login("partner")
        company=original["companies"][0]
        content="Название;Начало;Участники;Описание;Ответственный;ИНН\nКурс;"+original["today"]+";Дети;Тест;А;"+company["inn"]
        self.assertTrue(self.upload(raw=content.encode(),confirm=True).is_success)
        for role in ["partner","moderator","admin",""]:
            self.login(role)
            self.assertEqual(original["companies"],self.state()["companies"])
        self.login("moderator")
        self.assertTrue(self.post("event",id=self.state()["events"][-1]["id"],action="approve").is_success)
        self.assertNotEqual(original["companies"],self.state()["companies"])

    def test_shared_calendar(self):
        self.login("admin")
        self.assertTrue(self.post("admin/user",login="editor",password="test-1234",role="moderator").is_success)
        self.assertTrue(self.post("admin/share",enable=True).is_success)
        code=self.state()["shareCode"]
        second=TestClient(server.app,headers={"X-Projectim":"1","X-Projectim-Room":code})
        self.addCleanup(second.close)
        public=second.get("/api/state").json()
        self.assertTrue(public["shared"])
        self.assertNotIn("shareCode",public)
        self.assertEqual(public["role"],"guest")
        self.assertEqual(second.post("/api/login",json={"login":"admin","password":server.DEMO["admin"]}).status_code,401)
        self.assertTrue(second.post("/api/login",json={"login":"editor","password":"test-1234"}).is_success)
        self.assertEqual(second.get("/api/state").json()["role"],"moderator")
        event={**public["events"][0],"title":"Встреча в общем календаре"}
        self.assertTrue(second.post("/api/event",json={"version":public["version"],"event":event}).is_success)
        self.assertEqual(self.state()["events"][-1]["title"],event["title"])
        self.assertEqual(self.state()["events"][-1]["author"],"")
        self.assertTrue(self.post("admin/share",enable=False).is_success)
        self.assertEqual(second.get("/api/state").status_code,404)
        self.assertEqual(second.post("/api/event",json={"version":public["version"],"event":event}).status_code,404)


if __name__=="__main__":
    unittest.main()
