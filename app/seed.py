"""
Database seeder — populates the database with sample users and financial records.
Run with: python -m app.seed
"""

import asyncio
from datetime import datetime, timedelta
import random

from app.database import init_db, close_db
from app.models.user import Role, User
from app.models.record import FinancialRecord, RecordType
from app.utils.security import hash_password
from loguru import logger


SAMPLE_USERS = [
    {
        "username": "admin",
        "email": "admin@finance.com",
        "password": "Admin@123456",
        "role": Role.ADMIN,
    },
    {
        "username": "analyst",
        "email": "analyst@finance.com",
        "password": "Analyst@123456",
        "role": Role.ANALYST,
    },
    {
        "username": "viewer",
        "email": "viewer@finance.com",
        "password": "Viewer@123456",
        "role": Role.VIEWER,
    },
]

INCOME_CATEGORIES = ["salary", "freelance", "investment", "bonus", "refund", "rental_income"]
EXPENSE_CATEGORIES = ["rent", "food", "transport", "utilities", "entertainment", "healthcare", "shopping", "education"]


async def seed_users() -> dict:
    """Create sample users and return a mapping of username -> User."""
    users = {}
    for user_data in SAMPLE_USERS:
        existing = await User.find_one(User.username == user_data["username"])
        if existing:
            logger.info(f"User '{user_data['username']}' already exists, skipping")
            users[user_data["username"]] = existing
            continue

        user = User(
            username=user_data["username"],
            email=user_data["email"],
            hashed_password=hash_password(user_data["password"]),
            role=user_data["role"],
        )
        await user.insert()
        users[user_data["username"]] = user
        logger.success(f"Created user: {user_data['username']} (role: {user_data['role'].value})")

    return users


async def seed_records(admin_user: User, count: int = 50) -> None:
    """Generate sample financial records."""
    existing_count = await FinancialRecord.find({"is_deleted": False}).count()
    if existing_count > 0:
        logger.info(f"Found {existing_count} existing records, skipping seed")
        return

    records = []
    for i in range(count):
        is_income = random.random() < 0.4  # 40% income, 60% expense
        record_type = RecordType.INCOME if is_income else RecordType.EXPENSE

        if is_income:
            category = random.choice(INCOME_CATEGORIES)
            amount = round(random.uniform(500, 15000), 2)
        else:
            category = random.choice(EXPENSE_CATEGORIES)
            amount = round(random.uniform(50, 5000), 2)

        # Random date within last 6 months
        days_ago = random.randint(0, 180)
        record_date = datetime.utcnow() - timedelta(days=days_ago)

        notes_options = [
            None,
            f"Payment for {category}",
            f"Monthly {category} transaction",
            f"{category.replace('_', ' ').title()} — auto-generated",
        ]

        record = FinancialRecord(
            amount=amount,
            type=record_type,
            category=category,
            date=record_date,
            notes=random.choice(notes_options),
            creator_id=admin_user.id,
        )
        records.append(record)

    await FinancialRecord.insert_many(records)
    logger.success(f"Created {count} sample financial records")


async def main():
    """Run the seeder."""
    logger.info("🌱 Starting database seeder...")
    await init_db()

    users = await seed_users()
    admin = users.get("admin")

    if admin:
        await seed_records(admin, count=50)

    await close_db()

    logger.success("✅ Seeding complete!")
    logger.info("")
    logger.info("Sample credentials:")
    logger.info("─" * 40)
    for user_data in SAMPLE_USERS:
        logger.info(
            f"  {user_data['role'].value:>8}  │  "
            f"username: {user_data['username']:<10}  │  "
            f"password: {user_data['password']}"
        )
    logger.info("─" * 40)


if __name__ == "__main__":
    asyncio.run(main())
