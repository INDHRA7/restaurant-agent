
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import update

from database.session import get_db

from backend.app.core.dependencies import get_current_user
from backend.app.core.authorization import check_branch_access

from backend.app.models.user import User
from backend.app.models.branch import Branch
from backend.app.models.booking import Booking
from backend.app.models.food import Food
from backend.app.models.branch_food import BranchFood
from backend.app.models.order import Order
from backend.app.models.order_item import OrderItem

from backend.app.schemas.order import (
    OrderCreate,
    OrderResponse,
    OrderItemResponse,
    DemoPaymentRequest,
    DemoPaymentResponse,
    OrderCancellationPaymentRequest,
    OrderCancellationResponse,
)


router = APIRouter(
    prefix="/orders",
    tags=["Food Orders"]
)

CANCELLATION_WINDOW_MINUTES = 15
CANCELLATION_PENALTY = Decimal("50.00")


def normalize_datetime(value: datetime) -> datetime:
    """Make database datetime values timezone-aware."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def get_order_pickup_time(order: Order, db: Session) -> datetime:
    if order.order_type == "FOOD_ONLY":
        if order.scheduled_pickup_at is None:
            raise HTTPException(
                status_code=400,
                detail="Pickup time is missing for this legacy order"
            )

        return normalize_datetime(order.scheduled_pickup_at)

    if order.order_type == "TABLE_PREORDER":
        booking = db.query(Booking).filter(
            Booking.id == order.booking_id
        ).first()

        if booking is None:
            raise HTTPException(
                status_code=404,
                detail="Linked booking not found"
            )

        return normalize_datetime(booking.starts_at)

    raise HTTPException(
        status_code=400,
        detail="Unsupported order type"
    )


def restore_order_stock(order: Order, db: Session):
    """Restore reserved stock once, inside the current transaction."""

    items = db.query(OrderItem).filter(
        OrderItem.order_id == order.id
    ).all()

    if not items:
        return

    food_ids = sorted({
        item.branch_food_id
        for item in items
    })

    branch_foods = db.query(BranchFood).filter(
        BranchFood.id.in_(food_ids),
        BranchFood.branch_id == order.branch_id
    ).order_by(
        BranchFood.id
    ).with_for_update().all()

    food_map = {
        food.id: food
        for food in branch_foods
    }

    if len(food_map) != len(food_ids):
        raise HTTPException(
            status_code=409,
            detail="Unable to restore stock for this order"
        )

    for item in items:
        branch_food = food_map.get(item.branch_food_id)

        if branch_food is None:
            raise HTTPException(
                status_code=409,
                detail="Order food stock record not found"
            )

        branch_food.stock_quantity += item.quantity


def build_order_response(order: Order, db: Session):
    items = db.query(OrderItem).filter(
        OrderItem.order_id == order.id
    ).all()

    return OrderResponse(
        id=order.id,
        customer_id=order.customer_id,
        branch_id=order.branch_id,
        booking_id=order.booking_id,
        order_type=order.order_type,
        scheduled_pickup_at=order.scheduled_pickup_at,
        total_amount=order.total_amount,
        status=order.status,
        payment_status=order.payment_status,
        cancellation_penalty=order.cancellation_penalty,
        cancellation_payment_status=order.cancellation_payment_status,
        cancellation_requested_at=order.cancellation_requested_at,
        cancelled_at=order.cancelled_at,
        created_at=order.created_at,
        items=[
            OrderItemResponse(
                id=item.id,
                branch_food_id=item.branch_food_id,
                food_name=item.food_name,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=item.subtotal
            )
            for item in items
        ]
    )


def check_order_access(order: Order, current_user: User):
    if current_user.role == "OWNER":
        return

    if current_user.role == "MANAGER":
        if order.branch_id != current_user.branch_id:
            raise HTTPException(
                status_code=403,
                detail="You do not have access to this branch order"
            )
        return

    if current_user.role == "CUSTOMER":
        if order.customer_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can access only your own orders"
            )
        return

    raise HTTPException(
        status_code=403,
        detail="You do not have permission to access orders"
    )


@router.post("/", response_model=OrderResponse, status_code=201)
def create_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "CUSTOMER":
        raise HTTPException(
            status_code=403,
            detail="Only customers can create food orders"
        )

    try:
        if order_data.order_type == "FOOD_ONLY":
            pickup_time = order_data.scheduled_pickup_at

            if pickup_time is None or normalize_datetime(
                pickup_time
            ) <= datetime.now(timezone.utc):
                raise HTTPException(
                    status_code=400,
                    detail="Pickup time must be in the future"
                )

        branch = db.query(Branch).filter(
            Branch.id == order_data.branch_id,
            Branch.is_active.is_(True)
        ).first()

        if branch is None:
            raise HTTPException(
                status_code=404,
                detail="Branch not found or inactive"
            )

        if order_data.order_type == "TABLE_PREORDER":
            booking = db.query(Booking).filter(
                Booking.id == order_data.booking_id
            ).with_for_update().first()

            if booking is None:
                raise HTTPException(
                    status_code=404,
                    detail="Booking not found"
                )

            if booking.customer_id != current_user.id:
                raise HTTPException(
                    status_code=403,
                    detail="You can use only your own booking"
                )

            if booking.branch_id != order_data.branch_id:
                raise HTTPException(
                    status_code=400,
                    detail="Booking and order must belong to the same branch"
                )

            if booking.status != "CONFIRMED":
                raise HTTPException(
                    status_code=400,
                    detail="Only confirmed bookings can have food pre-orders"
                )

        requested_ids = sorted(
            item.branch_food_id for item in order_data.items
        )

        branch_foods = db.query(BranchFood).filter(
            BranchFood.id.in_(requested_ids),
            BranchFood.branch_id == order_data.branch_id
        ).order_by(
            BranchFood.id
        ).with_for_update().all()

        if len(branch_foods) != len(requested_ids):
            raise HTTPException(
                status_code=404,
                detail="One or more foods are not available in this branch"
            )

        food_ids = [item.food_id for item in branch_foods]

        foods = db.query(Food).filter(
            Food.id.in_(food_ids)
        ).all()

        food_map = {
            food.id: food
            for food in foods
        }

        branch_food_map = {
            item.id: item
            for item in branch_foods
        }

        total_amount = Decimal("0.00")
        order_items_data = []

        for requested_item in order_data.items:
            branch_food = branch_food_map[
                requested_item.branch_food_id
            ]

            food = food_map.get(branch_food.food_id)

            if food is None or not food.is_active:
                raise HTTPException(
                    status_code=400,
                    detail="One or more foods are inactive"
                )

            if not branch_food.is_available:
                raise HTTPException(
                    status_code=400,
                    detail=f"{food.food_name} is unavailable"
                )

            if branch_food.stock_quantity < requested_item.quantity:
                raise HTTPException(
                    status_code=409,
                    detail=f"Insufficient stock for {food.food_name}"
                )

            unit_price = Decimal(str(branch_food.price))
            subtotal = unit_price * requested_item.quantity
            total_amount += subtotal

            order_items_data.append({
                "branch_food_id": branch_food.id,
                "food_name": food.food_name,
                "quantity": requested_item.quantity,
                "unit_price": unit_price,
                "subtotal": subtotal
            })

        for item in order_data.items:
            result = db.execute(
                update(BranchFood)
                .where(
                    BranchFood.id == item.branch_food_id,
                    BranchFood.branch_id == order_data.branch_id,
                    BranchFood.is_available.is_(True),
                    BranchFood.stock_quantity >= item.quantity
                )
                .values(
                    stock_quantity=(
                        BranchFood.stock_quantity - item.quantity
                    )
                )
                .execution_options(synchronize_session=False)
            )

            if result.rowcount != 1:
                raise HTTPException(
                    status_code=409,
                    detail="Stock changed. Please retry your order"
                )

        new_order = Order(
            customer_id=current_user.id,
            branch_id=order_data.branch_id,
            booking_id=order_data.booking_id,
            order_type=order_data.order_type,
            scheduled_pickup_at=order_data.scheduled_pickup_at,
            total_amount=total_amount,
            status="PENDING_PAYMENT",
            payment_status="PENDING"
        )

        db.add(new_order)
        db.flush()

        for item_data in order_items_data:
            db.add(
                OrderItem(
                    order_id=new_order.id,
                    **item_data
                )
            )

        db.commit()
        db.refresh(new_order)

        return build_order_response(new_order, db)

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to create food order"
        )


@router.post(
    "/{order_id}/demo-payment",
    response_model=DemoPaymentResponse
)
def process_demo_payment(
    order_id: int,
    payment_data: DemoPaymentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "CUSTOMER":
        raise HTTPException(
            status_code=403,
            detail="Only customers can make order payments"
        )

    try:
        order = db.query(Order).filter(
            Order.id == order_id
        ).with_for_update().first()

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if order.customer_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can pay only for your own orders"
            )

        if order.status != "PENDING_PAYMENT":
            raise HTTPException(
                status_code=409,
                detail="This order is not awaiting payment"
            )

        if payment_data.simulated_result == "SUCCESS":
            order.payment_status = "PAID"
            order.status = "CONFIRMED"
            message = "Demo payment successful. Order confirmed."

        else:
            restore_order_stock(order, db)

            order.payment_status = "FAILED"
            order.status = "PAYMENT_FAILED"

            message = "Demo payment failed. Reserved stock restored."

        db.commit()
        db.refresh(order)

        return DemoPaymentResponse(
            order_id=order.id,
            total_amount=order.total_amount,
            status=order.status,
            payment_status=order.payment_status,
            message=message
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to process demo payment"
        )


@router.post(
    "/{order_id}/cancel",
    response_model=OrderCancellationResponse
)
def request_order_cancellation(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "CUSTOMER":
        raise HTTPException(
            status_code=403,
            detail="Only customers can cancel their food orders"
        )

    try:
        order = db.query(Order).filter(
            Order.id == order_id
        ).with_for_update().first()

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if order.customer_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can cancel only your own orders"
            )

        if order.status in ["CANCELLED", "PAYMENT_FAILED"]:
            raise HTTPException(
                status_code=409,
                detail="This order cannot be cancelled"
            )

        if order.status not in ["PENDING_PAYMENT", "CONFIRMED"]:
            raise HTTPException(
                status_code=409,
                detail="Order is not eligible for cancellation"
            )

        if order.cancellation_payment_status == "PENDING":
            raise HTTPException(
                status_code=409,
                detail="Cancellation payment is already pending"
            )

        pickup_time = get_order_pickup_time(order, db)
        now = datetime.now(timezone.utc)
        cutoff_time = pickup_time - timedelta(
            minutes=CANCELLATION_WINDOW_MINUTES
        )

        order.cancellation_requested_at = now

        if order.status == "PENDING_PAYMENT" or now < cutoff_time:
            restore_order_stock(order, db)

            order.status = "CANCELLED"
            order.cancellation_penalty = Decimal("0.00")
            order.cancellation_payment_status = "NOT_REQUIRED"
            order.cancelled_at = now

            message = "Order cancelled successfully. No cancellation fee."

        else:
            order.cancellation_penalty = CANCELLATION_PENALTY
            order.cancellation_payment_status = "PENDING"

            message = (
                "Cancellation is within the final 15 minutes. "
                "Pay the ₹50 demo cancellation penalty to complete cancellation."
            )

        db.commit()
        db.refresh(order)

        return OrderCancellationResponse(
            order_id=order.id,
            status=order.status,
            cancellation_penalty=order.cancellation_penalty,
            cancellation_payment_status=order.cancellation_payment_status,
            message=message
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to request order cancellation"
        )


@router.post(
    "/{order_id}/cancel/demo-payment",
    response_model=OrderCancellationResponse
)
def process_cancellation_payment(
    order_id: int,
    payment_data: OrderCancellationPaymentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "CUSTOMER":
        raise HTTPException(
            status_code=403,
            detail="Only customers can pay cancellation penalties"
        )

    try:
        order = db.query(Order).filter(
            Order.id == order_id
        ).with_for_update().first()

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if order.customer_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can pay only for your own orders"
            )

        if order.status == "CANCELLED":
            raise HTTPException(
                status_code=409,
                detail="Order is already cancelled"
            )

        if order.cancellation_payment_status not in [
            "PENDING",
            "FAILED"
        ]:
            raise HTTPException(
                status_code=409,
                detail="No cancellation payment is pending"
            )

        if payment_data.simulated_result == "FAILED":
            order.cancellation_payment_status = "FAILED"

            message = (
                "Demo cancellation payment failed. "
                "Order remains active. You can retry."
            )

        else:
            restore_order_stock(order, db)

            order.cancellation_payment_status = "PAID"
            order.status = "CANCELLED"
            order.cancelled_at = datetime.now(timezone.utc)

            message = (
                "Demo cancellation payment successful. "
                "Order cancelled and reserved stock restored."
            )

        db.commit()
        db.refresh(order)

        return OrderCancellationResponse(
            order_id=order.id,
            status=order.status,
            cancellation_penalty=order.cancellation_penalty,
            cancellation_payment_status=order.cancellation_payment_status,
            message=message
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to process cancellation payment"
        )


@router.get("/my", response_model=list[OrderResponse])
def get_my_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "CUSTOMER":
        raise HTTPException(
            status_code=403,
            detail="Customer access only"
        )

    orders = db.query(Order).filter(
        Order.customer_id == current_user.id
    ).order_by(
        Order.created_at.desc()
    ).all()

    return [
        build_order_response(order, db)
        for order in orders
    ]


@router.get("/branch/{branch_id}", response_model=list[OrderResponse])
def get_branch_orders(
    branch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role not in ["OWNER", "MANAGER"]:
        raise HTTPException(
            status_code=403,
            detail="Manager or Owner access required"
        )

    check_branch_access(
        current_user,
        branch_id,
        db
    )

    orders = db.query(Order).filter(
        Order.branch_id == branch_id
    ).order_by(
        Order.created_at.desc()
    ).all()

    return [
        build_order_response(order, db)
        for order in orders
    ]


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    check_order_access(order, current_user)

    return build_order_response(order, db)
