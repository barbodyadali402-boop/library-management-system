from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr
from .models import RoleEnum, TransactionStatus, ReservationStatus


# ---------- Auth / Users ----------
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    password: str
    role: Optional[RoleEnum] = RoleEnum.student


class UserOut(BaseModel):
    user_id: int
    username: str
    email: str
    full_name: Optional[str]
    role: RoleEnum
    is_active: bool

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str


# ---------- Books ----------
class BookCreate(BaseModel):
    isbn: str
    title: str
    author: Optional[str] = None
    publisher: Optional[str] = None
    year_of_publication: Optional[str] = None
    total_copies: int = 1
    image_url: Optional[str] = None


class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    publisher: Optional[str] = None
    year_of_publication: Optional[str] = None
    total_copies: Optional[int] = None
    image_url: Optional[str] = None


class BookOut(BaseModel):
    isbn: str
    title: str
    author: Optional[str]
    publisher: Optional[str]
    year_of_publication: Optional[str]
    total_copies: int
    available_copies: int
    image_url: Optional[str]

    class Config:
        from_attributes = True


# ---------- Borrow / Return ----------
class BorrowRequest(BaseModel):
    isbn: str
    user_id: Optional[int] = None  # optional override for librarians/admins


class ReturnRequest(BaseModel):
    transaction_id: int


class BorrowTransactionOut(BaseModel):
    transaction_id: int
    user_id: int
    isbn: str
    borrow_date: datetime
    due_date: datetime
    return_date: Optional[datetime]
    status: TransactionStatus

    class Config:
        from_attributes = True


# ---------- Reservations ----------
class ReservationCreate(BaseModel):
    isbn: str
    user_id: Optional[int] = None


class ReservationOut(BaseModel):
    reservation_id: int
    user_id: int
    isbn: str
    reservation_date: datetime
    status: ReservationStatus

    class Config:
        from_attributes = True


# ---------- Reports ----------
class MostBorrowedBook(BaseModel):
    isbn: str
    title: str
    borrow_count: int


class ActiveUser(BaseModel):
    user_id: int
    username: str
    borrow_count: int


class MonthlyStat(BaseModel):
    month: str
    total_borrows: int
