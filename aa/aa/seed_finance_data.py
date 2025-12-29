"""
Скрипт для добавления тестовых финансовых данных
Запуск: python seed_finance_data.py
"""
from datetime import datetime, timedelta
from app.database import SessionLocal
from app import models

def seed_finance_data():
    db = SessionLocal()
    
    try:
        # Проверяем, есть ли уже данные
        existing_transactions = db.query(models.Transaction).count()
        if existing_transactions > 0:
            print("Финансовые данные уже существуют. Пропускаем seed.")
            return
        
        # Получаем первого клиента (если есть)
        client = db.query(models.Client).first()
        client_id = client.id if client else None
        
        # Получаем первый заказ (если есть)
        order = db.query(models.Order).first()
        order_id = order.id if order else None
        
        # 1. Создаём сотрудников
        employee1 = models.Employee(
            full_name="Иванов Иван Иванович",
            position="Производственный рабочий",
            monthly_salary=50000.0,
            is_active="да"
        )
        db.add(employee1)
        db.flush()
        
        employee2 = models.Employee(
            full_name="Петрова Мария Сергеевна",
            position="Бухгалтер",
            monthly_salary=45000.0,
            is_active="да"
        )
        db.add(employee2)
        db.flush()
        
        # 2. Создаём 3 расхода
        expenses = [
            models.Transaction(
                date=datetime.now() - timedelta(days=10),
                amount=-15000.0,
                type="expense",
                category="Закупка сырья",
                description="Закупка мяса для производства"
            ),
            models.Transaction(
                date=datetime.now() - timedelta(days=5),
                amount=-5000.0,
                type="expense",
                category="Упаковка",
                description="Закупка упаковочных материалов"
            ),
            models.Transaction(
                date=datetime.now() - timedelta(days=2),
                amount=-20000.0,
                type="expense",
                category="Аренда",
                description="Аренда производственного помещения"
            )
        ]
        for expense in expenses:
            db.add(expense)
        
        # 3. Создаём 2 дохода от заказов
        if order_id:
            income1 = models.Transaction(
                date=datetime.now() - timedelta(days=7),
                amount=order.total_amount if order else 50000.0,
                type="sale",
                category="Продажа",
                description=f"Оплата заказа #{order_id}",
                linked_order_id=order_id
            )
            db.add(income1)
        
        # Второй доход (если есть второй заказ)
        order2 = db.query(models.Order).offset(1).first()
        if order2:
            income2 = models.Transaction(
                date=datetime.now() - timedelta(days=3),
                amount=order2.total_amount,
                type="sale",
                category="Продажа",
                description=f"Оплата заказа #{order2.id}",
                linked_order_id=order2.id
            )
            db.add(income2)
        else:
            # Создаём фиктивный доход
            income2 = models.Transaction(
                date=datetime.now() - timedelta(days=3),
                amount=35000.0,
                type="sale",
                category="Продажа",
                description="Оплата заказа #2"
            )
            db.add(income2)
        
        # 4. Создаём 1 долг
        debt = models.Debt(
            counterparty="ООО Поставщик Мяса" if not client else client.name,
            counterparty_id=client_id,
            amount=25000.0,
            direction="we_owe",
            due_date=datetime.now() + timedelta(days=30),
            status="open",
            description="Долг за поставку сырья"
        )
        db.add(debt)
        db.flush()
        
        # 5. Создаём 2 зарплаты
        salary1 = models.SalaryPayment(
            employee_id=employee1.id,
            amount=50000.0,
            period_start=datetime.now() - timedelta(days=30),
            period_end=datetime.now(),
            paid_at=datetime.now() - timedelta(days=1)
        )
        db.add(salary1)
        
        salary2 = models.SalaryPayment(
            employee_id=employee2.id,
            amount=45000.0,
            period_start=datetime.now() - timedelta(days=30),
            period_end=datetime.now(),
            paid_at=datetime.now() - timedelta(days=1)
        )
        db.add(salary2)
        
        # Создаём транзакции для зарплат (автоматически через API, но для seed создадим вручную)
        salary_transaction1 = models.Transaction(
            date=datetime.now() - timedelta(days=1),
            amount=-50000.0,
            type="salary",
            category="Зарплата",
            description=f"Зарплата: {employee1.full_name}"
        )
        db.add(salary_transaction1)
        
        salary_transaction2 = models.Transaction(
            date=datetime.now() - timedelta(days=1),
            amount=-45000.0,
            type="salary",
            category="Зарплата",
            description=f"Зарплата: {employee2.full_name}"
        )
        db.add(salary_transaction2)
        
        db.commit()
        print("✅ Seed-данные успешно добавлены:")
        print("   - 3 расхода")
        print("   - 2 дохода от заказов")
        print("   - 1 долг")
        print("   - 2 сотрудника")
        print("   - 2 зарплаты")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Ошибка при добавлении seed-данных: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed_finance_data()



