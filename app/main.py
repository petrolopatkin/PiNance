from fastapi import FastAPI, HTTPException, Depends, Query, Response
from fastapi.security import OAuth2PasswordBearer
from datetime import date, datetime, timezone
from decimal import Decimal
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Transaction, User, Category, RefreshToken
from app.schemas import TransactionRead, TransactionCreate, TransactionUpdate, TransactionReplace, UserSummary, CategoryRead, CategoryCreate, CategoryUpdate, UserRead, UserCreate, UserLogin, Token, RefreshTokenRequest
from app.security import hash_password, verify_password, create_access_token, decode_access_token, create_and_store_refresh_token, hash_refresh_token

app = FastAPI()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="You are not authorised"
        )

    user_id = int(payload["sub"])

    statement = select(User).where(User.id == user_id)
    result = db.execute(statement)
    current_user = result.scalar_one_or_none()

    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return current_user


def get_total(db: Session, user_id: int, transaction_type:str):
    statement = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == transaction_type
        )

    result = db.execute(statement)
    summary = result.scalar_one()

    return summary


@app.get("/users/me", response_model=UserRead)
def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user


@app.delete("/users/me", status_code=204)
def delete_user(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(current_user)
    db.commit()
    

@app.get("/users/{user_id}/transactions", response_model=list[TransactionRead])
def get_transactions_by_user_and_date(user_id: int, 
date_from: date | None = None, date_to: date | None = None, min_amount: Decimal | None = None,
max_amount: Decimal | None = None, skip: int = Query(default=0, ge=0), limit: int = Query(default=20, ge=1, le=100),
db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    user = db.get(User, user_id)
    
    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to access this resource"
        )

    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=422,
            detail="Start date must be earlier than or equal to end date"
        )

    if min_amount is not None and max_amount is not None and min_amount > max_amount:
        raise HTTPException(
            status_code=422,
            detail="Minimal amount cannot be bigger than maximum"
        )
    
    statement = select(Transaction).where(Transaction.user_id == user_id).order_by(Transaction.transaction_date.desc(), Transaction.id.desc())

    if date_from is not None:
        statement = statement.where(Transaction.transaction_date >= date_from)

    if date_to is not None:
        statement = statement.where(Transaction.transaction_date <= date_to)

    if min_amount is not None:
        statement = statement.where(Transaction.amount >= min_amount)

    if max_amount is not None:
        statement = statement.where(Transaction.amount <= max_amount)

    statement = statement.offset(skip).limit(limit)
    result = db.execute(statement)
    transactions = result.scalars().all()

    return transactions


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/transactions", response_model=list[TransactionRead])
def get_transactions(transaction_type: str | None = None, sort: str | None = None, 
db: Session = Depends(get_db), limit: int = Query(default=100, ge=1, le=100),
current_user: User = Depends(get_current_user)):
    statement = select(Transaction).where(Transaction.user_id == current_user.id)

    if transaction_type is not None:
        statement = statement.where(Transaction.transaction_type == transaction_type)

    if sort == "amount":
        statement = statement.order_by(Transaction.amount.desc())

    statement = statement.limit(limit)
    result = db.execute(statement)
    transactions_result = result.scalars().all()

    return transactions_result


@app.get("/transactions/{transaction_id}", response_model=TransactionRead)
def get_transaction_by_id(transaction_id: int, db: Session = Depends(get_db),
current_user: User = Depends(get_current_user)):
    statement = select(Transaction).where(Transaction.id == transaction_id)

    result = db.execute(statement)
    transaction = result.scalar_one_or_none()

    if transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    if transaction.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot access other users' transactions"
        )

    return transaction


@app.get("/users/{user_id}/summary", response_model=UserSummary)
def get_user_summary(user_id: int, db: Session = Depends(get_db),
current_user: User = Depends(get_current_user)):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user.id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot access other users' information"
        )

    total_income = get_total(db, user_id, "income")
    total_expense = get_total(db, user_id, "expense")

    balance = total_income - total_expense

    return UserSummary(
        total_income=total_income,
        total_expenses=total_expense,
        balance=balance
    )


