from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
from app.database import Base


class ClientType(enum.Enum):
    WHOLESALE = "оптовик"
    RETAIL = "розница"
    ONLINE = "интернет-магазин"


class OrderStatus(enum.Enum):
    PROCESSING = "в обработке"
    PRODUCED = "произведён"
    SHIPPED = "отгружен"
    PAID = "оплачен"


class Client(Base):
    __tablename__ = "clients"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, comment="ФИО или название компании")
    inn = Column(String(12), unique=True, nullable=True, comment="ИНН")
    phone = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)
    client_type = Column(String(20), nullable=False, comment="Тип клиента")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Связи
    orders = relationship("Order", back_populates="client", cascade="all, delete-orphan")
    interactions = relationship("Interaction", back_populates="client", cascade="all, delete-orphan")


class ProductCategory(Base):
    __tablename__ = "product_categories"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, comment="Название категории")
    description = Column(Text, nullable=True)
    
    # Связи
    products = relationship("Product", back_populates="category")


class Product(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    article = Column(String(50), unique=True, nullable=False, comment="Артикул")
    name = Column(String(200), nullable=False, comment="Название товара")
    category_id = Column(Integer, ForeignKey("product_categories.id"), nullable=False)
    weight_per_unit = Column(Float, nullable=False, comment="Вес за единицу (г)")
    price_wholesale = Column(Float, nullable=False, comment="Цена оптовая (руб)")
    price_retail = Column(Float, nullable=False, comment="Цена розничная (руб)")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Связи
    category = relationship("ProductCategory", back_populates="products")
    order_items = relationship("OrderItem", back_populates="product")


class Order(Base):
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    order_date = Column(DateTime, nullable=False, server_default=func.now())
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    status = Column(String(20), nullable=False, default=OrderStatus.PROCESSING.value)
    total_amount = Column(Float, nullable=False, default=0.0, comment="Общая сумма заказа")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Связи
    client = relationship("Client", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False, comment="Количество")
    unit_price = Column(Float, nullable=False, comment="Цена за единицу на момент заказа")
    total_price = Column(Float, nullable=False, comment="Общая стоимость позиции")
    
    # Связи
    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")


class Interaction(Base):
    __tablename__ = "interactions"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    interaction_type = Column(String(50), nullable=False, comment="Тип: звонок, встреча, комментарий")
    interaction_date = Column(DateTime, nullable=False, server_default=func.now())
    description = Column(Text, nullable=False, comment="Описание взаимодействия")
    created_at = Column(DateTime, server_default=func.now())
    
    # Связи
    client = relationship("Client", back_populates="interactions")


# Финансовые модели
class TransactionType(enum.Enum):
    SALE = "sale"  # Продажа
    EXPENSE = "expense"  # Расход
    SALARY = "salary"  # Зарплата
    DEBT_REPAYMENT = "debt_repayment"  # Погашение долга
    DEBT_RECEIVED = "debt_received"  # Получение долга
    BANK_TRANSFER = "bank_transfer"  # Банковский перевод
    OTHER = "other"  # Прочее


class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, nullable=False, server_default=func.now(), comment="Дата операции")
    amount = Column(Float, nullable=False, comment="Сумма (отрицательная для расходов)")
    type = Column(String(20), nullable=False, comment="Тип операции")
    category = Column(String(100), nullable=False, comment="Категория")
    description = Column(Text, nullable=True)
    linked_order_id = Column(Integer, ForeignKey("orders.id", ondelete="SET NULL"), nullable=True, comment="Связанный заказ")
    linked_debt_id = Column(Integer, ForeignKey("debts.id", ondelete="SET NULL"), nullable=True, comment="Связанный долг")
    created_at = Column(DateTime, server_default=func.now())
    
    # Связи
    linked_order = relationship("Order", foreign_keys=[linked_order_id])
    linked_debt = relationship("Debt", foreign_keys=[linked_debt_id])


class DebtDirection(enum.Enum):
    OWED_TO_US = "owed_to_us"  # Нам должны
    WE_OWE = "we_owe"  # Мы должны


class DebtStatus(enum.Enum):
    OPEN = "open"  # Открыт
    PARTIALLY_PAID = "partially_paid"  # Частично оплачен
    CLOSED = "closed"  # Закрыт


class Debt(Base):
    __tablename__ = "debts"
    
    id = Column(Integer, primary_key=True, index=True)
    counterparty = Column(String(200), nullable=False, comment="Контрагент (клиент/поставщик)")
    counterparty_id = Column(Integer, ForeignKey("clients.id"), nullable=True, comment="ID клиента, если есть")
    amount = Column(Float, nullable=False, comment="Сумма долга")
    direction = Column(String(20), nullable=False, comment="Направление: owed_to_us / we_owe")
    due_date = Column(DateTime, nullable=True, comment="Срок погашения")
    status = Column(String(20), nullable=False, default=DebtStatus.OPEN.value, comment="Статус")
    paid_amount = Column(Float, nullable=False, default=0.0, comment="Оплаченная сумма")
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Связи
    client = relationship("Client", foreign_keys=[counterparty_id])
    transactions = relationship("Transaction", foreign_keys=[Transaction.linked_debt_id])


