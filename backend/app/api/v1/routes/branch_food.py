
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.session import get_db

from backend.app.models.branch_food import BranchFood
from backend.app.models.food import Food
from backend.app.models.user import User

from backend.app.schemas.branch_food import (
    BranchFoodCreate,
    BranchFoodUpdate,
    BranchFoodResponse,
    BranchFoodDetailResponse,
    CustomerMenuResponse
)

from backend.app.core.authorization import (
    require_roles,
    check_branch_access
)


router = APIRouter(
    prefix="/branch-foods",
    tags=["Branch Food Management"]
)


@router.post(
    "/",
    response_model=BranchFoodResponse,
    status_code=status.HTTP_201_CREATED
)
def assign_food_to_branch(
    food_data: BranchFoodCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "MANAGER")
    )
):
    check_branch_access(
        current_user,
        food_data.branch_id,
        db
    )

    food = db.query(Food).filter(
        Food.id == food_data.food_id
    ).first()

    if food is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food not found"
        )

    if not food.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot assign inactive food to a branch"
        )

    existing_mapping = db.query(BranchFood).filter(
        BranchFood.branch_id == food_data.branch_id,
        BranchFood.food_id == food_data.food_id
    ).first()

    if existing_mapping:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Food already assigned to this branch"
        )

    new_mapping = BranchFood(
        **food_data.model_dump()
    )

    db.add(new_mapping)

    try:
        db.commit()
        db.refresh(new_mapping)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Food already assigned to this branch"
        )

    return new_mapping


@router.get(
    "/branch/{branch_id}",
    response_model=list[BranchFoodDetailResponse]
)
def get_branch_foods(
    branch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "MANAGER")
    )
):
    check_branch_access(
        current_user,
        branch_id,
        db
    )

    foods = (
        db.query(BranchFood, Food)
        .join(
            Food,
            BranchFood.food_id == Food.id
        )
        .filter(
            BranchFood.branch_id == branch_id
        )
        .all()
    )

    return [
        {
            "id": branch_food.id,
            "branch_id": branch_food.branch_id,
            "food_id": branch_food.food_id,
            "food_name": food.food_name,
            "description": food.description,
            "category": food.category,
            "food_is_active": food.is_active,
            "price": branch_food.price,
            "stock_quantity": branch_food.stock_quantity,
            "is_available": branch_food.is_available
        }
        for branch_food, food in foods
    ]


@router.patch(
    "/{branch_food_id}",
    response_model=BranchFoodResponse
)
def update_branch_food(
    branch_food_id: int,
    food_data: BranchFoodUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "MANAGER")
    )
):
    branch_food = db.query(BranchFood).filter(
        BranchFood.id == branch_food_id
    ).first()

    if branch_food is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Branch food not found"
        )

    check_branch_access(
        current_user,
        branch_food.branch_id,
        db
    )

    update_data = food_data.model_dump(
        exclude_unset=True
    )

    for key, value in update_data.items():
        setattr(branch_food, key, value)

    try:
        db.commit()
        db.refresh(branch_food)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid branch food update"
        )

    return branch_food


@router.delete(
    "/{branch_food_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def remove_food_from_branch(
    branch_food_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "MANAGER")
    )
):
    branch_food = db.query(BranchFood).filter(
        BranchFood.id == branch_food_id
    ).first()

    if branch_food is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Branch food not found"
        )

    check_branch_access(
        current_user,
        branch_food.branch_id,
        db
    )

    db.delete(branch_food)
    db.commit()

    return None


@router.get(
    "/customer-menu/{branch_id}",
    response_model=list[CustomerMenuResponse]
)
def get_customer_menu(
    branch_id: int,
    db: Session = Depends(get_db)
):
    foods = (
        db.query(BranchFood, Food)
        .join(
            Food,
            BranchFood.food_id == Food.id
        )
        .filter(
            BranchFood.branch_id == branch_id,
            BranchFood.is_available.is_(True),
            BranchFood.stock_quantity > 0,
            Food.is_active.is_(True)
        )
        .all()
    )

    return [
        {
            "food_id": food.id,
            "food_name": food.food_name,
            "description": food.description,
            "category": food.category,
            "price": branch_food.price,
            "is_available": branch_food.is_available
        }
        for branch_food, food in foods
    ]
