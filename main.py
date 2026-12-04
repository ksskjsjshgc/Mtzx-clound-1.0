
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="MTZ CLOUD",
    description="Painel de gerenciamento de hospedagem de bots",
    version="1.0.0"
)

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)

templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"title": "MTZ CLOUD"}
    )


@app.get("/api/health")
async def health():
    return {
        "application": "MTZ CLOUD",
        "status": "online",
        "mode": "demo",
        "hosting_connected": False
    }


@app.get("/api/dashboard")
async def dashboard():
    return {
        "bots_total": 0,
        "bots_online": 0,
        "bots_offline": 0,
        "plan": "Nenhuma assinatura",
        "hosting_mode": "demo"
    }


@app.get("/api/plans")
async def plans():
    return {
        "plans": [
            {
                "id": "basic",
                "name": "BASIC",
                "price": 9.99,
                "bots": 1,
                "ram": "512 MB",
                "cpu": "20%"
            },
            {
                "id": "premium",
                "name": "PREMIUM",
                "price": 19.99,
                "bots": 3,
                "ram": "2 GB",
                "cpu": "50%"
            },
            {
                "id": "elite",
                "name": "ELITE",
                "price": 34.99,
                "bots": 7,
                "ram": "4 GB",
                "cpu": "100%"
            }
        ]
    }


@app.get("/api/hosting")
async def hosting():
    return {
        "connected": False,
        "message": "O servidor VPS ainda não foi conectado.",
        "bots": []
    }
