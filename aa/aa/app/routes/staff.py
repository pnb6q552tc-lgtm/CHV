from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from typing import List, Optional
from datetime import datetime, timedelta
from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/staff", tags=["staff"])


@router.get("/employees", response_model=List[schemas.Employee])
def get_employees(is_active: Optional[str] = None, db: Session = Depends(get_db)):
    """Получить список сотрудников"""
    query = db.query(models.Employee)
    if is_active:
        query = query.filter(models.Employee.is_active == is_active)
    return query.all()


@router.post("/employees", response_model=schemas.Employee)
def create_employee(employee: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    """Создать сотрудника"""
    db_employee = models.Employee(**employee.dict())
    db.add(db_employee)
    db.commit()
    db.refresh(db_employee)
    return db_employee


@router.put("/employees/{employee_id}", response_model=schemas.Employee)
def update_employee(employee_id: int, employee_update: schemas.EmployeeUpdate, db: Session = Depends(get_db)):
    """Обновить сотрудника"""
    db_employee = db.query(models.Employee).filter(models.Employee.id == employee_id).first()
    if not db_employee:
        raise HTTPException(status_code=404, detail="Сотрудник не найден")
    
    update_data = employee_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_employee, field, value)
    
    db.commit()
    db.refresh(db_employee)
    return db_employee


