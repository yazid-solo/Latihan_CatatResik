from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routers import ai, auth, onboarding, prices, reports, transactions
from app.schemas.shop import HealthResponse

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Backend FastAPI produksi **CatatResik** — "
        "autentikasi multi-tenant Supabase Auth + RLS ketat, onboarding toko otomatis, "
        "ekstraksi suara & foto nota/struk/QRIS memakai `gemini-4-hydrogen` (`store=False`), "
        "Deterministic Pricing Engine Python, Smart QRIS Auto-Matcher, "
        "manajemen katalog harga, serta laporan tutup kas berbasis kas."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORSMiddleware ketat: hanya izinkan origin resmi Frontend dari ALLOWED_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "Origin"],
)


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"],
    summary="Health Check Server & Kesiapan Integrasi",
)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        model=settings.GEMINI_MODEL,
        store_ai_data=False,
        supabase_configured=settings.is_supabase_configured,
        gemini_configured=settings.is_gemini_configured,
    )


app.include_router(auth.router, prefix="/api/v1")
app.include_router(onboarding.router, prefix="/api/v1")
app.include_router(prices.router, prefix="/api/v1")
app.include_router(ai.router, prefix="/api/v1")
app.include_router(transactions.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
