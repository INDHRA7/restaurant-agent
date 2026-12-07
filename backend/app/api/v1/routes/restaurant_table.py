
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.session import get_db
from backend.app.models.restaurant_table import RestaurantTable
from backend.app.models.user import User
from backend.app.schemas.restaurant_table import (
    RestaurantTableCreate,
    RestaurantTableUpdate,
    RestaurantTableResponse
)
from backend.app.core.authorization import (
    require_roles,
    check_branch_access
)

router = APIRouter(
    prefix="/tables",
    tags=["Restaurant Table Management"]
)


@router.post(
    "/",
    response_model=RestaurantTableResponse,
    status_code=status.HTTP_201_CREATED
)
def create_table(
    table_data: RestaurantTableCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "MANAGER")
    )
):
    check_branch_access(
        current_user,
        table_data.branch_id,
        db
    )

    new_table = RestaurantTable(**table_data.model_dump())

    db.add(new_table)

    try:
        db.commit()
        db.refresh(new_table)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Table number already exists in this branch"
        )

    return new_table


@router.get(
    "/branch/{branch_id}",
    response_model=list[RestaurantTableResponse]
)
def get_branch_tables(
    branch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "MANAGER")
    )
):
    check_branch_access(current_user, branch_id, db)

    tables = db.query(RestaurantTable).filter(
        RestaurantTable.branch_id == branch_id
    ).order_by(RestaurantTable.table_number).all()

    return tables



@router.patch(
    "/branch/{branch_id}/{table_number}",
    response_model=RestaurantTableResponse
)
def update_table(
    branch_id: int,
    table_number: str,
    table_data: RestaurantTableUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "MANAGER")
    )
):
    check_branch_access(current_user, branch_id, db)

    table = db.query(RestaurantTable).filter(
        RestaurantTable.branch_id == branch_id,
        RestaurantTable.table_number == table_number
    ).first()

    if table is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Table not found in this branch"
        )

    update_data = table_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(table, key, value)

    try:
        db.commit()
        db.refresh(table)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Table number already exists in this branch"
        )

    return table


