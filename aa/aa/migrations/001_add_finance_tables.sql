-- Миграция для добавления финансовых таблиц
-- Выполнить: sqlite3 crm.db < migrations/001_add_finance_tables.sql

-- Таблица транзакций
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    amount REAL NOT NULL,
    type VARCHAR(20) NOT NULL,
    category VARCHAR(100) NOT NULL,
    description TEXT,
    linked_order_id INTEGER,
    linked_debt_id INTEGER,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (linked_order_id) REFERENCES orders(id),
    FOREIGN KEY (linked_debt_id) REFERENCES debts(id)
);

-- Таблица долгов
CREATE TABLE IF NOT EXISTS debts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    counterparty VARCHAR(200) NOT NULL,
    counterparty_id INTEGER,
    amount REAL NOT NULL,
    direction VARCHAR(20) NOT NULL,
    due_date DATETIME,
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    paid_amount REAL NOT NULL DEFAULT 0.0,
    description TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (counterparty_id) REFERENCES clients(id)
);

-- Таблица сотрудников
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name VARCHAR(200) NOT NULL,
    position VARCHAR(100) NOT NULL,
    hourly_rate REAL,
    monthly_salary REAL,
    is_active VARCHAR(10) NOT NULL DEFAULT 'да',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Таблица выплат зарплат
CREATE TABLE IF NOT EXISTS salary_payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER NOT NULL,
    amount REAL NOT NULL,
    period_start DATETIME NOT NULL,
    period_end DATETIME NOT NULL,
    paid_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employee_id) REFERENCES employees(id)
);

-- Индексы для оптимизации запросов
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);
CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(type);
CREATE INDEX IF NOT EXISTS idx_transactions_linked_order ON transactions(linked_order_id);
CREATE INDEX IF NOT EXISTS idx_debts_direction ON debts(direction);
CREATE INDEX IF NOT EXISTS idx_debts_status ON debts(status);
CREATE INDEX IF NOT EXISTS idx_salary_payments_employee ON salary_payments(employee_id);
CREATE INDEX IF NOT EXISTS idx_salary_payments_paid_at ON salary_payments(paid_at);



