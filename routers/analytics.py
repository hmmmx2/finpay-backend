from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from database import get_db
from models import User, Transaction
from dependencies import get_current_user

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _month_bounds(year: int, month: int):
    """Return (start, end) UTC datetimes for a given year/month."""
    start = datetime(year, month, 1, tzinfo=timezone.utc)
    if month == 12:
        end = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
    else:
        end = datetime(year, month + 1, 1, tzinfo=timezone.utc)
    return start, end


def _offset_month(year: int, month: int, offset: int):
    """Subtract `offset` months from (year, month)."""
    month -= offset
    while month <= 0:
        month += 12
        year -= 1
    return year, month


@router.get("/summary")
def get_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)

    # ── This month ──────────────────────────────────────────────────
    m_start, m_end = _month_bounds(now.year, now.month)
    month_txs = (
        db.query(Transaction)
        .filter(
            Transaction.user_id == current_user.id,
            Transaction.created_at >= m_start,
            Transaction.created_at < m_end,
        )
        .all()
    )
    total_in = sum(t.amount for t in month_txs if t.amount > 0)
    total_out = sum(abs(t.amount) for t in month_txs if t.amount < 0)

    # ── Last 6 months trend ─────────────────────────────────────────
    monthly = []
    for i in range(5, -1, -1):
        y, m = _offset_month(now.year, now.month, i)
        s, e = _month_bounds(y, m)
        txs = (
            db.query(Transaction)
            .filter(
                Transaction.user_id == current_user.id,
                Transaction.created_at >= s,
                Transaction.created_at < e,
            )
            .all()
        )
        m_in = sum(t.amount for t in txs if t.amount > 0)
        m_out = sum(abs(t.amount) for t in txs if t.amount < 0)
        monthly.append({
            "month": s.strftime("%b"),
            "income": round(m_in, 2),
            "spent": round(m_out, 2),
        })

    # ── All-time category breakdown (expenses only) ─────────────────
    all_expense_txs = (
        db.query(Transaction)
        .filter(
            Transaction.user_id == current_user.id,
            Transaction.amount < 0,
        )
        .all()
    )
    cat_map: dict = {}
    for t in all_expense_txs:
        cat = (t.category or "other").lower()
        cat_map[cat] = cat_map.get(cat, 0.0) + abs(t.amount)

    categories = [
        {"name": k.capitalize(), "value": round(v, 2)}
        for k, v in sorted(cat_map.items(), key=lambda x: -x[1])
    ]

    # ── This month category breakdown ───────────────────────────────
    month_cat_map: dict = {}
    for t in month_txs:
        if t.amount < 0:
            cat = (t.category or "other").lower()
            month_cat_map[cat] = month_cat_map.get(cat, 0.0) + abs(t.amount)

    month_categories = [
        {"name": k.capitalize(), "value": round(v, 2)}
        for k, v in sorted(month_cat_map.items(), key=lambda x: -x[1])
    ]

    return {
        "balance": round(current_user.balance, 2),
        "reward_points": current_user.reward_points,
        "this_month": {
            "income": round(total_in, 2),
            "spent": round(total_out, 2),
            "net": round(total_in - total_out, 2),
            "tx_count": len(month_txs),
        },
        "monthly": monthly,
        "categories": categories,
        "month_categories": month_categories,
    }
