# 📚 Library Management System

A full-stack Library Management System built for **WEX 328 – Work Experience (2025–2026 Spring)**.
It allows librarians and students to manage books, borrowing transactions, reservations, and
user accounts through a web application.

The initial book inventory is built from the
[Kaggle Books Dataset](https://www.kaggle.com/datasets/saurabhbagchi/books-dataset).

## Tech Stack

- **Backend:** Python, FastAPI, SQLAlchemy
- **Database:** PostgreSQL (SQLite by default for local/dev runs)
- **Frontend:** HTML, CSS, vanilla JavaScript (served via Nginx)
- **Auth:** JWT-based authentication with bcrypt password hashing
- **Containerization:** Docker & Docker Compose (frontend, backend, and database containers)

## Features

- User registration, login, logout (JWT)
- Role-based access control: `admin`, `librarian`, `student`
- Book catalog: add / update / delete / search by title, ISBN, author, publisher
- Borrowing and returning books with due-date tracking
- Reservation system for unavailable books (auto-fulfilled when a copy is returned)
- Transaction history per user
- Reports: most borrowed books, active users, currently borrowed, overdue books, monthly stats
- REST API with interactive Swagger docs at `/docs`

## Project Structure

```
library-management-system/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entrypoint
│   │   ├── models.py            # SQLAlchemy models (Books, Users, Transactions, Reservations)
│   │   ├── schemas.py           # Pydantic request/response schemas
│   │   ├── database.py          # DB engine/session setup
│   │   ├── auth.py              # JWT auth, password hashing, role guards
│   │   ├── data_clean.py        # Cleans & loads the Kaggle dataset into SQL
│   │   └── routers/
│   │       ├── auth_router.py
│   │       ├── books_router.py
│   │       ├── borrow_router.py
│   │       ├── reservations_router.py
│   │       └── reports_router.py
│   ├── sample_data/books_sample.csv
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── index.html
│   ├── app.js
│   ├── style.css
│   ├── nginx.conf
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## Database Schema

**Books**: `isbn (PK)`, `title`, `author`, `publisher`, `year_of_publication`, `total_copies`, `available_copies`

**Users**: `user_id (PK)`, `username`, `email`, `full_name`, `hashed_password`, `role`, `is_active`

**BorrowTransactions**: `transaction_id (PK)`, `user_id (FK)`, `isbn (FK)`, `borrow_date`, `due_date`, `return_date`, `status`

**Reservations**: `reservation_id (PK)`, `user_id (FK)`, `isbn (FK)`, `reservation_date`, `status`

## Getting Started

### Option A — Run with Docker (recommended)

```bash
git clone <your-repo-url>
cd library-management-system
docker-compose up --build
```

- Backend API: http://localhost:8000 (Swagger docs at http://localhost:8000/docs)
- Frontend: http://localhost:8080

A default admin account is seeded automatically:
- **username:** `admin`
- **password:** `admin123`

> ⚠️ Change this password immediately in any real deployment.

### Option B — Run locally without Docker

```bash
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

This uses a local SQLite file (`library.db`) by default.

Open `frontend/index.html` directly in your browser, or serve it with any static file server.
If your backend isn't at `http://localhost:8000`, set `window.API_BASE_URL` before `app.js` loads.

### Loading the Kaggle Dataset

1. Download the dataset from [Kaggle](https://www.kaggle.com/datasets/saurabhbagchi/books-dataset)
   (requires a free Kaggle account).
2. Place the CSV file inside `backend/sample_data/`.
3. Run the cleaning/import script:

```bash
cd backend
python -m app.data_clean --input sample_data/Books.csv
```

A small bundled sample (`sample_data/books_sample.csv`) is used by default if no path is given,
so the system can be demoed without downloading the full dataset.

## REST API Endpoints

| Method | Endpoint                       | Description                          | Auth required        |
|--------|---------------------------------|---------------------------------------|-----------------------|
| POST   | `/auth/register`               | Register a new user                  | No                    |
| POST   | `/auth/login`                  | Login, returns JWT                   | No                    |
| POST   | `/auth/logout`                 | Logout (client discards token)       | No                    |
| GET    | `/auth/me`                     | Current user info                    | Yes                   |
| GET    | `/books`                       | List/search books                    | No                    |
| GET    | `/books/{isbn}`                | Get a single book                    | No                    |
| POST   | `/books`                       | Add a book                           | admin/librarian       |
| PUT    | `/books/{isbn}`                | Update a book                        | admin/librarian       |
| DELETE | `/books/{isbn}`                | Delete a book                        | admin/librarian       |
| POST   | `/borrow`                      | Borrow a book                        | Yes                   |
| POST   | `/return`                      | Return a book                        | Yes                   |
| GET    | `/transactions/history`        | My borrow history                    | Yes                   |
| GET    | `/transactions`                | All transactions                     | admin/librarian       |
| POST   | `/reservations`                | Create a reservation                 | Yes                   |
| GET    | `/reservations/my`             | My reservations                      | Yes                   |
| PUT    | `/reservations/{id}/cancel`    | Cancel a reservation                 | Yes                   |
| GET    | `/reports/most-borrowed`       | Most borrowed books                  | admin/librarian       |
| GET    | `/reports/active-users`        | Active users                         | admin/librarian       |
| GET    | `/reports/borrowed-books`      | Currently borrowed books             | admin/librarian       |
| GET    | `/reports/overdue-books`       | Overdue books                        | admin/librarian       |
| GET    | `/reports/monthly-stats`       | Monthly borrowing statistics         | admin/librarian       |

## Roles

- **Administrator** — full access (manage books, users, view all reports)
- **Librarian** — manage books, process borrow/return, view reports
- **Student** — browse/search books, borrow, return, reserve, view own history

## Notes

- Passwords are hashed using bcrypt; never stored in plain text.
- Authentication uses stateless JWT access tokens (8-hour expiry by default).
- Reservations are automatically fulfilled (marked) for the next user in line when a book is returned.
