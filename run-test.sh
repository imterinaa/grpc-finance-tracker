#!/bin/bash
# run_tests.sh

echo "🔧 Running tests for gRPC Finance Tracker"
echo "========================================="

# Активируем виртуальное окружение
source venv/bin/activate

# Устанавливаем зависимости для тестирования
pip install -r requirements-dev.txt

# Запускаем тесты с покрытием
pytest tests/ -v --cov=server --cov=client --cov-report=html

# Показываем отчет о покрытии
echo "\n📊 Coverage report generated in htmlcov/index.html"

# Запускаем конкретные тесты
# pytest tests/test_server.py -v -k "test_add_transaction"  # конкретный тест
# pytest tests/ -m "unit" -v  # только unit тесты
# pytest tests/ -m "integration" -v  # только интеграционные тесты

# Запускаем с подробным выводом
# pytest -vv --tb=long