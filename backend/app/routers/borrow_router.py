from datetime import datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db

router = APIRouter(tags=["Borrowing"])


def _resolve_target_user_id(requested_user_id, current_user: models.User) -> int:
    """Students can only act on their own behalf; staff can act for others."""
    if requested_user_id is None or current_user.role == models.RoleEnum.student:
        return current_user.user_id
    return requested_user_id


@router.post("/borrow", response_model=schemas.BorrowTransactionOut, status_code=status.HTTP_201_CREATED)
def borrow_book(
    req: schemas.BorrowRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    book = db.query(models.Book).filter(models.Book.isbn == req.isbn).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    if book.available_copies <= 0:
        raise HTTPException(status_code=400, detail="No copies available. Please create a reservation instead.")

    user_id = _resolve_target_user_id(req.user_id, current_user)

    transaction = models.BorrowTransaction(user_id=user_id, isbn=req.isbn)
    book.available_copies -= 1
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction


@router.post("/return", response_model=schemas.BorrowTransactionOut)
def return_book(
    req: schemas.ReturnRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    transaction = db.query(models.BorrowTransaction).filter(
        models.BorrowTransaction.transaction_id == req.transaction_id
    ).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if transaction.status == models.TransactionStatus.returned:
        raise HTTPException(status_code=400, detail="This book was already returned")
    if current_user.role == models.RoleEnum.student and transaction.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="You can only return your own borrowed books")

    transaction.return_date = datetime.utcnow()
    transaction.status = models.TransactionStatus.returned

    book = db.query(models.Book).filter(models.Book.isbn == transaction.isbn).first()
    if book:
        book.available_copies += 1

        # Auto-fulfill the oldest pending reservation for this book, if any
        reservation = (
            db.query(models.Reservation)
            .filter(
                models.Reservation.isbn == book.isbn,
                models.Reservation.status == models.ReservationStatus.pending,
            )
            .order_by(models.Reservation.reservation_date.asc())
            .first()
        )
        if reservation:
            reservation.status = models.ReservationStatus.fulfilled

    db.commit()
    db.refresh(transaction)
    return transaction


@router.get("/transactions/history", response_model=List[schemas.BorrowTransactionOut])
def my_transaction_history(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return (
        db.query(models.BorrowTransaction)
        .filter(models.BorrowTransaction.user_id == current_user.user_id)
        .order_by(models.BorrowTransaction.borrow_date.desc())
        .all()
    )


@router.get("/transactions", response_model=List[schemas.BorrowTransactionOut])
def all_transactions(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role(models.RoleEnum.admin, models.RoleEnum.librarian)),
):
    return db.query(models.BorrowTransaction).order_by(models.BorrowTransaction.borrow_date.desc()).all()
