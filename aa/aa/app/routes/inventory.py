from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, and_
from typing import List, Optional
from datetime import datetime, timedelta
from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/inventory", tags=["inventory"])


# Сырьё
@router.get("/ingredients", response_model=List[schemas.Ingredient])
def get_ingredients(db: Session = Depends(get_db)):
    """Получить список сырья"""
    return db.query(models.Ingredient).all()


@router.post("/ingredients", response_model=schemas.Ingredient)
def create_ingredient(ingredient: schemas.IngredientCreate, db: Session = Depends(get_db)):
    """Создать сырьё"""
    # Валидация данных
    if ingredient.current_stock < 0:
        raise HTTPException(status_code=400, detail="Текущий остаток не может быть отрицательным")
    if ingredient.min_stock < 0:
        raise HTTPException(status_code=400, detail="Минимальный остаток не может быть отрицательным")
    if ingredient.price_per_unit is not None and ingredient.price_per_unit < 0:
        raise HTTPException(status_code=400, detail="Цена за единицу не может быть отрицательной")
    
    # Проверка уникальности названия
    existing = db.query(models.Ingredient).filter(models.Ingredient.name == ingredient.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Сырьё с таким названием уже существует")
    
    try:
        db_ingredient = models.Ingredient(**ingredient.dict())
        db.add(db_ingredient)
        db.commit()
        db.refresh(db_ingredient)
        return db_ingredient
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при создании сырья: {str(e)}")


@router.put("/ingredients/{ingredient_id}", response_model=schemas.Ingredient)
def update_ingredient(ingredient_id: int, ingredient_update: schemas.IngredientUpdate, db: Session = Depends(get_db)):
    """Обновить сырьё"""
    db_ingredient = db.query(models.Ingredient).filter(models.Ingredient.id == ingredient_id).first()
    if not db_ingredient:
        raise HTTPException(status_code=404, detail="Сырьё не найдено")
    
    update_data = ingredient_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_ingredient, field, value)
    
    db.commit()
    db.refresh(db_ingredient)
    return db_ingredient


@router.get("/ingredients/{ingredient_id}/stock", response_model=dict)
def get_ingredient_stock(ingredient_id: int, db: Session = Depends(get_db)):
    """Получить остаток сырья"""
    ingredient = db.query(models.Ingredient).filter(models.Ingredient.id == ingredient_id).first()
    if not ingredient:
        raise HTTPException(status_code=404, detail="Сырьё не найдено")
    
    return {
        "ingredient_id": ingredient_id,
        "current_stock": ingredient.current_stock,
        "min_stock": ingredient.min_stock,
        "is_low": ingredient.current_stock <= ingredient.min_stock
    }


