from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/interactions", tags=["interactions"])


@router.get("/client/{client_id}", response_model=List[schemas.Interaction])
def get_client_interactions(client_id: int, db: Session = Depends(get_db)):
    """Получить все взаимодействия с клиентом"""
    client = db.query(models.Client).filter(models.Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Клиент не найден")
    
    interactions = db.query(models.Interaction).filter(
        models.Interaction.client_id == client_id
    ).order_by(models.Interaction.interaction_date.desc()).all()
    return interactions


@router.post("/", response_model=schemas.Interaction)
def create_interaction(interaction: schemas.InteractionCreate, db: Session = Depends(get_db)):
    """Создать новое взаимодействие"""
    # Проверка существования клиента
    client = db.query(models.Client).filter(models.Client.id == interaction.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Клиент не найден")
    
    interaction_data = interaction.dict()
    if not interaction_data.get("interaction_date"):
        interaction_data["interaction_date"] = datetime.now()
    
    db_interaction = models.Interaction(**interaction_data)
    db.add(db_interaction)
    db.commit()
    db.refresh(db_interaction)
    return db_interaction


@router.delete("/{interaction_id}")
def delete_interaction(interaction_id: int, db: Session = Depends(get_db)):
    """Удалить взаимодействие"""
    db_interaction = db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()
    if not db_interaction:
        raise HTTPException(status_code=404, detail="Взаимодействие не найдено")
    
    db.delete(db_interaction)
    db.commit()
    return {"message": "Взаимодействие удалено"}

