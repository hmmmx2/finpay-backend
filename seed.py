from sqlalchemy.orm import Session
from models import Voucher
from datetime import datetime, timezone, timedelta


VOUCHERS = [
    {
        "title": "10% Off Food Delivery",
        "description": "Get 10% off your next food delivery order. Valid on all restaurants.",
        "discount_type": "percent",
        "discount_value": 10,
        "points_required": 200,
        "category": "food",
    },
    {
        "title": "$5 Shopping Credit",
        "description": "Redeem $5 credit on any shopping purchase over $30.",
        "discount_type": "fixed",
        "discount_value": 5,
        "points_required": 300,
        "category": "shopping",
    },
    {
        "title": "Free Bus Ride",
        "description": "One complimentary bus or train ride up to $3.50.",
        "discount_type": "fixed",
        "discount_value": 3.5,
        "points_required": 150,
        "category": "transport",
    },
    {
        "title": "20% Off Entertainment",
        "description": "20% discount on movie tickets, concerts or events.",
        "discount_type": "percent",
        "discount_value": 20,
        "points_required": 500,
        "category": "entertainment",
    },
    {
        "title": "$10 Bills Rebate",
        "description": "Get $10 back on utility or telecom bill payments.",
        "discount_type": "fixed",
        "discount_value": 10,
        "points_required": 600,
        "category": "bills",
    },
    {
        "title": "15% Off Groceries",
        "description": "15% off your next grocery purchase at participating stores.",
        "discount_type": "percent",
        "discount_value": 15,
        "points_required": 350,
        "category": "food",
    },
    {
        "title": "$15 Shopping Credit",
        "description": "Redeem $15 credit on any shopping purchase over $60.",
        "discount_type": "fixed",
        "discount_value": 15,
        "points_required": 800,
        "category": "shopping",
    },
]


def seed_vouchers(db: Session):
    count = db.query(Voucher).count()
    if count == 0:
        for v in VOUCHERS:
            voucher = Voucher(**v, is_active=True)
            db.add(voucher)
        db.commit()
