from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


# ── Auth ──────────────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    full_name: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    balance: float
    reward_points: int
    created_at: datetime

    class Config:
        from_attributes = True


# ── Cards ─────────────────────────────────────────────────────────────────────

class CardOut(BaseModel):
    id: int
    card_number: str
    card_holder: str
    expiry_month: int
    expiry_year: int
    cvv: str
    card_type: str
    is_frozen: bool

    class Config:
        from_attributes = True


class CardToggleFreeze(BaseModel):
    is_frozen: bool


# ── Transactions ──────────────────────────────────────────────────────────────

class AddMoneyRequest(BaseModel):
    amount: float
    description: Optional[str] = "Top up"


class TransferRequest(BaseModel):
    recipient_email: EmailStr
    amount: float
    description: Optional[str] = "Transfer"


class PaymentRequest(BaseModel):
    amount: float
    description: str
    category: Optional[str] = "other"


class TransactionOut(BaseModel):
    id: int
    type: str
    amount: float
    description: str
    category: str
    recipient_email: Optional[str]
    reference: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Rewards ───────────────────────────────────────────────────────────────────

class DailyRewardOut(BaseModel):
    streak: int
    last_claimed: Optional[datetime]
    total_claimed: int
    can_claim: bool
    points_today: int

    class Config:
        from_attributes = True


class RewardSummary(BaseModel):
    points: int
    streak: int
    can_claim: bool
    level: str
    progress_to_next: int
    next_level_points: int


# ── Vouchers ──────────────────────────────────────────────────────────────────

class VoucherOut(BaseModel):
    id: int
    title: str
    description: str
    discount_type: str
    discount_value: float
    points_required: int
    category: str
    expires_at: Optional[datetime]
    is_active: bool

    class Config:
        from_attributes = True


class UserVoucherOut(BaseModel):
    id: int
    voucher: VoucherOut
    is_used: bool
    redeemed_at: datetime
    used_at: Optional[datetime]

    class Config:
        from_attributes = True


class RedeemVoucherRequest(BaseModel):
    voucher_id: int
