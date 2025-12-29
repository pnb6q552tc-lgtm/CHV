from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List
from datetime import datetime
from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("/", response_model=List[schemas.Order])
def get_orders(skip: int = 0, limit: int = 100, status: str = None, db: Session = Depends(get_db)):
    """Получить список всех заказов"""
    query = db.query(models.Order).options(
        joinedload(models.Order.client),
        joinedload(models.Order.items).joinedload(models.OrderItem.product)
    )
    if status:
        query = query.filter(models.Order.status == status)
    orders = query.offset(skip).limit(limit).all()
    return orders


@router.get("/{order_id}", response_model=schemas.Order)
def get_order(order_id: int, db: Session = Depends(get_db)):
    """Получить заказ по ID"""
    order = db.query(models.Order).options(
        joinedload(models.Order.client),
        joinedload(models.Order.items).joinedload(models.OrderItem.product)
    ).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    return order


@router.post("/", response_model=schemas.Order)
def create_order(order: schemas.OrderCreate, db: Session = Depends(get_db)):
    """Создать новый заказ"""
    # Валидация: должен быть хотя бы один товар
    if not order.items or len(order.items) == 0:
        raise HTTPException(status_code=400, detail="Заказ должен содержать хотя бы один товар")
    
    # Проверка существования клиента
    client = db.query(models.Client).filter(models.Client.id == order.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Клиент не найден")
    
    # Определение цены в зависимости от типа клиента
    is_wholesale = client.client_type == "оптовик"
    
    try:
        # Создание заказа
        db_order = models.Order(
            client_id=order.client_id,
            status=order.status,
            notes=order.notes,
            total_amount=0.0
        )
        db.add(db_order)
        db.flush()  # Получаем ID заказа
        
        total_amount = 0.0
        
        # Создание позиций заказа
        for item_data in order.items:
            # Валидация количества
            if item_data.quantity <= 0:
                raise HTTPException(status_code=400, detail=f"Количество товара должно быть положительным (товар ID: {item_data.product_id})")
            
            product = db.query(models.Product).filter(models.Product.id == item_data.product_id).first()
            if not product:
                raise HTTPException(status_code=404, detail=f"Товар с ID {item_data.product_id} не найден")
            
            # Выбор цены в зависимости от типа клиента
            unit_price = product.price_wholesale if is_wholesale else product.price_retail
            if unit_price <= 0:
                raise HTTPException(status_code=400, detail=f"Цена товара должна быть положительной (товар ID: {item_data.product_id})")
            
            total_price = unit_price * item_data.quantity
            total_amount += total_price
            
            order_item = models.OrderItem(
                order_id=db_order.id,
                product_id=item_data.product_id,
                quantity=item_data.quantity,
                unit_price=unit_price,
                total_price=total_price
            )
            db.add(order_item)
        
        db_order.total_amount = total_amount
        db.commit()
        db.refresh(db_order)
        return db_order
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при создании заказа: {str(e)}")


@router.put("/{order_id}", response_model=schemas.Order)
def update_order(order_id: int, order_update: schemas.OrderUpdate, db: Session = Depends(get_db)):
    """Обновить заказ"""
    db_order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    
    old_status = db_order.status
    update_data = order_update.dict(exclude_unset=True)
    
    # Если статус меняется на "оплачен", создаём транзакцию
    if "status" in update_data and update_data["status"] == "оплачен" and old_status != "оплачен":
        # Проверяем, не создана ли уже транзакция для этого заказа
        existing_transaction = db.query(models.Transaction).filter(
            models.Transaction.linked_order_id == order_id,
            models.Transaction.type == "sale"
        ).first()
        
        if not existing_transaction:
            transaction = models.Transaction(
                date=datetime.now(),
                amount=db_order.total_amount,
                type="sale",
                category="Продажа",
                description=f"Оплата заказа #{order_id}",
                linked_order_id=order_id
            )
            db.add(transaction)
    
    for field, value in update_data.items():
        setattr(db_order, field, value)
    
    db.commit()
    db.refresh(db_order)
    return db_order


@router.delete("/{order_id}")
def delete_order(order_id: int, db: Session = Depends(get_db)):
    """Удалить заказ"""
    db_order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    
    db.delete(db_order)
    db.commit()
    return {"message": "Заказ удалён"}

