import enum
from datetime import datetime, timedelta
from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Enum, Boolean
)
from sqlalchemy.orm import relationship
from .database import Base


class RoleEnum(str, enum.Enum):
    admin = "admin"
    librarian = "librarian"
    student = "student"


class TransactionStatus(str, enum.Enum):
    borrowed = "borrowed"
    returned = "returned"
    overdue = "overdue"


class ReservationStatus(str, enum.Enum):
    pending = "pending"
    fulfilled = "fulfilled"
    cancelled = "cancelled"


class Book(Base):
    __tablename__ = "books"

    isbn = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=False, index=True)
    author = Column(String, index=True)
    publisher = Column(String)
    year_of_publication = Column(String)
    total_copies = Column(Integer, default=1)
    available_copies = Column(Integer, default=1)
    image_url = Column(String, nullable=True)

    borrow_transactions = relationship("BorrowTransaction", back_populates="book")
    reservations = relationship("Reservation", back_populates="book")


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(RoleEnum), default=RoleEnum.student)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    borrow_transactions = relationship("BorrowTransaction", back_populates="user")
    reservations = relationship("Reservation", back_populates="user")


class BorrowTransaction(Base):
    __tablename__ = "borrow_transactions"

    transaction_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    isbn = Column(String, ForeignKey("books.isbn"), nullable=False)
    borrow_date = Column(DateTime, default=datetime.utcnow)
    due_date = Column(DateTime, default=lambda: datetime.utcnow() + timedelta(days=14))
    return_date = Column(DateTime, nullable=True)
    status = Column(Enum(TransactionStatus), default=TransactionStatus.borrowed)

    user = relationship("User", back_populates="borrow_transactions")
    book = relationship("Book", back_populates="borrow_transactions")


class Reservation(Base):
    __tablename__ = "reservations"

    reservation_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    isbn = Column(String, ForeignKey("books.isbn"), nullable=False)
    reservation_date = Column(DateTime, default=datetime.utcnow)
    status = Column(Enum(ReservationStatus), default=ReservationStatus.pending)

    user = relationship("User", back_populates="reservations")
    book = relationship("Book", back_populates="reservations")
