from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/clients", tags=["clients"])


@router.get("/", response_model=List[schemas.Client])
def get_clients(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Получить список всех клиентов"""
    clients = db.query(models.Client).offset(skip).limit(limit).all()
    return clients


@router.get("/{client_id}", response_model=schemas.Client)
def get_client(client_id: int, db: Session = Depends(get_db)):
    """Получить клиента по ID"""
    client = db.query(models.Client).filter(models.Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Клиент не найден")
    return client


@router.post("/", response_model=schemas.Client)
def create_client(client: schemas.ClientCreate, db: Session = Depends(get_db)):
    """Создать нового клиента"""
    # Проверка уникальности ИНН, если указан
    if client.inn:
        existing = db.query(models.Client).filter(models.Client.inn == client.inn).first()
        if existing:
            raise HTTPException(status_code=400, detail="Клиент с таким ИНН уже существует")
    
    # Валидация типа клиента
    valid_types = ["оптовик", "розница", "интернет-магазин"]
    if client.client_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"Неверный тип клиента. Допустимые: {', '.join(valid_types)}")
    
    try:
        db_client = models.Client(**client.dict())
        db.add(db_client)
        db.commit()
        db.refresh(db_client)
        return db_client
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при создании клиента: {str(e)}")


@router.put("/{client_id}", response_model=schemas.Client)
def update_client(client_id: int, client_update: schemas.ClientUpdate, db: Session = Depends(get_db)):
    """Обновить данные клиента"""
    db_client = db.query(models.Client).filter(models.Client.id == client_id).first()
    if not db_client:
        raise HTTPException(status_code=404, detail="Клиент не найден")
    
    update_data = client_update.dict(exclude_unset=True)
    
    # Проверка уникальности ИНН при обновлении
    if "inn" in update_data and update_data["inn"]:
        existing = db.query(models.Client).filter(
            models.Client.inn == update_data["inn"],
            models.Client.id != client_id
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="Клиент с таким ИНН уже существует")
    
    # Валидация типа клиента
    if "client_type" in update_data:
        valid_types = ["оптовик", "розница", "интернет-магазин"]
        if update_data["client_type"] not in valid_types:
            raise HTTPException(status_code=400, detail=f"Неверный тип клиента. Допустимые: {', '.join(valid_types)}")
    
    try:
        for field, value in update_data.items():
            setattr(db_client, field, value)
        
        db.commit()
        db.refresh(db_client)
        return db_client
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении клиента: {str(e)}")


@router.delete("/{client_id}")
def delete_client(client_id: int, db: Session = Depends(get_db)):
    """Удалить клиента"""
    db_client = db.query(models.Client).filter(models.Client.id == client_id).first()
    if not db_client:
        raise HTTPException(status_code=404, detail="Клиент не найден")
    
    db.delete(db_client)
    db.commit()
    return {"message": "Клиент удалён"}

