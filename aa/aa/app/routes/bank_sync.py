from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
import os
import requests
from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/bank", tags=["bank"])

# Конфигурация Альфа-Банк API (из переменных окружения)
ALPHA_BANK_API_URL = os.getenv("ALPHA_BANK_API_URL", "https://api.alfabank.ru/openapi/v1")
ALPHA_BANK_CLIENT_ID = os.getenv("ALPHA_BANK_CLIENT_ID", "")
ALPHA_BANK_CLIENT_SECRET = os.getenv("ALPHA_BANK_CLIENT_SECRET", "")
ALPHA_BANK_REFRESH_TOKEN = os.getenv("ALPHA_BANK_REFRESH_TOKEN", "")

# Для тестирования без реального API
USE_MOCK = os.getenv("USE_BANK_MOCK", "true").lower() == "true"


def get_access_token() -> str:
    """Получить access token для Альфа-Банк API"""
    if USE_MOCK:
        return "mock_token"
    
    if not ALPHA_BANK_CLIENT_ID or not ALPHA_BANK_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Банковские ключи не настроены")
    
    # Запрос токена через OAuth2
    response = requests.post(
        f"{ALPHA_BANK_API_URL}/oauth/token",
        data={
            "grant_type": "refresh_token",
            "refresh_token": ALPHA_BANK_REFRESH_TOKEN,
            "client_id": ALPHA_BANK_CLIENT_ID,
            "client_secret": ALPHA_BANK_CLIENT_SECRET
        }
    )
    
    if response.status_code != 200:
        raise HTTPException(status_code=500, detail="Ошибка получения токена")
    
    return response.json()["access_token"]


def fetch_bank_transactions(start_date: datetime, end_date: datetime) -> List[dict]:
    """Получить транзакции из банка"""
    if USE_MOCK:
        # Имитация банковских операций для тестирования
        mock_transactions = []
        current = start_date
        transaction_id = 1
        while current <= end_date:
            # Случайные доходы и расходы
            if transaction_id % 3 == 0:
                amount = 50000 + (transaction_id * 1000)
                description = f"Поступление от клиента #{transaction_id}"
            else:
                amount = -(10000 + (transaction_id * 500))
                description = f"Оплата поставщику #{transaction_id}"
            
            mock_transactions.append({
                "id": f"MOCK_{transaction_id}",
                "date": current.isoformat(),
                "amount": amount,
                "description": description,
                "counterparty": f"Контрагент {transaction_id}"
            })
            transaction_id += 1
            current += timedelta(days=2)
        
        return mock_transactions[:10]  # Возвращаем 10 операций
    
    # Реальный запрос к API Альфа-Банка
    token = get_access_token()
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.get(
        f"{ALPHA_BANK_API_URL}/accounts/transactions",
        headers=headers,
        params={
            "from": start_date.strftime("%Y-%m-%d"),
            "to": end_date.strftime("%Y-%m-%d")
        }
    )
    
    if response.status_code != 200:
        raise HTTPException(status_code=500, detail="Ошибка получения транзакций из банка")
    
    return response.json().get("transactions", [])


def sync_bank_transactions_to_db(db: Session, start_date: datetime, end_date: datetime):
    """Синхронизировать банковские транзакции в БД"""
    try:
        bank_transactions = fetch_bank_transactions(start_date, end_date)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка получения транзакций из банка: {str(e)}")
    
    created_count = 0
    try:
        for bank_tx in bank_transactions:
            # Проверяем, не синхронизирована ли уже эта операция
            existing = db.query(models.BankTransaction).filter(
                models.BankTransaction.bank_id == bank_tx["id"]
            ).first()
            
            if existing:
                continue
            
            # Валидация данных транзакции
            if "id" not in bank_tx or not bank_tx["id"]:
                continue  # Пропускаем транзакции без ID
            
            try:
                tx_date = datetime.fromisoformat(bank_tx["date"]) if isinstance(bank_tx["date"], str) else bank_tx["date"]
            except (ValueError, TypeError):
                continue  # Пропускаем транзакции с неверной датой
            
            # Создаём запись в bank_transactions
            db_bank_tx = models.BankTransaction(
                bank_id=bank_tx["id"],
                date=tx_date,
                amount=bank_tx.get("amount", 0.0),
                description=bank_tx.get("description", ""),
                counterparty=bank_tx.get("counterparty")
            )
            db.add(db_bank_tx)
            
            # Создаём транзакцию в transactions
            transaction = models.Transaction(
                date=db_bank_tx.date,
                amount=bank_tx.get("amount", 0.0),
                type="bank_transfer",
                category="Альфа-Банк",
                description=bank_tx.get("description", "Банковская операция")
            )
            db.add(transaction)
            db.flush()
            
            # Связываем
            db_bank_tx.transaction_id = transaction.id
            created_count += 1
        
        db.commit()
        return created_count
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при сохранении транзакций: {str(e)}")


@router.post("/sync")
def sync_bank_transactions(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Синхронизировать транзакции из банка"""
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
    
    try:
        created_count = sync_bank_transactions_to_db(db, start_date, end_date)
        return {"message": f"Синхронизировано {created_count} операций", "count": created_count}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка синхронизации: {str(e)}")


@router.get("/transactions", response_model=List[schemas.BankTransaction])
def get_bank_transactions(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить список банковских транзакций"""
    query = db.query(models.BankTransaction)
    
    if start_date:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(models.BankTransaction.date >= start)
    if end_date:
        end = datetime.strptime(end_date, "%Y-%m-%d")
        query = query.filter(models.BankTransaction.date <= end)
    
    return query.order_by(models.BankTransaction.date.desc()).all()


@router.get("/balance")
def get_bank_balance(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить оборот по банковскому счёту за период"""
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
    
    # Получаем все банковские транзакции за период
    bank_txs = db.query(models.BankTransaction).filter(
        models.BankTransaction.date >= start_date,
        models.BankTransaction.date <= end_date
    ).all()
    
    income = sum(tx.amount for tx in bank_txs if tx.amount > 0)
    expenses = abs(sum(tx.amount for tx in bank_txs if tx.amount < 0))
    
    return {
        "period_start": start_date.strftime("%Y-%m-%d"),
        "period_end": end_date.strftime("%Y-%m-%d"),
        "income": income,
        "expenses": expenses,
        "balance": income - expenses
    }

