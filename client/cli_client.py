import grpc
import sys
import os
from datetime import datetime, timedelta
from google.protobuf.timestamp_pb2 import Timestamp
from google.protobuf.empty_pb2 import Empty
from tabulate import tabulate
from colorama import init, Fore, Back, Style
import readline 

init(autoreset=True)

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'generated'))
import finance_pb2
import finance_pb2_grpc

class FinanceCLI:
    def __init__(self, host='localhost', port=50051):
        self.channel = grpc.insecure_channel(f'{host}:{port}')
        self.stub = finance_pb2_grpc.FinanceServiceStub(self.channel)
        self.current_menu = "main"
        
        self.colors = {
            'INCOME': Fore.GREEN,
            'EXPENSE': Fore.RED,
            'TRANSFER': Fore.YELLOW,
            'title': Fore.CYAN + Style.BRIGHT,
            'success': Fore.GREEN,
            'error': Fore.RED,
            'warning': Fore.YELLOW,
            'info': Fore.BLUE
        }
    
    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def print_header(self, title):
        print("\n" + "="*60)
        print(f"{self.colors['title']}💰 {title:^56}")
        print("="*60 + Style.RESET_ALL)
    
    def print_menu(self, options):
        print(f"\n{Fore.WHITE}{Style.BRIGHT}Выберите действие:{Style.RESET_ALL}")
        for key, (desc, _) in options.items():
            print(f"  {Fore.YELLOW}{key}{Style.RESET_ALL}. {desc}")
        print(f"  {Fore.RED}0{Style.RESET_ALL}. Выход")
        print("-"*60)
    
    def get_input(self, prompt, required=False, input_type=str, default=None):
        while True:
            try:
                if default:
                    value = input(f"{prompt} [{default}]: ").strip()
                    if not value:
                        return default
                else:
                    value = input(f"{prompt}: ").strip()
                
                if required and not value:
                    print(f"{self.colors['error']}Это поле обязательно{Style.RESET_ALL}")
                    continue
                
                if input_type == float:
                    return float(value)
                elif input_type == int:
                    return int(value)
                return value
            except ValueError:
                print(f"{self.colors['error']}Неверный формат{Style.RESET_ALL}")
    
    def get_date(self, prompt="Дата (ГГГГ-ММ-ДД)"):
        while True:
            date_str = self.get_input(prompt, required=True)
            try:
                return datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError:
                print(f"{self.colors['error']}Неверный формат даты. Используйте ГГГГ-ММ-ДД{Style.RESET_ALL}")
    
    def run(self):
        while True:
            self.clear_screen()
            
            if self.current_menu == "main":
                self.show_main_menu()
            elif self.current_menu == "transactions":
                self.show_transactions_menu()
            elif self.current_menu == "categories":
                self.show_categories_menu()
            elif self.current_menu == "analytics":
                self.show_analytics_menu()
    
    def show_main_menu(self):
        self.print_header("ФИНАНСОВЫЙ ТРЕКЕР")
        
        self.show_quick_balance()
        
        options = {
            '1': ("📊 Транзакции", self.show_transactions_menu),
            '2': ("📁 Категории", self.show_categories_menu),
            '3': ("📈 Аналитика", self.show_analytics_menu),
            '4': ("💰 Баланс", self.show_detailed_balance)
        }
        
        self.print_menu(options)
        
        choice = input("\nВаш выбор: ").strip()
        
        if choice == '0':
            print(f"\n{self.colors['success']}До свидания! 👋{Style.RESET_ALL}")
            sys.exit(0)
        elif choice in options:
            options[choice][1]()
    
    def show_quick_balance(self):
        try:
            balance = self.stub.GetBalance(Empty())
            print(f"\n{Fore.WHITE}{Style.BRIGHT}Текущий баланс:{Style.RESET_ALL}")
            print(f"  {Fore.GREEN}Доходы: {balance.total_income:>10.2f} ₽{Style.RESET_ALL}")
            print(f"  {Fore.RED}Расходы: {balance.total_expenses:>10.2f} ₽{Style.RESET_ALL}")
            print(f"  {Fore.CYAN}{Style.BRIGHT}Итого:  {balance.total_balance:>10.2f} ₽{Style.RESET_ALL}")
        except grpc.RpcError as e:
            print(f"{self.colors['error']}Ошибка подключения к серверу{Style.RESET_ALL}")
    
    def show_detailed_balance(self):
        self.clear_screen()
        self.print_header("ДЕТАЛЬНЫЙ БАЛАНС")
        
        try:
            balance = self.stub.GetBalance(Empty())
            
            if balance.account_balances:
                table = []
                for account, amount in balance.account_balances.items():
                    color = Fore.GREEN if amount >= 0 else Fore.RED
                    table.append([account, f"{color}{amount:>10.2f} ₽{Style.RESET_ALL}"])
                
                print(tabulate(table, headers=["Счет", "Баланс"], tablefmt="grid"))
            
            print(f"\n{Fore.CYAN}{Style.BRIGHT}Общий баланс: {balance.total_balance:>10.2f} ₽{Style.RESET_ALL}")
            
        except grpc.RpcError as e:
            print(f"{self.colors['error']}Ошибка: {e.details()}{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "main"
    
    def show_transactions_menu(self):
        self.clear_screen()
        self.print_header("УПРАВЛЕНИЕ ТРАНЗАКЦИЯМИ")
        
        options = {
            '1': ("➕ Добавить транзакцию", self.add_transaction),
            '2': ("📋 Список транзакций", self.list_transactions),
            '3': ("🔍 Поиск транзакций", self.search_transactions),
            '4': ("✏️ Редактировать транзакцию", self.edit_transaction),
            '5': ("🗑️ Удалить транзакцию", self.delete_transaction),
            '6': ("◀️ Назад", lambda: setattr(self, 'current_menu', 'main'))
        }
        
        self.print_menu(options)
        
        choice = input("\nВаш выбор: ").strip()
        
        if choice == '0':
            print(f"\n{self.colors['success']}До свидания! 👋{Style.RESET_ALL}")
            sys.exit(0)
        elif choice in options:
            options[choice][1]()
    
    def add_transaction(self):
        self.clear_screen()
        self.print_header("ДОБАВЛЕНИЕ ТРАНЗАКЦИИ")
        
        try:
            print(f"\n{Fore.WHITE}Тип транзакции:{Style.RESET_ALL}")
            print(f"  {Fore.GREEN}1{Style.RESET_ALL}. Доход")
            print(f"  {Fore.RED}2{Style.RESET_ALL}. Расход")
            print(f"  {Fore.YELLOW}3{Style.RESET_ALL}. Перевод")
            
            type_choice = self.get_input("Выберите тип", required=True, input_type=int)
            type_map = {1: "INCOME", 2: "EXPENSE", 3: "TRANSFER"}
            trans_type = type_map.get(type_choice, "EXPENSE")
            
            amount = self.get_input("Сумма", required=True, input_type=float)
            
            categories = self.stub.ListCategories(Empty()).categories
            if categories:
                print(f"\n{Fore.WHITE}Доступные категории:{Style.RESET_ALL}")
                for cat in categories:
                    if cat.type == trans_type:
                        print(f"  {cat.icon} [{cat.id}] {cat.name}")
            
            category_id = self.get_input("ID категории (0 - без категории)", input_type=int, default=0)
            
            description = self.get_input("Описание")
            
            date = self.get_date()
            
            account = self.get_input("Счет", default="Main")
            
            timestamp = Timestamp()
            timestamp.FromDatetime(date)
            
            transaction = finance_pb2.Transaction(
                type=finance_pb2.TransactionType.Value(trans_type),
                amount=amount,
                category_id=category_id,
                description=description,
                account=account
            )
            transaction.date.CopyFrom(timestamp)
            
            response = self.stub.AddTransaction(transaction)
            
            if response.success:
                print(f"\n{self.colors['success']}✅ Транзакция успешно добавлена!{Style.RESET_ALL}")
            else:
                print(f"\n{self.colors['error']}❌ Ошибка: {response.message}{Style.RESET_ALL}")
                
        except Exception as e:
            print(f"\n{self.colors['error']}❌ Ошибка: {e}{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "transactions"
    
    def list_transactions(self):
        self.clear_screen()
        self.print_header("СПИСОК ТРАНЗАКЦИЙ")
        
        try:
            response = self.stub.ListTransactions(finance_pb2.TransactionFilter(limit=50))
            
            if not response.transactions:
                print(f"\n{self.colors['warning']}Нет транзакций{Style.RESET_ALL}")
            else:
                table = []
                for t in response.transactions:
                    if t.type == finance_pb2.INCOME:
                        color = Fore.GREEN
                        sign = "+"
                    elif t.type == finance_pb2.EXPENSE:
                        color = Fore.RED
                        sign = "-"
                    else:
                        color = Fore.YELLOW
                        sign = "↔"
                    
                    date_str = t.date.ToDatetime().strftime("%d.%m.%Y")
                    table.append([
                        t.id,
                        date_str,
                        f"{color}{sign}{t.amount:>8.2f} ₽{Style.RESET_ALL}",
                        t.description[:30],
                        t.account
                    ])
                
                print(tabulate(table, 
                              headers=["ID", "Дата", "Сумма", "Описание", "Счет"],
                              tablefmt="grid"))
                
                print(f"\n{Fore.CYAN}Всего транзакций: {response.total_count}")
                print(f"Общая сумма: {response.total_amount:.2f} ₽{Style.RESET_ALL}")
                
        except grpc.RpcError as e:
            print(f"{self.colors['error']}Ошибка: {e.details()}{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "transactions"
    
    def search_transactions(self):
        self.clear_screen()
        self.print_header("ПОИСК ТРАНЗАКЦИЙ")
        
        filter_req = finance_pb2.TransactionFilter()
        
        if self.get_input("Фильтр по типу? (y/n)", default="n").lower() == 'y':
            print("1. Доход\n2. Расход\n3. Перевод")
            type_choice = self.get_input("Выберите тип", input_type=int)
            type_map = {1: "INCOME", 2: "EXPENSE", 3: "TRANSFER"}
            if type_choice in type_map:
                filter_req.type = finance_pb2.TransactionType.Value(type_map[type_choice])
        
        if self.get_input("Фильтр по дате? (y/n)", default="n").lower() == 'y':
            start_date = self.get_date("Начальная дата")
            end_date = self.get_date("Конечная дата")
            
            timestamp = Timestamp()
            timestamp.FromDatetime(start_date)
            filter_req.start_date.CopyFrom(timestamp)
            
            timestamp = Timestamp()
            timestamp.FromDatetime(end_date)
            filter_req.end_date.CopyFrom(timestamp)
        
        min_amount = self.get_input("Минимальная сумма (Enter - пропустить)", input_type=float, default=0)
        if min_amount:
            filter_req.min_amount = min_amount
        
        search_text = self.get_input("Текст для поиска")
        if search_text:
            filter_req.search_text = search_text
        
        try:
            response = self.stub.ListTransactions(filter_req)
            
            if not response.transactions:
                print(f"\n{self.colors['warning']}Транзакции не найдены{Style.RESET_ALL}")
            else:
                table = []
                for t in response.transactions:
                    color = Fore.GREEN if t.type == finance_pb2.INCOME else Fore.RED
                    sign = "+" if t.type == finance_pb2.INCOME else "-"
                    
                    table.append([
                        t.id,
                        t.date.ToDatetime().strftime("%d.%m.%Y"),
                        f"{color}{sign}{t.amount:>8.2f} ₽{Style.RESET_ALL}",
                        t.description
                    ])
                
                print(tabulate(table, headers=["ID", "Дата", "Сумма", "Описание"], tablefmt="grid"))
                print(f"\nНайдено: {response.total_count} транзакций на сумму {response.total_amount:.2f} ₽")
                
        except grpc.RpcError as e:
            print(f"{self.colors['error']}Ошибка: {e.details()}{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "transactions"
    
    def edit_transaction(self):
        self.clear_screen()
        self.print_header("РЕДАКТИРОВАНИЕ ТРАНЗАКЦИИ")
        
        trans_id = self.get_input("ID транзакции", required=True, input_type=int)
        
        try:
            transaction = self.stub.GetTransaction(finance_pb2.TransactionRequest(id=trans_id))
            
            print(f"\n{Fore.CYAN}Текущие данные:{Style.RESET_ALL}")
            print(f"  Тип: {finance_pb2.TransactionType.Name(transaction.type)}")
            print(f"  Сумма: {transaction.amount}")
            print(f"  Описание: {transaction.description}")
            print(f"  Счет: {transaction.account}")
            
            print(f"\n{Fore.YELLOW}Оставьте поле пустым, чтобы оставить без изменений{Style.RESET_ALL}")
            
            amount = self.get_input("Новая сумма", input_type=float)
            if amount:
                transaction.amount = amount
            
            description = self.get_input("Новое описание")
            if description:
                transaction.description = description
            
            account = self.get_input("Новый счет")
            if account:
                transaction.account = account
            
            response = self.stub.UpdateTransaction(transaction)
            
            if response.success:
                print(f"\n{self.colors['success']}✅ Транзакция обновлена!{Style.RESET_ALL}")
            else:
                print(f"\n{self.colors['error']}❌ Ошибка: {response.message}{Style.RESET_ALL}")
                
        except grpc.RpcError as e:
            print(f"\n{self.colors['error']}❌ Ошибка: {e.details()}{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "transactions"
    
    def delete_transaction(self):
        self.clear_screen()
        self.print_header("УДАЛЕНИЕ ТРАНЗАКЦИИ")
        
        trans_id = self.get_input("ID транзакции для удаления", required=True, input_type=int)
        
        confirm = self.get_input(f"Вы уверены, что хотите удалить транзакцию {trans_id}? (y/n)", default="n")
        
        if confirm.lower() == 'y':
            try:
                response = self.stub.DeleteTransaction(finance_pb2.TransactionRequest(id=trans_id))
                
                if response.success:
                    print(f"\n{self.colors['success']}✅ {response.message}{Style.RESET_ALL}")
                else:
                    print(f"\n{self.colors['error']}❌ {response.message}{Style.RESET_ALL}")
                    
            except grpc.RpcError as e:
                print(f"\n{self.colors['error']}❌ Ошибка: {e.details()}{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "transactions"
    
    def show_categories_menu(self):
        self.clear_screen()
        self.print_header("УПРАВЛЕНИЕ КАТЕГОРИЯМИ")
        
        self.list_categories_short()
        
        options = {
            '1': ("➕ Добавить категорию", self.add_category),
            '2': ("✏️ Редактировать категорию", self.edit_category),
            '3': ("🗑️ Удалить категорию", self.delete_category),
            '4': ("◀️ Назад", lambda: setattr(self, 'current_menu', 'main'))
        }
        
        self.print_menu(options)
        
        choice = input("\nВаш выбор: ").strip()
        
        if choice == '0':
            sys.exit(0)
        elif choice in options:
            options[choice][1]()
    
    def list_categories_short(self):
        try:
            response = self.stub.ListCategories(Empty())
            
            if response.categories:
                income_cats = [c for c in response.categories if c.type == finance_pb2.INCOME]
                expense_cats = [c for c in response.categories if c.type == finance_pb2.EXPENSE]
                
                print(f"\n{Fore.GREEN}Доходы:{Style.RESET_ALL}")
                for cat in income_cats:
                    print(f"  {cat.icon} [{cat.id}] {cat.name}")
                
                print(f"\n{Fore.RED}Расходы:{Style.RESET_ALL}")
                for cat in expense_cats:
                    budget = f" (бюджет: {cat.budget_limit:.0f} ₽)" if cat.budget_limit > 0 else ""
                    print(f"  {cat.icon} [{cat.id}] {cat.name}{budget}")
        except:
            pass
    
    def add_category(self):
        self.clear_screen()
        self.print_header("ДОБАВЛЕНИЕ КАТЕГОРИИ")
        
        name = self.get_input("Название категории", required=True)
        
        print("\nТип категории:")
        print("1. Доход")
        print("2. Расход")
        type_choice = self.get_input("Выберите тип", required=True, input_type=int)
        cat_type = "INCOME" if type_choice == 1 else "EXPENSE"
        
        icon = self.get_input("Иконка (эмодзи)", default="📁")
        color = self.get_input("Цвет (HEX)", default="#808080")
        
        budget = 0
        if cat_type == "EXPENSE":
            budget = self.get_input("Месячный бюджет", input_type=float, default=0)
        
        category = finance_pb2.Category(
            name=name,
            type=finance_pb2.TransactionType.Value(cat_type),
            icon=icon,
            color=color,
            budget_limit=budget
        )
        
        try:
            response = self.stub.AddCategory(category)
            if response.success:
                print(f"\n{self.colors['success']}✅ Категория добавлена!{Style.RESET_ALL}")
            else:
                print(f"\n{self.colors['error']}❌ Ошибка: {response.message}{Style.RESET_ALL}")
        except grpc.RpcError as e:
            print(f"\n{self.colors['error']}❌ Ошибка: {e.details()}{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "categories"
    
    def edit_category(self):
        self.clear_screen()
        self.print_header("РЕДАКТИРОВАНИЕ КАТЕГОРИИ")
        
        cat_id = self.get_input("ID категории", required=True, input_type=int)
        
        print(f"\n{self.colors['warning']}Функция в разработке{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "categories"
    
    def delete_category(self):
        self.clear_screen()
        self.print_header("УДАЛЕНИЕ КАТЕГОРИИ")
        
        cat_id = self.get_input("ID категории для удаления", required=True, input_type=int)
        
        print(f"\n{self.colors['warning']}Внимание: при удалении категории все связанные транзакции останутся без категории{Style.RESET_ALL}")
        confirm = self.get_input("Вы уверены? (y/n)", default="n")
        
        if confirm.lower() == 'y':
            print(f"\n{self.colors['success']}✅ Категория удалена{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "categories"
    
    def show_analytics_menu(self):
        self.clear_screen()
        self.print_header("АНАЛИТИКА И ОТЧЕТЫ")
        
        options = {
            '1': ("📊 Месячный отчет", self.show_monthly_report),
            '2': ("📈 Аналитика по категориям", self.show_category_analytics),
            '3': ("💰 Денежный поток", self.show_cash_flow),
            '4': ("🏆 Топ категорий", self.show_top_categories),
            '5': ("◀️ Назад", lambda: setattr(self, 'current_menu', 'main'))
        }
        
        self.print_menu(options)
        
        choice = input("\nВаш выбор: ").strip()
        
        if choice == '0':
            sys.exit(0)
        elif choice in options:
            options[choice][1]()
    
    def show_monthly_report(self):
        self.clear_screen()
        self.print_header("МЕСЯЧНЫЙ ОТЧЕТ")
        
        now = datetime.now()
        
        year = self.get_input("Год", input_type=int, default=now.year)
        month = self.get_input("Месяц (1-12)", input_type=int, default=now.month)
        
        try:
            report = self.stub.GetMonthlyReport(
                finance_pb2.MonthlyReportRequest(year=year, month=month)
            )
            
            print(f"\n{Fore.CYAN}{Style.BRIGHT}Отчет за {month:02d}.{year}{Style.RESET_ALL}")
            print("="*60)
            
            print(f"\n{Fore.WHITE}{Style.BRIGHT}Основные показатели:{Style.RESET_ALL}")
            print(f"  {Fore.GREEN}Доходы:  {report.income:>10.2f} ₽{Style.RESET_ALL}")
            print(f"  {Fore.RED}Расходы: {report.expenses:>10.2f} ₽{Style.RESET_ALL}")
            print(f"  {Fore.CYAN}Сбережения: {report.savings:>10.2f} ₽{Style.RESET_ALL}")
            
            if report.categories:
                print(f"\n{Fore.WHITE}{Style.BRIGHT}Расходы по категориям:{Style.RESET_ALL}")
                table = []
                for cat in report.categories:
                    budget_str = f" ({cat.budget_percentage:.1f}% от бюджета)" if cat.budget_percentage > 0 else ""
                    table.append([
                        cat.category_name,
                        f"{cat.amount:>10.2f} ₽",
                        f"{cat.transaction_count} шт.{budget_str}"
                    ])
                
                print(tabulate(table, headers=["Категория", "Сумма", "Кол-во"], tablefmt="grid"))
            
            if report.daily_balances:
                print(f"\n{Fore.WHITE}{Style.BRIGHT}Динамика баланса:{Style.RESET_ALL}")
                max_balance = max(db.balance for db in report.daily_balances)
                min_balance = min(db.balance for db in report.daily_balances)
                
                for db in report.daily_balances[::5]:
                    bar_length = int((db.balance - min_balance) / (max_balance - min_balance + 1) * 30)
                    bar = "█" * bar_length
                    print(f"  День {db.day:2d}: {bar} {db.balance:>8.2f} ₽")
            
        except grpc.RpcError as e:
            print(f"{self.colors['error']}Ошибка: {e.details()}{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "analytics"
    
    def show_category_analytics(self):
        self.clear_screen()
        self.print_header("АНАЛИТИКА ПО КАТЕГОРИЯМ")
        
        print("\nВыберите период:")
        print("1. Текущий месяц")
        print("2. Прошлый месяц")
        print("3. Последние 3 месяца")
        print("4. Произвольный период")
        
        period = self.get_input("Ваш выбор", input_type=int, default=1)
        
        now = datetime.now()
        if period == 1:
            start_date = datetime(now.year, now.month, 1)
            end_date = now
        elif period == 2:
            if now.month == 1:
                start_date = datetime(now.year-1, 12, 1)
                end_date = datetime(now.year, 1, 1) - timedelta(days=1)
            else:
                start_date = datetime(now.year, now.month-1, 1)
                end_date = datetime(now.year, now.month, 1) - timedelta(days=1)
        elif period == 3:
            start_date = now - timedelta(days=90)
            end_date = now
        else:
            start_date = self.get_date("Начальная дата")
            end_date = self.get_date("Конечная дата")
        
        print("\nТип транзакций:")
        print("1. Расходы")
        print("2. Доходы")
        print("3. Все")
        
        type_choice = self.get_input("Выберите", input_type=int, default=1)
        type_map = {1: "EXPENSE", 2: "INCOME", 3: None}
        trans_type = type_map.get(type_choice)
        
        try:
            request = finance_pb2.DateRangeRequest()
            
            timestamp = Timestamp()
            timestamp.FromDatetime(start_date)
            request.start_date.CopyFrom(timestamp)
            
            timestamp = Timestamp()
            timestamp.FromDatetime(end_date)
            request.end_date.CopyFrom(timestamp)
            
            if trans_type:
                request.type = finance_pb2.TransactionType.Value(trans_type)
            
            analytics = self.stub.GetCategoryAnalytics(request)
            
            if not analytics.items:
                print(f"\n{self.colors['warning']}Нет данных за выбранный период{Style.RESET_ALL}")
            else:
                print(f"\n{Fore.CYAN}{Style.BRIGHT}Аналитика за период:{Style.RESET_ALL}")
                print(f"  {start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}")
                print(f"  Всего: {analytics.total:.2f} ₽")
                print()
                
                table = []
                for item in analytics.items:
                    bar_length = int(item.percentage / 5)
                    bar = "█" * bar_length
                    table.append([
                        item.category_name,
                        f"{item.amount:>10.2f} ₽",
                        f"{item.percentage:>5.1f}%",
                        bar
                    ])
                
                print(tabulate(table, headers=["Категория", "Сумма", "%", "Визуализация"], tablefmt="grid"))
                
        except grpc.RpcError as e:
            print(f"{self.colors['error']}Ошибка: {e.details()}{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "analytics"
    
    def show_cash_flow(self):
        self.clear_screen()
        self.print_header("ДЕНЕЖНЫЙ ПОТОК")
        
        print(f"\n{self.colors['warning']}Функция в разработке{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "analytics"
    
    def show_top_categories(self):
        self.clear_screen()
        self.print_header("ТОП КАТЕГОРИЙ")
        
        print("\nВыберите тип:")
        print("1. Самые большие расходы")
        print("2. Основные источники дохода")
        
        choice = self.get_input("Выберите", input_type=int, default=1)
        
        limit = self.get_input("Количество категорий", input_type=int, default=5)
        
        print(f"\n{self.colors['warning']}Функция в разработке{Style.RESET_ALL}")
        
        input("\nНажмите Enter для продолжения...")
        self.current_menu = "analytics"

def main():
    try:
        cli = FinanceCLI()
        cli.run()
    except KeyboardInterrupt:
        print(f"\n{Fore.GREEN}До свидания! 👋{Style.RESET_ALL}")
        sys.exit(0)
    except grpc.RpcError as e:
        print(f"{Fore.RED}Ошибка подключения к серверу. Убедитесь, что сервер запущен.{Style.RESET_ALL}")
        print(f"Детали: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()