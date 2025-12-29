from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, and_
from typing import List
from datetime import datetime, timedelta
import csv
import io
from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/rospotreb", response_model=schemas.RosPotrebReport)
def get_rospotreb_report(
    period_start: str,
    period_end: str,
    db: Session = Depends(get_db)
):
    """Отчёт для Роспотребнадзора"""
    try:
        start = datetime.strptime(period_start, "%Y-%m-%d")
        end = datetime.strptime(period_end, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail="Неверный формат даты. Используйте YYYY-MM-DD")
    
    # Валидация: дата начала должна быть раньше даты окончания
    if start > end:
        raise HTTPException(status_code=400, detail="Дата начала должна быть раньше даты окончания")
    
    # Объём производства по партиям с eager loading
    batches = db.query(models.Batch).options(
        joinedload(models.Batch.product)
    ).filter(
        and_(
            models.Batch.production_date >= start,
            models.Batch.production_date <= end
        )
    ).all()
    
    total_production = sum(b.quantity for b in batches)
    
    # Группировка по SKU (артикулам)
    products_by_sku = {}
    for batch in batches:
        if batch.product:
            sku = batch.product.article
            if sku not in products_by_sku:
                products_by_sku[sku] = {
                    "sku": sku,
                    "name": batch.product.name,
                    "quantity": 0,
                    "batches": []
                }
            products_by_sku[sku]["quantity"] += batch.quantity
            products_by_sku[sku]["batches"].append({
                "batch_number": batch.batch_number,
                "production_date": batch.production_date.isoformat(),
                "expiry_date": batch.expiry_date.isoformat(),
                "quantity": batch.quantity
            })
    
    # Оборот (доходы от продаж)
    transactions = db.query(models.Transaction).filter(
        and_(
            models.Transaction.date >= start,
            models.Transaction.date <= end,
            models.Transaction.type == "sale"
        )
    ).all()
    
    total_revenue = sum(t.amount for t in transactions)
    
    return schemas.RosPotrebReport(
        period_start=period_start,
        period_end=period_end,
        total_production=total_production,
        products_by_sku=list(products_by_sku.values()),
        total_revenue=total_revenue
    )


@router.get("/rospotreb/export")
def export_rospotreb_report(
    period_start: str,
    period_end: str,
    db: Session = Depends(get_db)
):
    """Экспорт отчёта для Роспотребнадзора в CSV"""
    report = get_rospotreb_report(period_start, period_end, db)
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Заголовки
    writer.writerow(['Отчёт для Роспотребнадзора'])
    writer.writerow(['Период:', f"{period_start} - {period_end}"])
    writer.writerow([])
    writer.writerow(['Общий объём производства:', report.total_production, 'единиц'])
    writer.writerow(['Общий оборот:', f"{report.total_revenue:.2f}", '₽'])
    writer.writerow([])
    writer.writerow(['Производство по SKU:'])
    writer.writerow(['Артикул', 'Название', 'Количество', 'Партий'])
    
    for product in report.products_by_sku:
        writer.writerow([
            product['sku'],
            product['name'],
            product['quantity'],
            len(product['batches'])
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=rospotreb_{period_start}_{period_end}.csv"}
    )



