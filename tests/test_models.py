
import pytest
from sqlalchemy.orm import Session
from db.models import Base
from db.storage import get_engine, get_session

@pytest.fixture(scope="module")
def db_session():
    engine = get_engine(echo=False)
    Base.metadata.create_all(engine)
    session = get_session()
    yield session
    session.close()
    Base.metadata.drop_all(engine)

def test_create_category(db_session: Session):
    from db.models.category import Category
    cat = Category(name="Test Category", description="Описание", color="#FF0000")
    db_session.add(cat)
    db_session.commit()
    assert cat.id is not None

def test_create_item_with_tags(db_session: Session):
    from db.models.item import Item
    from db.models.tag import Tag

    tag = Tag(name="Важное")
    item = Item(title="Тестовая заметка", content="Текст", tags=[tag])
    db_session.add(item)
    db_session.commit()

    assert item.id is not None
    assert tag.id is not None
    assert tag in item.tags

def test_unique_constraints(db_session: Session):
    from db.models.category import Category
    cat1 = Category(name="Уникальное", color="#123456")
    db_session.add(cat1)
    db_session.commit()

    cat2 = Category(name="Уникальное", color="#654321")
    db_session.add(cat2)

    with pytest.raises(Exception):
        db_session.commit()
