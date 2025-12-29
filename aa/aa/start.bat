@echo off
REM Быстрый запуск CRM приложения для Windows
REM Использование: двойной клик по файлу или start.bat в командной строке

echo ================================================
echo   Запуск CRM для производства мясных снеков
echo ================================================
echo.

REM Проверка наличия Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ОШИБКА] Python не найден!
    echo Установите Python с https://www.python.org/
    pause
    exit /b 1
)

REM Проверка наличия виртуального окружения (опционально)
if exist "venv\Scripts\activate.bat" (
    echo Активация виртуального окружения...
    call venv\Scripts\activate.bat
)

REM Запуск приложения
echo Запуск приложения...
echo.
echo Приложение будет доступно по адресу: http://localhost:8000
echo Для остановки нажмите Ctrl+C
echo.
python run.py

pause


