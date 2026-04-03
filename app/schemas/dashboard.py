"""
Dashboard analytics response schemas.
"""

from typing import List, Optional

from pydantic import BaseModel


class BalanceSummary(BaseModel):
    """Overall financial summary."""
    total_income: float
    total_expenses: float
    net_balance: float
    total_records: int


class CategoryTotal(BaseModel):
    """Income/expense total for a single category."""
    category: str
    total: float
    count: int
    type: str  # "income" or "expense"


class TrendDataPoint(BaseModel):
    """Single data point for trend analysis."""
    period: str  # e.g., "2026-04" for monthly, "2026-W14" for weekly
    income: float
    expense: float
    net: float


class RecentActivityItem(BaseModel):
    """A single recent transaction."""
    id: str
    amount: float
    type: str
    category: str
    date: str
    notes: Optional[str] = None


class DashboardOverview(BaseModel):
    """Combined dashboard data — single API call for full overview."""
    balance: BalanceSummary
    category_totals: List[CategoryTotal]
    monthly_trends: List[TrendDataPoint]
    recent_activity: List[RecentActivityItem]
