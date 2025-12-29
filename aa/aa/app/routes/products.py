from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List
from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/products", tags=["products"])


@router.get("/categories", response_model=List[schemas.ProductCategory])
def get_categories(db: Session = Depends(get_db)):
    """Получить все категории товаров"""
    categories = db.query(models.ProductCategory).all()
    return categories


@router.post("/categories", response_model=schemas.ProductCategory)
def create_category(category: schemas.ProductCategoryCreate, db: Session = Depends(get_db)):
    """Создать новую категорию"""
    db_category = models.ProductCategory(**category.dict())
    db.add(db_category)
    db.commit()
    db.refresh(db_category)
    return db_category


@router.get("/", response_model=List[schemas.Product])
def get_products(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Получить список всех товаров"""
    products = db.query(models.Product).options(
        joinedload(models.Product.category)
    ).offset(skip).limit(limit).all()
    return products


@router.get("/{product_id}", response_model=schemas.Product)
def get_product(product_id: int, db: Session = Depends(get_db)):
    """Получить товар по ID"""
    product = db.query(models.Product).options(
        joinedload(models.Product.category)
    ).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")
    return product


@router.post("/", response_model=schemas.Product)
def create_product(product: schemas.ProductCreate, db: Session = Depends(get_db)):
    """Создать новый товар"""
    # Валидация данных
    if product.weight_per_unit <= 0:
        raise HTTPException(status_code=400, detail="Вес за единицу должен быть положительным")
    if product.price_wholesale < 0 or product.price_retail < 0:
        raise HTTPException(status_code=400, detail="Цены не могут быть отрицательными")
    if product.price_wholesale > product.price_retail:
        raise HTTPException(status_code=400, detail="Оптовая цена не может быть выше розничной")
    
    # Проверка существования категории
    category = db.query(models.ProductCategory).filter(models.ProductCategory.id == product.category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    
    # Проверка уникальности артикула
    existing = db.query(models.Product).filter(models.Product.article == product.article).first()
    if existing:
        raise HTTPException(status_code=400, detail="Товар с таким артикулом уже существует")
    
    try:
        db_product = models.Product(**product.dict())
        db.add(db_product)
        db.commit()
        db.refresh(db_product)
        return db_product
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при создании товара: {str(e)}")


@router.put("/{product_id}", response_model=schemas.Product)
def update_product(product_id: int, product_update: schemas.ProductUpdate, db: Session = Depends(get_db)):
    """Обновить данные товара"""
    db_product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="Товар не найден")
    
    update_data = product_update.dict(exclude_unset=True)
    
    # Валидация данных
    if "weight_per_unit" in update_data and update_data["weight_per_unit"] <= 0:
        raise HTTPException(status_code=400, detail="Вес за единицу должен быть положительным")
    if "price_wholesale" in update_data and update_data["price_wholesale"] < 0:
        raise HTTPException(status_code=400, detail="Оптовая цена не может быть отрицательной")
    if "price_retail" in update_data and update_data["price_retail"] < 0:
        raise HTTPException(status_code=400, detail="Розничная цена не может быть отрицательной")
    
    # Проверка логики цен
    wholesale = update_data.get("price_wholesale", db_product.price_wholesale)
    retail = update_data.get("price_retail", db_product.price_retail)
    if wholesale > retail:
        raise HTTPException(status_code=400, detail="Оптовая цена не может быть выше розничной")
    
    # Проверка категории, если она обновляется
    if "category_id" in update_data:
        category = db.query(models.ProductCategory).filter(
            models.ProductCategory.id == update_data["category_id"]
        ).first()
        if not category:
            raise HTTPException(status_code=404, detail="Категория не найдена")
    
    # Проверка уникальности артикула, если он обновляется
    if "article" in update_data:
        existing = db.query(models.Product).filter(
            models.Product.article == update_data["article"],
            models.Product.id != product_id
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="Товар с таким артикулом уже существует")
    
    try:
        for field, value in update_data.items():
            setattr(db_product, field, value)
        
        db.commit()
        db.refresh(db_product)
        return db_product
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении товара: {str(e)}")


@router.delete("/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db)):
    """Удалить товар"""
    db_product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="Товар не найден")
    
    db.delete(db_product)
    db.commit()
    return {"message": "Товар удалён"}

