import os
import sys
import pytest
import grpc
from concurrent import futures
from datetime import datetime
from google.protobuf.timestamp_pb2 import Timestamp
from faker import Faker

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from server.server import FinanceServicer
from server.database import Database, Category
import finance_pb2
import finance_pb2_grpc

fake = Faker()

@pytest.fixture(scope="session")
def test_db_path():
    return os.path.join(project_root, "test_finance.db")

@pytest.fixture
def db(test_db_path):
    if os.path.exists(test_db_path):
        os.remove(test_db_path)
    
    db = Database(db_path=test_db_path)
    
    yield db
    
    if os.path.exists(test_db_path):
        os.remove(test_db_path)

@pytest.fixture
def servicer(db):
    servicer = FinanceServicer()
    servicer.db = db
    return servicer

@pytest.fixture
def grpc_server(servicer):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=1))
    finance_pb2_grpc.add_FinanceServiceServicer_to_server(servicer, server)
    port = server.add_insecure_port('[::]:0')
    server.start()
    yield server, port
    server.stop(None)

@pytest.fixture
def grpc_channel(grpc_server):
    server, port = grpc_server
    channel = grpc.insecure_channel(f'localhost:{port}')
    yield channel

@pytest.fixture
def stub(grpc_channel):
    return finance_pb2_grpc.FinanceServiceStub(grpc_channel)

@pytest.fixture
def sample_category():
    return {
        "name": fake.word().capitalize(),
        "type": finance_pb2.EXPENSE,
        "icon": fake.random_element(["🍔", "🚗", "🏠", "📚"]),
        "color": fake.color(),
        "budget_limit": fake.random_int(min=1000, max=10000)
    }

@pytest.fixture
def sample_transaction(db, sample_category):
    session = db.get_session()
    category = Category(
        name=sample_category["name"],
        type="EXPENSE",
        icon=sample_category["icon"],
        color=sample_category["color"],
        budget_limit=sample_category["budget_limit"]
    )
    session.add(category)
    session.commit()
    category_id = category.id
    session.close()
    
    return {
        "type": finance_pb2.EXPENSE,
        "amount": fake.random_int(min=10, max=1000),
        "category_id": category_id,
        "description": fake.sentence(),
        "account": fake.random_element(["Main", "Cash", "Card"]),
        "date": datetime.now()
    }

@pytest.fixture
def create_test_transaction(stub):
    def _create(**kwargs):
        transaction = finance_pb2.Transaction(
            type=kwargs.get('type', finance_pb2.EXPENSE),
            amount=kwargs.get('amount', 100.0),
            category_id=kwargs.get('category_id', 1),
            description=kwargs.get('description', fake.sentence()),
            account=kwargs.get('account', 'Main')
        )
        
        if 'date' in kwargs:
            timestamp = Timestamp()
            timestamp.FromDatetime(kwargs['date'])
            transaction.date.CopyFrom(timestamp)
        
        response = stub.AddTransaction(transaction)
        return response.transaction
    return _create