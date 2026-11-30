from fastapi.testclient import TestClient
from app.main import app
from datetime import date
from decimal import Decimal
from sqlalchemy import select, func
from app.models import Transaction, User, Category
from app.seed import STANDARD_CATEGORIES
from app.security import hash_password, create_access_token

client = TestClient(app)

def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_get_transactions(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    transaction = Transaction(
        id = 1,
        transaction_type="expense",
        amount=Decimal("25.50"),
        description="Lunch",
        transaction_date=date(2026, 11, 6),
        user_id=1
    )

    test_db.add(transaction)
    test_db.commit()

    response = test_client.get("/transactions", headers=headers)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == 1


def test_transactions_filtered_by_type(test_client, test_db):
    users = [
        User(
            id=2,
            username="Kathy",
            email="mail@example.com",
            hashed_password="test-password-hash"
        ),
        User(
            id=3,
            username="Mary",
            email="mail1@example.com",
            hashed_password="test-password-hash1"        )
    ]

    test_db.add_all(users)
    test_db.commit()

    test_token = create_access_token(users[0].id)
    headers = {
            "Authorization": f"Bearer {test_token}"
        }

    transactions = [Transaction(
        id=2,
        transaction_type="income",
        amount=Decimal("50"),
        description="Part-time Job",
        transaction_date=date(2026, 11, 6),
        user_id=2
    ),
    Transaction(
        id=3,
        transaction_type="expense",
        amount=Decimal("15.50"),
        description="Lunch",
        transaction_date=date(2026, 11, 6),
        user_id=3
    )]

    test_db.add_all(transactions)
    test_db.commit()

    response = test_client.get("/transactions?transaction_type=income", headers=headers)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == 2


def test_transactions_sorted_by_amount(test_client, test_db):
    user = User(
            id=2,
            username="Kathy",
            email="mail@example.com",
            hashed_password="test-password-hash"
        )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    transactions = [
        Transaction(
        id=2,
        transaction_type="income",
        amount=Decimal("50"),
        description="Part-time Job",
        transaction_date=date(2026, 11, 6),
        user_id=2
    ),
    Transaction(
        id=3,
        transaction_type="expense",
        amount=Decimal("15.50"),
        description="Lunch",
        transaction_date=date(2026, 11, 6),
        user_id=2),
    Transaction(
        id=4,
        transaction_type="expense",
        amount=Decimal("42.40"),
        description="Coat",
        transaction_date = date(2026, 11, 6),
        user_id=2
    )
    ]

    test_db.add_all(transactions)
    test_db.commit()

    response = test_client.get("/transactions?sort=amount", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 3
    assert result[0]["id"] == 2
    assert result[1]["id"] == 4
    assert result[2]["id"] == 3


def test_transactions_transaction_id_accepts(test_client, test_db):
    user = User(
        id=4,
        username="Daniel",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    transactions = Transaction(
        id=4,
        transaction_type="expense",
        amount=Decimal("42.40"),
        description="Coat",
        transaction_date = date(2026, 11, 6),
        user_id=4
    )

    test_db.add(transactions)
    test_db.commit()

    response = test_client.get("/transactions/4", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert result["id"] == 4
    assert result["description"] == "Coat"


def test_transactions_transaction_id_rejects(test_client, test_db):
    user = User(
        id=4,
        username="Daniel",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
            
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    transactions = Transaction(
        id=4,
        transaction_type="expense",
        amount=Decimal("42.40"),
        description="Coat",
        transaction_date = date(2026, 11, 6),
        user_id=4
    )

    test_db.add(transactions)
    test_db.commit()

    response = test_client.get("/transactions/5", headers=headers)

    assert response.status_code == 404

    result = response.json()

    assert result["detail"] == "Transaction not found"


def test_transactions_limit_one(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
        ),
        User(
            id=2,
            username="Kathy",
            email="mail1@example.com",
            hashed_password="test-password-hash1"
        ),
        User(
            id=3,
            username="Mary",
            email="mail2@example.com",
            hashed_password="test-password-hash2"
        ),
    ]

    test_db.add_all(users)
    test_db.commit()

    test_token = create_access_token(users[0].id)
    headers = {
            "Authorization": f"Bearer {test_token}"
        }

    transactions = Transaction(
            id=1,
            transaction_type="expense",
            amount=Decimal("42.40"),
            description="Coat",
            transaction_date = date(2026, 11, 6),
            user_id=1
    ),
    Transaction(
            id=2,
            transaction_type="income",
            amount=Decimal("50"),
            description="Part-time Job",
            transaction_date=date(2026, 11, 6),
            user_id=2
    ),
    Transaction(
            id=3,
            transaction_type="expense",
            amount=Decimal("15.50"),
            description="Lunch",
            transaction_date=date(2026, 11, 6),
            user_id=3
    )

    test_db.add_all(transactions)
    test_db.commit()

    response = test_client.get("/transactions?limit=1", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 1


def test_transactions_limit_zero(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.get("/transactions?limit=0", headers=headers)

    assert response.status_code == 422


def test_transactions_limit_more_than_hundred(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()
    
    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    response = test_client.get("/transactions?limit=101", headers=headers)

    assert response.status_code == 422


def test_transactions_negative_limit(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()
        
    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.get("/transactions?limit=-1", headers=headers)

    assert response.status_code == 422


def test_transactions_filter_returns_empty_list(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    transactions = Transaction(
        id=1,
        transaction_type="income",
        amount=Decimal("50.00"),
        description="Part-time Job",
        transaction_date=date(2026, 11, 8),
        user_id=1
    )

    test_db.add(transactions)
    test_db.commit()

    response = test_client.get("/transactions?transaction_type=expense", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert result == []


def test_post_transactions(test_client, test_db):
    user = User(
        id=2,
        username="Kathy",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.post("/transactions", json={
        "transaction_type":"expense",
        "amount": 42.50,
        "description": "Lunch",
        "transaction_date": "2026-11-08",
        "user_id": 2
    }, headers=headers)

    count = test_db.scalar(select(func.count()).select_from(Transaction))

    assert response.status_code == 201

    result = response.json()

    assert result["id"] > 0
    assert result["transaction_type"] == "expense"
    assert result["amount"] == "42.50"
    assert result["description"] == "Lunch"
    assert result["user_id"] == 2
    assert count == 1


def test_post_transactions_missing_date(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="peter@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
            "Authorization": f"Bearer {test_token}"
        }
    
    response = test_client.post("/transactions", json={
            "transaction_type":"expense",
            "amount": 42.50,
            "description": "Lunch",
            "user_id": 2
    }, headers=headers)

    assert response.status_code == 422


def test_post_transactions_rejects_incorrect_amount(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="peter@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()
    
    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    response = test_client.post("/transactions", json={
            "transaction_type":"expense",
            "amount": -42.50,
            "description": "Lunch",
            "transaction_date": "2026-11-08",
            "user_id": 2
    }, headers=headers)

    assert response.status_code == 422


def test_post_transactions_rejects_incorrect_transaction_type(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="peter@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()
        
    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    response = test_client.post("/transactions", json={
            "transaction_type":"gift",
            "amount": 42.50,
            "description": "Lunch",
            "transaction_date": "2026-11-08",
            "user_id": 2
    }, headers=headers)

    assert response.status_code == 422


def test_post_transactions_ignores_client_user_id(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="peter@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()
        
    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.post("/transactions", json={
        "transaction_type": "expense",
        "amount": 36.50,
        "description": "Parfume",
        "transaction_date": "2026-11-11",
        "user_id": 999
    }, headers=headers)

    assert response.status_code == 201
    assert response.json()["user_id"] == 1


def test_post_create_transaction_with_users_category(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )

    test_db.add(category)
    test_db.commit()

    response = test_client.post("/transactions", json= {
        "transaction_type": "expense",
        "amount":"50.00",
        "description": "Game",
        "transaction_date": "2026-11-18",
        "user_id": 1,
        "category_id": category.id
    }, headers=headers)

    assert response.status_code == 201

    result = response.json()

    assert test_db.get(Transaction, 1) is not None
    assert result["category_id"] == category.id
    assert result["description"] == "Game"
    assert result["amount"] == "50.00"
    assert result["user_id"] == 1
    assert result["transaction_type"] == "expense"


def test_post_create_transaction_with_standart_category(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    for category_data in STANDARD_CATEGORIES:
        category = Category(**category_data)
        test_db.add(category)
        
    test_db.commit()

    food_category = test_db.query(Category).filter(Category.name == "Food", 
    Category.transaction_type == "expense").first()

    response = test_client.post("/transactions", json={
        "transaction_type": "expense",
        "amount":"25.00",
        "description": "Products",
        "transaction_date": "2026-11-18",
        "user_id": 1,
        "category_id": food_category.id
    }, headers=headers)

    assert response.status_code == 201

    result = response.json()

    assert test_db.get(Transaction, result["id"]) is not None
    assert result["transaction_type"] == "expense"
    assert result["amount"] == "25.00"
    assert result["description"] == "Products"
    assert result["category_id"] == food_category.id


def test_post_create_transaction_with_nonexistent_category(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.post("/transactions", json={
        "transaction_type": "expense",
        "amount":"50.00",
        "description": "Game",
        "transaction_date": "2026-11-18",
        "user_id": 1,
        "category_id": 999
    }, headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"


def test_post_create_transaction_with_other_users_category(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
        ),
        User(
            id=2,
            username="Mary",
            email="mail1@example.com",
            hashed_password="test-password-hash1"
        )
    ]

    test_db.add_all(users)
    test_db.commit()

    test_token = create_access_token(users[1].id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )

    test_db.add(category)
    test_db.commit()

    response = test_client.post("/transactions", json={
        "transaction_type": "expense",
        "amount":"50.00",
        "description": "Game",
        "transaction_date": "2026-11-18",
        "user_id": 2,
        "category_id": category.id
    }, headers=headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "You do not have permission to use this category"


def test_post_create_transaction_with_wrong_transaction_type_in_category(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )

    test_db.add(category)
    test_db.commit()

    response = test_client.post("/transactions", json={
        "transaction_type": "income",
        "amount":"50.00",
        "description": "Game",
        "transaction_date": "2026-11-18",
        "user_id": 1,
        "category_id": category.id
    }, headers=headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "Category type must match transaction type"


def test_user_cannot_update_another_user_transaction(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="peter@example.com",
            hashed_password=hash_password("MyPassword123!")
        ),
        User(
            id=2,
            username="Alex",
            email="alex@example.com",
            hashed_password=hash_password("MyPassword124!")
        )
    ]

    test_db.add_all(users)
    test_db.commit()

    test_token = create_access_token(users[0].id)

    transaction = Transaction(
        id=1,
        transaction_type="income",
        amount=2000.00,
        description="salary",
        transaction_date=date(2026, 11, 5),
        user_id=2
    )

    test_db.add(transaction)
    test_db.commit()

    response = test_client.patch("/transactions/1",json={
        "description": "Updated salary"
    },
    headers={
        "Authorization": f"Bearer {test_token}"
    })

    assert response.status_code == 403


def test_patch_transactions(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    transactions = Transaction(
        id=1,
        transaction_type="expense",
        amount=42.00,
        description="Lunch",
        transaction_date=date(2026, 11, 9),
        user_id=1
    )

    test_db.add(transactions)
    test_db.commit()
    
    response = test_client.patch("/transactions/1", json={
        "amount": 45.00
    }, headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert result["transaction_type"] == "expense"
    assert result["description"] == "Lunch"
    assert result["amount"] == "45.00"
    assert result["transaction_date"] == "2026-11-09"


def test_patch_rejects_negative_amount(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    transactions = Transaction(
            id=1,
            transaction_type="expense",
            amount=42.00,
            description="Lunch",
            transaction_date=date(2026, 11, 9),
            user_id=1
    )

    test_db.add(transactions)
    test_db.commit()

    response = test_client.patch("/transactions/1", json={
        "amount": "-50.00"
    }, headers=headers)

    assert response.status_code == 422


def test_patch_rejects_transaction_with_wrong_id(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    transactions = Transaction(
                id=1,
                transaction_type="expense",
                amount=42.00,
                description="Lunch",
                transaction_date=date(2026, 11, 9),
                user_id=1
    )

    test_db.add(transactions)
    test_db.commit()

    response = test_client.patch("/transactions/2", json={
        "amount": "45.00"
    }, headers=headers)

    assert response.status_code == 404


def test_patch_update_transaction_with_other_user_category(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="peter@example.com",
            hashed_password=hash_password("MyPassword123!")
        ),
        User(
            id=2,
            username="Alex",
            email="alex@example.com",
            hashed_password=hash_password("MyPassword124!")
        )
    ]
    
    test_db.add_all(users)
    test_db.commit()
    
    test_token = create_access_token(users[0].id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    categories = [
        Category(
            name="Gaming",
            transaction_type="expense",
            user_id=1
        ),
        Category(
            name="Virtual Name",
            transaction_type="expense",
            user_id=2
        )  
    ]

    test_db.add_all(categories)
    test_db.commit()

    transaction = Transaction(
        id=1,
        transaction_type="expense",
        amount=42.00,
        description="Lunch",
        transaction_date=date(2026, 11, 9),
        user_id=1,
        category_id=1
    )

    test_db.add(transaction)
    test_db.commit()

    response = test_client.patch("/transactions/1", json={
        "description": "New Lunch",
        "category_id": categories[1].id
    }, headers=headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "You do not have permission to use this category"
    


def test_patch_updates_with_multiple_fields(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    transactions = Transaction(
                    id=1,
                    transaction_type="expense",
                    amount=42.00,
                    description="Lunch",
                    transaction_date=date(2026, 11, 9),
                    user_id=1
    )

    test_db.add(transactions)
    test_db.commit()

    response = test_client.patch("/transactions/1", json={
        "amount": "45.00",
        "description": "Bus Ticket",
        "transaction_date": "2026-11-08"
    }, headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert result["transaction_type"] == "expense"
    assert result["amount"] == "45.00"
    assert result["description"] == "Bus Ticket"
    assert result["transaction_date"] == "2026-11-08"


def test_patch_update_users_category(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    categories = [
        Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
        ),
        Category(
            name="Virtual Name",
            transaction_type="expense",
            user_id=1
        )  
    ]

    test_db.add_all(categories)
    test_db.commit()

    transaction = Transaction(
        transaction_type="expense",
        amount=Decimal("50.00"),
        description="Game",
        transaction_date=date(2026, 11, 18),
        user_id=1,
        category_id=1
    )
    
    test_db.add(transaction)
    test_db.commit()

    response = test_client.patch("/transactions/1", json={
        "category_id": 2
    }, headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert result["category_id"] == 2
    assert result["transaction_type"] == "expense"
    assert result["amount"] == "50.00"
    assert result["description"] == "Game"
    assert result["transaction_date"] == "2026-11-18"
    assert result["user_id"] == 1


def test_patch_remove_category_from_transaction(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
            
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )
    
    test_db.add(category)
    test_db.commit()

    transaction = Transaction(
        transaction_type="expense",
        amount=Decimal("50.00"),
        description="Game",
        transaction_date=date(2026, 11, 18),
        user_id=1,
        category_id=1
    )
        
    test_db.add(transaction)
    test_db.commit()

    response = test_client.patch("/transactions/1", json={
        "category_id": None
    }, headers=headers)

    assert response.status_code == 200
    
    result = response.json()
    
    assert result["category_id"] is None
    assert result["transaction_type"] == "expense"
    assert result["amount"] == "50.00"
    assert result["description"] == "Game"
    assert result["transaction_date"] == "2026-11-18"
    assert result["user_id"] == 1


def test_patch_update_nonexistent_category(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
                
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )
        
    test_db.add(category)
    test_db.commit()
    
    transaction = Transaction(
        transaction_type="expense",
        amount=Decimal("50.00"),
        description="Game",
        transaction_date=date(2026, 11, 18),
        user_id=1,
        category_id=1
    )
            
    test_db.add(transaction)
    test_db.commit()

    response = test_client.patch("/transactions/1", json={
        "category_id": 999
    }, headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"


def test_patch_updates_other_users_category(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
        ),
        User(
            id=2,
            username="Mary",
            email="mail1@example.com",
            hashed_password="test-password-hash1"
        )
    ]
    
    test_db.add_all(users)
    test_db.commit()

    test_token = create_access_token(users[0].id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=2
    )
    
    test_db.add(category)
    test_db.commit()

    transaction =  Transaction(
            transaction_type="expense",
            amount=Decimal("70.00"),
            description="Game",
            transaction_date=date(2026, 11, 18),
            user_id=1,
            category_id=1
        )
    
    test_db.add(transaction)
    test_db.commit()

    response = test_client.patch("/transactions/1", json={
        "category_id": category.id
    }, headers=headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "You do not have permission to use this category"


def test_patch_update_category_type_mismatch(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
                    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
        
    category = Category(
        name="Salary",
        transaction_type="income",
        user_id=1
    )
            
    test_db.add(category)
    test_db.commit()
        
    transaction = Transaction(
            transaction_type="expense",
            amount=Decimal("50.00"),
            description="Game",
            transaction_date=date(2026, 11, 18),
            user_id=1,
            category_id=category.id
    )
                
    test_db.add(transaction)
    test_db.commit()

    response = test_client.patch("/transactions/1", json={
        "category_id": category.id
    }, headers=headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "Category type must match transaction type"


def test_patch_update_category_with_invalid_transaction_type(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
                        
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
            
    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )
                
    test_db.add(category)
    test_db.commit()
            
    transaction = Transaction(
        transaction_type="expense",
        amount=Decimal("50.00"),
        description="Game",
        transaction_date=date(2026, 11, 18),
        user_id=1,
        category_id=category.id
    )
                    
    test_db.add(transaction)
    test_db.commit()

    response = test_client.patch("/transactions/1", json={
        "transaction_type": "income"
    }, headers=headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "Category type must match transaction type"


def test_patch_updates_multiple_values(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
                            
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
                
    category = [
        Category(
            name="Gaming",
            transaction_type="expense",
            user_id=1
        ),
        Category(
            name="Salary",
            transaction_type="income",
            user_id=1
        )
    ]
                    
    test_db.add_all(category)
    test_db.commit()

    salary_category = category[1]
                
    transaction = Transaction(
        transaction_type="expense",
        amount=Decimal("50.00"),
        description="Game",
        transaction_date=date(2026, 11, 18),
        user_id=1,
        category_id=category[0].id
    )
                        
    test_db.add(transaction)
    test_db.commit()

    response = test_client.patch("/transactions/1", json={
        "transaction_type": "income",
        "category_id": salary_category.id
    }, headers=headers)

    assert response.status_code == 200

    result = response.json() 

    assert result["transaction_type"] == "income"
    assert result["category_id"] == salary_category.id
    assert result["amount"] == "50.00"
    assert result["description"] == "Game"
    assert result["transaction_date"] == "2026-11-18"
    assert result["user_id"] == 1


def test_put_user_cannot_update_another_user_transaction(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="peter@example.com",
            hashed_password=hash_password("MyPassword123!")
        ),
        User(
            id=2,
            username="Alex",
            email="alex@example.com",
            hashed_password=hash_password("MyPassword124!")
        )
    ]

    test_db.add_all(users)
    test_db.commit()

    test_token = create_access_token(users[0].id)

    transaction = Transaction(
        id=1,
        transaction_type="income",
        amount=2000.00,
        description="salary",
        transaction_date=date(2026, 11, 5),
        user_id=2
    )

    test_db.add(transaction)
    test_db.commit()

    response = test_client.put("/transactions/1",json={
        "transaction_type": "income",
        "amount": "2000.00",
        "description": "salary",
        "transaction_date": "2026-11-26"
    },
    headers={
        "Authorization": f"Bearer {test_token}"
    })

    assert response.status_code == 403


def test_put_transactions(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    transactions = Transaction(
        id=1,
        transaction_type="expense",
        amount=42.00,
        description="Lunch",
        transaction_date=date(2026, 11, 9),
        user_id=1
    )
    
    test_db.add(transactions)
    test_db.commit()

    response = test_client.put("/transactions/1", json={
        "transaction_type": "expense",
        "amount": "50.00",
        "transaction_date": "2026-11-09"
    }, headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert result["transaction_type"] == "expense"
    assert result["amount"] == "50.00"
    assert result["description"] is None
    assert result["transaction_date"] == "2026-11-09"


def test_put_transaction_with_wrong_id(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    transactions = Transaction(
        id=1,
        transaction_type="expense",
        amount=42.00,
        description="Lunch",
        transaction_date=date(2026, 11, 9),
        user_id=1
    )
        
    test_db.add(transactions)
    test_db.commit()

    response = test_client.put("/transactions/2", json={
        "transaction_type": "expense",
        "amount": "50.00",
        "transaction_date": "2026-11-09"
    }, headers=headers)

    assert response.status_code == 404


def test_put_rejects_negative_amount(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    transactions = Transaction(
        id=1,
        transaction_type="expense",
        amount=42.00,
        description="Lunch",
        transaction_date=date(2026, 11, 9),
        user_id=1
    )
            
    test_db.add(transactions)
    test_db.commit()
    
    response = test_client.put("/transactions/1", json={
        "transaction_type": "expense",
        "amount": "-50.00",
        "transaction_date": "2026-11-09"
    }, headers=headers)
    
    assert response.status_code == 422


def test_put_replaces_transaction(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
                            
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
                
    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )
                    
    test_db.add(category)
    test_db.commit()
                
    transaction = Transaction(
        transaction_type="expense",
        amount=Decimal("50.00"),
        description="Game",
        transaction_date=date(2026, 11, 18),
        user_id=1,
        category_id=category.id
    )
                        
    test_db.add(transaction)
    test_db.commit()

    response = test_client.put("/transactions/1", json={
        "transaction_type": "expense",
        "amount": "70.00",
        "description": "Games",
        "transaction_date": "2026-11-18",
        "category_id": category.id
    }, headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert result["transaction_type"] == "expense"
    assert result["amount"] == "70.00"
    assert result["description"] == "Games"
    assert result["transaction_date"] == "2026-11-18"
    assert result["category_id"] == category.id


def test_put_remove_category_from_transaction(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
                                
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
                    
    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )
                        
    test_db.add(category)
    test_db.commit()
                    
    transaction = Transaction(
        transaction_type="expense",
        amount=Decimal("50.00"),
        description="Game",
        transaction_date=date(2026, 11, 18),
        user_id=1,
        category_id=category.id
    )
                            
    test_db.add(transaction)
    test_db.commit()
    
    response = test_client.put("/transactions/1", json={
        "transaction_type": "expense",
        "amount": "70.00",
        "description": "Games",
        "transaction_date": "2026-11-18",
        "category_id": None
    }, headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert result["transaction_type"] == "expense"
    assert result["amount"] == "70.00"
    assert result["description"] == "Games"
    assert result["transaction_date"] == "2026-11-18"
    assert result["category_id"] is None


def test_put_update_nonexistent_category(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
                                    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    transaction = Transaction(
        transaction_type="expense",
        amount=Decimal("50.00"),
        description="Game",
        transaction_date=date(2026, 11, 18),
        user_id=1
    )
                                
    test_db.add(transaction)
    test_db.commit()

    response = test_client.put("/transactions/1", json={
        "transaction_type": "expense",
        "amount": "50.00",
        "description": "Game",
        "transaction_date": "2026-11-18",
        "category_id": 999
    }, headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"


def test_put_updates_transaction_with_invalid_transaction_type(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
                                        
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    category = Category(
        name="Salary",
        transaction_type="income",
        user_id=1
    )

    test_db.add(category)
    test_db.commit()
    
    transaction = Transaction(
        transaction_type="expense",
        amount=Decimal("50.00"),
        description="Game",
        transaction_date=date(2026, 11, 18),
        user_id=1,
        category_id=category.id
    )
                                    
    test_db.add(transaction)
    test_db.commit()

    response = test_client.put("/transactions/1", json={
        "transaction_type": "expense",
        "amount": "70.00",
        "description": "Game",
        "transaction_date": "2026-11-18",
        "category_id": category.id
    }, headers=headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "Category type must match transaction type"


def test_user_cannot_delete_another_user_transaction(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="peter@example.com",
            hashed_password=hash_password("MyPassword123!")
        ),
        User(
            id=2,
            username="Alex",
            email="alex@example.com",
            hashed_password=hash_password("MyPassword124!")
        )
    ]

    test_db.add_all(users)
    test_db.commit()

    test_token = create_access_token(users[0].id)

    transaction = Transaction(
        id=1,
        transaction_type="income",
        amount=2000.00,
        description="salary",
        transaction_date=date(2026, 11, 5),
        user_id=2
    )

    test_db.add(transaction)
    test_db.commit()

    response = test_client.delete("/transactions/1",
    headers={
        "Authorization": f"Bearer {test_token}"
    })

    assert response.status_code == 403


def test_delete_transaction(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    transactions = Transaction(
        id=1,
        transaction_type="expense",
        amount=42.00,
        description="Lunch",
        transaction_date=date(2026, 11, 9),
        user_id=1
    )
                
    test_db.add(transactions)
    test_db.commit()

    response = test_client.delete("/transactions/1", headers=headers)

    assert response.status_code == 204
    assert test_db.get(Transaction, 1) is None


def test_delete_transaction_with_wrong_id(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    transactions = Transaction(
        id=1,
        transaction_type="expense",
        amount=42.00,
        description="Lunch",
        transaction_date=date(2026, 11, 9),
        user_id=1
    )
                    
    test_db.add(transactions)
    test_db.commit()

    response = test_client.delete("/transactions/2", headers=headers)

    assert response.status_code == 404
    assert test_db.get(Transaction, 1) is not None


def test_get_transactions_by_user_without_transactions(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.get("/users/1/transactions", headers=headers)

    assert response.status_code == 200
    assert response.json() == []


def test_get_transactions_by_user(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
            "Authorization": f"Bearer {test_token}"
        }

    transactions = Transaction(
        id=1,
        transaction_type="expense",
        amount=42.00,
        description="Lunch",
        transaction_date=date(2026, 11, 11),
        user_id=1
    )

    test_db.add(transactions)
    test_db.commit()

    response = test_client.get("/users/1/transactions", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 1

    transaction = result[0]

    assert transaction["id"] == 1
    assert transaction["transaction_type"] == "expense"
    assert transaction["amount"] == '42.00'
    assert transaction["description"] == "Lunch"
    assert transaction["transaction_date"] == "2026-11-11"


def test_transactions_rejects_transaction_by_another_user(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="peter@example.com",
            hashed_password=hash_password("MyPassword123!")
        ),
        User(
            id=2,
            username="Alex",
            email="alex@example.com",
            hashed_password=hash_password("MyPassword124!")
        )
    ]

    test_db.add_all(users)
    test_db.commit()

    test_token = create_access_token(users[0].id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    transaction = Transaction(
        id=1,
        transaction_type="expense",
        amount=42.00,
        description="Lunch",
        transaction_date=date(2026, 11, 11),
        user_id=2
    )

    test_db.add(transaction)
    test_db.commit()

    response = test_client.get("/transactions/1", headers=headers)

    assert response.status_code == 403


def test_get_transactions_by_non_existed_user(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
                "Authorization": f"Bearer {test_token}"
            }
    
    response = test_client.get("/users/999/transactions", headers=headers)

    assert response.status_code == 404


def test_get_user_summary_with_transactions(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
            "Authorization": f"Bearer {test_token}"
        }

    transactions = [
        Transaction(
            id=1,
            transaction_type="income",
            amount=2000.00,
            description="salary",
            transaction_date=date(2026, 11, 12),
            user_id=1
        ),
        Transaction(
            id=2,
            transaction_type="income",
            amount=500.00,
            description="part-time job",
            transaction_date=date(2026, 11, 12),
            user_id=1
        ),
        Transaction(
            id=3,
            transaction_type="expense",
            amount=600.00,
            description="laptop",
            transaction_date=date(2026, 11, 12),
            user_id=1
        ),
        Transaction(
            id=4,
            transaction_type="expense",
            amount=250.00,
            description="phone",
            transaction_date=date(2026, 11, 12),
            user_id=1
        )
    ]

    test_db.add_all(transactions)
    test_db.commit()

    response = test_client.get("/users/1/summary", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert result["total_income"] == "2500.00"
    assert result["total_expenses"] == "850.00"
    assert result["balance"] == "1650.00"


def test_get_user_summary_without_transactions(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.get("/users/1/summary", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert result["total_income"] == "0.00"
    assert result["total_expenses"] == "0.00"
    assert result["balance"] == "0.00"


def test_get_user_summary_user_not_found(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
            
    test_db.add(user)
    test_db.commit()
    
    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    response = test_client.get("/users/999/summary", headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_get_another_user_summary(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="peter@example.com",
            hashed_password=hash_password("MyPassword123!")
        ),
        User(
            id=2,
            username="Alex",
            email="alex@example.com",
            hashed_password=hash_password("MyPassword124!")
        )
    ]
    
    test_db.add_all(users)
    test_db.commit()

    test_token = create_access_token(users[0].id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.get("/users/2/summary", headers=headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "You cannot access other users' information"


def test_get_transactions_by_user_with_date_range(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
            "Authorization": f"Bearer {test_token}"
        }
    
    transactions = [
        Transaction(
            id=1,
            transaction_type="income",
            amount=2000.00,
            description="salary",
            transaction_date=date(2026, 11, 5),
            user_id=1
        ),
        Transaction(
            id=2,
            transaction_type="income",
            amount=500.00,
            description="part-time job",
            transaction_date=date(2026, 11, 15),
            user_id=1
        ),
        Transaction(
            id=3,
            transaction_type="expense",
            amount=600.00,
            description="laptop",
            transaction_date=date(2026, 11, 10),
            user_id=1
        ),
        Transaction(
            id=4,
            transaction_type="expense",
            amount=250.00,
            description="phone",
            transaction_date=date(2026, 11, 20),
            user_id=1
        )
    ]
    
    test_db.add_all(transactions)
    test_db.commit()

    response = test_client.get("/users/1/transactions?date_from=2026-11-10&date_to=2026-11-15", 
    headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 2
    assert {transaction["id"] for transaction in result} == {2, 3}


def test_get_transactions_by_user_with_date_from(test_client, test_db):
    user = User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
        )
            
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
            "Authorization": f"Bearer {test_token}"
        }
        
    transactions = [
            Transaction(
                id=1,
                transaction_type="income",
                amount=2000.00,
                description="salary",
                transaction_date=date(2026, 11, 5),
                user_id=1
            ),
            Transaction(
                id=2,
                transaction_type="income",
                amount=500.00,
                description="part-time job",
                transaction_date=date(2026, 11, 15),
                user_id=1
            ),
            Transaction(
                id=3,
                transaction_type="expense",
                amount=600.00,
                description="laptop",
                transaction_date=date(2026, 11, 10),
                user_id=1
            ),
            Transaction(
                id=4,
                transaction_type="expense",
                amount=250.00,
                description="phone",
                transaction_date=date(2026, 11, 20),
                user_id=1
            )
        ]
        
    test_db.add_all(transactions)
    test_db.commit()

    response = test_client.get("/users/1/transactions?date_from=2026-11-10", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 3
    assert {transaction["id"] for transaction in result} == {2, 3, 4}


def test_get_transactions_by_user_with_date_to(test_client, test_db):
    user = User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
        )
            
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
            "Authorization": f"Bearer {test_token}"
        }
        
    transactions = [
            Transaction(
                id=1,
                transaction_type="income",
                amount=2000.00,
                description="salary",
                transaction_date=date(2026, 11, 5),
                user_id=1
            ),
            Transaction(
                id=2,
                transaction_type="income",
                amount=500.00,
                description="part-time job",
                transaction_date=date(2026, 11, 15),
                user_id=1
            ),
            Transaction(
                id=3,
                transaction_type="expense",
                amount=600.00,
                description="laptop",
                transaction_date=date(2026, 11, 10),
                user_id=1
            ),
            Transaction(
                id=4,
                transaction_type="expense",
                amount=250.00,
                description="phone",
                transaction_date=date(2026, 11, 20),
                user_id=1
            )
        ]
        
    test_db.add_all(transactions)
    test_db.commit()

    response = test_client.get("/users/1/transactions?date_to=2026-11-15", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 3
    assert {transaction["id"] for transaction in result} == {1, 2, 3}


def test_get_transactions_by_user_without_transactions_with_limit(test_client, test_db):
    user = User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
        )
            
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
            "Authorization": f"Bearer {test_token}"
        }

    response = test_client.get("/users/1/transactions?date_from=2026-11-01&date_to=2026-11-30",
    headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert result == []


def test_get_transactions_by_user_with_invalid_date(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
                "Authorization": f"Bearer {test_token}"
            }

    response = test_client.get("/users/1/transactions?date_from=not-a-date", headers=headers)

    assert response.status_code == 422


def test_get_transactions_by_user_with_invalid_date_range(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
                
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
                "Authorization": f"Bearer {test_token}"
            }
    
    response = test_client.get("/users/1/transactions?date_from=2026-11-30&date_to=2026-11-01",
    headers=headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "Start date must be earlier than or equal to end date"


def test_get_transactions_by_user_with_minimum_amount(test_client, test_db):
    user = User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
        )
            
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
                "Authorization": f"Bearer {test_token}"
            }
        
    transactions = [
            Transaction(
                id=1,
                transaction_type="income",
                amount=2000.00,
                description="salary",
                transaction_date=date(2026, 11, 5),
                user_id=1
            ),
            Transaction(
                id=2,
                transaction_type="income",
                amount=500.00,
                description="part-time job",
                transaction_date=date(2026, 11, 15),
                user_id=1
            ),
            Transaction(
                id=3,
                transaction_type="expense",
                amount=600.00,
                description="laptop",
                transaction_date=date(2026, 11, 10),
                user_id=1
            ),
            Transaction(
                id=4,
                transaction_type="expense",
                amount=250.00,
                description="phone",
                transaction_date=date(2026, 11, 20),
                user_id=1
            )
        ]
        
    test_db.add_all(transactions)
    test_db.commit()

    response = test_client.get("/users/1/transactions?min_amount=600", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 2
    assert {transaction["id"] for transaction in result} == {1, 3}


def test_get_transactions_by_user_with_maximum_amount(test_client, test_db):
    user = User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
        )
            
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
                "Authorization": f"Bearer {test_token}"
            }
        
    transactions = [
            Transaction(
                id=1,
                transaction_type="income",
                amount=2000.00,
                description="salary",
                transaction_date=date(2026, 11, 5),
                user_id=1
            ),
            Transaction(
                id=2,
                transaction_type="income",
                amount=500.00,
                description="part-time job",
                transaction_date=date(2026, 11, 15),
                user_id=1
            ),
            Transaction(
                id=3,
                transaction_type="expense",
                amount=600.00,
                description="laptop",
                transaction_date=date(2026, 11, 10),
                user_id=1
            ),
            Transaction(
                id=4,
                transaction_type="expense",
                amount=250.00,
                description="phone",
                transaction_date=date(2026, 11, 20),
                user_id=1
            )
        ]
        
    test_db.add_all(transactions)
    test_db.commit()

    response = test_client.get("/users/1/transactions?max_amount=600", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 3
    assert {transaction["id"] for transaction in result} == {2, 3, 4}


def test_get_transactions_by_user_with_amount_range(test_client, test_db):
    user = User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
        )
            
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
                    "Authorization": f"Bearer {test_token}"
                }
        
    transactions = [
            Transaction(
                id=1,
                transaction_type="income",
                amount=2000.00,
                description="salary",
                transaction_date=date(2026, 11, 5),
                user_id=1
            ),
            Transaction(
                id=2,
                transaction_type="income",
                amount=500.00,
                description="part-time job",
                transaction_date=date(2026, 11, 15),
                user_id=1
            ),
            Transaction(
                id=3,
                transaction_type="expense",
                amount=600.00,
                description="laptop",
                transaction_date=date(2026, 11, 10),
                user_id=1
            ),
            Transaction(
                id=4,
                transaction_type="expense",
                amount=250.00,
                description="phone",
                transaction_date=date(2026, 11, 20),
                user_id=1
            )
        ]
        
    test_db.add_all(transactions)
    test_db.commit()

    response = test_client.get("/users/1/transactions?min_amount=500&max_amount=1000", 
    headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 2
    assert {transaction["id"] for transaction in result} == {2, 3}


def test_get_transactions_by_user_with_invalid_amount_range(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
                
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
                    "Authorization": f"Bearer {test_token}"
                }

    response = test_client.get("/users/1/transactions?min_amount=500&max_amount=250",
    headers=headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "Minimal amount cannot be bigger than maximum"


def test_get_transactions_by_user_default_pagination(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
                    "Authorization": f"Bearer {test_token}"
                }

    transactions = [
        Transaction(
            id=i,
            transaction_type="expense",
            amount=Decimal("10.00"),
            description=f"Transaction {i}",
            transaction_date=date(2026, 11, i),
            user_id=1
        )
        for i in range(1, 26)
    ]

    test_db.add_all(transactions)
    test_db.commit()

    response = test_client.get("/users/1/transactions", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 20
    assert result[0]["id"] == 25
    assert result[-1]["id"] == 6


def test_get_transactions_by_user_with_custom_pagination(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
                    "Authorization": f"Bearer {test_token}"
                }

    transactions = [
        Transaction(
            id=i,
            transaction_type="expense",
            amount=Decimal("10.00"),
            description=f"Transaction {i}",
            transaction_date=date(2026, 11, i),
            user_id=1
        )
        for i in range(1, 26)
    ]

    test_db.add_all(transactions)
    test_db.commit()

    response = test_client.get("/users/1/transactions?skip=2&limit=3", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 3
    assert result[0]["id"] == 23
    assert result[1]["id"] == 22
    assert result[-1]["id"] == 21


def test_get_transactions_by_user_with_invalid_limit(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
                    "Authorization": f"Bearer {test_token}"
                }

    response = test_client.get("/users/1/transactions?limit=0", headers=headers)

    assert response.status_code == 422


def test_get_transactions_by_user_with_invalid_skip(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.get("/users/1/transactions?skip=-1", headers=headers)

    assert response.status_code == 422


def test_get_standart_categories(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    for category_data in STANDARD_CATEGORIES:
        category = Category(**category_data)
        test_db.add(category)

    test_db.commit()

    response = test_client.get("/users/1/categories", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 14

    for category in result:
        assert category["user_id"] is None


def test_get_standart_categories_with_custom_categories(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
        ),
        User(
            id=2,
            username="Mary",
            email="mail1@example.com",
            hashed_password="test-password-hash1"        
        )
    ]

    test_db.add_all(users)
    test_db.commit()

    test_token = create_access_token(users[0].id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    for category_data in STANDARD_CATEGORIES:
        category = Category(**category_data)
        test_db.add(category)

    test_db.commit()

    categories = [
        Category(
            name="Gaming",
            transaction_type="expense",
            user_id=1
        ),
        Category(
            name="Photography",
            transaction_type="expense",
            user_id=2
        ),
    ]

    test_db.add_all(categories)
    test_db.commit()

    response = test_client.get("/users/1/categories", headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert len(result) == 15

    names = [category["name"] for category in result]

    assert "Gaming" in names
    assert "Photography" not in names


def test_get_categories_with_invalid_user_id(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()
    
    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.get("/users/999/categories", headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_get_another_user_category(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="peter@example.com",
            hashed_password=hash_password("MyPassword123!")
        ),
         User(
            id=2,
            username="Alex",
            email="alex@example.com",
            hashed_password=hash_password("MyPassword124!")
        )
    ]
        
    test_db.add_all(users)
    test_db.commit()
    
    test_token = create_access_token(users[0].id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.get("/users/2/categories", headers=headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "You cannot access other users' categories"


def test_post_create_category_by_user(test_client, test_db):
    user =  User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.post("/users/1/categories", json={
        "name": "My Hobby",
        "transaction_type": "expense"
    }, headers=headers)

    assert response.status_code == 201

    result = response.json()

    assert result["id"] > 0
    assert result["name"] == "My Hobby"
    assert result["transaction_type"] == "expense"
    assert result["user_id"] == 1


def test_post_create_category_with_invalid_transaction_type(test_client, test_db):
    user =  User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.post("/users/1/categories", json={
        "name": "My Hobby",
        "transaction_type": "saving"
    }, headers=headers)

    assert response.status_code == 422


def test_post_create_category_with_invalid_user_id(test_client, test_db):
    user =  User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()
    
    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.post("/users/999/categories", json={
        "name": "My Hobby",
        "transaction_type": "expense"
    }, headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_create_category_for_other_user(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="peter@example.com",
            hashed_password=hash_password("MyPassword123!")
        ),
         User(
            id=2,
            username="Alex",
            email="alex@example.com",
            hashed_password=hash_password("MyPassword124!")
        )
    ]
        
    test_db.add_all(users)
    test_db.commit()
    
    test_token = create_access_token(users[0].id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.post("/users/2/categories",json={
        "name": "New Category",
        "transaction_type": "income"
    }, headers=headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "You cannot create categories for other users"


def test_patch_update_category_forbids_changing_categories_of_different_user(test_client, test_db):
    users = [
            User(
                id=1,
                username="Peter",
                email="mail@example.com",
                hashed_password="test-password-hash"
            ),
            User(
                id=2,
                username="Mary",
                email="mail1@example.com",
                hashed_password="test-password-hash1"            
            )
        ]

    test_db.add_all(users)
    test_db.commit()

    test_token = create_access_token(users[0].id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    category = Category(
        name="Photography",
        transaction_type="expense",
        user_id=2
    )

    test_db.add(category)
    test_db.commit()

    response = test_client.patch(f"/users/1/categories/{category.id}", json = {
        "name": "Not Photography"
    }, headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"


def test_patch_by_user_changes_category_correctly(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )

    test_db.add(category)
    test_db.commit()

    response = test_client.patch(f"/users/1/categories/{category.id}", json={
        "name": "Virtual Gaming"
    }, headers=headers)

    assert response.status_code == 200

    result = response.json()

    assert result["name"] == "Virtual Gaming"
    assert result["transaction_type"] == "expense"
    assert result["user_id"] == 1


def test_patch_forbids_changing_standart_category(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    for category_data in STANDARD_CATEGORIES:
        category = Category(**category_data)
        test_db.add(category)

    test_db.commit()

    response = test_client.patch("/users/1/categories/2", json={
        "name": "Public Transport"
    }, headers=headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "Standard categories cannot be modified"


def test_patch_forbids_empty_json_data(test_client, test_db):
    user = User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )
    
    test_db.add(category)
    test_db.commit()

    response = test_client.patch(f"/users/1/categories/{category.id}", json={},
    headers=headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "A valid category name must be provided"


def test_patch_forbids_none_json_data(test_client, test_db):
    user = User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )
    
    test_db.add(category)
    test_db.commit()

    response = test_client.patch(f"/users/1/categories/{category.id}", json={
        "name": None
    }, headers=headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "A valid category name must be provided"


def test_patch_update_category_with_nonexistent_user(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()
    
    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )
            
    test_db.add(category)
    test_db.commit()

    response = test_client.patch("/users/999/categories/1", json={
        "name": "New Name"
    }, headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_patch_update_other_user_category(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
        ),
        User(
            id=2,
            username="Mary",
            email="mail1@example.com",
            hashed_password="test-password-hash1"            
        )
    ]
    
    test_db.add_all(users)
    test_db.commit()

    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=2
    )
                
    test_db.add(category)
    test_db.commit()
    
    test_token = create_access_token(users[0].id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.patch("/users/2/categories/1", json={
        "name": "New Name"
    }, headers=headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "You cannot change other users' categories"


def test_patch_update_nonexsistent_category(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()
        
    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.patch("/users/1/categories/999", json={
        "name": "New Name"
    }, headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"


def test_delete_category(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )
        
    test_db.add(category)
    test_db.commit()

    response = test_client.delete(f"/users/1/categories/{category.id}", headers=headers)

    assert response.status_code == 204
    assert test_db.get(Category, category.id) is None


def test_delete_category_with_transactions_is_not_allowed(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
    
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    category = Category(
        name="Gaming",
        transaction_type="expense",
        user_id=1
    )
            
    test_db.add(category)
    test_db.commit()

    transaction = Transaction(
        id = 1,
        transaction_type="expense",
        amount=Decimal("25.50"),
        description="Lunch",
        transaction_date=date(2026, 11, 16),
        user_id=1,
        category_id=category.id
    )

    test_db.add(transaction)
    test_db.commit()

    response = test_client.delete(f"/users/1/categories/{category.id}", headers=headers)

    assert response.status_code == 409
    assert response.json()["detail"] == "This category contains some transactions. Delete them before deleting the category"
    assert test_db.get(Category, category.id) is not None


def test_delete_category_with_nonexistent_user(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()
    
    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.delete("/users/999/categories/1", headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_delete_forbids_another_user_category(test_client, test_db):
    users = [
                User(
                    id=1,
                    username="Peter",
                    email="mail@example.com",
                    hashed_password="test-password-hash"
                ),
                User(
                    id=2,
                    username="Mary",
                    email="mail1@example.com",
                    hashed_password="test-password-hash1"                
                )
            ]
    
    test_db.add_all(users)
    test_db.commit()

    test_token = create_access_token(users[0].id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }
    
    category = Category(
            name="Photography",
            transaction_type="expense",
            user_id=2
        )
    
    test_db.add(category)
    test_db.commit()
    
    response = test_client.delete(f"/users/1/categories/{category.id}", headers=headers)
    
    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"


def test_delete_forbids_standart_category(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )
        
    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    for category_data in STANDARD_CATEGORIES:
        category = Category(**category_data)
        test_db.add(category)
    
    test_db.commit()

    response = test_client.delete("/users/1/categories/2", headers=headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "Standard categories cannot be deleted"


def test_delete_nonexistent_category(test_client, test_db):
    user = User(
        id=1,
        username="Peter",
        email="mail@example.com",
        hashed_password="test-password-hash"
    )

    test_db.add(user)
    test_db.commit()

    test_token = create_access_token(user.id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    response = test_client.delete("/users/1/categories/999", headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"


def test_delete_other_user_category(test_client, test_db):
    users = [
        User(
            id=1,
            username="Peter",
            email="mail@example.com",
            hashed_password="test-password-hash"
        ),
        User(
            id=2,
            username="Mary",
            email="mail1@example.com",
            hashed_password="test-password-hash1"                
        )
    ]
        
    test_db.add_all(users)
    test_db.commit()
    
    test_token = create_access_token(users[0].id)
    headers = {
        "Authorization": f"Bearer {test_token}"
    }

    category = Category(
        name="Photography",
        transaction_type="expense",
        user_id=2
    )
        
    test_db.add(category)
    test_db.commit()

    response = test_client.delete("/users/2/categories/1", headers=headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "You cannot delete other users' categories"