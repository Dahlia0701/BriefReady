import re

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .api import analyze, briefs, imports
from .config import ROOT, settings
from .rules.checklist import CHECKLISTS
from .storage import local

app = FastAPI(title="BriefReady", description="Turns vague project requests into clear briefs, without guessing.")
app.include_router(analyze.router)
app.include_router(imports.router)
app.include_router(briefs.router)


@app.middleware("http")
async def safety_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/api/config")
def config() -> dict:
    online = settings.accounts == "supabase"
    return {"accounts": settings.accounts, "ai": bool(settings.gemini_key), "project_types": list(CHECKLISTS),
            "supabase_url": settings.supabase_url if online else "", "supabase_key": settings.supabase_key if online else ""}


class LocalAccount(BaseModel):
    create: bool = False
    username: str = Field(min_length=3, max_length=254)
    email: str = Field(default="", max_length=254)
    password: str = Field(min_length=8, max_length=72)


@app.post("/api/local-account")
def local_account(body: LocalAccount) -> dict:
    if settings.accounts != "local":
        raise HTTPException(404, "Not found")
    if body.create and not re.fullmatch(r"[A-Za-z0-9_]{3,20}", body.username):
        raise HTTPException(422, "Please use 3 to 20 letters, numbers or _ for the username.")
    if body.create and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", body.email):
        raise HTTPException(422, "Please enter a full email address.")
    user = local.account(body.create, body.username, body.password, body.email)
    if not user:
        raise HTTPException(409 if body.create else 401, "This username or email already has an account. Try another one, or sign in." if body.create else "The username or password is wrong.")
    return user


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"], include_in_schema=False)
def unknown_api(path: str):
    raise HTTPException(404, "Not found")


DIST = ROOT / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def website(path: str):
        return FileResponse(DIST / "favicon.svg" if path == "favicon.svg" else DIST / "index.html")