@router.get("/shifts", response_model=List[schemas.Shift])
def get_shifts(
    employee_id: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить список смен"""
    query = db.query(models.Shift)
    
    if employee_id:
        query = query.filter(models.Shift.employee_id == employee_id)
    if start_date:
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(models.Shift.date >= start)
        except ValueError:
            raise HTTPException(status_code=400, detail="Неверный формат даты начала. Используйте YYYY-MM-DD")
    if end_date:
        try:
            end = datetime.strptime(end_date, "%Y-%m-%d")
            query = query.filter(models.Shift.date <= end)
        except ValueError:
            raise HTTPException(status_code=400, detail="Неверный формат даты окончания. Используйте YYYY-MM-DD")
    
    # Валидация: если обе даты указаны, проверяем их порядок
    if start_date and end_date:
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            end = datetime.strptime(end_date, "%Y-%m-%d")
            if start > end:
                raise HTTPException(status_code=400, detail="Дата начала должна быть раньше даты окончания")
        except ValueError:
            pass  # Уже обработано выше
    
    return query.order_by(models.Shift.date.desc()).all()


@router.post("/shifts", response_model=schemas.Shift)
def create_shift(shift: schemas.ShiftCreate, db: Session = Depends(get_db)):
    """Создать смену"""
    # Проверка существования сотрудника
    employee = db.query(models.Employee).filter(models.Employee.id == shift.employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Сотрудник не найден")
    
    # Валидация времени
    try:
        start_time = datetime.strptime(shift.start_time, "%H:%M").time()
        end_time = datetime.strptime(shift.end_time, "%H:%M").time()
        if start_time >= end_time:
            raise HTTPException(status_code=400, detail="Время начала должно быть раньше времени окончания")
    except ValueError:
        raise HTTPException(status_code=400, detail="Неверный формат времени. Используйте HH:MM")
    
    try:
        db_shift = models.Shift(**shift.dict())
        db.add(db_shift)
        db.commit()
        db.refresh(db_shift)
        return db_shift
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при создании смены: {str(e)}")


@router.put("/shifts/{shift_id}", response_model=schemas.Shift)
def update_shift(shift_id: int, shift_update: schemas.ShiftCreate, db: Session = Depends(get_db)):
    """Обновить смену"""
    db_shift = db.query(models.Shift).filter(models.Shift.id == shift_id).first()
    if not db_shift:
        raise HTTPException(status_code=404, detail="Смена не найдена")
    
    # Проверка существования сотрудника, если он обновляется
    if shift_update.employee_id:
        employee = db.query(models.Employee).filter(models.Employee.id == shift_update.employee_id).first()
        if not employee:
            raise HTTPException(status_code=404, detail="Сотрудник не найден")
    
    # Валидация времени
    try:
        start_time = datetime.strptime(shift_update.start_time, "%H:%M").time()
        end_time = datetime.strptime(shift_update.end_time, "%H:%M").time()
        if start_time >= end_time:
            raise HTTPException(status_code=400, detail="Время начала должно быть раньше времени окончания")
    except ValueError:
        raise HTTPException(status_code=400, detail="Неверный формат времени. Используйте HH:MM")
    
    try:
        update_data = shift_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_shift, field, value)
        
        db.commit()
        db.refresh(db_shift)
        return db_shift
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении смены: {str(e)}")


@router.delete("/shifts/{shift_id}")
def delete_shift(shift_id: int, db: Session = Depends(get_db)):
    """Удалить смену"""
    db_shift = db.query(models.Shift).filter(models.Shift.id == shift_id).first()
    if not db_shift:
        raise HTTPException(status_code=404, detail="Смена не найдена")
    
    db.delete(db_shift)
    db.commit()
    return {"message": "Смена удалена"}


@router.get("/shifts/{employee_id}/hours")
def get_employee_hours(
    employee_id: int,
    period_start: str,
    period_end: str,
    db: Session = Depends(get_db)
):
    """Получить количество отработанных часов сотрудника за период"""
    # Проверка существования сотрудника
    employee = db.query(models.Employee).filter(models.Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Сотрудник не найден")
    
    try:
        start = datetime.strptime(period_start, "%Y-%m-%d")
        end = datetime.strptime(period_end, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail="Неверный формат даты. Используйте YYYY-MM-DD")
    
    # Валидация: дата начала должна быть раньше даты окончания
    if start > end:
        raise HTTPException(status_code=400, detail="Дата начала должна быть раньше даты окончания")
    
    shifts = db.query(models.Shift).filter(
        and_(
            models.Shift.employee_id == employee_id,
            models.Shift.date >= start,
            models.Shift.date <= end
        )
    ).all()
    
    total_hours = 0.0
    for shift in shifts:
        start_time = datetime.strptime(shift.start_time, "%H:%M").time()
        end_time = datetime.strptime(shift.end_time, "%H:%M").time()
        start_dt = datetime.combine(shift.date.date(), start_time)
        end_dt = datetime.combine(shift.date.date(), end_time)
        if end_dt < start_dt:
            end_dt += timedelta(days=1)
        hours = (end_dt - start_dt).total_seconds() / 3600
        total_hours += hours
    
    return {"employee_id": employee_id, "total_hours": total_hours, "shifts_count": len(shifts)}


@router.get("/shift-templates", response_model=List[schemas.ShiftTemplate])
def get_shift_templates(employee_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Получить шаблоны смен"""
    query = db.query(models.ShiftTemplate)
    if employee_id:
        query = query.filter(models.ShiftTemplate.employee_id == employee_id)
    return query.all()


@router.post("/shift-templates", response_model=schemas.ShiftTemplate)
def create_shift_template(template: schemas.ShiftTemplateCreate, db: Session = Depends(get_db)):
    """Создать шаблон смены"""
    db_template = models.ShiftTemplate(**template.dict())
    db.add(db_template)
    db.commit()
    db.refresh(db_template)
    return db_template


@router.post("/shift-templates/{template_id}/apply")
def apply_shift_template(template_id: int, start_date: str, end_date: str, db: Session = Depends(get_db)):
    """Применить шаблон смены на период"""
    template = db.query(models.ShiftTemplate).filter(models.ShiftTemplate.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="Шаблон не найден")
    
    # Валидация: шаблон должен иметь employee_id или быть для всех сотрудников
    if not template.employee_id:
        raise HTTPException(status_code=400, detail="Шаблон должен быть привязан к конкретному сотруднику для применения")
    
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail="Неверный формат даты. Используйте YYYY-MM-DD")
    
    # Валидация: дата начала должна быть раньше даты окончания
    if start > end:
        raise HTTPException(status_code=400, detail="Дата начала должна быть раньше даты окончания")
    
    # Проверка существования сотрудника
    employee = db.query(models.Employee).filter(models.Employee.id == template.employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Сотрудник не найден")
    
    try:
        created_shifts = []
        current = start
        while current <= end:
            if current.weekday() == template.day_of_week:
                shift = models.Shift(
                    employee_id=template.employee_id,
                    date=current,
                    start_time=template.start_time,
                    end_time=template.end_time,
                    type=template.type
                )
                db.add(shift)
                created_shifts.append(shift)
            current += timedelta(days=1)
        
        db.commit()
        return {"message": f"Создано {len(created_shifts)} смен"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при применении шаблона: {str(e)}")



