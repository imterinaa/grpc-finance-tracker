import pytest
import grpc
from datetime import datetime, timedelta
from google.protobuf.empty_pb2 import Empty
import time
import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)
sys.path.insert(0, os.path.join(parent_dir, 'generated'))

import finance_pb2

class TestIntegration:
    
    def test_full_transaction_flow(self, stub, sample_category):
        category = finance_pb2.Category(
            name=sample_category["name"],
            type=sample_category["type"],
            icon=sample_category.get("icon", "📁")
        )
        cat_response = stub.AddCategory(category)
        assert cat_response.success
        category_id = cat_response.category.id
        
        transaction = finance_pb2.Transaction(
            type=finance_pb2.EXPENSE,
            amount=500.0,
            category_id=category_id,
            description="Test transaction",
            account="Main"
        )
        trans_response = stub.AddTransaction(transaction)
        assert trans_response.success
        transaction_id = trans_response.transaction.id
        
        get_request = finance_pb2.TransactionRequest(id=transaction_id)
        retrieved = stub.GetTransaction(get_request)
        assert retrieved.amount == 500.0
        
        retrieved.amount = 600.0
        retrieved.description = "Updated"
        update_response = stub.UpdateTransaction(retrieved)
        assert update_response.success
        
        delete_response = stub.DeleteTransaction(
            finance_pb2.TransactionRequest(id=transaction_id)
        )
        assert delete_response.success
    
    def test_analytics_flow(self, stub, create_test_transaction, db):
        now = datetime.now()
        
        for i in range(3):
            create_test_transaction(
                type=finance_pb2.EXPENSE,
                amount=100.0 * (i+1),
                date=now
            )
        
        time.sleep(0.1)
        
        balance = stub.GetBalance(Empty())
        assert balance.total_expenses > 0
        assert balance.total_expenses >= 600.0
        
        now = datetime.now()
        report = stub.GetMonthlyReport(
            finance_pb2.MonthlyReportRequest(
                year=now.year,
                month=now.month
            )
        )
        assert report.expenses >= 600.0