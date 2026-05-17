from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

load_dotenv()

from database import engine, Base
from models import User, VirtualCard, Transaction, Voucher, UserVoucher, DailyReward
from routers import auth, cards, transactions, rewards, vouchers, analytics
from seed import seed_vouchers

# Create all tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="FinPay API", version="1.0.0")

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:3000", "http://localhost:3001", "https://*.onrender.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(cards.router)
app.include_router(transactions.router)
app.include_router(rewards.router)
app.include_router(vouchers.router)
app.include_router(analytics.router)


@app.on_event("startup")
def on_startup():
    from database import SessionLocal
    db = SessionLocal()
    try:
        seed_vouchers(db)
    finally:
        db.close()


@app.get("/")
def root():
    return {"status": "FinPay API is running", "version": "1.0.0"}


@app.get("/health")
def health():
    return {"status": "ok"}
