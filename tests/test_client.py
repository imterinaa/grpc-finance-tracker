import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
import os
from datetime import datetime
import grpc
import finance_pb2

# Добавляем пути для импортов
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from client.cli_client import FinanceCLI

class TestFinanceCLI:
    """Тесты для CLI клиента"""
    
    @pytest.fixture
    def mock_stub(self):
        """Мок для gRPC стаба"""
        stub = Mock()
        
        # Мокаем методы с правильными возвращаемыми значениями
        mock_balance = Mock()
        mock_balance.total_income = 1000.0
        mock_balance.total_expenses = 600.0
        mock_balance.total_balance = 400.0
        stub.GetBalance = Mock(return_value=mock_balance)
        
        mock_transaction = Mock()
        mock_transaction.id = 1
        mock_transaction.type = finance_pb2.INCOME
        mock_transaction.amount = 1000.0
        mock_transaction.description = "Test"
        mock_transaction.account = "Main"
        mock_date = Mock()
        mock_date.strftime = Mock(return_value="01.01.2024")
        mock_transaction.date = mock_date
        
        mock_response = Mock()
        mock_response.transactions = [mock_transaction]
        mock_response.total_count = 1
        mock_response.total_amount = 1000.0
        stub.ListTransactions = Mock(return_value=mock_response)
        
        stub.AddTransaction = Mock()
        stub.GetMonthlyReport = Mock()
        
        return stub
    
    @pytest.fixture
    def cli(self, mock_stub):
        """CLI с замоканным стабом"""
        cli = FinanceCLI()
        cli.stub = mock_stub
        return cli
    
    def test_show_quick_balance_success(self, cli, mock_stub, capsys):
        """Тест отображения баланса при успешном ответе"""
        # Вызываем метод
        cli.show_quick_balance()
        
        # Захватываем вывод
        captured = capsys.readouterr()
        output = captured.out
        
        # Проверяем наличие ключевых фраз (без учета цветов и форматирования)
        assert "Текущий баланс" in output
        assert "Доходы:" in output
        assert "1000.00" in output
        assert "Расходы:" in output
        assert "600.00" in output
        assert "Итого:" in output
        assert "400.00" in output
    
    def test_show_quick_balance_error(self, cli, mock_stub, capsys):
        """Тест отображения баланса при ошибке"""
        # Настраиваем мок на ошибку
        mock_stub.GetBalance.side_effect = grpc.RpcError()
        
        # Вызываем метод
        cli.show_quick_balance()
        
        # Проверяем вывод ошибки
        captured = capsys.readouterr()
        assert "Ошибка подключения" in captured.out
    
    @patch('builtins.input')
    def test_get_input_with_default(self, mock_input, cli):
        """Тест получения ввода со значением по умолчанию"""
        mock_input.return_value = ""
        
        result = cli.get_input("Test prompt", default="default")
        
        assert result == "default"
    
    @patch('builtins.input')
    def test_get_input_required(self, mock_input, cli):
        """Тест обязательного ввода"""
        mock_input.side_effect = ["", "test"]
        
        result = cli.get_input("Test prompt", required=True)
        
        assert result == "test"
        assert mock_input.call_count == 2
        
    @patch('builtins.input')  # Мокаем input, чтобы избежать чтения из stdin
    def test_list_transactions_display(self, mock_input, cli, mock_stub, capsys):
        """Тест отображения списка транзакций"""
        # Настраиваем мок input (метод может вызывать input в конце для паузы)
        mock_input.return_value = ""
        
        # Вызываем метод
        cli.list_transactions()
        
        # Проверяем, что stub.ListTransactions был вызван
        mock_stub.ListTransactions.assert_called_once()
        
        # Проверяем вывод
        captured = capsys.readouterr()
        output = captured.out
        
        # Проверяем наличие ключевых элементов в выводе
        assert "ID" in output or "Дата" in output or "Сумма" in output
        assert "Test transaction" in output or "1000.00" in output
        assert "Всего транзакций:" in output or "total_count" in output