from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User, VirtualCard
from schemas import CardOut, CardToggleFreeze
from dependencies import get_current_user

router = APIRouter(prefix="/cards", tags=["cards"])


@router.get("/", response_model=CardOut)
def get_card(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    card = db.query(VirtualCard).filter(VirtualCard.user_id == current_user.id).first()
    if not card:
        raise HTTPException(status_code=404, detail="No card found")
    return card


@router.patch("/freeze", response_model=CardOut)
def toggle_freeze(
    body: CardToggleFreeze,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    card = db.query(VirtualCard).filter(VirtualCard.user_id == current_user.id).first()
    if not card:
        raise HTTPException(status_code=404, detail="No card found")
    card.is_frozen = body.is_frozen
    db.commit()
    db.refresh(card)
    return card
