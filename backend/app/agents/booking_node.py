
from fastapi import HTTPException
from pydantic import ValidationError

from database.session import SessionLocal
from backend.app.models.user import User
from backend.app.schemas.booking import BookingRequest
from backend.app.services.booking_service import create_booking
from backend.app.state.restaurant_state import RestaurantState


def booking_node(state: RestaurantState) -> dict:
    if state.get("booking_confirmed") is not True:
        return {
            "execution_status": "NEEDS_INPUT",
            "response": "Please confirm your booking details before proceeding. Reply YES to confirm.",
        }

    user_id = state.get("user_id")
    thread_id = state.get("thread_id")

    if user_id is None:
        return {
            "execution_status": "FAILED",
            "error": "Authenticated user ID is missing.",
            "response": "Authentication is required to create a booking.",
        }

    if not isinstance(thread_id, str) or not thread_id.strip() or len(thread_id) > 36:
        return {
            "execution_status": "FAILED",
            "error": "Invalid conversation thread ID.",
            "response": "Unable to verify your booking request. Please start a new conversation.",
        }

    booking_data = state.get("booking_data")

    if not isinstance(booking_data, dict) or not booking_data:
        return {
            "execution_status": "NEEDS_INPUT",
            "response": "Booking details are missing. Please provide your booking requirements.",
        }

    db = SessionLocal()

    try:
        current_user = (
            db.query(User)
            .filter(
                User.id == user_id,
                User.is_active.is_(True),
            )
            .first()
        )

        if current_user is None:
            return {
                "execution_status": "FAILED",
                "error": "User not found or inactive.",
                "response": "Your account is unavailable. Please log in again.",
            }

        if current_user.role != "CUSTOMER":
            return {
                "execution_status": "FAILED",
                "error": "Unauthorized booking creation attempt.",
                "response": "Only customers can create table bookings.",
            }

        validated_data = {
            **booking_data,
            "customer_name": current_user.full_name,
        }

        validated_booking = BookingRequest.model_validate(validated_data)

        booking = create_booking(
            validated_booking,
            db,
            current_user,
            idempotency_key=thread_id,
        )

        agent_result = {
            "booking_id": booking.id,
            "status": booking.status,
            "branch_id": booking.branch_id,
            "table_id": booking.table_id,
            "starts_at": booking.starts_at.isoformat(),
            "ends_at": booking.ends_at.isoformat(),
            "duration_charge": booking.duration_charge,
        }

        return {
            "execution_status": "COMPLETED",
            "agent_result": agent_result,
            "response": (
                f"Your table booking has been created successfully. "
                f"Your booking ID is {booking.id}."
            ),
            "booking_confirmed": True,
            "booking_step": "COMPLETED",
        }

    except ValidationError:
        db.rollback()
        return {
            "execution_status": "NEEDS_INPUT",
            "error": "Booking validation failed.",
            "response": "Some booking details are invalid. Please check your booking information.",
        }

    except HTTPException as exc:
        db.rollback()
        return {
            "execution_status": "FAILED",
            "error": str(exc.detail),
            "response": str(exc.detail),
        }

    except Exception:
        db.rollback()
        return {
            "execution_status": "FAILED",
            "error": "Unexpected booking creation error.",
            "response": "Sorry, something went wrong while creating your booking. Please try again.",
        }

    finally:
        db.close()
