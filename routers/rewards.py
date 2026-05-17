from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta

from database import get_db
from models import User, DailyReward, Transaction
from schemas import DailyRewardOut, RewardSummary
from dependencies import get_current_user

router = APIRouter(prefix="/rewards", tags=["rewards"])

DAILY_POINTS = [10, 15, 20, 25, 30, 40, 50]  # Day 1–7 streak
LEVELS = [
    ("Bronze", 0),
    ("Silver", 500),
    ("Gold", 1500),
    ("Platinum", 3000),
    ("Diamond", 6000),
]


def get_user_level(points: int) -> tuple[str, int, int]:
    level_name = "Bronze"
    next_threshold = 500
    for i, (name, threshold) in enumerate(LEVELS):
        if points >= threshold:
            level_name = name
            next_threshold = LEVELS[i + 1][1] if i + 1 < len(LEVELS) else threshold
    progress = points - next(t for n, t in LEVELS if n == level_name)
    return level_name, progress, next_threshold


@router.get("/summary", response_model=RewardSummary)
def get_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    daily = db.query(DailyReward).filter(DailyReward.user_id == current_user.id).first()
    can_claim = False
    streak = 0

    if daily:
        streak = daily.streak
        if daily.last_claimed is None:
            can_claim = True
        else:
            last = daily.last_claimed.replace(tzinfo=timezone.utc) if daily.last_claimed.tzinfo is None else daily.last_claimed
            now = datetime.now(timezone.utc)
            can_claim = (now - last) >= timedelta(hours=24)

    level_name, progress, next_threshold = get_user_level(current_user.reward_points)

    return RewardSummary(
        points=current_user.reward_points,
        streak=streak,
        can_claim=can_claim,
        level=level_name,
        progress_to_next=progress,
        next_level_points=next_threshold,
    )


@router.post("/daily-claim", response_model=DailyRewardOut)
def claim_daily(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    daily = db.query(DailyReward).filter(DailyReward.user_id == current_user.id).first()
    if not daily:
        daily = DailyReward(user_id=current_user.id, streak=0, total_claimed=0)
        db.add(daily)

    now = datetime.now(timezone.utc)

    if daily.last_claimed:
        last = daily.last_claimed.replace(tzinfo=timezone.utc) if daily.last_claimed.tzinfo is None else daily.last_claimed
        elapsed = now - last
        if elapsed < timedelta(hours=24):
            raise HTTPException(status_code=400, detail="Already claimed today")
        # Reset streak if missed a day
        if elapsed > timedelta(hours=48):
            daily.streak = 0

    daily.streak = min(daily.streak + 1, 7)
    points = DAILY_POINTS[daily.streak - 1]
    current_user.reward_points += points
    daily.last_claimed = now
    daily.total_claimed += 1

    # Log as reward transaction
    tx = Transaction(
        user_id=current_user.id,
        type="reward",
        amount=0,
        description=f"Daily reward — Day {daily.streak} streak (+{points} pts)",
        category="other",
    )
    db.add(tx)
    db.commit()
    db.refresh(daily)

    return DailyRewardOut(
        streak=daily.streak,
        last_claimed=daily.last_claimed,
        total_claimed=daily.total_claimed,
        can_claim=False,
        points_today=points,
    )
