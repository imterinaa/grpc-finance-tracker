#!/usr/bin/env python3
import grpc
from concurrent import futures
import sys
import os
from datetime import datetime, timedelta
from google.protobuf.timestamp_pb2 import Timestamp
from google.protobuf.empty_pb2 import Empty
import threading
import time

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

try:
    import finance_pb2
    import finance_pb2_grpc
except ImportError:
    generated_dir = os.path.join(parent_dir, 'generated')
    if generated_dir not in sys.path:
        sys.path.insert(0, generated_dir)
    import finance_pb2
    import finance_pb2_grpc

from database import Database, Transaction, Category

class FinanceServicer(finance_pb2_grpc.FinanceServiceServicer):
    
    def __init__(self):
        self.db = Database()
        print("💰 Finance Tracker Server initialized")
    
    def AddTransaction(self, request, context):
        session = self.db.get_session()
        try:
            transaction = Transaction(
                type=finance_pb2.TransactionType.Name(request.type),
                amount=request.amount,
                category_id=request.category_id if request.category_id != 0 else None,
                description=request.description,
                date=request.date.ToDatetime() if request.HasField('date') else datetime.now(),
                account=request.account or "Main",
                is_recurring=request.is_recurring,
                recurring_period=request.recurring_period
            )
            
            session.add(transaction)
            session.commit()
            
            print(f"✅ Added transaction: {request.amount} ({request.description})")
            
            return finance_pb2.TransactionResponse(
                success=True,
                message="Transaction added successfully",
                transaction=self._transaction_to_proto(transaction)
            )
        except Exception as e:
            session.rollback()
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(str(e))
            return finance_pb2.TransactionResponse(success=False, message=str(e))
        finally:
            session.close()
    
    def GetTransaction(self, request, context):
        session = self.db.get_session()
        try:
            transaction = session.query(Transaction).get(request.id)
            if not transaction:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Transaction {request.id} not found")
                return finance_pb2.Transaction()
            
            return self._transaction_to_proto(transaction)
        finally:
            session.close()
    
    def ListTransactions(self, request, context):
        session = self.db.get_session()
        try:
            query = session.query(Transaction)
            
            if request.type:
                query = query.filter(Transaction.type == finance_pb2.TransactionType.Name(request.type))
            
            if request.category_id:
                query = query.filter(Transaction.category_id == request.category_id)
            
            if request.HasField('start_date'):
                start_date = request.start_date.ToDatetime()
                query = query.filter(Transaction.date >= start_date)
            
            if request.HasField('end_date'):
                end_date = request.end_date.ToDatetime()
                query = query.filter(Transaction.date <= end_date)
            
            if request.min_amount:
                query = query.filter(Transaction.amount >= request.min_amount)
            
            if request.max_amount:
                query = query.filter(Transaction.amount <= request.max_amount)
            
            if request.search_text:
                query = query.filter(Transaction.description.contains(request.search_text))
            
            query = query.order_by(Transaction.date.desc())
            
            total_count = query.count()
            
            all_transactions = query.all()
            total_amount = sum(t.amount for t in all_transactions)
            
            if request.limit:
                query = query.limit(request.limit)
            if request.offset:
                query = query.offset(request.offset)
            
            transactions = query.all()
            
            return finance_pb2.TransactionList(
                transactions=[self._transaction_to_proto(t) for t in transactions],
                total_count=total_count,
                total_amount=total_amount
            )
        finally:
            session.close()
    
    def UpdateTransaction(self, request, context):
        session = self.db.get_session()
        try:
            transaction = session.query(Transaction).get(request.id)
            if not transaction:
                return finance_pb2.TransactionResponse(
                    success=False,
                    message=f"Transaction {request.id} not found"
                )
            
            if request.type:
                transaction.type = finance_pb2.TransactionType.Name(request.type)
            if request.amount > 0:
                transaction.amount = request.amount
            if request.category_id:
                transaction.category_id = request.category_id
            if request.description:
                transaction.description = request.description
            if request.HasField('date'):
                transaction.date = request.date.ToDatetime()
            if request.account:
                transaction.account = request.account
            
            session.commit()
            
            return finance_pb2.TransactionResponse(
                success=True,
                message="Transaction updated successfully",
                transaction=self._transaction_to_proto(transaction)
            )
        except Exception as e:
            session.rollback()
            return finance_pb2.TransactionResponse(success=False, message=str(e))
        finally:
            session.close()
    
    def DeleteTransaction(self, request, context):
        session = self.db.get_session()
        try:
            transaction = session.query(Transaction).get(request.id)
            if not transaction:
                return finance_pb2.DeleteResponse(
                    success=False,
                    message=f"Transaction {request.id} not found"
                )
            
            session.delete(transaction)
            session.commit()
            
            return finance_pb2.DeleteResponse(
                success=True,
                message=f"Transaction {request.id} deleted successfully"
            )
        except Exception as e:
            session.rollback()
            return finance_pb2.DeleteResponse(success=False, message=str(e))
        finally:
            session.close()
    
    def AddCategory(self, request, context):
        session = self.db.get_session()
        try:
            category = Category(
                name=request.name,
                type=finance_pb2.TransactionType.Name(request.type),
                icon=request.icon or "📁",
                color=request.color or "#808080",
                budget_limit=request.budget_limit,
                parent_category_id=request.parent_category_id if request.parent_category_id != 0 else None
            )
            
            session.add(category)
            session.commit()
            
            return finance_pb2.CategoryResponse(
                success=True,
                message="Category added successfully",
                category=self._category_to_proto(category)
            )
        except Exception as e:
            session.rollback()
            return finance_pb2.CategoryResponse(success=False, message=str(e))
        finally:
            session.close()
    
    def GetCategory(self, request, context):
        session = self.db.get_session()
        try:
            category = session.query(Category).get(request.id)
            if not category:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Category {request.id} not found")
                return finance_pb2.Category()
            
            return self._category_to_proto(category)
        finally:
            session.close()
    
    def ListCategories(self, request, context):
        session = self.db.get_session()
        try:
            categories = session.query(Category).all()
            return finance_pb2.CategoryList(
                categories=[self._category_to_proto(c) for c in categories]
            )
        finally:
            session.close()
    
    def UpdateCategory(self, request, context):
        session = self.db.get_session()
        try:
            category = session.query(Category).get(request.id)
            if not category:
                return finance_pb2.CategoryResponse(
                    success=False,
                    message=f"Category {request.id} not found"
                )
            
            if request.name:
                category.name = request.name
            if request.type:
                category.type = finance_pb2.TransactionType.Name(request.type)
            if request.icon:
                category.icon = request.icon
            if request.color:
                category.color = request.color
            if request.budget_limit > 0:
                category.budget_limit = request.budget_limit
            
            session.commit()
            
            return finance_pb2.CategoryResponse(
                success=True,
                message="Category updated successfully",
                category=self._category_to_proto(category)
            )
        except Exception as e:
            session.rollback()
            return finance_pb2.CategoryResponse(success=False, message=str(e))
        finally:
            session.close()
    
    def DeleteCategory(self, request, context):
        session = self.db.get_session()
        try:
            category = session.query(Category).get(request.id)
            if not category:
                return finance_pb2.DeleteResponse(
                    success=False,
                    message=f"Category {request.id} not found"
                )
            
            session.delete(category)
            session.commit()
            
            return finance_pb2.DeleteResponse(
                success=True,
                message=f"Category {request.id} deleted successfully"
            )
        except Exception as e:
            session.rollback()
            return finance_pb2.DeleteResponse(success=False, message=str(e))
        finally:
            session.close()
    
    def GetBalance(self, request, context):
        session = self.db.get_session()
        try:
            transactions = session.query(Transaction).all()
            
            total_income = sum(t.amount for t in transactions if t.type == "INCOME")
            total_expenses = sum(t.amount for t in transactions if t.type == "EXPENSE")
            total_balance = total_income - total_expenses
            
            accounts = {}
            for t in transactions:
                if t.account not in accounts:
                    accounts[t.account] = 0
                if t.type == "INCOME":
                    accounts[t.account] += t.amount
                elif t.type == "EXPENSE":
                    accounts[t.account] -= t.amount
            
            return finance_pb2.BalanceResponse(
                total_balance=total_balance,
                total_income=total_income,
                total_expenses=total_expenses,
                account_balances=accounts
            )
        finally:
            session.close()
    
    def GetMonthlyReport(self, request, context):
        session = self.db.get_session()
        try:
            start_date = datetime(request.year, request.month, 1)
            if request.month == 12:
                end_date = datetime(request.year + 1, 1, 1)
            else:
                end_date = datetime(request.year, request.month + 1, 1)
            
            transactions = session.query(Transaction).filter(
                Transaction.date >= start_date,
                Transaction.date < end_date
            ).all()
            
            income = sum(t.amount for t in transactions if t.type == "INCOME")
            expenses = sum(t.amount for t in transactions if t.type == "EXPENSE")
            savings = income - expenses
            
            category_dict = {}
            
            for t in transactions:
                if t.category_id and t.type == "EXPENSE":
                    cat_id = t.category_id
                    if cat_id not in category_dict:
                        category = session.query(Category).get(cat_id)
                        category_dict[cat_id] = {
                            "id": cat_id,
                            "name": category.name if category else "Unknown",
                            "amount": 0,
                            "count": 0,
                            "budget": category.budget_limit if category else 0
                        }
                    category_dict[cat_id]["amount"] += t.amount
                    category_dict[cat_id]["count"] += 1
            
            category_summary = []
            for cat_id, data in category_dict.items():
                budget_percentage = (data["amount"] / data["budget"] * 100) if data["budget"] > 0 else 0
                category_summary.append(finance_pb2.CategorySummary(
                    category_id=data["id"],
                    category_name=data["name"],
                    amount=data["amount"],
                    transaction_count=data["count"],
                    budget_percentage=budget_percentage
                ))
            
            daily_balances = []
            current_date = start_date
            balance = 0
            
            while current_date < end_date:
                day_transactions = [t for t in transactions if t.date.date() == current_date.date()]
                for t in day_transactions:
                    if t.type == "INCOME":
                        balance += t.amount
                    elif t.type == "EXPENSE":
                        balance -= t.amount
                
                daily_balances.append(finance_pb2.DailyBalance(
                    day=current_date.day,
                    balance=balance
                ))
                current_date += timedelta(days=1)
            
            return finance_pb2.MonthlyReport(
                year=request.year,
                month=request.month,
                income=income,
                expenses=expenses,
                savings=savings,
                categories=category_summary,
                daily_balances=daily_balances
            )
        finally:
            session.close()
    
    def GetCategoryAnalytics(self, request, context):
        session = self.db.get_session()
        try:
            query = session.query(Transaction)
            
            if request.HasField('start_date'):
                query = query.filter(Transaction.date >= request.start_date.ToDatetime())
            if request.HasField('end_date'):
                query = query.filter(Transaction.date <= request.end_date.ToDatetime())
            if request.type:
                query = query.filter(Transaction.type == finance_pb2.TransactionType.Name(request.type))
            
            transactions = query.all()
            
            category_totals = {}
            total_amount = 0
            
            for t in transactions:
                if t.category_id:
                    cat_id = t.category_id
                    if cat_id not in category_totals:
                        category = session.query(Category).get(cat_id)
                        category_totals[cat_id] = {
                            "name": category.name if category else "Unknown",
                            "amount": 0
                        }
                    category_totals[cat_id]["amount"] += t.amount
                    total_amount += t.amount
            
            items = []
            for cat_id, data in category_totals.items():
                percentage = (data["amount"] / total_amount * 100) if total_amount > 0 else 0
                items.append(finance_pb2.CategoryAnalyticItem(
                    category_id=cat_id,
                    category_name=data["name"],
                    amount=data["amount"],
                    percentage=percentage
                ))
            
            items.sort(key=lambda x: x.amount, reverse=True)
            
            return finance_pb2.CategoryAnalytics(
                items=items,
                total=total_amount
            )
        finally:
            session.close()
    
    def _transaction_to_proto(self, transaction):
        proto = finance_pb2.Transaction(
            id=transaction.id,
            type=finance_pb2.TransactionType.Value(transaction.type),
            amount=transaction.amount,
            category_id=transaction.category_id or 0,
            description=transaction.description or "",
            account=transaction.account or "Main",
            is_recurring=transaction.is_recurring,
            recurring_period=transaction.recurring_period or ""
        )
        
        timestamp = Timestamp()
        timestamp.FromDatetime(transaction.date)
        proto.date.CopyFrom(timestamp)
        
        return proto
    
    def _category_to_proto(self, category):
        return finance_pb2.Category(
            id=category.id,
            name=category.name,
            type=finance_pb2.TransactionType.Value(category.type),
            icon=category.icon or "📁",
            color=category.color or "#808080",
            budget_limit=category.budget_limit or 0,
            parent_category_id=category.parent_category_id or 0
        )

__all__ = ['FinanceServicer']

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    finance_pb2_grpc.add_FinanceServiceServicer_to_server(
        FinanceServicer(), server
    )
    
    server.add_insecure_port('[::]:50051')
    print("🚀 Finance Tracker Server starting on port 50051...")
    print(f"📁 Database: {os.path.abspath('finance.db')}")
    server.start()
    
    try:
        while True:
            time.sleep(86400)
    except KeyboardInterrupt:
        print("\n👋 Server stopping...")
        server.stop(0)

if __name__ == '__main__':
    serve()