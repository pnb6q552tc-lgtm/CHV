from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app.database import engine, Base
from app.routes import clients, products, orders, interactions, analytics, finance, staff, bank_sync, inventory, reports

# Создание таблиц БД
Base.metadata.create_all(bind=engine)

app = FastAPI(title="CRM для производства мясных снеков", version="1.0.0")

# Подключение статических файлов и шаблонов
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Подключение роутов
app.include_router(clients.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(interactions.router)
app.include_router(analytics.router)
app.include_router(finance.router)
app.include_router(staff.router)
app.include_router(bank_sync.router)
app.include_router(inventory.router)
app.include_router(reports.router)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Главная страница"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/clients", response_class=HTMLResponse)
async def clients_page(request: Request):
    """Страница клиентов"""
    return templates.TemplateResponse("clients.html", {"request": request})


@app.get("/orders", response_class=HTMLResponse)
async def orders_page(request: Request):
    """Страница заказов"""
    return templates.TemplateResponse("orders.html", {"request": request})


@app.get("/products", response_class=HTMLResponse)
async def products_page(request: Request):
    """Страница товаров"""
    return templates.TemplateResponse("products.html", {"request": request})


@app.get("/analytics", response_class=HTMLResponse)
async def analytics_page(request: Request):
    """Страница аналитики"""
    return templates.TemplateResponse("analytics.html", {"request": request})


@app.get("/finance", response_class=HTMLResponse)
async def finance_page(request: Request):
    """Страница финансов"""
    return templates.TemplateResponse("finance.html", {"request": request})


@app.get("/staff", response_class=HTMLResponse)
async def staff_page(request: Request):
    """Страница сотрудников"""
    return templates.TemplateResponse("staff.html", {"request": request})


@app.get("/inventory", response_class=HTMLResponse)
async def inventory_page(request: Request):
    """Страница склада"""
    return templates.TemplateResponse("inventory.html", {"request": request})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

