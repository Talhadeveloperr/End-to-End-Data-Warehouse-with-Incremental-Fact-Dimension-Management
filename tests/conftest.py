# tests/conftest.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db import Base
import models

@pytest.fixture(scope="function")
def db_session():
    # Use SQLite in-memory DB for testing
    engine = create_engine("sqlite:///:memory:", echo=False, future=True)
    # Create tables
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, future=True)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
