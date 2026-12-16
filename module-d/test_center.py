from unittest import TestCase
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path
from io import BytesIO
from fastapi.testclient import TestClient
from openpyxl import load_workbook
import server, roster, center, records
import json
import os
import sqlite3
import hashlib

MOVE=dict(project="П01",revision=1,at="2027-05-18T14:30",reason="Новый слот")
DETAILS=dict(author="Эксперт",source="Протокол")
M="2:С04:П01"


class CenterTest(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home=patch.object(server,"DATA",Path(temp.name))
        home.start()
        self.addCleanup(home.stop)
        self.c=TestClient(server.app)
        self.c.__enter__()
        self.addCleanup(self.c.__exit__,None,None,None)
        self.c.headers["X-Projectim"]="1"
        self.state()
        self.login("coord")

    def state(self):
        return self.c.get("/api/state").json()

    def login(self,name="",password=None):
        r=self.c.post("/api/login",json=dict(login=name,password=server.DEMO.get(name,"") if password is None else password))
        self.assertEqual(r.status_code,200,r.text)

    def center(self):
        return self.state()["center"]

    def action(self,action,expect=200,**body):
        url=action if action=="event" or "/" in action else "center/"+action
        if "version" not in body:
            body["version"]=self.state()["version"]
        r=self.c.post("/api/"+url,json=body)
        self.assertEqual(r.status_code,expect,r.text[:300])
        return r.json()

    def import_list(self,ext,commit=False,raw=None):
        kw={"files":{"file":("input.csv",raw)}} if raw else {}
        data={"version":self.state()["version"],"example":ext,"confirm":commit}
        return self.c.post("/api/roster",data=data,**kw)

    def test_scoped_login_T01_T17(self):
        self.login("restricted")
        self.action("move",403,**MOVE)
        self.assertNotIn("А",self.center()["groups"])
        self.login("other")
        self.assertFalse(self.center()["members"])
        self.login("student")
        self.assertEqual([x["code"] for x in self.center()["members"]],["С04"])
        self.assertEqual(self.center()["archives"][0]["role"],"Тестировщик")
        self.login("customer")
        self.assertEqual(len(self.center()["orders"]),1)
        self.assertNotIn("members",self.center())
        self.action("move",403,**MOVE)
        self.assertEqual(self.c.get("/api/document/1").status_code,403)
        self.login("chair")
        self.assertEqual(list(self.center()["sheets"]),["А"])
        self.action("verify",403,group="А")
        self.login()
        self.assertNotIn("center",self.state())

    def test_snapshot_recovery(self):
        self.enable_collaboration()
        if os.getenv("DATABASE_URL") or os.getenv("S3_BUCKET"):
            self.skipTest("SQLite")
        from snapshots import snapshot,restore
        self.login("student")
        self.action("participation/apply",id=2,note="Работа с картами")
        raw=b"student essay"
        res=self.c.post("/api/material/submission",data={"payload":json.dumps(dict(uid=M,title="Тест",proof="Проверка",version=self.state()["version"]))},files={"file":("proof.txt",raw)})
        self.assertEqual(res.status_code,200,res.text)
        copy=snapshot(server.DATA,force=True)
        target=server.DATA/"restored"
        restore(copy,target)
        with patch.object(server,"DATA",target):
            self.assertEqual(self.state()["role"],"student")
            f=self.center()["members"][0]["work"][-1]["file"]
            self.assertEqual(self.c.get("/api/material/"+f["id"]).content,raw)
            self.login("customer")
            self.assertEqual(self.c.get("/api/material/"+f["id"]).status_code,403)
        with self.assertRaises(FileExistsError):
            restore(copy,target)

    def enable_collaboration(self):
        self.login("admin")
        self.action("admin/mode",centerOnly=False)

    def test_center_only(self):
        self.assertTrue(self.state()["centerOnly"])
        self.login("admin")
        self.action("admin/mode",centerOnly=True)
        for who in ("student","chair","customer"):
            self.login(who)
            self.assertTrue(self.state()["centerOnly"])
            self.action("participation/apply",expect=403,id=2,note="Тест")
            self.assertEqual(self.c.post("/api/material/submission",data={"payload":"{}"}).status_code,403)
        self.login("admin")
        self.action("admin/mode",centerOnly=False)
        self.login("student")
        self.action("participation/apply",id=2,note="Тест")

    def test_from_case_to_university(self):
        self.enable_collaboration()
        self.login("student")
        old=self.center()["portfolio"]["rating"]
        self.action("participation/apply",id=2,note="Макет маршрута")
        self.login("customer")
        self.action("participation/invite",id=2,student="2:С04",accept=True)
        self.login("coord")
        self.action("participation/enrol",id=2,student="2:С04",group="А",role="Аналитик",tutor="Куратор",contact="office@example.org",brief="Прототип карты",deadline="2027-05-14T09:00",defense="2027-05-16T13:00")
        self.login("student")
        m=self.center()["members"][-1]
        self.assertEqual(m["projectInfo"]["brief"],"Прототип карты")
        payload=dict(uid=m["uid"],title="Карта",proof="Проверены маршруты",version=self.state()["version"],share=True)
        r=self.c.post("/api/material/submission",data={"payload":json.dumps(payload)})
        self.assertEqual(r.status_code,200,r.text)
        self.login("customer")
        def points():
            return next(c for c in self.state()["companies"] if c["inn"]=="5501246942")["score"]
        before=points()
        self.action("participation/acceptance",project=m["project"],revision=1,approve=True,reason="Работает")
        self.assertAlmostEqual(points(),before+15)
        self.action("participation/offer",project=m["project"],student="2:С04",terms="Два месяца")
        self.login("chair")
        self.action("participation/evaluate",uid=m["uid"],revision=1,score=95,decision="Зачёт",comment="Успешная защита")
        self.login("student")
        self.assertEqual(self.center()["portfolio"]["rating"],old+95)
        self.assertEqual(self.center()["portfolio"]["certificates"][0]["id"],"case:"+m["uid"])
        placement=self.center()["internships"][0]
        self.action("participation/intern",id=placement["id"],yes=True)
        self.login("coord")
        self.action("participation/intern",id=placement["id"],basis="Договор 2")
        self.assertAlmostEqual(points(),before+35)
        self.login("university")
        c=self.center()
        self.assertTrue(c["university"]["rows"][-1]["complete"])
        self.assertNotIn("members",c)
        self.assertNotIn("reviews",c)
        self.assertEqual(self.c.get("/api/bundle/А").status_code,403)

    def test_company_case(self):
        self.enable_collaboration()
        self.login("customer")
        inn=self.center()["inn"]
        def score():
            return next(c["score"] for c in self.state()["companies"] if c["inn"]==inn)
        old=score()
        case=dict(title="Умная карта",goal="Фильтр парков",skills="UX")
        self.action("participation/propose",**case)
        key=self.center()["cases"][0]["id"]
        self.action("participation/propose",409,**case)
        self.assertEqual(score(),old)
        self.action("participation/decide",403,id=key,approve=True)
        self.login("coord")
        self.action("participation/decide",id=key,approve=True)
        self.login("student")
        self.assertAlmostEqual(score(),old+5)
        self.action("participation/apply",id=key,note="Делаю прототип")
        self.login("customer")
        self.action("participation/invite",id=key,student="2:С04",accept=True)
        self.login("student")
        self.assertEqual(self.center()["cases"][0]["replies"][0]["status"],"invited")

    def test_personal_exchange(self):
        self.enable_collaboration()
        def file(kind,filename,content,**fields):
            payload=json.dumps(dict(title="Пример",version=self.state()["version"],**fields))
            r=self.c.post("/api/material/"+kind,data={"payload":payload},files={"file":(filename,content)})
            self.assertTrue(r.is_success,r.text)
        self.login("chair")
        file("exchange","plan.txt",b"plan",group="А",student="2:С04")
        k=self.center()["exchange"][0]["id"]
        self.login("student")
        self.assertEqual(self.c.get("/api/material/"+k).content,b"plan")
        self.action("participation/received",id=k)
        file("exchange","reply.txt",b"reply",group="А")
        file("certificate","cert.pdf",b"%PDF-1.4",issuer="Учебный центр",date="2026-01-03")
        key=self.center()["portfolio"]["certificates"][0]["id"]
        self.action("participation/entry",key=M,included=True,text="Импорт")
        self.login("chair")
        self.assertEqual(len(self.center()["exchange"]),2)
        self.assertTrue(self.center()["exchange"][1]["received"])
        self.assertEqual(self.c.get("/api/material/"+key).status_code,403)
        self.login("coord")
        self.assertEqual(self.c.get("/api/material/"+k).status_code,403)
        self.login("student")
        self.assertTrue(self.center()["portfolio"]["entries"][M]["included"])

    def test_assign_revoke(self):
        self.login("admin")
        self.action("admin/user",role="student",login="stud",password="test-1234",scope="2:С04")
        self.action("admin/share",enable=True)
        other=TestClient(server.app,headers={"X-Projectim":"1","X-Projectim-Room":self.state()["shareCode"]})
        self.addCleanup(other.close)
        other.get("/api/state")
        self.assertTrue(other.post("/api/login",json=dict(login="stud",password="test-1234")).is_success)
        self.assertIn("center",other.get("/api/state").json())
        self.action("admin/revoke",login="stud")
        self.assertNotIn("center",other.get("/api/state").json())

    def test_draft_import_T02_T03_T04(self):
        for ext in ["csv","xlsx"]:
            self.login("admin")
            self.action("admin/reset",blank=True,confirm="reset")
            self.login("coord")
            self.assertFalse(self.center()["groups"]["А"]["open"])
            self.assertFalse(self.import_list(ext,True).is_success)
            self.action("rules",422,group="А",form="",due="")
            self.action("rules",group="А",form="Лист А",due="2027-05-25T16:00",contact="Кафедра 1",basis="Протокол",accept=True)
            self.assertEqual(self.import_list(ext).json()["added"],39)
            for _ in range(2):
                self.assertTrue(self.import_list(ext,True).is_success)
            self.assertEqual(self.import_list(ext).json()["duplicates"],39)
            snapshot=self.center()
            self.assertEqual(len(snapshot["projects"]),11)
            self.assertEqual([v["total"] for v in snapshot["sheets"].values()],[27,5,6,1])
        self.action("group",code="М",dept="3",uni="15",term="2027-1")
        self.action("rules",group="М",form="Лист М",due="2027-05-25T16:00",contact="Кафедра",basis="Б")
        raw=roster.SAMPLE.read_text("utf-8").splitlines()
        another=(raw[0]+"\n"+raw[4].replace("2;С04;А","15;С04;М")).encode()
        self.assertTrue(self.import_list("",True,another).is_success)
        self.assertEqual(len([m for m in self.center()["members"] if m["code"]=="С04"]),2)

    def test_conflicts_T05(self):
        rows=roster.SAMPLE.read_text("utf8").splitlines()
        rows[1]=rows[1].replace("С01"," ")
        rows[4]=rows[4].replace(";А;",";Б;")
        rows[7]=rows[7].replace("Отбор","")
        raw="\n".join(rows).encode()
        self.assertEqual(len(self.import_list("",False,raw).json()["errors"]),3)
        self.assertEqual(self.import_list("",True,raw).status_code,422)
        self.assertEqual(len(self.center()["members"]),39)

    def schedule(self):
        return self.center()["projects"][0]["schedule"]

    def test_reschedule_T06_T07_T08_T10_T11(self):
        self.action("move",422,**{**MOVE,"reason":"  "})
        self.login("moderator")
        self.action("event",event=dict(title="Бронь",kind="Курс",start="2027-05-19",end="2027-05-19",time="12:00",
                    organizer="Университет",place="Центр · аудитория 203",audience=["Студенты"],description="Тест конфликта"))
        self.login("coord")
        self.action("move",409,**{**MOVE,"at":"2027-05-19T12:15"})
        version=self.state()["version"]
        self.action("move",**MOVE)
        self.action("move",409,version=version,**MOVE)
        self.action("move",409,**MOVE)
        q=self.schedule()[-1]["queue"]
        self.assertEqual([sum(r["group"]==g for r in q) for g in "АБВ"],[4,1,2])
        for n in [6,7]:
            self.action("dispatch",project="П01",revision=2)
            self.assertEqual(sum(bool(r["receipt"]) for r in self.schedule()[-1]["queue"]),n)
        self.assertEqual(self.schedule()[-1]["queue"][-1]["attempts"],2)
        self.action("move",project="П01",revision=2,at="2027-05-16T09:00",reason="Перенос раньше")
        self.action("dispatch",409,project="П01",revision=2)
        self.assertEqual(len(self.schedule()),3)
        self.assertFalse(any(r["receipt"] for r in self.schedule()[-1]["queue"]))
        self.login("student")
        m=self.center()["members"][0]
        self.assertEqual(m["practice"]["end"],"2027-05-28")
        self.assertEqual(m["projectInfo"]["date"],"2027-05-16T09:00")
        self.login()
        event=next(e for e in self.state()["events"] if e.get("project")=="П01")
        self.assertEqual((event["version"],event["start"]),(3,"2027-05-16"))
        self.assertNotIn("queue",event)

    def test_concurrent_T07_and_rollback_T18(self):
        with patch.object(server,"save",side_effect=RuntimeError("Остановка записи очереди")):
            with self.assertRaises(RuntimeError):
                self.action("move",**MOVE)
        self.assertEqual(len(self.schedule()),1)
        version=self.state()["version"]
        def post(_):
            return self.c.post("/api/center/move",json={**MOVE,"version":version}).status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(post,[0,1])),[200,409])
        self.assertEqual(len(self.schedule()[-1]["queue"]),7)

    def test_patch_contract(self):
        body={"expectedRevision":1,"startsAt":"2027-05-18T14:30:00+06:00","reason":"Новый слот"}
        path="/api/projects/1/events/1"
        self.assertEqual(self.c.patch(path,json={**body,"startsAt":"wrong"}).status_code,422)
        self.assertEqual(self.c.patch(path,json=body).json(),{"revision":2,"queued":7})
        self.assertEqual(self.c.patch(path,json=body).status_code,409)
        self.login("student")
        self.assertEqual(self.c.patch(path,json=body).status_code,403)
        self.login("admin")
        self.assertIn("projects",[x["what"] for x in self.state()["denials"]])

    def test_private_material_and_restore_T17_T21(self):
        content="Повтор · 39 строк".encode()
        def attach(kind,filename,params):
            return self.c.post("/api/material/"+kind,data={"payload":json.dumps({"version":self.state()["version"],**params})},
                               files={"file":(filename,content)})
        work=dict(uid=M,title="Контрольный результат",proof="Результат сверки")
        self.assertEqual(attach("work","demo.xlsx",work).status_code,422)
        self.assertTrue(attach("work","контроль.txt",work).is_success)
        self.assertTrue(attach("delivery","test.txt",dict(project="П01",title="Тест",criterion="Пример",result="На проверке",**DETAILS)).is_success)
        self.login("student")
        meta=self.center()["members"][0]["work"][-1]["file"]
        path="/api/material/"+meta["id"]
        self.assertEqual(self.c.get(path).content,content)
        self.assertEqual(meta["sha"],hashlib.sha256(content).hexdigest())
        if not os.getenv("DATABASE_URL"):
            restore=server.DATA/"copy"
            restore.mkdir()
            origin=server.connect()
            dest=sqlite3.connect(restore/"projectim.sqlite")
            try:
                origin.backup(dest)
            finally:
                origin.close()
                dest.close()
            with patch.object(server,"DATA",restore):
                self.assertEqual(self.c.get(path).content,content)
                self.assertEqual(self.center()["members"][0]["code"],"С04")
                self.login("customer")
                self.assertEqual(self.c.get(path).status_code,403)
            self.c.cookies.clear()
            self.state()
            self.assertEqual(self.c.get(path).status_code,403)
        else:
            self.login("customer")
            self.assertEqual(self.c.get(path).status_code,403)
            f=self.center()["orders"][0]["deliveries"][-1]["file"]
            self.assertEqual(self.c.get("/api/material/"+f["id"]).content,content)

    def test_failures_T09_T19(self):
        self.action("move",**MOVE)
        for _ in range(3):
            self.action("dispatch",project="П01",revision=2,failure=True)
        q=self.schedule()[-1]["queue"]
        self.assertEqual(q[-1]["status"],"Нужен резерв")
        reserved=dict(uid=q[-1]["uid"],project="П01",revision=2,at="2027-05-18T14:31",via="Резерв")
        self.action("reserve",422,**reserved)
        self.action("reserve",**reserved,basis="Согласование")
        self.action("actual",project="П01",revision=2,actual="2027-05-18T14:32")
        self.assertEqual(self.schedule()[-1]["queue"][-1]["status"],"Резерв")

    def test_zero_and_acceptance_T12_T13(self):
        uid="2:С05:П01"
        for score in (-1,101,None):
            self.action("review",422,uid=uid,score=score,comment="Проверка",**DETAILS)
        self.action("review",uid=uid,score=0,comment="Проверка",**DETAILS)
        self.action("grade",uid=uid,decision="Незачёт",**DETAILS)
        self.assertEqual(self.center()["sheets"]["Б"]["ready"],1)
        self.action("review",uid=uid,score=100,comment="Проверка",**DETAILS)
        self.assertEqual(self.center()["sheets"]["Б"]["ready"],0)
        self.action("delivery",project="П01",title="Новая",criterion="Пример",result="Возвращено",**DETAILS)
        self.assertEqual(self.center()["sheets"]["А"]["ready"],0)

    def test_issue_T14_T15_T16_T22_T23(self):
        data=dict(group="А",sent="2027-05-25T15:10",source="Акт")
        self.assertIsNone(self.center()["metrics"]["onTime"])
        self.assertEqual(self.center()["sheets"]["А"]["ready"],1)
        self.action("issue",409,**data)
        self.action("request",uid="2:С01:П01",expert="Эксперт",due="2027-05-24T11:00")
        self.action("complete",group="А")
        self.action("verify",group="А")
        self.action("grade",uid=M,decision="Незачёт",**DETAILS)
        self.action("issue",409,**data)
        self.action("verify",group="А")
        self.action("issue",**data)
        self.action("receive",group="А",id=1,received="2027-05-25T15:25",receipt="Квитанция")
        self.action("work",uid=M,title="Вторая версия",proof="Проверка")
        self.assertEqual(self.center()["sheets"]["А"]["ready"],26)
        self.action("time",group="А",active=60,wait=20,n=100)
        self.assertEqual(self.center()["metrics"]["per100"],60)
        self.action("complete",group="Б")
        self.action("verify",group="Б")
        self.action("issue",**{**data,"group":"Б"})
        self.assertEqual(self.center()["metrics"]["onTime"],50)
        self.login("chair")
        self.assertEqual(len(self.center()["docs"]),1)
        self.assertEqual(self.c.get("/api/document/2").status_code,404)
        raw=self.c.get("/api/document/1").content
        self.assertEqual(hashlib.sha256(raw).hexdigest(),self.center()["docs"][0]["file"]["sha"])
        book=load_workbook(BytesIO(raw))
        rows=list(book.active.values)
        self.assertEqual(len(rows),28)
        self.assertTrue(all(row[2]=="А" for row in rows[1:]))
        self.assertEqual(rows[4][5],1)
        book.close()
        self.login("restricted")
        self.assertEqual(self.c.get("/api/document/1").status_code,404)
