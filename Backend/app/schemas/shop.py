from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.transactions import normalize_wa_number

ServiceCategory = Literal["kiloan", "satuan", "express", "antar_jemput", "lainnya"]
ServiceUnit = Literal["kg", "pcs", "trip"]
PricingType = Literal["fixed", "range"]


class HealthResponse(BaseModel):
    """Response `GET /health`."""

    status: str = Field(default="ok")
    service: str
    version: str
    model: str
    store_ai_data: bool = False
    supabase_configured: bool
    gemini_configured: bool


class ShopInfo(BaseModel):
    """Profil toko aktif dari tabel `public.shops`."""

    model_config = ConfigDict(extra="ignore")

    id: str
    user_id: str
    shop_name: str
    wa_number: str | None = None
    created_at: str | None = None


class AuthRegisterRequest(BaseModel):
    """Payload registrasi pemilik laundry baru lewat Supabase Auth."""

    shop_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=6, max_length=128)
    wa_number: str | None = Field(default=None, max_length=30)

    @field_validator("shop_name", "email")
    @classmethod
    def _strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("wa_number")
    @classmethod
    def _validate_wa(cls, value: str | None) -> str | None:
        return normalize_wa_number(value)


class AuthLoginRequest(BaseModel):
    """Payload login pemilik laundry lewat Supabase Auth (Email & Sandi)."""

    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def _strip_email(cls, value: str) -> str:
        return value.strip()


class AuthSessionResponse(BaseModel):
    """Response sesi autentikasi nyata dari Supabase Auth."""

    access_token: str | None = None
    refresh_token: str | None = None
    token_type: str = "bearer"
    expires_in: int | None = None
    user_id: str
    email: str
    shop: ShopInfo | None = None
    requires_email_confirmation: bool = False


class AuthMeResponse(BaseModel):
    """Identitas user & profil toko aktif saat ini."""

    user_id: str
    email: str | None = None
    shop: ShopInfo


class AuthRefreshRequest(BaseModel):
    """Payload perpanjangan sesi JWT memakai refresh_token Supabase Auth."""

    refresh_token: str = Field(min_length=10)


class GoogleOAuthUrlResponse(BaseModel):
    """URL otorisasi Google OAuth 2.0 resmi dari Supabase Auth."""

    provider: Literal["google"] = "google"
    url: str
    redirect_to: str


class ShopSetupRequest(BaseModel):
    """Payload `POST /api/v1/shops/setup` untuk inisialisasi / pembaruan profil toko."""

    shop_name: str = Field(min_length=2, max_length=120)
    wa_number: str | None = Field(default=None, max_length=30)

    @field_validator("shop_name")
    @classmethod
    def _strip_shop_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Nama usaha minimal 2 karakter.")
        return cleaned

    @field_validator("wa_number")
    @classmethod
    def _validate_wa(cls, value: str | None) -> str | None:
        return normalize_wa_number(value)


class ShopSetupResponse(BaseModel):
    """Response onboarding otomatis toko + jumlah layanan katalog aktif."""

    shop: ShopInfo
    created: bool
    prices_initialized: int


class ServicePriceCreateRequest(BaseModel):
    """Payload tambah/ubah layanan daftar harga toko (`fixed` atau `range`)."""

    name: str = Field(min_length=1, max_length=120)
    category: ServiceCategory
    unit: ServiceUnit
    pricing_type: PricingType = "fixed"
    price_idr: int | None = Field(default=None, ge=0)
    min_price_idr: int | None = Field(default=None, ge=0)
    max_price_idr: int | None = Field(default=None, ge=0)
    quick_prices: list[int] = Field(default_factory=list)
    aliases: list[str] = Field(default_factory=list)
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        return value.strip()

    @field_validator("aliases")
    @classmethod
    def _normalize_aliases(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value:
            norm = item.strip().lower()
            if norm and norm not in cleaned:
                cleaned.append(norm)
        return cleaned

    @field_validator("quick_prices")
    @classmethod
    def _normalize_quick_prices(cls, value: list[int]) -> list[int]:
        for price in value:
            if price < 0:
                raise ValueError("quick_prices tidak boleh bernilai negatif.")
        return sorted(set(value))

    @model_validator(mode="after")
    def _validate_pricing_fields(self) -> "ServicePriceCreateRequest":
        if self.pricing_type == "fixed":
            if self.price_idr is None:
                raise ValueError("Layanan harga tetap ('fixed') wajib mengisi price_idr.")
            self.min_price_idr = None
            self.max_price_idr = None
            self.quick_prices = []
        else:
            if self.min_price_idr is None or self.max_price_idr is None:
                raise ValueError(
                    "Layanan harga rentang ('range') wajib mengisi min_price_idr dan max_price_idr."
                )
            if self.max_price_idr < self.min_price_idr:
                raise ValueError("max_price_idr tidak boleh lebih kecil dari min_price_idr.")
            self.price_idr = None
        return self


class ServicePriceUpdateRequest(BaseModel):
    """Payload update parsial/penuh layanan pada `/api/v1/prices/{price_id}`."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    category: ServiceCategory | None = None
    unit: ServiceUnit | None = None
    pricing_type: PricingType | None = None
    price_idr: int | None = Field(default=None, ge=0)
    min_price_idr: int | None = Field(default=None, ge=0)
    max_price_idr: int | None = Field(default=None, ge=0)
    quick_prices: list[int] | None = None
    aliases: list[str] | None = None
    is_active: bool | None = None


class ServicePriceResponse(BaseModel):
    """Representasi baris tabel `public.service_prices`."""

    model_config = ConfigDict(extra="ignore")

    id: str
    shop_id: str
    name: str
    category: str
    unit: str
    pricing_type: PricingType
    price_idr: int | None = None
    min_price_idr: int | None = None
    max_price_idr: int | None = None
    quick_prices: list[int] = Field(default_factory=list)
    aliases: list[str] = Field(default_factory=list)
    is_active: bool = True
    created_at: str | None = None


class DailyCashflowBreakdown(BaseModel):
    """Rincian arus kas per tanggal WIB dari view `v_daily_cashflow`."""

    tanggal_wib: str
    masuk_tunai: int = 0
    masuk_non_tunai: int = 0
    keluar_tunai: int = 0
    keluar_non_tunai: int = 0
    total_pengeluaran: int = 0
    saldo_laci_tunai: int = 0
    laba_bersih_kas: int = 0


class CashflowSummaryResponse(BaseModel):
    """Response `GET /api/v1/reports/summary?period=daily|weekly` (Tutup Kas)."""

    period: Literal["daily", "weekly"]
    start_date_wib: str
    end_date_wib: str
    masuk_tunai: int = 0
    masuk_non_tunai: int = 0
    total_pemasukan_lunas: int = 0
    keluar_tunai: int = 0
    keluar_non_tunai: int = 0
    total_pengeluaran: int = 0
    saldo_laci_tunai: int = 0
    laba_bersih_kas: int = 0
    total_piutang_aktif: int = 0
    jumlah_belum_bayar: int = 0
    daily_breakdown: list[DailyCashflowBreakdown] = Field(default_factory=list)
