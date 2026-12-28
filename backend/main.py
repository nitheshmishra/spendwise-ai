"""SpendWise REST API. All money is stored as integer paise."""
import csv
import io
import json
import os
import re
import secrets
import hashlib
import hmac
import time
from threading import Lock
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Annotated, Literal

import httpx
import jwt
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, StringConstraints, field_validator, ValidationError
from sqlalchemy import create_engine, String, Integer, BigInteger, Date, ForeignKey, UniqueConstraint, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from sqlalchemy.exc import IntegrityError

load_dotenv()
PRODUCTION = os.getenv("APP_ENV") == "production"
SECRET = os.getenv("JWT_SECRET", "")
if len(SECRET) < 32 or SECRET.startswith("replace-"):
    raise RuntimeError("Set JWT_SECRET in backend/.env to a random secret of at least 32 characters.")
URL = os.getenv("DATABASE_URL", "sqlite:///./spendwise.db")
if URL.startswith(("postgresql://", "postgres://")):
    URL = "postgresql+psycopg://" + URL.split("://", 1)[1]
if PRODUCTION and not URL.startswith("postgresql+psycopg://"):
    raise RuntimeError("Production requires PostgreSQL.")
engine = create_engine(URL, pool_pre_ping=True, connect_args={"check_same_thread": False} if URL.startswith("sqlite") else {})

class Base(DeclarativeBase): pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))

class Transaction(Base):
    __tablename__ = "transactions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    kind: Mapped[str] = mapped_column(String(8))
    category: Mapped[str] = mapped_column(String(40))
    amount: Mapped[int] = mapped_column(BigInteger)
    date: Mapped[date] = mapped_column(Date)
    note: Mapped[str] = mapped_column(String(200))

class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (UniqueConstraint("user_id", "month", "category"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    month: Mapped[str] = mapped_column(String(7))
    category: Mapped[str] = mapped_column(String(40))
    amount: Mapped[int] = mapped_column(BigInteger)

class Goal(Base):
    __tablename__ = "goals"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    target: Mapped[int] = mapped_column(BigInteger)
    saved: Mapped[int] = mapped_column(BigInteger)
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield
    engine.dispose()

app = FastAPI(title="SpendWise API", version="1.0.0", lifespan=lifespan)
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if x.strip()]
if "*" in origins: raise RuntimeError("Configure explicit CORS origins.")


# Small single-process abuse guard. Deploy a shared gateway limiter for multi-worker public use.
rate_lock = Lock()
rate_hits = {}
def permit(key, limit, seconds=60):
    now = time.monotonic()
    with rate_lock:
        for k, hits in list(rate_hits.items()):
            if not hits or now - hits[-1] >= seconds: del rate_hits[k]
        if key not in rate_hits and len(rate_hits) >= 10000: return False
        hits = rate_hits.setdefault(key, [])
        hits[:] = [hit for hit in hits if now-hit < seconds]
        if len(hits) >= limit: return False
        hits.append(now)
        return True

@app.middleware("http")
async def auth_guard(request: Request, call_next):
    if request.method == "POST" and request.url.path in ("/api/login","/api/register"):
        host = request.client.host if request.client else "unknown"
        if not permit(("auth",host), 20):
            return JSONResponse({"detail":"Too many attempts. Try again in a minute."},status_code=429,headers={"Retry-After":"60"})
    return await call_next(request)

app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET","POST","PUT","DELETE"], allow_headers=["Authorization","Content-Type"])

def db():
    with Session(engine) as session:
        yield session
DB = Annotated[Session, Depends(db)]
bearer = HTTPBearer(auto_error=False)
def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=32768, r=8, p=1, maxmem=64*1024*1024)
    return salt.hex() + ":" + digest.hex()
def check_password(password, stored):
    s, d = stored.split(":")
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(s), n=32768, r=8, p=1, maxmem=64*1024*1024)
    return hmac.compare_digest(digest.hex(), d)
