"""Т20. Собственный временный сервер на loopback, 500 участий, 10 координаторов."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import csv
import os
import socket
import sys
import time
import httpx
import uvicorn


def run(output,quick=False):
    with TemporaryDirectory() as name, ExitStack() as stack:
        os.environ["APP_DATA"]=name
        os.environ.pop("REGISTRY_CSV",None)
        os.environ.pop("DATABASE_URL",None)
        import server
        sock=stack.enter_context(socket.socket())
        sock.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
        proc=uvicorn.Server(uvicorn.Config(server.app,log_level="error",access_log=False))
        thread=Thread(target=proc.run,kwargs={"sockets":[sock]},daemon=True)
        thread.start()
        stack.callback(thread.join,10)
        stack.callback(setattr,proc,"should_exit",True)
        for _ in range(150):
            if proc.started: break
            time.sleep(.1)
        def client(room=""):
            c=stack.enter_context(httpx.Client(base_url=url,timeout=20,trust_env=False,
                        headers={"X-Projectim":"1","X-Projectim-Room":room}))
            c.get("/api/state").raise_for_status()
            return c
        owner=client()
        def login(c,name,password):
            c.post("/api/login",json=dict(login=name,password=password)).raise_for_status()
        login(owner,"admin","Admin21!")
        owner.post("/api/admin/share",json={"enable":True,"version":1}).raise_for_status()
        room=owner.get("/api/state").json()["shareCode"]
        owner.post("/api/admin/user",json=dict(login="operator",password="sample-21",role="coord",scope="all",version=2)).raise_for_status()
        login(owner,"coord","Coord21!")
        header=";".join(server.roster.FIELDS)
        lines=[f"2;С{n:03};А;2027-1;П{1+n%10:02};Разработчик;Наставник;Отбор" for n in range(100,561)]
        owner.post("/api/roster",files={"file":("control.csv","\n".join([header]+lines).encode())},data={"version":"3","confirm":"true"}).raise_for_status()
        assert len(owner.get("/api/state").json()["center"]["members"])==500
        sessions=[client(room) for _ in range(10)]
        for c in sessions:
            login(c,"operator","sample-21")

        def measure(i):
            c=sessions[i%10]
            t=time.perf_counter()
            s=c.get("/api/state").raise_for_status().json()
            assert len(s["center"]["members"])==500 and s["events"]
            elapsed=time.perf_counter()-t
            proj=s["center"]["projects"][i%10]
            version=proj["schedule"][-1]["v"]
            t=time.perf_counter()
            starts=f"2027-05-{18+i//10:02}T{8+i%10:02}:30:00+06:00"
            response=c.patch(f"/api/projects/{i%10+1}/events/1",json=dict(expectedRevision=version,startsAt=starts,reason="Контрольный замер"))
            assert response.status_code==200,(i,response.status_code,response.text[:120])
            res=response.json()
            written=time.perf_counter()-t
            assert res["revision"]==version+1 and res["queued"]==len(proj["team"])
            return [i+1,proj["code"],round(elapsed*1000,3),round(written*1000,3)]

        def wait_until(end):
            if not quick:
                time.sleep(max(0,end-time.perf_counter()))
        print("Пробный запуск" if quick else "T20 · 500 участий · прогрев 60 с",flush=True)
        with ThreadPoolExecutor(max_workers=10) as pool:
            start=time.perf_counter()
            for n in range(1 if quick else 6):
                wait_until(start+10*n)
                list(pool.map(lambda c:c.get("/api/state").raise_for_status().status_code,sessions))
            wait_until(start+60)
            start=time.perf_counter()
            rows=[]
            for n in range(1 if quick else 10):
                wait_until(start+n*60)
                rows.extend(pool.map(measure,range(n*10,n*10+10)))
                print(f"{(n+1)*10}/100",flush=True)
            wait_until(start+600)
        if quick:
            print("10 сеансов · OK")
            return
        final=owner.get("/api/state").raise_for_status().json()["center"]
        assert sum(len(x["schedule"])-1 for x in final["projects"])==100
        p95=[sorted(r[j] for r in rows)[94] for j in (2,3)]
        with Path(output).open("w",encoding="utf-8-sig",newline="") as f:
            writer=csv.writer(f,delimiter=";")
            writer.writerow(["Замер","Проект","Календарь API, мс","Перенос API, мс"])
            writer.writerows(rows)
        print("T20 · 100 + 100 · p95 ms",p95,flush=True)
        assert p95[0]<=2000 and p95[1]<=3000

if __name__=="__main__":
    run(sys.argv[1] if len(sys.argv)>1 else "t20.csv","--quick" in sys.argv)
