#!/usr/bin/env python
"""
Быстрый запуск CRM приложения
Использование: python run.py
"""
import uvicorn

if __name__ == "__main__":
    print("=" * 50)
    print("🚀 Запуск CRM для производства мясных снеков")
    print("=" * 50)
    print("\n📋 Приложение будет доступно по адресу:")
    print("   http://localhost:8000")
    print("\n📚 Документация API:")
    print("   http://localhost:8000/docs")
    print("\n⏹️  Для остановки нажмите Ctrl+C")
    print("=" * 50)
    print()
    
    uvicorn.run(
        "app.main:app",  # Передаём как строку импорта для работы reload
        host="0.0.0.0",
        port=8000,
        reload=True  # Автоматическая перезагрузка при изменении кода
    )


