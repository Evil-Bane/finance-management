"""
Dashboard analytics service — MongoDB Aggregation Pipelines for financial insights.
This is where MongoDB shines. Each method uses the aggregation framework
to compute results server-side, avoiding pulling raw data into Python.
"""

from datetime import datetime, timedelta
from typing import List, Optional

from loguru import logger

from app.models.record import FinancialRecord
from app.schemas.dashboard import (
    BalanceSummary,
    CategoryTotal,
    DashboardOverview,
    RecentActivityItem,
    TrendDataPoint,
)


async def get_balance_summary() -> BalanceSummary:
    """
    Aggregate total income, total expenses, and net balance.
    Uses $group with $cond to split income vs expense in a single pass.
    """
    pipeline = [
        {"$match": {"is_deleted": False}},
        {
            "$group": {
                "_id": None,
                "total_income": {
                    "$sum": {
                        "$cond": [{"$eq": ["$type", "income"]}, "$amount", 0]
                    }
                },
                "total_expenses": {
                    "$sum": {
                        "$cond": [{"$eq": ["$type", "expense"]}, "$amount", 0]
                    }
                },
                "total_records": {"$sum": 1},
            }
        },
    ]

    results = await FinancialRecord.aggregate(pipeline).to_list()

    if not results:
        return BalanceSummary(
            total_income=0, total_expenses=0, net_balance=0, total_records=0
        )

    data = results[0]
    total_income = round(data.get("total_income", 0), 2)
    total_expenses = round(data.get("total_expenses", 0), 2)

    return BalanceSummary(
        total_income=total_income,
        total_expenses=total_expenses,
        net_balance=round(total_income - total_expenses, 2),
        total_records=data.get("total_records", 0),
    )


async def get_category_totals(
    record_type: Optional[str] = None,
) -> List[CategoryTotal]:
    """
    Get totals grouped by category.
    Optionally filter by record type (income/expense).
    """
    match_stage = {"is_deleted": False}
    if record_type:
        match_stage["type"] = record_type

    pipeline = [
        {"$match": match_stage},
        {
            "$group": {
                "_id": {"category": "$category", "type": "$type"},
                "total": {"$sum": "$amount"},
                "count": {"$sum": 1},
            }
        },
        {"$sort": {"total": -1}},
    ]

    results = await FinancialRecord.aggregate(pipeline).to_list()

    return [
        CategoryTotal(
            category=r["_id"]["category"],
            total=round(r["total"], 2),
            count=r["count"],
            type=r["_id"]["type"],
        )
        for r in results
    ]


async def get_monthly_trends(months: int = 12) -> List[TrendDataPoint]:
    """
    Get income vs expense trends by month.
    Uses $dateToString to group by YYYY-MM format.
    """
    cutoff_date = datetime.utcnow() - timedelta(days=months * 30)

    pipeline = [
        {"$match": {"is_deleted": False, "date": {"$gte": cutoff_date}}},
        {
            "$group": {
                "_id": {"$dateToString": {"format": "%Y-%m", "date": "$date"}},
                "income": {
                    "$sum": {
                        "$cond": [{"$eq": ["$type", "income"]}, "$amount", 0]
                    }
                },
                "expense": {
                    "$sum": {
                        "$cond": [{"$eq": ["$type", "expense"]}, "$amount", 0]
                    }
                },
            }
        },
        {"$sort": {"_id": 1}},
    ]

    results = await FinancialRecord.aggregate(pipeline).to_list()

    return [
        TrendDataPoint(
            period=r["_id"],
            income=round(r["income"], 2),
            expense=round(r["expense"], 2),
            net=round(r["income"] - r["expense"], 2),
        )
        for r in results
    ]


async def get_weekly_trends(weeks: int = 12) -> List[TrendDataPoint]:
    """
    Get income vs expense trends by ISO week.
    Uses $isoWeekYear and $isoWeek for proper week grouping.
    """
    cutoff_date = datetime.utcnow() - timedelta(weeks=weeks)

    pipeline = [
        {"$match": {"is_deleted": False, "date": {"$gte": cutoff_date}}},
        {
            "$group": {
                "_id": {
                    "$concat": [
                        {"$toString": {"$isoWeekYear": "$date"}},
                        "-W",
                        {
                            "$cond": {
                                "if": {"$lt": [{"$isoWeek": "$date"}, 10]},
                                "then": {
                                    "$concat": [
                                        "0",
                                        {"$toString": {"$isoWeek": "$date"}},
                                    ]
                                },
                                "else": {"$toString": {"$isoWeek": "$date"}},
                            }
                        },
                    ]
                },
                "income": {
                    "$sum": {
                        "$cond": [{"$eq": ["$type", "income"]}, "$amount", 0]
                    }
                },
                "expense": {
                    "$sum": {
                        "$cond": [{"$eq": ["$type", "expense"]}, "$amount", 0]
                    }
                },
            }
        },
        {"$sort": {"_id": 1}},
    ]

    results = await FinancialRecord.aggregate(pipeline).to_list()

    return [
        TrendDataPoint(
            period=r["_id"],
            income=round(r["income"], 2),
            expense=round(r["expense"], 2),
            net=round(r["income"] - r["expense"], 2),
        )
        for r in results
    ]


async def get_recent_activity(limit: int = 10) -> List[RecentActivityItem]:
    """Get the most recent financial transactions."""
    records = (
        await FinancialRecord.find(FinancialRecord.is_deleted == False)
        .sort([("date", -1)])
        .limit(limit)
        .to_list()
    )

    return [
        RecentActivityItem(
            id=str(r.id),
            amount=r.amount,
            type=r.type.value,
            category=r.category,
            date=r.date.isoformat(),
            notes=r.notes,
        )
        for r in records
    ]


async def get_dashboard_overview() -> DashboardOverview:
    """
    Combined dashboard endpoint — returns all analytics in a single response.
    This reduces the number of API calls the frontend needs to make.
    """
    balance = await get_balance_summary()
    categories = await get_category_totals()
    monthly = await get_monthly_trends(months=6)
    recent = await get_recent_activity(limit=10)

    return DashboardOverview(
        balance=balance,
        category_totals=categories,
        monthly_trends=monthly,
        recent_activity=recent,
    )
