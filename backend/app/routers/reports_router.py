from datetime import datetime
from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db

router = APIRouter(prefix="/reports", tags=["Reports"])

staff_only = auth.require_role(models.RoleEnum.admin, models.RoleEnum.librarian)


@router.get("/most-borrowed", response_model=List[schemas.MostBorrowedBook])
def most_borrowed_books(limit: int = 10, db: Session = Depends(get_db), _=Depends(staff_only)):
    results = (
        db.query(
            models.BorrowTransaction.isbn,
            models.Book.title,
            func.count(models.BorrowTransaction.transaction_id).label("borrow_count"),
        )
        .join(models.Book, models.Book.isbn == models.BorrowTransaction.isbn)
        .group_by(models.BorrowTransaction.isbn, models.Book.title)
        .order_by(func.count(models.BorrowTransaction.transaction_id).desc())
        .limit(limit)
        .all()
    )
    return [
        schemas.MostBorrowedBook(isbn=r[0], title=r[1], borrow_count=r[2]) for r in results
    ]


@router.get("/active-users", response_model=List[schemas.ActiveUser])
def active_users(limit: int = 10, db: Session = Depends(get_db), _=Depends(staff_only)):
    results = (
        db.query(
            models.User.user_id,
            models.User.username,
            func.count(models.BorrowTransaction.transaction_id).label("borrow_count"),
        )
        .join(models.BorrowTransaction, models.BorrowTransaction.user_id == models.User.user_id)
        .group_by(models.User.user_id, models.User.username)
        .order_by(func.count(models.BorrowTransaction.transaction_id).desc())
        .limit(limit)
        .all()
    )
    return [schemas.ActiveUser(user_id=r[0], username=r[1], borrow_count=r[2]) for r in results]


@router.get("/borrowed-books", response_model=List[schemas.BorrowTransactionOut])
def currently_borrowed_books(db: Session = Depends(get_db), _=Depends(staff_only)):
    return db.query(models.BorrowTransaction).filter(
        models.BorrowTransaction.status == models.TransactionStatus.borrowed
    ).all()


@router.get("/overdue-books", response_model=List[schemas.BorrowTransactionOut])
def overdue_books(db: Session = Depends(get_db), _=Depends(staff_only)):
    now = datetime.utcnow()
    return db.query(models.BorrowTransaction).filter(
        models.BorrowTransaction.status == models.TransactionStatus.borrowed,
        models.BorrowTransaction.due_date < now,
    ).all()


@router.get("/monthly-stats", response_model=List[schemas.MonthlyStat])
def monthly_borrowing_statistics(db: Session = Depends(get_db), _=Depends(staff_only)):
    results = (
        db.query(
            func.strftime("%Y-%m", models.BorrowTransaction.borrow_date).label("month"),
            func.count(models.BorrowTransaction.transaction_id).label("total"),
        )
        .group_by("month")
        .order_by("month")
        .all()
    )
    return [schemas.MonthlyStat(month=r[0], total_borrows=r[1]) for r in results]
