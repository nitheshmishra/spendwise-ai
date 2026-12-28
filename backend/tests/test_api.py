import os
import tempfile
from datetime import date
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

tmp=tempfile.TemporaryDirectory()
os.environ.update(APP_ENV="development",DATABASE_URL="sqlite:///"+str(Path(tmp.name)/"test.db"),JWT_SECRET="test-secret-"*6,GEMINI_API_KEY="")
from main import app, rate_hits

@pytest.fixture
def client():
    rate_hits.clear()
    with TestClient(app) as c: yield c

def signup(c,name):
    response=c.post("/api/register",json={"name":name,"email":name+"@example.com","password":"DemoPassword123!"})
    assert response.status_code==201,response.text
    return {"Authorization":"Bearer "+response.json()["token"]}

def test_auth(client):
    headers=signup(client,"auth")
    assert client.get("/api/me",headers=headers).json()["name"]=="auth"
    assert client.get("/api/transactions").status_code==401
    assert client.get("/api/me",headers={"Authorization":"Bearer invalid"}).status_code==401
    assert client.post("/api/login",json={"email":"auth@example.com","password":"Incorrect123"}).status_code==401
    assert client.post("/api/login",json={"email":"AUTH@example.com","password":"DemoPassword123!"}).status_code==200
    assert client.post("/api/register",json={"name":"other","email":"auth@example.com","password":"OtherPassword123"}).status_code==409
    assert client.post("/api/register",json={"name":"bad","email":"invalid","password":"xx"}).status_code==422

def test_transactions_and_isolation(client):
    h=signup(client,"owner")
    other=signup(client,"outsider")
    body={"kind":"expense","category":"Food","amount":"100.25","date":"2026-12-01","note":"Lunch"}
    result=client.post("/api/transactions",json=body,headers=h)
    assert result.status_code==201,result.text
    id=result.json()["id"]
    assert result.json()["amount"]==100.25
    assert client.get("/api/transactions",headers=other).json()==[]
    assert client.put(f"/api/transactions/{id}",headers=other,json=body).status_code==404
    assert client.delete(f"/api/transactions/{id}",headers=other).status_code==404
    assert client.put(f"/api/transactions/{id}",headers=h,json={**body,"amount":"150"}).json()["amount"]==150
    for invalid in [{"amount":0},{"amount":1.123},{"category":"Salary"},{"date":"not-date"}]:
        assert client.post("/api/transactions",headers=h,json={**body,**invalid}).status_code==422
    assert client.delete(f"/api/transactions/{id}",headers=h).status_code==200
    assert client.get("/api/transactions",headers=h).json()==[]

def test_budget_goal_crud(client):
    h=signup(client,"planning")
    other=signup(client,"planningother")
    b={"month":"2026-12","category":"Food","amount":5000}
    g={"name":"Laptop","target":70000,"saved":2000}
    for path,body,new in [("budgets",b,{"amount":6500}),("goals",g,{"saved":3000})]:
        r=client.post("/api/"+path,headers=h,json=body); assert r.status_code==201,r.text
        id=r.json()["id"]
        assert client.get("/api/"+path,headers=other).json()==[]
        assert client.put(f"/api/{path}/{id}",headers=other,json=body).status_code==404
        assert client.delete(f"/api/{path}/{id}",headers=other).status_code==404
        assert client.put(f"/api/{path}/{id}",headers=h,json={**body,**new}).status_code==200
        if path=="budgets": assert client.post("/api/"+path,headers=h,json=body).status_code==409
        assert client.delete(f"/api/{path}/{id}",headers=h).status_code==200

def test_csv_atomic_and_formula_safety(client):
    h=signup(client,"csv")
    valid="kind,category,amount,date,note\nexpense,Food,99.99,2026-12-01,=1+1\n"
    assert client.post("/api/csv/import",headers=h,json={"content":valid+"expense,Food,-1,2026-12-01,test"}).status_code==422
    assert client.get("/api/transactions",headers=h).json()==[]
    assert client.post("/api/csv/import",headers=h,json={"content":valid}).json()["imported"]==1
    export=client.get("/api/csv/export",headers=h)
    assert export.status_code==200 and "'=1+1" in export.text and "99.99" in export.text

def test_demo_and_insights(client):
    h=signup(client,"demo")
    assert client.post("/api/demo",headers=h).status_code==200
    assert len(client.get("/api/transactions",headers=h).json())==9
    assert client.post("/api/demo",headers=h).status_code==409
    r=client.get("/api/insights?month="+date.today().strftime("%Y-%m"),headers=h)
    assert r.json()["source"]=="local"
    assert "60,000.00" in r.json()["text"]

def test_gemini_mock_success_and_failure(client,monkeypatch):
    h=signup(client,"ai")
    monkeypatch.setenv("GEMINI_API_KEY","test")
    import main,httpx
    def fake(*args,**kwargs):
        assert kwargs["headers"]["x-goog-api-key"]=="test"
        assert "email" not in str(kwargs["json"])
        return httpx.Response(200,request=httpx.Request("POST",args[0]),json={"candidates":[{"content":{"parts":[{"text":"Mock analysis"}]}}]})
    monkeypatch.setattr(main.httpx,"post",fake)
    assert client.get("/api/insights?month=2026-12",headers=h).json()["source"]=="gemini"
    def fail(*args,**kwargs): raise httpx.ConnectError("offline")
    monkeypatch.setattr(main.httpx,"post",fail)
    r=client.get("/api/insights?month=2026-12",headers=h).json()
    assert r["source"]=="local" and "warning" in r

def test_health_and_cors(client):
    assert client.get("/health").json()=={"status":"ok"}
    response=client.options("/api/transactions",headers={"Origin":"http://localhost:5173","Access-Control-Request-Method":"POST","Access-Control-Request-Headers":"authorization,content-type"})
    assert response.status_code==200
    assert response.headers["access-control-allow-origin"]=="http://localhost:5173"
