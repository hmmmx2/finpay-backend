from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from jose import jwt
import bcrypt
import os

from database import get_db
from models import User, VirtualCard, DailyReward
from schemas import UserRegister, UserLogin, TokenResponse, UserOut
from dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])

SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 10080))


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def _generate_card_number() -> str:
    import random
    groups = ["4" + "".join([str(random.randint(0, 9)) for _ in range(3)])]
    for _ in range(3):
        groups.append("".join([str(random.randint(0, 9)) for _ in range(4)]))
    return " ".join(groups)


def _generate_cvv() -> str:
    import random
    return "".join([str(random.randint(0, 9)) for _ in range(3)])


@router.post("/register", response_model=TokenResponse)
def register(body: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == body.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        full_name=body.full_name,
        email=body.email,
        hashed_password=hash_password(body.password),
        balance=0.0,
        reward_points=0,
    )
    db.add(user)
    db.flush()

    # Auto-create virtual card
    card = VirtualCard(
        user_id=user.id,
        card_number=_generate_card_number(),
        card_holder=body.full_name.upper(),
        expiry_month=12,
        expiry_year=datetime.now().year + 4,
        cvv=_generate_cvv(),
        card_type="VISA",
    )
    db.add(card)

    # Init daily reward tracker
    daily = DailyReward(user_id=user.id, streak=0, total_claimed=0)
    db.add(daily)

    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id)})
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
def login(body: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({"sub": str(user.id)})
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
