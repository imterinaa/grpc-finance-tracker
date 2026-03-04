import pytest
import grpc
from datetime import datetime, timedelta
from google.protobuf.empty_pb2 import Empty
from google.protobuf.timestamp_pb2 import Timestamp
import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)
sys.path.insert(0, os.path.join(parent_dir, 'generated'))

import finance_pb2
from server.database import Transaction, Category

class TestFinanceServicer:
    
    def test_add_transaction(self, servicer, sample_transaction):
        request = finance_pb2.Transaction(
            type=sample_transaction["type"],
            amount=sample_transaction["amount"],
            category_id=sample_transaction["category_id"],
            description=sample_transaction["description"],
            account=sample_transaction["account"]
        )
        
        timestamp = Timestamp()
        timestamp.FromDatetime(sample_transaction["date"])
        request.date.CopyFrom(timestamp)
        
        response = servicer.AddTransaction(request, None)
        
        assert response.success == True
        assert response.transaction.id > 0
        assert response.transaction.amount == sample_transaction["amount"]
        assert response.transaction.description == sample_transaction["description"]
    
    def test_list_transactions(self, servicer, create_test_transaction):
        for i in range(3):
            create_test_transaction(
                amount=100.0 + i,
                description=f"Test transaction {i}"
            )
        
        filter_req = finance_pb2.TransactionFilter()
        response = servicer.ListTransactions(filter_req, None)
        
        assert len(response.transactions) >= 3
        assert response.total_count >= 3