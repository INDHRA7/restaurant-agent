
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.session import get_db
from backend.app.models.table_duration_rate import TableDurationRate
from backend.app.schemas.table_duration_rate import (
    TableDurationRateCreate,
    TableDurationRateUpdate,
    TableDurationRateResponse
)
from backend.app.core.authorization import (
    require_roles,
    check_branch_access
)
from backend.app.models.user import User


router = APIRouter(
    prefix="/table-duration-rates",
    tags=["Table Duration Pricing"]
)


@router.post(
    "/branch/{branch_id}",
    response_model=TableDurationRateResponse,
    status_code=status.HTTP_201_CREATED
)
def create_duration_rate(
    branch_id: int,
    rate_data: TableDurationRateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER", "MANAGER"))
):
    check_branch_access(current_user, branch_id, db)

    new_rate = TableDurationRate(
        branch_id=branch_id,
        duration_minutes=rate_data.duration_minutes,
        charge=rate_data.charge
    )

    db.add(new_rate)

    try:
        db.commit()
        db.refresh(new_rate)
    except IntegrityError as exc:
        db.rollback()

        constraint_name = getattr(
            getattr(exc.orig, "diag", None),
            "constraint_name",
            None
        )

        if constraint_name == "uq_branch_duration_rate":
            raise HTTPException(
                status_code=409,
                detail="Pricing already exists for this duration in this branch"
            )

        raise

    return new_rate


@router.get(
    "/branch/{branch_id}",
    response_model=list[TableDurationRateResponse]
)
def get_duration_rates(
    branch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER", "MANAGER"))
):
    check_branch_access(current_user, branch_id, db)

    return db.query(TableDurationRate).filter(
        TableDurationRate.branch_id == branch_id
    ).order_by(
        TableDurationRate.duration_minutes
    ).all()


@router.patch(
    "/branch/{branch_id}/{duration_minutes}",
    response_model=TableDurationRateResponse
)
def update_duration_rate(
    branch_id: int,
    duration_minutes: Literal[60, 90, 120],
    rate_data: TableDurationRateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER", "MANAGER"))
):
    check_branch_access(current_user, branch_id, db)

    rate = db.query(TableDurationRate).filter(
        TableDurationRate.branch_id == branch_id,
        TableDurationRate.duration_minutes == duration_minutes
    ).first()

    if rate is None:
        raise HTTPException(
            status_code=404,
            detail="Duration pricing not found for this branch"
        )

    rate.charge = rate_data.charge

    db.commit()
    db.refresh(rate)

    return rate
