from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.pool import StaticPool
from datetime import datetime
import os

Base = declarative_base()

class Category(Base):
    __tablename__ = 'categories'
    
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)
    icon = Column(String, default="📁")
    color = Column(String, default="#808080")
    budget_limit = Column(Float, default=0)
    parent_category_id = Column(Integer, ForeignKey('categories.id'), nullable=True)
    
    transactions = relationship("Transaction", back_populates="category")
    subcategories = relationship("Category", backref="parent", remote_side=[id])

class Transaction(Base):
    __tablename__ = 'transactions'
    
    id = Column(Integer, primary_key=True)
    type = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    category_id = Column(Integer, ForeignKey('categories.id'))
    description = Column(String)
    date = Column(DateTime, default=datetime.now)
    account = Column(String, default="Main")
    is_recurring = Column(Boolean, default=False)
    recurring_period = Column(String, nullable=True)
    
    category = relationship("Category", back_populates="transactions")

class Database:
    def __init__(self, db_path="finance.db"):
        if not os.path.isabs(db_path):
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            db_path = os.path.join(base_dir, db_path)
        
        self.engine = create_engine(
            f'sqlite:///{db_path}',
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        
        self._init_default_categories()
    
    def _init_default_categories(self):
        session = self.Session()
        if session.query(Category).count() == 0:
            income_cats = [
                {"name": "Зарплата", "icon": "💰", "color": "#4CAF50", "type": "INCOME"},
                {"name": "Фриланс", "icon": "💻", "color": "#2196F3", "type": "INCOME"},
                {"name": "Инвестиции", "icon": "📈", "color": "#9C27B0", "type": "INCOME"},
                {"name": "Подарки", "icon": "🎁", "color": "#FF9800", "type": "INCOME"},
            ]
            
            expense_cats = [
                {"name": "Продукты", "icon": "🛒", "color": "#F44336", "type": "EXPENSE"},
                {"name": "Транспорт", "icon": "🚗", "color": "#FF5722", "type": "EXPENSE"},
                {"name": "Жилье", "icon": "🏠", "color": "#795548", "type": "EXPENSE"},
                {"name": "Развлечения", "icon": "🎮", "color": "#E91E63", "type": "EXPENSE"},
                {"name": "Здоровье", "icon": "🏥", "color": "#00BCD4", "type": "EXPENSE"},
                {"name": "Образование", "icon": "📚", "color": "#3F51B5", "type": "EXPENSE"},
            ]
            
            for cat_data in income_cats + expense_cats:
                category = Category(**cat_data)
                session.add(category)
            
            session.commit()
        session.close()
    
    def get_session(self):
        return self.Session()