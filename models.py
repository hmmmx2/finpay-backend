from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    balance = Column(Float, default=0.0)
    reward_points = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    cards = relationship("VirtualCard", back_populates="owner")
    transactions = relationship("Transaction", back_populates="owner")
    vouchers = relationship("UserVoucher", back_populates="user")
    daily_reward = relationship("DailyReward", back_populates="user", uselist=False)


class VirtualCard(Base):
    __tablename__ = "virtual_cards"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    card_number = Column(String, unique=True, nullable=False)
    card_holder = Column(String, nullable=False)
    expiry_month = Column(Integer, nullable=False)
    expiry_year = Column(Integer, nullable=False)
    cvv = Column(String, nullable=False)
    card_type = Column(String, default="VISA")
    is_frozen = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    owner = relationship("User", back_populates="cards")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    type = Column(String, nullable=False)  # add_money | transfer | payment | reward
    amount = Column(Float, nullable=False)
    description = Column(String, nullable=False)
    category = Column(String, default="other")  # food, transport, shopping, bills, entertainment, health, other
    recipient_email = Column(String, nullable=True)
    reference = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    owner = relationship("User", back_populates="transactions")


class Voucher(Base):
    __tablename__ = "vouchers"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    discount_type = Column(String, nullable=False)  # percent | fixed
    discount_value = Column(Float, nullable=False)
    points_required = Column(Integer, nullable=False)
    category = Column(String, nullable=False)  # food | shopping | transport | bills | entertainment
    expires_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)

    user_vouchers = relationship("UserVoucher", back_populates="voucher")


class UserVoucher(Base):
    __tablename__ = "user_vouchers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    voucher_id = Column(Integer, ForeignKey("vouchers.id"), nullable=False)
    is_used = Column(Boolean, default=False)
    redeemed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    used_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="vouchers")
    voucher = relationship("Voucher", back_populates="user_vouchers")


class DailyReward(Base):
    __tablename__ = "daily_rewards"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    streak = Column(Integer, default=0)
    last_claimed = Column(DateTime, nullable=True)
    total_claimed = Column(Integer, default=0)

    user = relationship("User", back_populates="daily_reward")
