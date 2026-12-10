
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models.booking import Booking
from backend.app.models.branch import Branch
from backend.app.models.restaurant_table import RestaurantTable
from backend.app.models.table_duration_rate import TableDurationRate
from backend.app.models.user import User

from backend.app.schemas.booking import (
    BookingRequest,
    BookingResponse,
    DemoCancellationPaymentRequest,
)


ACTIVE_BOOKING_STATUSES = [
    "PENDING_PAYMENT",
    "CONFIRMED",
]

CANCELLATION_CUTOFF_MINUTES = 35
CANCELLATION_PENALTY = Decimal("100.00")


def check_booking_access(
    booking: Booking,
    current_user: User,
):
    if current_user.role == "OWNER":
        return

    if current_user.role == "MANAGER":
        if (
            current_user.branch_id is None
            or booking.branch_id != current_user.branch_id
        ):
            raise HTTPException(
                status_code=403,
                detail="You do not have access to this branch booking",
            )
        return

    if current_user.role == "CUSTOMER":
        if booking.customer_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can access only your own bookings",
            )
        return

    raise HTTPException(
        status_code=403,
        detail="You do not have permission to access bookings",
    )


def validate_and_calculate_booking(
    booking_data: BookingRequest,
    db: Session,
    exclude_booking_id: int | None = None,
):
    if (
        booking_data.starts_at.tzinfo is None
        or booking_data.starts_at.utcoffset() is None
    ):
        raise HTTPException(
            status_code=422,
            detail="starts_at must include a timezone offset",
        )

    starts_at = booking_data.starts_at.astimezone(timezone.utc)

    if starts_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=422,
            detail="Booking time must be in the future",
        )

    branch = db.query(Branch).filter(
        Branch.id == booking_data.branch_id,
        Branch.is_active.is_(True),
    ).first()

    if branch is None:
        raise HTTPException(
            status_code=404,
            detail="Branch not found or inactive",
        )

    table = db.query(RestaurantTable).filter(
        RestaurantTable.id == booking_data.table_id,
        RestaurantTable.branch_id == booking_data.branch_id,
        RestaurantTable.is_active.is_(True),
    ).with_for_update().first()

    if table is None:
        raise HTTPException(
            status_code=404,
            detail="Active table not found in this branch",
        )

    if table.capacity < booking_data.guest_count:
        raise HTTPException(
            status_code=422,
            detail="Guest count exceeds table capacity",
        )

    rate = db.query(TableDurationRate).filter(
        TableDurationRate.branch_id == booking_data.branch_id,
        TableDurationRate.duration_minutes == booking_data.duration_minutes,
    ).first()

    if rate is None:
        raise HTTPException(
            status_code=422,
            detail="Duration pricing is not configured for this branch",
        )

    ends_at = starts_at + timedelta(
        minutes=booking_data.duration_minutes,
    )

    overlap_query = db.query(Booking).filter(
        Booking.table_id == booking_data.table_id,
        Booking.status.in_(ACTIVE_BOOKING_STATUSES),
        Booking.starts_at < ends_at,
        Booking.ends_at > starts_at,
    )

    if exclude_booking_id is not None:
        overlap_query = overlap_query.filter(
            Booking.id != exclude_booking_id,
        )

    if overlap_query.first():
        raise HTTPException(
            status_code=409,
            detail="Selected table is already booked for this time",
        )

    return starts_at, ends_at, rate.charge


