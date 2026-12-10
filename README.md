# PiNance

PiNance is a personal finance REST API built with FastAPI and PostgreSQL. It provides secure user authentication and allows users to manage their income, expenses, and categories.

The project focuses on backend development principles, including RESTful API design, database management, authentication, data validation, and automated testing.

## Features

### User Management & Authentication

- User registration and login.
- Password hashing for secure credential storage.
- JWT-based access token authentication.
- Refresh token rotation and revocation.
- User account deletion.

### Transaction Management

- Create, retrieve, update, and delete transactions.
- Support for income and expense transactions.
- Transaction filtering, sorting, and pagination.
- User-specific transaction access.

### Category Management

- Standard and custom transaction categories.
- Create, retrieve, update, and delete custom categories.
- Protection of standard categories from modification or deletion.

### Financial Overview

- Financial summary based on user transactions.
- Income and expense statistics.

### Database & Testing

- PostgreSQL database integration.
- Database schema migrations with Alembic.
- Automated tests with pytest.
- 99% test coverage.

## Tech Stack

- Python 3.13 — primary programming language.
- FastAPI — REST API framework.
- SQLAlchemy — ORM for database operations.
- PostgreSQL — relational database.
- Alembic — database schema migrations.
- Pydantic — data validation and serialization.
- PyJWT — JWT access token implementation.
- pwdlib — password hashing.
- psycopg — PostgreSQL database driver.
- pytest — automated testing.
- pytest-cov — test coverage reporting.
- Uvicorn — ASGI server.

## Project Structure
```text
PiNance/
├── app/
│   ├── config.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   ├── security.py
│   └── seed.py
├── alembic/
│   ├── versions/
│   ├── env.py
│   └── script.py.mako
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_config.py
│   ├── test_database.py
│   ├── test_jwt.py
│   ├── test_main.py
│   ├── test_security.py
│   └── test_user_schemas.py
├── .env.example
├── .gitignore
├── alembic.ini
├── README.md
└── requirements.txt
```
## Installation

### 1. Clone the repository:
```bash 
git clone https://github.com/petrolopatkin/PiNance
cd PiNance
```
### 2. Create and activate a virtual environment:
   
#### Windows (PowerShell):
```bash  
python -m venv .venv
.venv\Scripts\Activate.ps1
```
#### Linux / macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
```
### 3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Configuration

### 1. Create a PostgreSQL database for the project.

### 2. Create a ".env" file in the project root directory based on ".env.example".

### 3. Configure the database connection and application secret key in the ".env" file.

### 4. Apply database migrations:
```bash
alembic upgrade head
```
### 5. Start the development server:
```bash
uvicorn app.main:app --reload --port 8001
```
### The API will be available at:

"http://127.0.0.1:8001"

### Interactive API documentation:

"http://127.0.0.1:8001/docs"


## Testing

The project uses pytest for automated testing and pytest-cov for code coverage.

### Run the test suite:
```bash
python -m pytest
```
### Run tests with coverage:
```bash
python -m pytest --cov=app --cov-report=term-missing
```

## API Documentation

The API provides 19 endpoints organized into the following categories.

### Authentication

| Method | Endpoint  | Description                                                    |
| ------ | --------- | -------------------------------------------------------------- |
| POST   | /register | Register a new user account.                                   |
| POST   | /login    | Authenticate a user and obtain access and refresh tokens.      |
| POST   | /refresh  | Refresh access and refresh tokens using a valid refresh token. |
| POST   | /logout   | Revoke the current refresh token.                              |

Authentication features:
- JWT-based access tokens.
- Refresh tokens stored as SHA-256 hashes in the database.
- Automatic refresh token rotation.
- Refresh token revocation on logout.

### Users

| Method | Endpoint  | Description                                              |
| ------ | --------- | -------------------------------------------------------- |
| GET    | /users/me | Retrieve the currently authenticated user's information. |
| DELETE | /users/me | Delete the current user's account and associated data.   |

### Transactions

| Method | Endpoint                       | Description                                                                                                  |
| ------ | ------------------------------ | ------------------------------------------------------------------------------------------------------------ |
| GET    | /transactions                  | Retrieve transactions with optional filtering by transaction type and sorting by amount in descending order. |
| GET    | /transactions/{transaction_id} | Retrieve a specific transaction.                                                                             |
| POST   | /transactions                  | Create a new transaction.                                                                                    |
| PATCH  | /transactions/{transaction_id} | Partially update an existing transaction.                                                                    |
| PUT    | /transactions/{transaction_id} | Replace an existing transaction.                                                                             |
| DELETE | /transactions/{transaction_id} | Delete a transaction.                                                                                        |
| GET    | /users/{user_id}/transactions  | Retrieve user transactions with filtering by date and amount, sorting by date, and pagination.               |

Transaction features:
- Supports income and expense transactions.
- Optional category assignment.
- Filtering by transaction type, date range, and minimum/maximum amount.
- Sorting by amount or transaction date.
- Pagination using skip and limit.
- User ownership checks to prevent unauthorized access.

### Categories

| Method | Endpoint                                  | Description                                    |
| ------ | ----------------------------------------- | ---------------------------------------------- |
| GET    | /users/{user_id}/categories               | Retrieve standard and user-created categories. |
| POST   | /users/{user_id}/categories               | Create a custom category.                      |
| PATCH  | /users/{user_id}/categories/{category_id} | Update a custom category.                      |
| DELETE | /users/{user_id}/categories/{category_id} | Delete a custom category.                      |

Category features:
- Standard categories are shared between users.
- Users can create and manage their own custom categories.
- Standard categories cannot be modified or deleted.
- Categories must match the transaction type.
- Categories assigned to existing transactions cannot be deleted.

### Financial Summary

| Method | Endpoint                 | Description                                                            |
| ------ | ------------------------ | ---------------------------------------------------------------------- |
| GET    | /users/{user_id}/summary | Retrieve a financial summary, including income and expense statistics. |

### Health Check

| Method | Endpoint | Description                       |
| ------ | -------- | --------------------------------- |
| GET    | /health  | Check whether the API is running. |