@app.get("/users/{user_id}/categories", response_model=list[CategoryRead])
def get_categories_by_user(user_id: int, db: Session = Depends(get_db),
current_user: User = Depends(get_current_user)):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user.id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot access other users' categories"
        )

    statement = select(Category).where(or_(Category.user_id == user_id, Category.user_id.is_(None)))
    result = db.execute(statement)
    categories = result.scalars().all()

    return categories


@app.post("/transactions", response_model=TransactionRead, status_code=201)
def create_transaction(transaction: TransactionCreate, db: Session = Depends(get_db),
current_user: User = Depends(get_current_user)):
    if transaction.category_id is not None:
        category = db.get(Category, transaction.category_id)

        if category is None:
            raise HTTPException(
                status_code=404,
                detail="Category not found"
            )

        if category.user_id is not None and category.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to use this category"
            )

        if category.transaction_type != transaction.transaction_type:
            raise HTTPException(
                status_code=422,
                detail="Category type must match transaction type"
            )

    transaction_data = transaction.model_dump(exclude={
        "user_id"
    })
    new_transaction = Transaction(**transaction_data, user_id=current_user.id)

    db.add(new_transaction)
    db.commit()
    db.refresh(new_transaction)

    return new_transaction


@app.post("/users/{user_id}/categories", response_model=CategoryRead, status_code=201)
def create_category(user_id: int, category: CategoryCreate, db: Session = Depends(get_db),
current_user: User = Depends(get_current_user)):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user.id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot create categories for other users"
        )

    new_category = Category(user_id=user_id, **category.model_dump())

    db.add(new_category)
    db.commit()
    db.refresh(new_category)

    return new_category


@app.post("/register", response_model=UserRead)
def user_register(user_data: UserCreate, db: Session = Depends(get_db)):
    statement = select(User).where(User.email == user_data.email)
    result = db.execute(statement)
    existing_user = result.scalar_one_or_none()

    if existing_user is not None:
        raise HTTPException(
            status_code=400,
            detail="A user with this email already exists"
        )

    hashed_password = hash_password(user_data.password)

    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return UserRead.model_validate(new_user)


@app.post("/login", response_model=Token)
def user_login(user_data: UserLogin, db: Session = Depends(get_db)):
    statement = select(User).where(User.email == user_data.email)
    result = db.execute(statement)
    logged_user = result.scalar_one_or_none()

    if logged_user is None:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    verified_password = verify_password(user_data.password, logged_user.hashed_password)

    if not verified_password:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    access_token = create_access_token(logged_user.id)
    refresh_token = create_and_store_refresh_token(logged_user.id, db)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "refresh_token": refresh_token
    }


@app.post("/refresh", response_model=Token)
def user_refresh_token(user_data: RefreshTokenRequest, db: Session = Depends(get_db)):
    token_hash = hash_refresh_token(user_data.refresh_token)
    statement = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    result = db.execute(statement)
    refresh_result = result.scalar_one_or_none()

    if refresh_result is None or refresh_result.revoked_at is not None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token"
        )

    time_now = datetime.now(timezone.utc)

    if refresh_result.expires_at.tzinfo is None:
        refresh_result.expires_at = refresh_result.expires_at.replace(tzinfo=timezone.utc)

    if refresh_result.expires_at <= time_now:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token"
        )

    refresh_result.revoked_at = time_now
    new_access_token = create_access_token(refresh_result.user_id)
    new_refresh_token = create_and_store_refresh_token(refresh_result.user_id, db)

    db.commit()

    return {
        "access_token": new_access_token,
        "token_type": "bearer",
        "refresh_token": new_refresh_token
    }


@app.post("/logout")
def user_logout(user_data: RefreshTokenRequest, db: Session = Depends(get_db)):
    token_hash = hash_refresh_token(user_data.refresh_token)
    statement = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    result = db.execute(statement)
    refresh_result = result.scalar_one_or_none()

    if refresh_result is None or refresh_result.revoked_at is not None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token"
        )

    refresh_result.revoked_at = datetime.now(timezone.utc)   
    db.commit() 

    return {
        "detail": "Logged out successfully"
    }