class Employee(Base):
    __tablename__ = "employees"
    
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(200), nullable=False, comment="ФИО")
    position = Column(String(100), nullable=False, comment="Должность")
    phone = Column(String(20), nullable=True, comment="Телефон")
    email = Column(String(100), nullable=True, comment="Email")
    hire_date = Column(DateTime, nullable=True, comment="Дата найма")
    hourly_rate = Column(Float, nullable=True, comment="Почасовая ставка")
    monthly_salary = Column(Float, nullable=True, comment="Месячная зарплата")
    is_active = Column(String(10), nullable=False, default="да", comment="Активен")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Связи
    salary_payments = relationship("SalaryPayment", back_populates="employee", cascade="all, delete-orphan")
    shifts = relationship("Shift", back_populates="employee", cascade="all, delete-orphan")


class SalaryPayment(Base):
    __tablename__ = "salary_payments"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    amount = Column(Float, nullable=False, comment="Сумма выплаты")
    period_start = Column(DateTime, nullable=False, comment="Начало периода")
    period_end = Column(DateTime, nullable=False, comment="Конец периода")
    paid_at = Column(DateTime, nullable=False, server_default=func.now(), comment="Дата выплаты")
    created_at = Column(DateTime, server_default=func.now())
    
    # Связи
    employee = relationship("Employee", back_populates="salary_payments")


# Модуль сотрудников и смен
class ShiftType(enum.Enum):
    PRODUCTION = "production"  # Производство
    PACKING = "packing"  # Упаковка
    DELIVERY = "delivery"  # Доставка


class Shift(Base):
    __tablename__ = "shifts"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    date = Column(DateTime, nullable=False, comment="Дата смены")
    start_time = Column(String(10), nullable=False, comment="Время начала (HH:MM)")
    end_time = Column(String(10), nullable=False, comment="Время окончания (HH:MM)")
    type = Column(String(20), nullable=False, comment="Тип смены")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Связи
    employee = relationship("Employee", back_populates="shifts")


class ShiftTemplate(Base):
    __tablename__ = "shift_templates"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=True, comment="ID сотрудника (null = для всех)")
    day_of_week = Column(Integer, nullable=False, comment="День недели (0=Пн, 6=Вс)")
    start_time = Column(String(10), nullable=False, comment="Время начала")
    end_time = Column(String(10), nullable=False, comment="Время окончания")
    type = Column(String(20), nullable=False, comment="Тип смены")
    is_active = Column(String(10), nullable=False, default="да")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


# Модуль учёта сырья
class Ingredient(Base):
    __tablename__ = "ingredients"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, unique=True, comment="Название сырья")
    unit = Column(String(20), nullable=False, comment="Единица измерения (кг, л, шт)")
    current_stock = Column(Float, nullable=False, default=0.0, comment="Текущий остаток")
    min_stock = Column(Float, nullable=False, default=0.0, comment="Минимальный остаток")
    price_per_unit = Column(Float, nullable=True, comment="Цена за единицу")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Связи
    stock_movements = relationship("StockMovement", back_populates="ingredient", cascade="all, delete-orphan")
    batch_ingredients = relationship("BatchIngredient", back_populates="ingredient")


class StockMovementType(enum.Enum):
    INCOME = "income"  # Приход
    OUTGO = "outgo"  # Списание
    ADJUSTMENT = "adjustment"  # Корректировка


class StockMovement(Base):
    __tablename__ = "stock_movements"
    
    id = Column(Integer, primary_key=True, index=True)
    ingredient_id = Column(Integer, ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False)
    movement_type = Column(String(20), nullable=False, comment="Тип движения")
    quantity = Column(Float, nullable=False, comment="Количество")
    linked_order_id = Column(Integer, ForeignKey("orders.id", ondelete="SET NULL"), nullable=True, comment="Связанный заказ")
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    
    # Связи
    ingredient = relationship("Ingredient", back_populates="stock_movements")
    linked_order = relationship("Order", foreign_keys=[linked_order_id])


# Модуль партий и сроков годности
class Batch(Base):
    __tablename__ = "batches"
    
    id = Column(Integer, primary_key=True, index=True)
    batch_number = Column(String(50), nullable=False, unique=True, comment="Номер партии")
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    production_date = Column(DateTime, nullable=False, comment="Дата производства")
    expiry_date = Column(DateTime, nullable=False, comment="Срок годности")
    quantity = Column(Integer, nullable=False, comment="Количество единиц")
    linked_order_id = Column(Integer, ForeignKey("orders.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    
    # Связи
    product = relationship("Product")
    linked_order = relationship("Order", foreign_keys=[linked_order_id])
    batch_ingredients = relationship("BatchIngredient", back_populates="batch", cascade="all, delete-orphan")


class BatchIngredient(Base):
    __tablename__ = "batch_ingredients"
    
    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("batches.id", ondelete="CASCADE"), nullable=False)
    ingredient_id = Column(Integer, ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False)
    quantity = Column(Float, nullable=False, comment="Количество использованного сырья")
    created_at = Column(DateTime, server_default=func.now())
    
    # Связи
    batch = relationship("Batch", back_populates="batch_ingredients")
    ingredient = relationship("Ingredient", back_populates="batch_ingredients")


# Банковские транзакции
class BankTransaction(Base):
    __tablename__ = "bank_transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(String(100), nullable=False, unique=True, comment="ID операции в банке")
    date = Column(DateTime, nullable=False, comment="Дата операции")
    amount = Column(Float, nullable=False, comment="Сумма")
    description = Column(Text, nullable=True, comment="Описание")
    counterparty = Column(String(200), nullable=True, comment="Контрагент")
    transaction_id = Column(Integer, ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True, comment="Связанная транзакция")
    synced_at = Column(DateTime, nullable=False, server_default=func.now(), comment="Дата синхронизации")
    created_at = Column(DateTime, server_default=func.now())
    
    # Связи
    transaction = relationship("Transaction", foreign_keys=[transaction_id])

