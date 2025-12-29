from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List


# Клиенты
class ClientBase(BaseModel):
    name: str
    inn: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    client_type: str


class ClientCreate(ClientBase):
    pass


class ClientUpdate(BaseModel):
    name: Optional[str] = None
    inn: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    client_type: Optional[str] = None


class Client(ClientBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Категории товаров
class ProductCategoryBase(BaseModel):
    name: str
    description: Optional[str] = None


class ProductCategoryCreate(ProductCategoryBase):
    pass


class ProductCategory(ProductCategoryBase):
    id: int
    
    class Config:
        from_attributes = True


# Товары
class ProductBase(BaseModel):
    article: str
    name: str
    category_id: int
    weight_per_unit: float
    price_wholesale: float
    price_retail: float


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    article: Optional[str] = None
    name: Optional[str] = None
    category_id: Optional[int] = None
    weight_per_unit: Optional[float] = None
    price_wholesale: Optional[float] = None
    price_retail: Optional[float] = None


class Product(ProductBase):
    id: int
    created_at: datetime
    updated_at: datetime
    category: Optional[ProductCategory] = None
    
    class Config:
        from_attributes = True


# Позиции заказа
class OrderItemBase(BaseModel):
    product_id: int
    quantity: int
    unit_price: float
    total_price: float


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int


class OrderItem(OrderItemBase):
    id: int
    order_id: int
    product: Optional[Product] = None
    
    class Config:
        from_attributes = True


# Заказы
class OrderBase(BaseModel):
    client_id: int
    status: str
    notes: Optional[str] = None


class OrderCreate(BaseModel):
    client_id: int
    status: str = "в обработке"
    notes: Optional[str] = None
    items: List[OrderItemCreate]


class OrderUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None


class Order(OrderBase):
    id: int
    order_date: datetime
    total_amount: float
    created_at: datetime
    updated_at: datetime
    client: Optional[Client] = None
    items: List[OrderItem] = []
    
    class Config:
        from_attributes = True


# Взаимодействия
class InteractionBase(BaseModel):
    client_id: int
    interaction_type: str
    interaction_date: datetime
    description: str


class InteractionCreate(BaseModel):
    client_id: int
    interaction_type: str
    interaction_date: Optional[datetime] = None
    description: str


class Interaction(InteractionBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# Аналитика
class TopClient(BaseModel):
    client_id: int
    client_name: str
    total_orders: int
    total_amount: float


class OrderStats(BaseModel):
    date: str
    orders_count: int
    total_amount: float


# Финансовые схемы
class TransactionBase(BaseModel):
    date: datetime
    amount: float
    type: str
    category: str
    description: Optional[str] = None
    linked_order_id: Optional[int] = None
    linked_debt_id: Optional[int] = None


class TransactionCreate(BaseModel):
    date: Optional[datetime] = None
    amount: float
    type: str
    category: str
    description: Optional[str] = None
    linked_order_id: Optional[int] = None
    linked_debt_id: Optional[int] = None


class Transaction(TransactionBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class DebtBase(BaseModel):
    counterparty: str
    counterparty_id: Optional[int] = None
    amount: float
    direction: str
    due_date: Optional[datetime] = None
    status: str = "open"
    description: Optional[str] = None


class DebtCreate(DebtBase):
    pass


class DebtUpdate(BaseModel):
    counterparty: Optional[str] = None
    counterparty_id: Optional[int] = None
    amount: Optional[float] = None
    direction: Optional[str] = None
    due_date: Optional[datetime] = None
    status: Optional[str] = None
    paid_amount: Optional[float] = None
    description: Optional[str] = None


class Debt(DebtBase):
    id: int
    paid_amount: float
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class EmployeeBase(BaseModel):
    full_name: str
    position: str
    phone: Optional[str] = None
    email: Optional[str] = None
    hire_date: Optional[datetime] = None
    hourly_rate: Optional[float] = None
    monthly_salary: Optional[float] = None
    is_active: str = "да"


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = None
    position: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    hire_date: Optional[datetime] = None
    hourly_rate: Optional[float] = None
    monthly_salary: Optional[float] = None
    is_active: Optional[str] = None


class Employee(EmployeeBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class SalaryPaymentBase(BaseModel):
    employee_id: int
    amount: float
    period_start: datetime
    period_end: datetime
    paid_at: Optional[datetime] = None


class SalaryPaymentCreate(SalaryPaymentBase):
    pass


class SalaryPayment(SalaryPaymentBase):
    id: int
    created_at: datetime
    employee: Optional[Employee] = None
    
    class Config:
        from_attributes = True


# Финансовая аналитика
class FinanceOverview(BaseModel):
    total_income: float
    total_expenses: float
    balance: float
    period_start: str
    period_end: str


class CashFlowData(BaseModel):
    week: str
    income: float
    expenses: float


class ShiftBase(BaseModel):
    employee_id: int
    date: datetime
    start_time: str
    end_time: str
    type: str


class ShiftCreate(ShiftBase):
    pass


class Shift(ShiftBase):
    id: int
    created_at: datetime
    updated_at: datetime
    employee: Optional[Employee] = None
    
    class Config:
        from_attributes = True


class ShiftTemplateBase(BaseModel):
    employee_id: Optional[int] = None
    day_of_week: int
    start_time: str
    end_time: str
    type: str
    is_active: str = "да"


class ShiftTemplateCreate(ShiftTemplateBase):
    pass


class ShiftTemplate(ShiftTemplateBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Сырьё и остатки
class IngredientBase(BaseModel):
    name: str
    unit: str
    current_stock: float = 0.0
    min_stock: float = 0.0
    price_per_unit: Optional[float] = None


class IngredientCreate(IngredientBase):
    pass


class IngredientUpdate(BaseModel):
    name: Optional[str] = None
    unit: Optional[str] = None
    current_stock: Optional[float] = None
    min_stock: Optional[float] = None
    price_per_unit: Optional[float] = None


class Ingredient(IngredientBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class StockMovementBase(BaseModel):
    ingredient_id: int
    movement_type: str
    quantity: float
    linked_order_id: Optional[int] = None
    description: Optional[str] = None


class StockMovementCreate(StockMovementBase):
    pass


class StockMovement(StockMovementBase):
    id: int
    created_at: datetime
    ingredient: Optional[Ingredient] = None
    
    class Config:
        from_attributes = True


# Партии и сроки годности
class BatchBase(BaseModel):
    batch_number: str
    product_id: int
    production_date: datetime
    expiry_date: datetime
    quantity: int
    linked_order_id: Optional[int] = None


class BatchCreate(BatchBase):
    pass


class Batch(BatchBase):
    id: int
    created_at: datetime
    product: Optional[Product] = None
    
    class Config:
        from_attributes = True


class BatchIngredientBase(BaseModel):
    batch_id: int
    ingredient_id: int
    quantity: float


class BatchIngredientCreate(BatchIngredientBase):
    pass


class BatchIngredient(BatchIngredientBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# Банковские транзакции
class BankTransactionBase(BaseModel):
    bank_id: str
    date: datetime
    amount: float
    description: Optional[str] = None
    counterparty: Optional[str] = None


class BankTransactionCreate(BankTransactionBase):
    pass


class BankTransaction(BankTransactionBase):
    id: int
    transaction_id: Optional[int] = None
    synced_at: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True


# Калькулятор себестоимости
class CostCalculation(BaseModel):
    product_id: int
    batch_id: Optional[int] = None
    ingredient_costs: float
    labor_costs: float
    overhead_costs: float
    total_cost: float
    cost_per_unit: float


# Отчётность
class RosPotrebReport(BaseModel):
    period_start: str
    period_end: str
    total_production: int
    products_by_sku: List[dict]
    total_revenue: float