@app.patch("/transactions/{transaction_id}", response_model=TransactionRead)
def update_transaction(transaction_id: int, transaction: TransactionUpdate, 
db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    statement = select(Transaction).where(Transaction.id == transaction_id)
    result = db.execute(statement)
    db_transaction = result.scalar_one_or_none()

    if db_transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    if db_transaction.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot change other users transactions"
        )

    update_data = transaction.model_dump(exclude_unset=True)
    category_id = update_data.get("category_id", db_transaction.category_id)

    if category_id is not None:
        category = db.get(Category, category_id)

        if category is None:
            raise HTTPException(
                status_code=404,
                detail="Category not found"
            )

        if category.user_id is not None and category.user_id != db_transaction.user_id:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to use this category"
            )

        new_transaction_type = update_data.get("transaction_type", db_transaction.transaction_type)
        
        if category.transaction_type != new_transaction_type:
            raise HTTPException(
                status_code=422,
                detail="Category type must match transaction type"
            )

    for key, value in update_data.items():
        setattr(db_transaction, key, value)

    db.commit()
    db.refresh(db_transaction)
    
    return db_transaction


@app.patch("/users/{user_id}/categories/{category_id}", response_model=CategoryRead)
def update_category(user_id: int, category_id: int, category: CategoryUpdate, 
db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user.id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot change other users' categories"
        )

    db_category = db.get(Category, category_id)

    if db_category is None:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    if db_category.user_id is None:
        raise HTTPException(
            status_code=403,
            detail="Standard categories cannot be modified"
        )

    if db_category.user_id != user_id:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    category_data = category.model_dump(exclude_unset=True)

    if not category_data or category_data.get("name") is None:
        raise HTTPException(
            status_code=422,
            detail="A valid category name must be provided"
        )
    
    for key, value in category_data.items():
            setattr(db_category, key, value)

    db.commit()
    db.refresh(db_category)

    return db_category
    

@app.put("/transactions/{transaction_id}", response_model=TransactionRead)
def replace_transaction(transaction_id: int, transaction: TransactionReplace,
db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    statement = select(Transaction).where(Transaction.id == transaction_id)
    result = db.execute(statement)
    db_transaction = result.scalar_one_or_none()

    if db_transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    if db_transaction.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot change other users transactions"
        )

    update_data = transaction.model_dump(exclude={"user_id"})
    category_id = update_data.get("category_id")

    if category_id is not None:
        db_category = db.get(Category, category_id)

        if db_category is None:
            raise HTTPException(
                status_code=404,
                detail="Category not found"
            )

        if db_category.user_id is not None and db_category.user_id != db_transaction.user_id:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to use this category"
            )
                
        if db_category.transaction_type != transaction.transaction_type:
            raise HTTPException(
                status_code=422,
                detail="Category type must match transaction type"
            )

    for key, value in update_data.items():
        setattr(db_transaction, key, value)

    db.commit()
    db.refresh(db_transaction)

    return db_transaction


@app.delete("/transactions/{transaction_id}", status_code=204)
def delete_transaction(transaction_id: int, db: Session = Depends(get_db),
current_user: User = Depends(get_current_user)):
    statement = select(Transaction).where(Transaction.id == transaction_id)
    result = db.execute(statement)
    db_transaction = result.scalar_one_or_none()

    if db_transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    if db_transaction.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot delete other users transactions"
        )

    db.delete(db_transaction)
    db.commit()

    return Response(status_code=204)


@app.delete("/users/{user_id}/categories/{category_id}", status_code=204)
def delete_category(user_id: int, category_id: int, db: Session = Depends(get_db),
current_user: User = Depends(get_current_user)):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user.id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot delete other users' categories"
        )

    db_category = db.get(Category, category_id)

    if db_category is None:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    if db_category.user_id is None:
        raise HTTPException(
            status_code=403,
            detail="Standard categories cannot be deleted"
        )

    if db_category.user_id != user_id:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    statement = select(Transaction).where(Transaction.category_id == category_id)
    result = db.execute(statement)
    transaction = result.scalar_one_or_none()

    if transaction is not None:
        raise HTTPException(
            status_code=409,
            detail="This category contains some transactions. Delete them before deleting the category"
        )

    db.delete(db_category)
    db.commit()

    return Response(status_code=204)