def create_booking(
    booking_data: BookingRequest,
    db: Session,
    current_user: User,
    idempotency_key: str | None = None,
):
    if current_user.role != "CUSTOMER":
        raise HTTPException(
            status_code=403,
            detail="Only customers can create customer bookings",
        )

    if idempotency_key is not None:
        if (
            not isinstance(idempotency_key, str)
            or not idempotency_key.strip()
            or len(idempotency_key) > 36
        ):
            raise HTTPException(
                status_code=422,
                detail="Invalid booking idempotency key",
            )

        existing_booking = db.query(Booking).filter(
            Booking.idempotency_key == idempotency_key,
        ).first()

        if existing_booking is not None:
            if existing_booking.customer_id != current_user.id:
                raise HTTPException(
                    status_code=403,
                    detail="This booking request belongs to another customer",
                )
            return existing_booking

    starts_at, ends_at, duration_charge = (
        validate_and_calculate_booking(booking_data, db)
    )

    new_booking = Booking(
        customer_id=current_user.id,
        idempotency_key=idempotency_key,
        customer_name=current_user.full_name,
        phone_number=booking_data.phone_number,
        guest_count=booking_data.guest_count,
        branch_id=booking_data.branch_id,
        table_id=booking_data.table_id,
        starts_at=starts_at,
        ends_at=ends_at,
        duration_minutes=booking_data.duration_minutes,
        duration_charge=duration_charge,
        status="CONFIRMED",
    )

    try:
        db.add(new_booking)
        db.commit()
        db.refresh(new_booking)
        return new_booking

    except IntegrityError:
        db.rollback()

        if idempotency_key is not None:
            existing_booking = db.query(Booking).filter(
                Booking.idempotency_key == idempotency_key,
            ).first()

            if existing_booking is not None:
                if existing_booking.customer_id != current_user.id:
                    raise HTTPException(
                        status_code=403,
                        detail="This booking request belongs to another customer",
                    )
                return existing_booking

        raise

    except Exception:
        db.rollback()
        raise


def get_bookings(
    db: Session,
    current_user: User,
):
    query = db.query(Booking)

    if current_user.role == "CUSTOMER":
        query = query.filter(
            Booking.customer_id == current_user.id,
        )

    elif current_user.role == "MANAGER":
        if current_user.branch_id is None:
            raise HTTPException(
                status_code=403,
                detail="Manager has no assigned branch",
            )

        query = query.filter(
            Booking.branch_id == current_user.branch_id,
        )

    elif current_user.role != "OWNER":
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to view bookings",
        )

    return query.order_by(Booking.id.desc()).all()


def get_booking(
    booking_id: int,
    db: Session,
    current_user: User,
):
    booking = db.query(Booking).filter(
        Booking.id == booking_id,
    ).first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found",
        )

    check_booking_access(booking, current_user)
    return booking


def update_booking(
    booking_id: int,
    booking_data: BookingRequest,
    db: Session,
    current_user: User,
):
    booking = db.query(Booking).filter(
        Booking.id == booking_id,
    ).with_for_update().first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found",
        )

    check_booking_access(booking, current_user)

    if booking.status not in ACTIVE_BOOKING_STATUSES:
        raise HTTPException(
            status_code=409,
            detail="This booking cannot be updated",
        )

    if booking.cancellation_payment_status == "PENDING":
        raise HTTPException(
            status_code=409,
            detail="Complete or retry the pending cancellation payment first",
        )

    if current_user.role == "CUSTOMER":
        if booking_data.branch_id != booking.branch_id:
            raise HTTPException(
                status_code=403,
                detail="Customers cannot move bookings to another branch",
            )

    elif current_user.role == "MANAGER":
        if (
            current_user.branch_id is None
            or booking_data.branch_id != current_user.branch_id
        ):
            raise HTTPException(
                status_code=403,
                detail="Managers can update bookings only within their assigned branch",
            )

    starts_at, ends_at, duration_charge = (
        validate_and_calculate_booking(
            booking_data,
            db,
            exclude_booking_id=booking_id,
        )
    )

    if current_user.role == "CUSTOMER":
        booking.customer_name = current_user.full_name

    booking.phone_number = booking_data.phone_number
    booking.guest_count = booking_data.guest_count
    booking.branch_id = booking_data.branch_id
    booking.table_id = booking_data.table_id
    booking.starts_at = starts_at
    booking.ends_at = ends_at
    booking.duration_minutes = booking_data.duration_minutes
    booking.duration_charge = duration_charge

    try:
        db.commit()
        db.refresh(booking)
        return booking

    except Exception:
        db.rollback()
        raise


