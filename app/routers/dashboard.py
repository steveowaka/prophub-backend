from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Property, User
from app.routers.payments import get_rent_status
from app.schemas import DashboardSummary
from app.security import get_current_user

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def is_living_there(tenant, today):
    """A tenant counts if they have moved in and have not moved out yet."""
    moved_in = tenant.move_in_date <= today
    not_moved_out = tenant.move_out_date is None or tenant.move_out_date >= today
    return moved_in and not_moved_out


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    today = date.today()
    month = today.strftime("%Y-%m")          

    # Only this landlord's properties
    properties = db.query(Property).filter(
        Property.owner_id == current_user.id
    ).all()

    units_total = 0
    units_occupied = 0
    rent_expected = 0
    rent_collected = 0
    amount_owed = 0
    not_paid = []

    for prop in properties:
        for unit in prop.units:
            units_total += 1

            # Find the tenant living in this unit right now (if any)
            current_tenants = [t for t in unit.tenants if is_living_there(t, today)]
            if not current_tenants:
                continue                     

            tenant = current_tenants[0]
            units_occupied += 1
            rent_expected += unit.monthly_rent

            # Add up what this tenant paid for this month
            paid = 0
            for payment in tenant.payments:
                if payment.month_paid_for == month:
                    paid += payment.amount
            rent_collected += paid

            
            status = get_rent_status(tenant, month)
            if status != "Paid":
                amount_owed += max(unit.monthly_rent - paid, 0)

                due_date = date(today.year, today.month, tenant.rent_due_day)
                days_late = max((today - due_date).days, 0)

                not_paid.append({
                    "tenant_id": tenant.id,
                    "tenant_name": tenant.full_name,
                    "unit": f"{prop.name} · {unit.unit_number}",
                    "rent": unit.monthly_rent,
                    "status": status,
                    "days_late": days_late,
                })

    # Most overdue tenants first
    not_paid.sort(key=lambda row: row["days_late"], reverse=True)

    return {
        "month": month,
        "rent_expected": rent_expected,
        "rent_collected": rent_collected,
        "unpaid_tenants": len(not_paid),
        "amount_owed": amount_owed,
        "units_total": units_total,
        "units_occupied": units_occupied,
        "units_vacant": units_total - units_occupied,
        "properties_total": len(properties),
        "not_paid": not_paid,
    }
