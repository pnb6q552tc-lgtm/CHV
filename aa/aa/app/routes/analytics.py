from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List
from datetime import datetime, timedelta
from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/top-clients", response_model=List[schemas.TopClient])
def get_top_clients(limit: int = 5, db: Session = Depends(get_db)):
    """Получить ТОП клиентов по объёму заказов"""
    results = db.query(
        models.Client.id,
        models.Client.name,
        func.count(models.Order.id).label("total_orders"),
        func.sum(models.Order.total_amount).label("total_amount")
    ).join(
        models.Order, models.Client.id == models.Order.client_id
    ).group_by(
        models.Client.id, models.Client.name
    ).order_by(
        desc("total_amount")
    ).limit(limit).all()
    
    top_clients = [
        schemas.TopClient(
            client_id=row.id,
            client_name=row.name,
            total_orders=row.total_orders,
            total_amount=float(row.total_amount or 0)
        )
        for row in results
    ]
    
    return top_clients


@router.get("/order-dynamics", response_model=List[schemas.OrderStats])
def get_order_dynamics(
    start_date: str = None,
    end_date: str = None,
    db: Session = Depends(get_db)
):
    """Получить динамику заказов за период"""
    # Если даты не указаны, берём последние 30 дней
    if not end_date:
        end_date = datetime.now()
    else:
        try:
            end_date = datetime.strptime(end_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="Неверный формат даты окончания. Используйте YYYY-MM-DD")
    
    if not start_date:
        start_date = end_date - timedelta(days=30)
    else:
        try:
            start_date = datetime.strptime(start_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="Неверный формат даты начала. Используйте YYYY-MM-DD")
    
    # Валидация: дата начала должна быть раньше даты окончания
    if start_date > end_date:
        raise HTTPException(status_code=400, detail="Дата начала должна быть раньше даты окончания")
    
    results = db.query(
        func.date(models.Order.order_date).label("date"),
        func.count(models.Order.id).label("orders_count"),
        func.sum(models.Order.total_amount).label("total_amount")
    ).filter(
        models.Order.order_date >= start_date,
        models.Order.order_date <= end_date
    ).group_by(
        func.date(models.Order.order_date)
    ).order_by(
        func.date(models.Order.order_date)
    ).all()
    
    dynamics = [
        schemas.OrderStats(
            date=row.date.strftime("%Y-%m-%d"),
            orders_count=row.orders_count,
            total_amount=float(row.total_amount or 0)
        )
        for row in results
    ]
    
    return dynamics

