from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db

router = APIRouter(prefix="/books", tags=["Books"])


@router.get("", response_model=List[schemas.BookOut])
def list_books(
    q: Optional[str] = Query(None, description="Search by title, ISBN, author or publisher"),
    available_only: bool = False,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    query = db.query(models.Book)
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                models.Book.title.ilike(like),
                models.Book.isbn.ilike(like),
                models.Book.author.ilike(like),
                models.Book.publisher.ilike(like),
            )
        )
    if available_only:
        query = query.filter(models.Book.available_copies > 0)

    return query.offset(skip).limit(limit).all()


@router.get("/{isbn}", response_model=schemas.BookOut)
def get_book(isbn: str, db: Session = Depends(get_db)):
    book = db.query(models.Book).filter(models.Book.isbn == isbn).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@router.post("", response_model=schemas.BookOut, status_code=status.HTTP_201_CREATED)
def create_book(
    book_in: schemas.BookCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role(models.RoleEnum.admin, models.RoleEnum.librarian)),
):
    if db.query(models.Book).filter(models.Book.isbn == book_in.isbn).first():
        raise HTTPException(status_code=400, detail="A book with this ISBN already exists")

    book = models.Book(
        isbn=book_in.isbn,
        title=book_in.title,
        author=book_in.author,
        publisher=book_in.publisher,
        year_of_publication=book_in.year_of_publication,
        total_copies=book_in.total_copies,
        available_copies=book_in.total_copies,
        image_url=book_in.image_url,
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    return book


@router.put("/{isbn}", response_model=schemas.BookOut)
def update_book(
    isbn: str,
    book_in: schemas.BookUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role(models.RoleEnum.admin, models.RoleEnum.librarian)),
):
    book = db.query(models.Book).filter(models.Book.isbn == isbn).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    data = book_in.dict(exclude_unset=True)
    if "total_copies" in data:
        diff = data["total_copies"] - book.total_copies
        book.available_copies = max(0, book.available_copies + diff)
    for field, value in data.items():
        setattr(book, field, value)

    db.commit()
    db.refresh(book)
    return book


@router.delete("/{isbn}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(
    isbn: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role(models.RoleEnum.admin, models.RoleEnum.librarian)),
):
    book = db.query(models.Book).filter(models.Book.isbn == isbn).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    db.delete(book)
    db.commit()
    return None
