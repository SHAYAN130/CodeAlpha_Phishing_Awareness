import re
import secrets

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import (
    get_swagger_ui_html,
    get_swagger_ui_oauth2_redirect_html,
)
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.middleware.cors import CORSMiddleware

from app.api.routes.admin import router as admin_router
from app.api.routes.achievements import router as achievements_router
from app.api.routes.auth import router as auth_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.health import router as health_router
from app.api.routes.lessons import router as lessons_router
from app.api.routes.progress import router as progress_router
from app.api.routes.quizzes import router as quizzes_router
from app.api.routes.training import router as training_router
from app.api.routes.users import router as users_router
from app.api.routes.ai import router as ai_router
from app.api.routes.leaderboard import router as leaderboard_router
from app.config import settings

OPENAPI_URL = "/api/openapi.json"
DOCS_CSP_PATHS = {
    "/api/docs",
    "/api/docs/oauth2-redirect",
    "/docs",
    "/docs/oauth2-redirect",
    OPENAPI_URL,
}
INLINE_SCRIPT_TAG = re.compile(r"<script(?![^>]*\bsrc\s*=)([^>]*)>", re.IGNORECASE)

app = FastAPI(
    title="PhishAware API",
    description="API for the PhishAware cybersecurity awareness platform.",
    version="0.1.0",
    docs_url=None,
    openapi_url=OPENAPI_URL,
)


@app.exception_handler(RequestValidationError)
async def sanitized_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = [
        {
            "loc": list(error.get("loc", ())),
            "msg": error.get("msg", "Invalid request value."),
            "type": error.get("type", "value_error"),
        }
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


def add_inline_script_nonce(html: str, nonce: str) -> str:
    html, replacements = INLINE_SCRIPT_TAG.subn(
        lambda match: f'<script{match.group(1)} nonce="{nonce}">',
        html,
    )
    if replacements == 0:
        raise RuntimeError("Swagger documentation HTML has no inline script to nonce.")
    return html


@app.middleware("http")
async def apply_documentation_csp(request: Request, call_next):
    nonce = None
    if request.url.path in DOCS_CSP_PATHS:
        nonce = secrets.token_urlsafe(18)
        request.state.docs_csp_nonce = nonce
    response = await call_next(request)
    if nonce:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            f"script-src 'self' 'nonce-{nonce}' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data: https://fastapi.tiangolo.com; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none'"
        )
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if settings.production:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


def create_swagger_page(request: Request) -> HTMLResponse:
    nonce = request.state.docs_csp_nonce
    page = get_swagger_ui_html(
        openapi_url=OPENAPI_URL,
        title=f"{app.title} - Swagger UI",
        oauth2_redirect_url="/api/docs/oauth2-redirect",
    )
    html = add_inline_script_nonce(page.body.decode("utf-8"), nonce)
    return HTMLResponse(content=html)


@app.get("/api/docs", include_in_schema=False)
@app.get("/docs", include_in_schema=False)
async def swagger_documentation(request: Request) -> HTMLResponse:
    return create_swagger_page(request)


def create_oauth2_redirect_page(request: Request) -> HTMLResponse:
    nonce = request.state.docs_csp_nonce
    page = get_swagger_ui_oauth2_redirect_html()
    html = add_inline_script_nonce(page.body.decode("utf-8"), nonce)
    return HTMLResponse(content=html)


@app.get("/api/docs/oauth2-redirect", include_in_schema=False)
@app.get("/docs/oauth2-redirect", include_in_schema=False)
async def swagger_oauth2_redirect(request: Request) -> HTMLResponse:
    return create_oauth2_redirect_page(request)


app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(lessons_router, prefix="/api")
app.include_router(quizzes_router, prefix="/api")
app.include_router(training_router, prefix="/api")
app.include_router(progress_router, prefix="/api")
app.include_router(achievements_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(ai_router, prefix="/api")
app.include_router(leaderboard_router, prefix="/api")

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.frontend_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)
