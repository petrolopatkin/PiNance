import pytest
from unittest.mock import patch
from app.database import get_db
from app.seed import seed_categories, STANDARD_CATEGORIES
from app.models import Category

def test_get_db_returns_session():
    with patch("app.database.SessionLocal") as mock_session:
        db_generator = get_db()
        db = next(db_generator)

        assert db is mock_session.return_value

        with pytest.raises(StopIteration):
            next(db_generator)

        mock_session.return_value.close.assert_called_once()


def test_seed_categories(test_db):
    with patch("app.seed.SessionLocal") as mock_session:
        mock_session.return_value = test_db

        seed_categories()

        category_count = test_db.query(Category).count()

        assert category_count == len(STANDARD_CATEGORIES)

        seed_categories()

        second_count = test_db.query(Category).count()

        assert second_count == category_count


def test_seed_categories_already_has_existing_category(test_db):
    existing_category = Category(**STANDARD_CATEGORIES[0])

    test_db.add(existing_category)
    test_db.commit()

    with patch("app.seed.SessionLocal") as mock_session:
        mock_session.return_value = test_db

        seed_categories()

        category_count = test_db.query(Category).count()

        assert category_count == len(STANDARD_CATEGORIES)


def test_seed_caategories_rolls_back_on_error(test_db):
    with patch("app.seed.SessionLocal") as mock_session:
        mock_session.return_value = test_db

        with ( 
        patch.object(test_db, "query", side_effect=RuntimeError("Database error")),
        patch.object(test_db, "rollback") as mock_rollback,
        patch.object(test_db, "close") as mock_close
        ):
            with pytest.raises(RuntimeError):
                seed_categories()

            mock_rollback.assert_called_once()
            mock_close.assert_called_once()