DUMMY_HASH = hash_password(secrets.token_hex(32))
def token(user):
    now = datetime.now(timezone.utc)
    return {"token": jwt.encode({"sub":str(user.id),"iat":now,"exp":now+timedelta(hours=2),"iss":"spendwise"}, SECRET, algorithm="HS256"), "user":{"name":user.name,"email":user.email}}
def current_user(session: DB, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    try:
        if not credentials: raise ValueError()
        payload = jwt.decode(credentials.credentials, SECRET, algorithms=["HS256"], issuer="spendwise", options={"require":["exp","sub","iat","iss"]})
        user = session.get(User, int(payload["sub"]))
        if not user: raise ValueError()
        return user
    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise HTTPException(401, "Please sign in again.", headers={"WWW-Authenticate":"Bearer"})
Account = Annotated[User, Depends(current_user)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Money = Annotated[Decimal, Field(gt=0, le=100000000, decimal_places=2)]
Nonnegative = Annotated[Decimal, Field(ge=0, le=100000000, decimal_places=2)]
Category = Literal["Salary","Freelance","Other income","Housing","Food","Transport","Shopping","Bills","Health","Entertainment","Education","Other"]
EXPENSES = ["Housing","Food","Transport","Shopping","Bills","Health","Entertainment","Education","Other"]
INCOME = ["Salary","Freelance","Other income"]
class Login(BaseModel):
    email: str = Field(min_length=5,max_length=254)
    password: str = Field(min_length=8,max_length=128)
    @field_validator("email")
    @classmethod
    def normalize(cls,v):
        v=v.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",v): raise ValueError("Enter a valid email")
        return v
class Register(Login):
    name: Name
class TxIn(BaseModel):
    kind: Literal["income","expense"]
    category: Category
    amount: Money
    date: date
    note: str = Field(default="",max_length=200)
    @field_validator("category")
    @classmethod
    def match_kind(cls,v,info):
        if v not in (INCOME if info.data.get("kind")=="income" else EXPENSES):
            raise ValueError("Category does not match transaction type")
        return v
class BudgetIn(BaseModel):
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    category: Category
    amount: Money
    @field_validator("category")
    @classmethod
    def expense_only(cls,v):
        if v not in EXPENSES: raise ValueError("Choose an expense category")
        return v
class GoalIn(BaseModel):
    name: Name
    target: Money
    saved: Nonnegative = Decimal(0)
    deadline: date | None = None
class CSVIn(BaseModel):
    content: str = Field(max_length=200000)
def paise(value): return int(value*100)
def tx_dict(t): return {"id":t.id,"kind":t.kind,"category":t.category,"amount":t.amount/100,"date":t.date.isoformat(),"note":t.note}
def budget_dict(b): return {"id":b.id,"month":b.month,"category":b.category,"amount":b.amount/100}
def goal_dict(g): return {"id":g.id,"name":g.name,"target":g.target/100,"saved":g.saved/100,"deadline":g.deadline.isoformat() if g.deadline else None}
def owned(session, model, id, user):
    obj=session.scalar(select(model).where(model.id==id,model.user_id==user.id))
    if not obj: raise HTTPException(404,"Item not found")
    return obj
def rows(session, model, user):
    return session.scalars(select(model).where(model.user_id==user.id).order_by(model.id.desc())).all()
def tx_values(body):
    return {**body.model_dump(), "amount":paise(body.amount)}
def goal_values(body):
    return {**body.model_dump(), "target":paise(body.target), "saved":paise(body.saved)}
def persist(session,obj):
    session.add(obj)
    try: session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409,"This item already exists")
    session.refresh(obj)
    return obj
def remove(session, model, id, user):
    session.delete(owned(session,model,id,user)); session.commit()
    return {"ok":True}

@app.get("/health")
def health(): return {"status":"ok"}
@app.post("/api/register",status_code=201)
def register(body:Register,session:DB):
    user=persist(session,User(name=body.name,email=body.email,password_hash=hash_password(body.password)))
    return token(user)
@app.post("/api/login")
def login(body:Login,session:DB):
    user=session.scalar(select(User).where(User.email==body.email))
    valid = check_password(body.password,user.password_hash if user else DUMMY_HASH)
    if not user or not valid:
        raise HTTPException(401,"Invalid email or password")
    return token(user)
@app.get("/api/me")
def me(user:Account): return {"name":user.name,"email":user.email}

@app.get("/api/transactions")
def transactions(session:DB,user:Account): return [tx_dict(t) for t in rows(session,Transaction,user)]
@app.post("/api/transactions",status_code=201)
def create_tx(body:TxIn,session:DB,user:Account):
    return tx_dict(persist(session,Transaction(user_id=user.id,**tx_values(body))))
@app.put("/api/transactions/{id}")
def update_tx(id:int,body:TxIn,session:DB,user:Account):
    obj=owned(session,Transaction,id,user)
    for k,v in tx_values(body).items(): setattr(obj,k,v)
    return tx_dict(persist(session,obj))
@app.delete("/api/transactions/{id}")
def delete_tx(id:int,session:DB,user:Account): return remove(session,Transaction,id,user)

@app.get("/api/budgets")
def budgets(session:DB,user:Account): return [budget_dict(b) for b in rows(session,Budget,user)]
@app.post("/api/budgets",status_code=201)
def create_budget(body:BudgetIn,session:DB,user:Account):
    return budget_dict(persist(session,Budget(user_id=user.id,**{**body.model_dump(),"amount":paise(body.amount)})))
@app.put("/api/budgets/{id}")
def update_budget(id:int,body:BudgetIn,session:DB,user:Account):
    obj=owned(session,Budget,id,user)
    for k,v in {**body.model_dump(),"amount":paise(body.amount)}.items(): setattr(obj,k,v)
    return budget_dict(persist(session,obj))
@app.delete("/api/budgets/{id}")
def delete_budget(id:int,session:DB,user:Account): return remove(session,Budget,id,user)

@app.get("/api/goals")
def goals(session:DB,user:Account): return [goal_dict(g) for g in rows(session,Goal,user)]
@app.post("/api/goals",status_code=201)
def create_goal(body:GoalIn,session:DB,user:Account):
    return goal_dict(persist(session,Goal(user_id=user.id,**goal_values(body))))
@app.put("/api/goals/{id}")
def update_goal(id:int,body:GoalIn,session:DB,user:Account):
    obj=owned(session,Goal,id,user)
    for k,v in goal_values(body).items(): setattr(obj,k,v)
    return goal_dict(persist(session,obj))
@app.delete("/api/goals/{id}")
def delete_goal(id:int,session:DB,user:Account): return remove(session,Goal,id,user)

@app.post("/api/demo")
def demo(session:DB,user:Account):
    if any(rows(session,model,user) for model in (Transaction,Budget,Goal)):
        raise HTTPException(409,"Sample data is only available in an empty account.")
    today=date.today()
    month=today.strftime("%Y-%m")
    for kind,cat,amount,note in [("income","Salary",52000,"Monthly salary"),("income","Freelance",8000,"Design project"),("expense","Housing",14500,"Rent"),("expense","Food",4200,"Groceries"),("expense","Transport",1800,"Commute"),("expense","Shopping",3200,"Clothing"),("expense","Bills",2400,"Utilities"),("expense","Entertainment",1200,"Cinema"),("expense","Food",1500,"Dining")]:
        session.add(Transaction(user_id=user.id,kind=kind,category=cat,amount=amount*100,note=note,date=today))
    for cat,amount in [("Food",8000),("Shopping",6000),("Transport",4000)]:
        session.add(Budget(user_id=user.id,month=month,category=cat,amount=amount*100))
    session.add_all([Goal(user_id=user.id,name="Emergency fund",target=10000000,saved=4200000),Goal(user_id=user.id,name="New laptop",target=7500000,saved=2800000)])
    try: session.commit()
    except IntegrityError:
        session.rollback(); raise HTTPException(409,"Sample data already loaded")
    return {"ok":True}

@app.post("/api/csv/import")
def import_csv(body:CSVIn,session:DB,user:Account):
    try:
        reader=csv.DictReader(io.StringIO(body.content.lstrip("\ufeff")),strict=True)
        if not reader.fieldnames or not {"kind","category","amount","date"}.issubset(reader.fieldnames):
            raise ValueError("Use headers kind,category,amount,date,note")
        parsed=[]
        for i,row in enumerate(reader,2):
            if i>501: raise ValueError("Import at most 500 rows")
            try: parsed.append(TxIn(**{k:v for k,v in row.items() if k in {"kind","category","amount","date","note"}}))
            except ValidationError: raise ValueError(f"Invalid transaction at CSV row {i}")
        if not parsed: raise ValueError("No transactions found")
    except (ValueError,csv.Error) as e:
        raise HTTPException(422,str(e))
    session.add_all([Transaction(user_id=user.id,**tx_values(t)) for t in parsed]); session.commit()
    return {"imported":len(parsed)}
@app.get("/api/csv/export")
def export_csv(session:DB,user:Account):
    file=io.StringIO()
    writer=csv.writer(file)
    writer.writerow(["kind","category","amount","date","note"])
    for t in rows(session,Transaction,user):
        note=t.note
        if note.lstrip().startswith(("=","+","-","@")) or note.startswith(("\t","\r","\n")): note="'"+note
        writer.writerow([t.kind,t.category,f"{Decimal(t.amount)/100:.2f}",t.date.isoformat(),note])
    return Response(file.getvalue(),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=spendwise-transactions.csv"})

@app.get("/api/insights")
def insights(session:DB,user:Account,month:Annotated[str,Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]):
    tx=[t for t in rows(session,Transaction,user) if t.date.isoformat().startswith(month)]
    categories=defaultdict(int)
    income=sum(t.amount for t in tx if t.kind=="income")
    expense=sum(t.amount for t in tx if t.kind=="expense")
    for t in tx:
        if t.kind=="expense": categories[t.category]+=t.amount
    top=max(categories,key=categories.get) if categories else None
    fallback=f"Recorded income: ₹{income/100:,.2f}. Recorded expenses: ₹{expense/100:,.2f}. Net cash flow: ₹{(income-expense)/100:,.2f}."
    if top: fallback+=f" Your largest expense category was {top} (₹{categories[top]/100:,.2f}). Review these entries against your monthly budget."
    else: fallback+=" No expenses recorded for this month."
    key=os.getenv("GEMINI_API_KEY","").strip()
    if not key: return {"source":"local","text":fallback}
    if not permit(("ai",user.id), 4) or not permit(("ai-global",), 20):
        return {"source":"local","text":fallback,"warning":"AI request limit reached; try again in a minute."}
    model=os.getenv("GEMINI_MODEL","gemini-2.5-flash")
    if not re.fullmatch(r"[\w.-]+",model): return {"source":"local","text":fallback,"warning":"Invalid configured Gemini model."}
    summary={"month":month,"income_inr":income/100,"expenses_inr":expense/100,"categories_inr":{k:v/100 for k,v in categories.items()}}
    prompt="Describe this aggregate expense summary in plain text in 3 short observations. Do not give investment, credit, tax or other regulated financial advice. Do not invent facts. "+json.dumps(summary)
    try:
        res=httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",headers={"x-goog-api-key":key},json={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"maxOutputTokens":512}},timeout=25)
        res.raise_for_status()
        parts=res.json()["candidates"][0]["content"]["parts"]
        result="\n".join(p["text"] for p in parts if "text" in p and not p.get("thought")).strip()
        if not result: raise ValueError("empty")
        return {"source":"gemini","text":result}
    except (httpx.HTTPError,KeyError,IndexError,ValueError,TypeError):
        return {"source":"local","text":fallback,"warning":"Gemini unavailable; showing local analysis."}
