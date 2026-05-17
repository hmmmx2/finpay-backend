from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid

from database import get_db
from models import User, Transaction
from schemas import AddMoneyRequest, TransferRequest, PaymentRequest, TransactionOut
from dependencies import get_current_user

router = APIRouter(prefix="/transactions", tags=["transactions"])

POINTS_PER_DOLLAR = 2  # reward points earned per dollar spent


@router.get("/", response_model=List[TransactionOut])
def list_transactions(
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
    category: Optional[str] = Query(None),
    tx_type: Optional[str] = Query(None, alias="type"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Transaction).filter(Transaction.user_id == current_user.id)
    if category:
        q = q.filter(Transaction.category == category)
    if tx_type:
        q = q.filter(Transaction.type == tx_type)
    q = q.order_by(Transaction.created_at.desc())
    return q.offset(offset).limit(limit).all()


@router.post("/add-money", response_model=TransactionOut)
def add_money(
    body: AddMoneyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")
    if body.amount > 10000:
        raise HTTPException(status_code=400, detail="Maximum top-up is $10,000")

    current_user.balance += body.amount
    tx = Transaction(
        user_id=current_user.id,
        type="add_money",
        amount=body.amount,
        description=body.description or "Top up",
        category="other",
        reference=str(uuid.uuid4())[:8].upper(),
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


@router.post("/transfer", response_model=TransactionOut)
def transfer(
    body: TransferRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")
    if body.recipient_email == current_user.email:
        raise HTTPException(status_code=400, detail="Cannot transfer to yourself")
    if current_user.balance < body.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    recipient = db.query(User).filter(User.email == body.recipient_email).first()
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient not found")

    current_user.balance -= body.amount
    recipient.balance += body.amount

    # Debit tx for sender
    ref = str(uuid.uuid4())[:8].upper()
    tx = Transaction(
        user_id=current_user.id,
        type="transfer",
        amount=-body.amount,
        description=body.description or f"Transfer to {recipient.full_name}",
        category="other",
        recipient_email=body.recipient_email,
        reference=ref,
    )
    db.add(tx)

    # Credit tx for recipient
    credit_tx = Transaction(
        user_id=recipient.id,
        type="transfer",
        amount=body.amount,
        description=f"Received from {current_user.full_name}",
        category="other",
        recipient_email=current_user.email,
        reference=ref,
    )
    db.add(credit_tx)
    db.commit()
    db.refresh(tx)
    return tx


@router.post("/pay", response_model=TransactionOut)
def pay(
    body: PaymentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")
    if current_user.balance < body.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    current_user.balance -= body.amount

    # Earn reward points on payment
    points_earned = int(body.amount * POINTS_PER_DOLLAR)
    current_user.reward_points += points_earned

    tx = Transaction(
        user_id=current_user.id,
        type="payment",
        amount=-body.amount,
        description=body.description,
        category=body.category or "other",
        reference=str(uuid.uuid4())[:8].upper(),
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx
