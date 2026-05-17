from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from models import User, Voucher, UserVoucher
from schemas import VoucherOut, UserVoucherOut, RedeemVoucherRequest
from dependencies import get_current_user

router = APIRouter(prefix="/vouchers", tags=["vouchers"])


@router.get("/available", response_model=List[VoucherOut])
def list_available(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vouchers = db.query(Voucher).filter(Voucher.is_active == True).all()
    return vouchers


@router.get("/mine", response_model=List[UserVoucherOut])
def my_vouchers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(UserVoucher)
        .filter(UserVoucher.user_id == current_user.id)
        .order_by(UserVoucher.redeemed_at.desc())
        .all()
    )


@router.post("/redeem", response_model=UserVoucherOut)
def redeem_voucher(
    body: RedeemVoucherRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    voucher = db.query(Voucher).filter(Voucher.id == body.voucher_id, Voucher.is_active == True).first()
    if not voucher:
        raise HTTPException(status_code=404, detail="Voucher not found")

    if current_user.reward_points < voucher.points_required:
        raise HTTPException(
            status_code=400,
            detail=f"Not enough points. Need {voucher.points_required}, have {current_user.reward_points}",
        )

    # Check if already redeemed
    existing = db.query(UserVoucher).filter(
        UserVoucher.user_id == current_user.id,
        UserVoucher.voucher_id == body.voucher_id,
        UserVoucher.is_used == False,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="You already have this voucher")

    current_user.reward_points -= voucher.points_required

    user_voucher = UserVoucher(
        user_id=current_user.id,
        voucher_id=body.voucher_id,
    )
    db.add(user_voucher)
    db.commit()
    db.refresh(user_voucher)
    return user_voucher
