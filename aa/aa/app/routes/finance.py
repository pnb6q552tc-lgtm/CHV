from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from typing import List, Optional
from datetime import datetime, timedelta
import csv
import io
from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/finance", tags=["finance"])


# Транзакции
@router.get("/transactions", response_model=List[schemas.Transaction])
def get_transactions(
    skip: int = 0,
    limit: int = 100,
    type: Optional[str] = None,
    category: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить список транзакций с фильтрами"""
    query = db.query(models.Transaction)
    
    if type:
        query = query.filter(models.Transaction.type == type)
    if category:
        query = query.filter(models.Transaction.category == category)
    if start_date:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(models.Transaction.date >= start)
    if end_date:
        end = datetime.strptime(end_date, "%Y-%m-%d")
        query = query.filter(models.Transaction.date <= end)
    
    transactions = query.order_by(models.Transaction.date.desc()).offset(skip).limit(limit).all()
    return transactions


@router.post("/transactions", response_model=schemas.Transaction)
def create_transaction(transaction: schemas.TransactionCreate, db: Session = Depends(get_db)):
    """Создать транзакцию"""
    # Валидация: сумма не может быть нулевой
    if transaction.amount == 0:
        raise HTTPException(status_code=400, detail="Сумма транзакции не может быть нулевой")
    
    transaction_data = transaction.dict()
    if not transaction_data.get("date"):
        transaction_data["date"] = datetime.now()
    
    # Валидация связанных сущностей
    if transaction_data.get("linked_order_id"):
        order = db.query(models.Order).filter(models.Order.id == transaction_data["linked_order_id"]).first()
        if not order:
            raise HTTPException(status_code=404, detail="Заказ не найден")
    
    if transaction_data.get("linked_debt_id"):
        debt = db.query(models.Debt).filter(models.Debt.id == transaction_data["linked_debt_id"]).first()
        if not debt:
            raise HTTPException(status_code=404, detail="Долг не найден")
    
    try:
        db_transaction = models.Transaction(**transaction_data)
        db.add(db_transaction)
        db.commit()
        db.refresh(db_transaction)
        return db_transaction
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при создании транзакции: {str(e)}")


@router.delete("/transactions/{transaction_id}")
def delete_transaction(transaction_id: int, db: Session = Depends(get_db)):
    """Удалить транзакцию"""
    db_transaction = db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()
    if not db_transaction:
        raise HTTPException(status_code=404, detail="Транзакция не найдена")
    
    db.delete(db_transaction)
    db.commit()
    return {"message": "Транзакция удалена"}


# Долги
@router.get("/debts", response_model=List[schemas.Debt])
def get_debts(
    direction: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить список долгов"""
    query = db.query(models.Debt)
    
    if direction:
        query = query.filter(models.Debt.direction == direction)
    if status:
        query = query.filter(models.Debt.status == status)
    
    debts = query.order_by(models.Debt.created_at.desc()).all()
    return debts


@router.get("/debts/{debt_id}", response_model=schemas.Debt)
def get_debt(debt_id: int, db: Session = Depends(get_db)):
    """Получить долг по ID"""
    debt = db.query(models.Debt).filter(models.Debt.id == debt_id).first()
    if not debt:
        raise HTTPException(status_code=404, detail="Долг не найден")
    return debt


@router.post("/debts", response_model=schemas.Debt)
def create_debt(debt: schemas.DebtCreate, db: Session = Depends(get_db)):
    """Создать долг"""
    db_debt = models.Debt(**debt.dict())
    db.add(db_debt)
    db.commit()
    db.refresh(db_debt)
    return db_debt


@router.put("/debts/{debt_id}", response_model=schemas.Debt)
def update_debt(debt_id: int, debt_update: schemas.DebtUpdate, db: Session = Depends(get_db)):
    """Обновить долг"""
    db_debt = db.query(models.Debt).filter(models.Debt.id == debt_id).first()
    if not db_debt:
        raise HTTPException(status_code=404, detail="Долг не найден")
    
    update_data = debt_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_debt, field, value)
    
    db.commit()
    db.refresh(db_debt)
    return db_debt


@router.post("/debts/{debt_id}/pay")
def pay_debt(debt_id: int, amount: float, db: Session = Depends(get_db)):
    """Оплатить долг (частично или полностью)"""
    # Валидация суммы
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Сумма оплаты должна быть положительной")
    
    debt = db.query(models.Debt).filter(models.Debt.id == debt_id).first()
    if not debt:
        raise HTTPException(status_code=404, detail="Долг не найден")
    
    # Проверка, что долг не закрыт
    if debt.status == "closed":
        raise HTTPException(status_code=400, detail="Долг уже полностью оплачен")
    
    # Проверка, что сумма не превышает остаток долга
    remaining = debt.amount - debt.paid_amount
    if amount > remaining:
        raise HTTPException(status_code=400, detail=f"Сумма оплаты ({amount}) превышает остаток долга ({remaining})")
    
    try:
        new_paid = debt.paid_amount + amount
        if new_paid >= debt.amount:
            debt.paid_amount = debt.amount
            debt.status = "closed"
        elif new_paid > 0:
            debt.paid_amount = new_paid
            debt.status = "partially_paid"
        
        # Создание транзакции
        transaction_type = "debt_repayment" if debt.direction == "we_owe" else "debt_received"
        transaction = models.Transaction(
            date=datetime.now(),
            amount=amount if debt.direction == "owed_to_us" else -amount,
            type=transaction_type,
            category="Погашение долга",
            description=f"Оплата долга: {debt.counterparty}",
            linked_debt_id=debt.id
        )
        db.add(transaction)
        
        db.commit()
        db.refresh(debt)
        return debt
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при оплате долга: {str(e)}")


