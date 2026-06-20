from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db
from .borrow_router import _resolve_target_user_id

router = APIRouter(prefix="/reservations", tags=["Reservations"])


@router.post("", response_model=schemas.ReservationOut, status_code=status.HTTP_201_CREATED)
def create_reservation(
    req: schemas.ReservationCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    book = db.query(models.Book).filter(models.Book.isbn == req.isbn).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    user_id = _resolve_target_user_id(req.user_id, current_user)

    existing = db.query(models.Reservation).filter(
        models.Reservation.isbn == req.isbn,
        models.Reservation.user_id == user_id,
        models.Reservation.status == models.ReservationStatus.pending,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="You already have a pending reservation for this book")

    reservation = models.Reservation(user_id=user_id, isbn=req.isbn)
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return reservation


@router.get("/my", response_model=List[schemas.ReservationOut])
def my_reservations(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return db.query(models.Reservation).filter(models.Reservation.user_id == current_user.user_id).all()


@router.put("/{reservation_id}/cancel", response_model=schemas.ReservationOut)
def cancel_reservation(
    reservation_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    reservation = db.query(models.Reservation).filter(
        models.Reservation.reservation_id == reservation_id
    ).first()
    if not reservation:
        raise HTTPException(status_code=404, detail="Reservation not found")
    if current_user.role == models.RoleEnum.student and reservation.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="You can only cancel your own reservations")

    reservation.status = models.ReservationStatus.cancelled
    db.commit()
    db.refresh(reservation)
    return reservation
