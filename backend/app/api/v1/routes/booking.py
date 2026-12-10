
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from database.session import get_db

from backend.app.models.user import User
from backend.app.schemas.booking import (
    BookingRequest,
    BookingResponse,
    DemoCancellationPaymentRequest,
)
from backend.app.core.dependencies import get_current_user
from backend.app.services import booking_service


router = APIRouter(
    prefix="/bookings",
    tags=["Bookings"],
)


@router.post(
    "/",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_booking(
    booking_data: BookingRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return booking_service.create_booking(
        booking_data,
        db,
        current_user,
    )


@router.get(
    "/",
    response_model=list[BookingResponse],
)
def get_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return booking_service.get_bookings(db, current_user)


@router.get(
    "/{booking_id}",
    response_model=BookingResponse,
)
def get_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return booking_service.get_booking(
        booking_id,
        db,
        current_user,
    )


@router.put(
    "/{booking_id}",
    response_model=BookingResponse,
)
def update_booking(
    booking_id: int,
    booking_data: BookingRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return booking_service.update_booking(
        booking_id,
        booking_data,
        db,
        current_user,
    )


@router.post("/{booking_id}/cancel")
def request_booking_cancellation(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return booking_service.request_booking_cancellation(
        booking_id,
        db,
        current_user,
    )


@router.post("/{booking_id}/cancel/demo-payment")
def process_demo_cancellation_payment(
    booking_id: int,
    payment_data: DemoCancellationPaymentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return booking_service.process_demo_cancellation_payment(
        booking_id,
        payment_data,
        db,
        current_user,
    )