# Движения по складу
@router.get("/stock-movements", response_model=List[schemas.StockMovement])
def get_stock_movements(
    ingredient_id: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить движения по складу"""
    query = db.query(models.StockMovement)
    
    if ingredient_id:
        query = query.filter(models.StockMovement.ingredient_id == ingredient_id)
    if start_date:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(models.StockMovement.created_at >= start)
    if end_date:
        end = datetime.strptime(end_date, "%Y-%m-%d")
        query = query.filter(models.StockMovement.created_at <= end)
    
    return query.order_by(models.StockMovement.created_at.desc()).all()


@router.post("/stock-movements", response_model=schemas.StockMovement)
def create_stock_movement(movement: schemas.StockMovementCreate, db: Session = Depends(get_db)):
    """Создать движение по складу"""
    # Валидация типа движения
    valid_types = ["income", "outgo", "adjustment"]
    if movement.movement_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"Неверный тип движения. Допустимые: {', '.join(valid_types)}")
    
    # Валидация количества
    if movement.quantity <= 0:
        raise HTTPException(status_code=400, detail="Количество должно быть положительным")
    
    ingredient = db.query(models.Ingredient).filter(models.Ingredient.id == movement.ingredient_id).first()
    if not ingredient:
        raise HTTPException(status_code=404, detail="Сырьё не найдено")
    
    try:
        # Обновляем остаток
        if movement.movement_type == "income":
            ingredient.current_stock += movement.quantity
        elif movement.movement_type == "outgo":
            if ingredient.current_stock < movement.quantity:
                raise HTTPException(status_code=400, detail=f"Недостаточно сырья на складе. Доступно: {ingredient.current_stock}, требуется: {movement.quantity}")
            ingredient.current_stock -= movement.quantity
        elif movement.movement_type == "adjustment":
            if movement.quantity < 0:
                raise HTTPException(status_code=400, detail="Остаток не может быть отрицательным")
            ingredient.current_stock = movement.quantity
        
        db_movement = models.StockMovement(**movement.dict())
        db.add(db_movement)
        db.commit()
        db.refresh(db_movement)
        return db_movement
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при создании движения: {str(e)}")


# Партии
@router.get("/batches", response_model=List[schemas.Batch])
def get_batches(
    product_id: Optional[int] = None,
    expired: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    """Получить список партий"""
    query = db.query(models.Batch).options(
        joinedload(models.Batch.product)
    )
    
    if product_id:
        query = query.filter(models.Batch.product_id == product_id)
    if expired is not None:
        now = datetime.now()
        if expired:
            query = query.filter(models.Batch.expiry_date < now)
        else:
            query = query.filter(models.Batch.expiry_date >= now)
    
    return query.order_by(models.Batch.production_date.desc()).all()


@router.post("/batches", response_model=schemas.Batch)
def create_batch(batch: schemas.BatchCreate, db: Session = Depends(get_db)):
    """Создать партию"""
    # Валидация данных
    if batch.quantity <= 0:
        raise HTTPException(status_code=400, detail="Количество должно быть положительным")
    
    # Валидация дат
    if batch.production_date >= batch.expiry_date:
        raise HTTPException(status_code=400, detail="Дата производства должна быть раньше срока годности")
    
    # Проверка существования товара
    product = db.query(models.Product).filter(models.Product.id == batch.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")
    
    # Проверка уникальности номера партии
    existing = db.query(models.Batch).filter(models.Batch.batch_number == batch.batch_number).first()
    if existing:
        raise HTTPException(status_code=400, detail="Партия с таким номером уже существует")
    
    try:
        db_batch = models.Batch(**batch.dict())
        db.add(db_batch)
        db.commit()
        db.refresh(db_batch)
        return db_batch
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при создании партии: {str(e)}")


@router.get("/batches/expiring")
def get_expiring_batches(days: int = 7, db: Session = Depends(get_db)):
    """Получить партии с истекающим сроком годности"""
    if days < 0:
        raise HTTPException(status_code=400, detail="Количество дней не может быть отрицательным")
    
    expiry_date = datetime.now() + timedelta(days=days)
    
    batches = db.query(models.Batch).options(
        joinedload(models.Batch.product)
    ).filter(
        and_(
            models.Batch.expiry_date <= expiry_date,
            models.Batch.expiry_date >= datetime.now()
        )
    ).all()
    
    return [{
        "id": b.id,
        "batch_number": b.batch_number,
        "product": b.product.name if b.product else None,
        "expiry_date": b.expiry_date.isoformat(),
        "days_left": (b.expiry_date - datetime.now()).days,
        "quantity": b.quantity
    } for b in batches]


# Калькулятор себестоимости
@router.get("/cost-calculation/{product_id}", response_model=schemas.CostCalculation)
def calculate_cost(
    product_id: int,
    batch_id: Optional[int] = None,
    quantity: int = 1,
    db: Session = Depends(get_db)
):
    """Рассчитать себестоимость продукта"""
    if quantity <= 0:
        raise HTTPException(status_code=400, detail="Количество должно быть положительным")
    
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")
    
    # Если указана партия, берём данные из неё
    if batch_id:
        batch = db.query(models.Batch).filter(models.Batch.id == batch_id).first()
        if not batch:
            raise HTTPException(status_code=404, detail="Партия не найдена")
        
        # Проверка соответствия партии товару
        if batch.product_id != product_id:
            raise HTTPException(status_code=400, detail="Партия не соответствует указанному товару")
        
        # Стоимость сырья из партии с eager loading
        batch_ingredients = db.query(models.BatchIngredient).options(
            joinedload(models.BatchIngredient.ingredient)
        ).filter(
            models.BatchIngredient.batch_id == batch_id
        ).all()
        
        ingredient_costs = sum(
            bi.quantity * (bi.ingredient.price_per_unit or 0)
            for bi in batch_ingredients
        )
    else:
        # Используем средние цены сырья
        ingredient_costs = 0.0  # Можно добавить логику расчёта
    
    # Стоимость труда (примерная)
    # Берём среднюю зарплату за смену и делим на количество произведённых единиц
    labor_costs = 5000.0 / 100  # 5000 руб за смену, 100 единиц = 50 руб за единицу
    
    # Накладные расходы (амортизация, аренда и т.д.)
    overhead_costs = 1000.0 / 100  # 1000 руб накладных на 100 единиц = 10 руб за единицу
    
    total_cost = ingredient_costs + labor_costs + overhead_costs
    cost_per_unit = total_cost
    
    return schemas.CostCalculation(
        product_id=product_id,
        batch_id=batch_id,
        ingredient_costs=ingredient_costs,
        labor_costs=labor_costs,
        overhead_costs=overhead_costs,
        total_cost=total_cost * quantity,
        cost_per_unit=cost_per_unit
    )



