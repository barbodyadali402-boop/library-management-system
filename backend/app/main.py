from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models, auth
from .database import engine, SessionLocal, Base
from .routers import auth_router, books_router, borrow_router, reservations_router, reports_router

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Library Management System API",
    description="REST API for managing books, users, borrowing and reservations.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(books_router.router)
app.include_router(borrow_router.router)
app.include_router(reservations_router.router)
app.include_router(reports_router.router)


@app.on_event("startup")
def seed_admin_user():
    """Create a default administrator account on first startup, if none exists."""
    db = SessionLocal()
    try:
        admin_exists = db.query(models.User).filter(models.User.role == models.RoleEnum.admin).first()
        if not admin_exists:
            admin = models.User(
                username="admin",
                email="admin@library.local",
                full_name="System Administrator",
                hashed_password=auth.hash_password("admin123"),
                role=models.RoleEnum.admin,
            )
            db.add(admin)
            db.commit()
            print("Seeded default admin user -> username: admin / password: admin123 (please change it)")
    finally:
        db.close()


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "service": "Library Management System API"}


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}