# Сотрудники
@router.get("/employees", response_model=List[schemas.Employee])
def get_employees(is_active: Optional[str] = None, db: Session = Depends(get_db)):
    """Получить список сотрудников"""
    query = db.query(models.Employee)
    if is_active:
        query = query.filter(models.Employee.is_active == is_active)
    employees = query.all()
    return employees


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


# Зарплаты
@router.get("/salary-payments", response_model=List[schemas.SalaryPayment])
def get_salary_payments(
    employee_id: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить список выплат зарплат"""
    query = db.query(models.SalaryPayment)
    
    if employee_id:
        query = query.filter(models.SalaryPayment.employee_id == employee_id)
    if start_date:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(models.SalaryPayment.paid_at >= start)
    if end_date:
        end = datetime.strptime(end_date, "%Y-%m-%d")
        query = query.filter(models.SalaryPayment.paid_at <= end)
    
    payments = query.order_by(models.SalaryPayment.paid_at.desc()).all()
    return payments


@router.post("/salary-payments", response_model=schemas.SalaryPayment)
def create_salary_payment(payment: schemas.SalaryPaymentCreate, db: Session = Depends(get_db)):
    """Создать выплату зарплаты"""
    # Валидация: зарплата не может быть отрицательной или нулевой
    if payment.amount <= 0:
        raise HTTPException(status_code=400, detail="Сумма зарплаты должна быть положительной")
    
    employee = db.query(models.Employee).filter(models.Employee.id == payment.employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Сотрудник не найден")
    
    # Валидация периода
    if payment.period_start >= payment.period_end:
        raise HTTPException(status_code=400, detail="Дата начала периода должна быть раньше даты окончания")
    
    try:
        payment_data = payment.dict()
        if not payment_data.get("paid_at"):
            payment_data["paid_at"] = datetime.now()
        
        db_payment = models.SalaryPayment(**payment_data)
        db.add(db_payment)
        
        # Создание транзакции
        transaction = models.Transaction(
            date=payment_data["paid_at"],
            amount=-payment.amount,
            type="salary",
            category="Зарплата",
            description=f"Зарплата: {employee.full_name} ({payment.period_start.strftime('%d.%m.%Y')} - {payment.period_end.strftime('%d.%m.%Y')})"
        )
        db.add(transaction)
        
        db.commit()
        db.refresh(db_payment)
        return db_payment
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при создании выплаты зарплаты: {str(e)}")


# Аналитика
@router.get("/overview", response_model=schemas.FinanceOverview)
def get_finance_overview(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить финансовый обзор за период"""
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
    
    # Доходы (положительные суммы)
    income = db.query(func.sum(models.Transaction.amount)).filter(
        and_(
            models.Transaction.date >= start_date,
            models.Transaction.date <= end_date,
            models.Transaction.amount > 0
        )
    ).scalar() or 0.0
    
    # Расходы (отрицательные суммы, берём по модулю)
    expenses = db.query(func.sum(func.abs(models.Transaction.amount))).filter(
        and_(
            models.Transaction.date >= start_date,
            models.Transaction.date <= end_date,
            models.Transaction.amount < 0
        )
    ).scalar() or 0.0
    
    return schemas.FinanceOverview(
        total_income=float(income),
        total_expenses=float(expenses),
        balance=float(income) - float(expenses),
        period_start=start_date.strftime("%Y-%m-%d"),
        period_end=end_date.strftime("%Y-%m-%d")
    )


@router.get("/cash-flow", response_model=List[schemas.CashFlowData])
def get_cash_flow(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить данные денежного потока по неделям"""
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
    
    # Группировка по неделям
    results = []
    current = start_date
    
    while current <= end_date:
        week_end = min(current + timedelta(days=6), end_date)
        
        income = db.query(func.sum(models.Transaction.amount)).filter(
            and_(
                models.Transaction.date >= current,
                models.Transaction.date <= week_end,
                models.Transaction.amount > 0
            )
        ).scalar() or 0.0
        
        expenses = db.query(func.sum(func.abs(models.Transaction.amount))).filter(
            and_(
                models.Transaction.date >= current,
                models.Transaction.date <= week_end,
                models.Transaction.amount < 0
            )
        ).scalar() or 0.0
        
        results.append(schemas.CashFlowData(
            week=f"{current.strftime('%d.%m')} - {week_end.strftime('%d.%m')}",
            income=float(income),
            expenses=float(expenses)
        ))
        
        current = week_end + timedelta(days=1)
    
    return results


@router.get("/transactions/export")
def export_transactions_csv(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Экспорт транзакций в CSV"""
    query = db.query(models.Transaction)
    
    if start_date:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(models.Transaction.date >= start)
    if end_date:
        end = datetime.strptime(end_date, "%Y-%m-%d")
        query = query.filter(models.Transaction.date <= end)
    
    transactions = query.order_by(models.Transaction.date).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Заголовки
    writer.writerow(['Дата', 'Сумма', 'Тип', 'Категория', 'Описание'])
    
    # Данные
    for t in transactions:
        writer.writerow([
            t.date.strftime('%d.%m.%Y'),
            t.amount,
            t.type,
            t.category,
            t.description or ''
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=transactions_{datetime.now().strftime('%Y%m%d')}.csv"}
    )

