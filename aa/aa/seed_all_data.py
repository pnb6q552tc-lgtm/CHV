"""
Скрипт для добавления всех тестовых данных
Запуск: python seed_all_data.py
"""
from datetime import datetime, timedelta
from app.database import SessionLocal
from app import models

def seed_all_data():
    db = SessionLocal()
    
    try:
        # Проверяем, есть ли уже данные
        existing_employees = db.query(models.Employee).count()
        if existing_employees > 0:
            print("Данные уже существуют. Пропускаем seed.")
            return
        
        # 1. Сотрудники (расширенные)
        employee1 = models.Employee(
            full_name="Иванов Иван Иванович",
            position="Производственный рабочий",
            phone="+7 (999) 123-45-67",
            email="ivanov@example.com",
            hire_date=datetime.now() - timedelta(days=365),
            monthly_salary=50000.0,
            is_active="да"
        )
        db.add(employee1)
        db.flush()
        
        employee2 = models.Employee(
            full_name="Петрова Мария Сергеевна",
            position="Бухгалтер",
            phone="+7 (999) 234-56-78",
            email="petrova@example.com",
            hire_date=datetime.now() - timedelta(days=180),
            monthly_salary=45000.0,
            is_active="да"
        )
        db.add(employee2)
        db.flush()
        
        # 2. Смены (5 смен)
        shifts_data = [
            {"employee_id": employee1.id, "date": datetime.now() - timedelta(days=5), "start_time": "08:00", "end_time": "16:00", "type": "production"},
            {"employee_id": employee1.id, "date": datetime.now() - timedelta(days=4), "start_time": "08:00", "end_time": "16:00", "type": "production"},
            {"employee_id": employee1.id, "date": datetime.now() - timedelta(days=3), "start_time": "08:00", "end_time": "16:00", "type": "packing"},
            {"employee_id": employee2.id, "date": datetime.now() - timedelta(days=2), "start_time": "09:00", "end_time": "18:00", "type": "production"},
            {"employee_id": employee1.id, "date": datetime.now() - timedelta(days=1), "start_time": "08:00", "end_time": "16:00", "type": "delivery"},
        ]
        
        for shift_data in shifts_data:
            shift = models.Shift(**shift_data)
            db.add(shift)
        
        # 3. Сырьё (3 вида)
        ingredient1 = models.Ingredient(
            name="Говядина",
            unit="кг",
            current_stock=50.0,
            min_stock=20.0,
            price_per_unit=450.0
        )
        db.add(ingredient1)
        db.flush()
        
        ingredient2 = models.Ingredient(
            name="Специи (смесь)",
            unit="кг",
            current_stock=5.0,
            min_stock=2.0,
            price_per_unit=800.0
        )
        db.add(ingredient2)
        db.flush()
        
        ingredient3 = models.Ingredient(
            name="Упаковка (пакет)",
            unit="шт",
            current_stock=1000.0,
            min_stock=500.0,
            price_per_unit=2.5
        )
        db.add(ingredient3)
        db.flush()
        
        # 4. Получаем товары (если есть)
        products = db.query(models.Product).limit(2).all()
        if not products:
            print("⚠️  Нет товаров в БД. Создайте товары перед созданием партий.")
        else:
            # 5. Партии (2 партии с датами годности)
            batch1 = models.Batch(
                batch_number="BATCH-2024-001",
                product_id=products[0].id if products else 1,
                production_date=datetime.now() - timedelta(days=10),
                expiry_date=datetime.now() + timedelta(days=20),
                quantity=100
            )
            db.add(batch1)
            db.flush()
            
            batch2 = models.Batch(
                batch_number="BATCH-2024-002",
                product_id=products[0].id if products else 1,
                production_date=datetime.now() - timedelta(days=5),
                expiry_date=datetime.now() + timedelta(days=25),
                quantity=150
            )
            db.add(batch2)
            db.flush()
            
            # Связь партий с сырьём
            batch_ingredient1 = models.BatchIngredient(
                batch_id=batch1.id,
                ingredient_id=ingredient1.id,
                quantity=10.0
            )
            db.add(batch_ingredient1)
            
            batch_ingredient2 = models.BatchIngredient(
                batch_id=batch1.id,
                ingredient_id=ingredient2.id,
                quantity=0.5
            )
            db.add(batch_ingredient2)
        
        # 6. Банковские транзакции (10 операций - имитация)
        bank_transactions = []
        for i in range(10):
            is_income = i % 3 == 0
            amount = 50000 + (i * 1000) if is_income else -(10000 + (i * 500))
            
            bank_tx = models.BankTransaction(
                bank_id=f"ALPHA_{i+1}_{int(datetime.now().timestamp())}",
                date=datetime.now() - timedelta(days=10-i),
                amount=amount,
                description=f"Банковская операция #{i+1}",
                counterparty=f"Контрагент {i+1}"
            )
            db.add(bank_tx)
            bank_transactions.append(bank_tx)
        
        db.flush()
        
        # Создаём связанные транзакции
        for bank_tx in bank_transactions:
            transaction = models.Transaction(
                date=bank_tx.date,
                amount=bank_tx.amount,
                type="bank_transfer",
                category="Альфа-Банк",
                description=bank_tx.description
            )
            db.add(transaction)
            db.flush()
            bank_tx.transaction_id = transaction.id
        
        db.commit()
        print("✅ Seed-данные успешно добавлены:")
        print("   - 2 сотрудника (с расширенными данными)")
        print("   - 5 смен")
        print("   - 3 вида сырья")
        print("   - 2 партии (если есть товары)")
        print("   - 10 банковских операций")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Ошибка при добавлении seed-данных: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed_all_data()



