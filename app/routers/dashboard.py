"""
Dashboard analytics endpoints — aggregated financial insights.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query

from app.dependencies.auth import get_current_user, role_required
from app.models.user import Role, User
from app.schemas.dashboard import (
    BalanceSummary,
    CategoryTotal,
    DashboardOverview,
    RecentActivityItem,
    TrendDataPoint,
)
from app.services import dashboard_service


router = APIRouter(prefix="/dashboard", tags=["Dashboard Analytics"])


@router.get(
    "/summary",
    response_model=BalanceSummary,
    summary="Get financial summary",
    description="Returns total income, total expenses, net balance, and record count.",
)
async def get_summary(
    user: User = Depends(get_current_user),
):
    return await dashboard_service.get_balance_summary()


@router.get(
    "/categories",
    response_model=List[CategoryTotal],
    summary="Get category-wise totals (Analyst, Admin)",
    description="Returns totals grouped by category. Optionally filter by income or expense.",
)
async def get_categories(
    type: Optional[str] = Query(None, pattern="^(income|expense)$", description="Filter by type"),
    user: User = Depends(role_required(Role.ADMIN, Role.ANALYST)),
):
    return await dashboard_service.get_category_totals(record_type=type)


@router.get(
    "/trends/monthly",
    response_model=List[TrendDataPoint],
    summary="Get monthly trends (Analyst, Admin)",
    description="Returns income vs expense for each month. Default: last 12 months.",
)
async def get_monthly_trends(
    months: int = Query(12, ge=1, le=60, description="Number of months to look back"),
    user: User = Depends(role_required(Role.ADMIN, Role.ANALYST)),
):
    return await dashboard_service.get_monthly_trends(months=months)


@router.get(
    "/trends/weekly",
    response_model=List[TrendDataPoint],
    summary="Get weekly trends (Analyst, Admin)",
    description="Returns income vs expense for each ISO week. Default: last 12 weeks.",
)
async def get_weekly_trends(
    weeks: int = Query(12, ge=1, le=52, description="Number of weeks to look back"),
    user: User = Depends(role_required(Role.ADMIN, Role.ANALYST)),
):
    return await dashboard_service.get_weekly_trends(weeks=weeks)


@router.get(
    "/recent",
    response_model=List[RecentActivityItem],
    summary="Get recent activity",
    description="Returns the most recent financial transactions.",
)
async def get_recent(
    limit: int = Query(10, ge=1, le=50, description="Number of recent records"),
    user: User = Depends(get_current_user),
):
    return await dashboard_service.get_recent_activity(limit=limit)


@router.get(
    "/overview",
    response_model=DashboardOverview,
    summary="Get full dashboard overview (Analyst, Admin)",
    description="Returns combined summary, categories, trends, and recent activity in one call.",
)
async def get_overview(
    user: User = Depends(role_required(Role.ADMIN, Role.ANALYST)),
):
    return await dashboard_service.get_dashboard_overview()
