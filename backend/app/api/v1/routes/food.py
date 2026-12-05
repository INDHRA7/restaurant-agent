from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database.session import get_db
from backend.app.models.food import Food
from backend.app.models.user import User
from backend.app.schemas.food import FoodCreate, FoodUpdate, FoodResponse
from backend.app.core.authorization import require_roles


router = APIRouter(prefix="/foods", tags=["Food Management"])


@router.post(
    "/",
    response_model=FoodResponse,
    status_code=status.HTTP_201_CREATED
)
def create_food(
    food_data: FoodCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER"))
):
    new_food = Food(**food_data.model_dump())

    db.add(new_food)
    db.commit()
    db.refresh(new_food)

    return new_food

@router.get("/", response_model=list[FoodResponse])
def get_all_foods(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER", "MANAGER"))
):
    foods = db.query(Food).all()
    return foods

@router.patch("/{food_id}", response_model=FoodResponse)
def update_food(
    food_id: int,
    food_data: FoodUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER"))
):
    food = db.query(Food).filter(
        Food.id == food_id
    ).first()

    if food is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food not found"
        )

    update_data = food_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(food, key, value)

    db.commit()
    db.refresh(food)

    return food

@router.patch("/{food_id}/deactivate", response_model=FoodResponse)
def deactivate_food(
    food_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER"))
):
    food = db.query(Food).filter(Food.id == food_id).first()

    if food is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food not found"
        )

    if not food.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Food is already inactive"
        )

    food.is_active = False

    db.commit()
    db.refresh(food)

    return food

@router.patch("/{food_id}/activate", response_model=FoodResponse)
def activate_food(
    food_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER"))
):
    food = db.query(Food).filter(Food.id == food_id).first()

    if food is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food not found"
        )

    if food.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Food is already active"
        )

    food.is_active = True

    db.commit()
    db.refresh(food)

    return food