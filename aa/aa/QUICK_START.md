# 🚀 Быстрый запуск CRM

## Самый простой способ

### Windows
Просто дважды кликните по файлу **`start.bat`**

Или в командной строке:
```cmd
start.bat
```

### Linux/Mac
```bash
chmod +x start.sh
./start.sh
```

### Универсальный способ (любая ОС)
```bash
python run.py
```

## Что происходит при запуске?

1. ✅ Проверяется наличие Python
2. ✅ Активируется виртуальное окружение (если есть)
3. ✅ Запускается сервер на порту 8000
4. ✅ Приложение доступно по адресу: http://localhost:8000

## Первый запуск

Если запускаете впервые:

1. **Установите зависимости:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Создайте базу данных:**
   ```bash
   python init_db.py
   ```

3. **Добавьте тестовые данные (опционально):**
   ```bash
   python seed_all_data.py
   ```

4. **Запустите приложение:**
   ```bash
   python run.py
   ```

## Остановка приложения

Нажмите **Ctrl+C** в окне терминала

## Доступ к приложению

После запуска откройте в браузере:
- **Главная страница**: http://localhost:8000
- **API документация**: http://localhost:8000/docs
- **Альтернативная документация**: http://localhost:8000/redoc

## Разделы системы

- 📊 **Главная** - http://localhost:8000
- 👥 **Клиенты** - http://localhost:8000/clients
- 📦 **Заказы** - http://localhost:8000/orders
- 🛍️ **Товары** - http://localhost:8000/products
- 💰 **Финансы** - http://localhost:8000/finance
- 👨‍💼 **Сотрудники** - http://localhost:8000/staff
- 📋 **Склад** - http://localhost:8000/inventory
- 📈 **Аналитика** - http://localhost:8000/analytics

## Решение проблем

### Python не найден
Установите Python 3.8+ с https://www.python.org/

### Порт 8000 занят
Измените порт в файле `run.py`:
```python
uvicorn.run(app, host="0.0.0.0", port=8001)  # вместо 8000
```

### Ошибки при импорте модулей
Убедитесь, что установлены все зависимости:
```bash
pip install -r requirements.txt
```

### База данных не создаётся
Запустите вручную:
```bash
python init_db.py
```


