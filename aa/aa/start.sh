#!/bin/bash
# Быстрый запуск CRM приложения для Linux/Mac
# Использование: ./start.sh или bash start.sh

echo "================================================"
echo "  🚀 Запуск CRM для производства мясных снеков"
echo "================================================"
echo ""

# Проверка наличия Python
if ! command -v python3 &> /dev/null; then
    echo "[ОШИБКА] Python3 не найден!"
    echo "Установите Python3"
    exit 1
fi

# Проверка наличия виртуального окружения (опционально)
if [ -d "venv" ]; then
    echo "Активация виртуального окружения..."
    source venv/bin/activate
fi

# Запуск приложения
echo "Запуск приложения..."
echo ""
echo "Приложение будет доступно по адресу: http://localhost:8000"
echo "Для остановки нажмите Ctrl+C"
echo ""

python3 run.py


