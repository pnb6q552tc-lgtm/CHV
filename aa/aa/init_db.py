"""
Скрипт инициализации базы данных с тестовыми данными
"""
from app.database import engine, Base, SessionLocal
from app.models import Client, ProductCategory, Product, Order, OrderItem, Interaction
from datetime import datetime, timedelta

# Создание таблиц
Base.metadata.create_all(bind=engine)

db = SessionLocal()

try:
    # Очистка существующих данных (опционально)
    db.query(OrderItem).delete()
    db.query(Order).delete()
    db.query(Interaction).delete()
    db.query(Product).delete()
    db.query(ProductCategory).delete()
    db.query(Client).delete()
    db.commit()
    
    print("Создание тестовых данных...")
    
    # 1. Создание категорий товаров
    category1 = ProductCategory(name="Вяленая", description="Вяленые мясные снеки")
    category2 = ProductCategory(name="Копчёная", description="Копчёные мясные снеки")
    
    db.add(category1)
    db.add(category2)
    db.flush()
    
    print(f"✓ Создано категорий: 2")
    
    # 2. Создание товаров
    products_data = [
        {
            "article": "SNK-001",
            "name": "Вяленое мясо говядина",
            "category_id": category1.id,
            "weight_per_unit": 50.0,
            "price_wholesale": 150.0,
            "price_retail": 200.0
        },
        {
            "article": "SNK-002",
            "name": "Вяленое мясо свинина",
            "category_id": category1.id,
            "weight_per_unit": 50.0,
            "price_wholesale": 140.0,
            "price_retail": 190.0
        },
        {
            "article": "SNK-003",
            "name": "Копчёная колбаса острая",
            "category_id": category2.id,
            "weight_per_unit": 100.0,
            "price_wholesale": 180.0,
            "price_retail": 250.0
        },
        {
            "article": "SNK-004",
            "name": "Копчёная колбаса классическая",
            "category_id": category2.id,
            "weight_per_unit": 100.0,
            "price_wholesale": 170.0,
            "price_retail": 240.0
        },
        {
            "article": "SNK-005",
            "name": "Вяленое мясо курица",
            "category_id": category1.id,
            "weight_per_unit": 50.0,
            "price_wholesale": 120.0,
            "price_retail": 170.0
        }
    ]
    
    products = []
    for prod_data in products_data:
        product = Product(**prod_data)
        db.add(product)
        products.append(product)
    
    db.flush()
    print(f"✓ Создано товаров: {len(products)}")
    
    # 3. Создание клиентов
    clients_data = [
        {
            "name": "ООО 'Мясной Дом'",
            "inn": "7701234567",
            "phone": "+7 (495) 123-45-67",
            "email": "info@myasnoy-dom.ru",
            "address": "г. Москва, ул. Мясная, д. 1",
            "client_type": "оптовик"
        },
        {
            "name": "Иванов Иван Иванович",
            "inn": None,
            "phone": "+7 (916) 234-56-78",
            "email": "ivanov@example.com",
            "address": "г. Москва, ул. Розничная, д. 5",
            "client_type": "розница"
        },
        {
            "name": "Интернет-магазин 'Снеки Онлайн'",
            "inn": "7709876543",
            "phone": "+7 (800) 555-00-11",
            "email": "sales@snacki-online.ru",
            "address": "г. Санкт-Петербург, пр. Интернетный, д. 10",
            "client_type": "интернет-магазин"
        }
    ]
    
    clients = []
    for client_data in clients_data:
        client = Client(**client_data)
        db.add(client)
        clients.append(client)
    
    db.flush()
    print(f"✓ Создано клиентов: {len(clients)}")
    
    # 4. Создание заказов
    now = datetime.now()
    
    orders_data = [
        {
            "order_date": now - timedelta(days=10),
            "client_id": clients[0].id,  # ООО 'Мясной Дом'
            "status": "оплачен",
            "notes": "Срочный заказ",
            "items": [
                {"product_id": products[0].id, "quantity": 20},  # Вяленое мясо говядина
                {"product_id": products[2].id, "quantity": 15}   # Копчёная колбаса острая
            ]
        },
        {
            "order_date": now - timedelta(days=5),
            "client_id": clients[1].id,  # Иванов И.И.
            "status": "отгружен",
            "notes": None,
            "items": [
                {"product_id": products[1].id, "quantity": 5},   # Вяленое мясо свинина
                {"product_id": products[4].id, "quantity": 3}    # Вяленое мясо курица
            ]
        },
        {
            "order_date": now - timedelta(days=3),
            "client_id": clients[2].id,  # Интернет-магазин
            "status": "произведён",
            "notes": "Крупный заказ",
            "items": [
                {"product_id": products[0].id, "quantity": 50},
                {"product_id": products[1].id, "quantity": 30},
                {"product_id": products[3].id, "quantity": 25}
            ]
        },
        {
            "order_date": now - timedelta(days=1),
            "client_id": clients[0].id,  # ООО 'Мясной Дом'
            "status": "в обработке",
            "notes": "Повторный заказ",
            "items": [
                {"product_id": products[2].id, "quantity": 10},
                {"product_id": products[4].id, "quantity": 8}
            ]
        }
    ]
    
    orders = []
    for order_data in orders_data:
        items_data = order_data.pop("items")
        
        # Определение типа клиента для расчёта цены
        client = db.query(Client).filter(Client.id == order_data["client_id"]).first()
        is_wholesale = client.client_type == "оптовик"
        
        # Создание заказа
        order = Order(**order_data)
        db.add(order)
        db.flush()
        
        total_amount = 0.0
        
        # Создание позиций заказа
        for item_data in items_data:
            product = db.query(Product).filter(Product.id == item_data["product_id"]).first()
            unit_price = product.price_wholesale if is_wholesale else product.price_retail
            total_price = unit_price * item_data["quantity"]
            total_amount += total_price
            
            order_item = OrderItem(
                order_id=order.id,
                product_id=item_data["product_id"],
                quantity=item_data["quantity"],
                unit_price=unit_price,
                total_price=total_price
            )
            db.add(order_item)
        
        order.total_amount = total_amount
        orders.append(order)
    
    db.flush()
    print(f"✓ Создано заказов: {len(orders)}")
    
    # 5. Создание взаимодействий с клиентами
    interactions_data = [
        {
            "client_id": clients[0].id,
            "interaction_type": "звонок",
            "interaction_date": now - timedelta(days=12),
            "description": "Обсуждение условий поставки. Клиент заинтересован в оптовых закупках."
        },
        {
            "client_id": clients[0].id,
            "interaction_type": "встреча",
            "interaction_date": now - timedelta(days=11),
            "description": "Личная встреча. Подписание договора на поставку."
        },
        {
            "client_id": clients[1].id,
            "interaction_type": "звонок",
            "interaction_date": now - timedelta(days=6),
            "description": "Уточнение наличия товара. Клиент сделал заказ."
        },
        {
            "client_id": clients[2].id,
            "interaction_type": "комментарий",
            "interaction_date": now - timedelta(days=4),
            "description": "Клиент запросил увеличение объёма поставки. Требуется согласование."
        }
    ]
    
    for interaction_data in interactions_data:
        interaction = Interaction(**interaction_data)
        db.add(interaction)
    
    db.flush()
    print(f"✓ Создано взаимодействий: {len(interactions_data)}")
    
    # Сохранение всех изменений
    db.commit()
    
    print("\n✓ База данных успешно инициализирована!")
    print("\nСоздано:")
    print(f"  - Категорий: 2")
    print(f"  - Товаров: {len(products)}")
    print(f"  - Клиентов: {len(clients)}")
    print(f"  - Заказов: {len(orders)}")
    print(f"  - Взаимодействий: {len(interactions_data)}")
    
except Exception as e:
    db.rollback()
    print(f"Ошибка при инициализации: {e}")
    raise
finally:
    db.close()