def request_booking_cancellation(
    booking_id: int,
    db: Session,
    current_user: User,
):
    booking = db.query(Booking).filter(
        Booking.id == booking_id,
    ).with_for_update().first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found",
        )

    check_booking_access(booking, current_user)

    if booking.status not in ACTIVE_BOOKING_STATUSES:
        raise HTTPException(
            status_code=409,
            detail="This booking cannot be cancelled",
        )

    if booking.starts_at is None:
        raise HTTPException(
            status_code=409,
            detail="Booking start time is unavailable",
        )

    now = datetime.now(timezone.utc)
    booking_start = booking.starts_at

    if booking_start.tzinfo is None:
        booking_start = booking_start.replace(tzinfo=timezone.utc)

    booking_start = booking_start.astimezone(timezone.utc)

    if booking_start <= now:
        raise HTTPException(
            status_code=409,
            detail="Started or past bookings cannot be cancelled",
        )

    remaining_time = booking_start - now

    if remaining_time > timedelta(
        minutes=CANCELLATION_CUTOFF_MINUTES,
    ):
        booking.cancellation_penalty = Decimal("0.00")
        booking.cancellation_payment_status = "NOT_REQUIRED"
        booking.status = "CANCELLED"
        booking.cancelled_at = now
        booking.cancelled_by_user_id = current_user.id

        try:
            db.commit()
            db.refresh(booking)
        except Exception:
            db.rollback()
            raise

        return {
            "message": "Booking cancelled successfully",
            "cancellation_type": "FREE",
            "payment_required": False,
            "booking": BookingResponse.model_validate(booking),
        }

    booking.cancellation_penalty = CANCELLATION_PENALTY
    booking.cancellation_payment_status = "PENDING"

    duration_charge = (
        booking.duration_charge
        if booking.duration_charge is not None
        else Decimal("0.00")
    )

    total_due = duration_charge + CANCELLATION_PENALTY

    try:
        db.commit()
        db.refresh(booking)
    except Exception:
        db.rollback()
        raise

    return {
        "message": "Late cancellation requires demo payment",
        "cancellation_type": "LATE",
        "payment_required": True,
        "duration_charge": duration_charge,
        "cancellation_penalty": CANCELLATION_PENALTY,
        "total_due": total_due,
        "currency": "INR",
        "payment_status": booking.cancellation_payment_status,
        "next_endpoint": (
            f"/api/v1/bookings/{booking.id}/cancel/demo-payment"
        ),
    }


def process_demo_cancellation_payment(
    booking_id: int,
    payment_data: DemoCancellationPaymentRequest,
    db: Session,
    current_user: User,
):
    if current_user.role != "CUSTOMER":
        raise HTTPException(
            status_code=403,
            detail="Only the customer can complete cancellation payment",
        )

    booking = db.query(Booking).filter(
        Booking.id == booking_id,
    ).with_for_update().first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found",
        )

    check_booking_access(booking, current_user)

    if booking.status not in ACTIVE_BOOKING_STATUSES:
        raise HTTPException(
            status_code=409,
            detail="This booking is no longer active",
        )

    if booking.cancellation_payment_status not in [
        "PENDING",
        "FAILED",
    ]:
        raise HTTPException(
            status_code=409,
            detail="No pending cancellation payment exists",
        )

    duration_charge = (
        booking.duration_charge
        if booking.duration_charge is not None
        else Decimal("0.00")
    )

    cancellation_penalty = (
        booking.cancellation_penalty
        if booking.cancellation_penalty is not None
        else CANCELLATION_PENALTY
    )

    total_due = duration_charge + cancellation_penalty

    if payment_data.simulated_result == "FAILED":
        booking.cancellation_payment_status = "FAILED"

        try:
            db.commit()
            db.refresh(booking)
        except Exception:
            db.rollback()
            raise

        return {
            "message": "Demo cancellation payment failed",
            "payment_status": "FAILED",
            "booking_status": booking.status,
            "booking_cancelled": False,
            "total_due": total_due,
            "currency": "INR",
        }

    now = datetime.now(timezone.utc)

    booking.cancellation_payment_status = "PAID"
    booking.status = "CANCELLED"
    booking.cancelled_at = now
    booking.cancelled_by_user_id = current_user.id

    try:
        db.commit()
        db.refresh(booking)
    except Exception:
        db.rollback()
        raise

    return {
        "message": "Demo payment successful. Booking cancelled.",
        "payment_status": "PAID",
        "booking_status": booking.status,
        "booking_cancelled": True,
        "duration_charge": duration_charge,
        "cancellation_penalty": cancellation_penalty,
        "total_paid": total_due,
        "currency": "INR",
    }
