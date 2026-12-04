from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import Client, create_client
from supabase.lib.client_options import SyncClientOptions

from app.core.config import Settings, get_settings
from app.schemas.shop import ShopInfo
from app.services.onboarding_service import ensure_shop_for_user

bearer_scheme = HTTPBearer(
    scheme_name="SupabaseBearerJWT",
    description=(
        "Masukkan `access_token` JWT nyata dari Supabase Auth "
        "(hasil Google OAuth, `POST /api/v1/auth/register`, atau `POST /api/v1/auth/login`)."
    ),
    auto_error=True,
)


@dataclass(frozen=True)
class AuthenticatedUser:
    """Identitas user terverifikasi beserta klien Supabase ber-JWT (RLS aktif)."""

    user_id: str
    email: str | None
    default_shop_name: str | None
    access_token: str
    supabase: Client


@dataclass(frozen=True)
class ShopContext:
    """Konteks lengkap request terautentikasi + profil toko pemilik."""

    user: AuthenticatedUser
    shop: ShopInfo


def _require_supabase_settings(settings: Settings) -> None:
    if not settings.is_supabase_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Supabase belum dikonfigurasi. Isi SUPABASE_URL dan "
                "SUPABASE_PUBLISHABLE_KEY di Backend/.env terlebih dahulu."
            ),
        )


def create_anon_supabase_client(settings: Settings) -> Client:
    """Klien Supabase berbasis Publishable Key (non-privileged, tanpa service_role)."""
    _require_supabase_settings(settings)
    options = SyncClientOptions(
        auto_refresh_token=False,
        persist_session=False,
    )
    return create_client(
        settings.SUPABASE_URL.strip(),
        settings.SUPABASE_PUBLISHABLE_KEY.strip(),
        options=options,
    )


def create_user_scoped_supabase_client(
    settings: Settings,
    access_token: str,
) -> Client:
    """Klien Supabase dengan Bearer JWT milik user agar RLS PostgreSQL & Storage 100% aktif.

    DILARANG menggunakan `service_role` / secret key di sini.
    """
    _require_supabase_settings(settings)
    options = SyncClientOptions(
        headers={"Authorization": f"Bearer {access_token}"},
        auto_refresh_token=False,
        persist_session=False,
    )
    return create_client(
        settings.SUPABASE_URL.strip(),
        settings.SUPABASE_PUBLISHABLE_KEY.strip(),
        options=options,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedUser:
    """Dependency FastAPI: verifikasi Bearer JWT lewat `supabase.auth.get_user(token)`."""
    token = credentials.credentials.strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token Bearer tidak boleh kosong.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    auth_client = create_anon_supabase_client(settings)
    try:
        user_response = auth_client.auth.get_user(token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token tidak valid atau sudah kedaluwarsa. Silakan login ulang.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = getattr(user_response, "user", None)
    if user is None or not getattr(user, "id", None):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesi pengguna tidak ditemukan atau sudah dicabut.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    metadata = getattr(user, "user_metadata", None) or {}
    default_shop_name = (
        metadata.get("shop_name")
        or metadata.get("business_name")
        or None
    )

    user_client = create_user_scoped_supabase_client(settings, token)
    return AuthenticatedUser(
        user_id=str(user.id),
        email=getattr(user, "email", None),
        default_shop_name=str(default_shop_name).strip() if default_shop_name else None,
        access_token=token,
        supabase=user_client,
    )


def get_current_shop(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ShopContext:
    """Ambil profil toko milik user lewat klien ber-JWT (RLS aktif).

    Jika pengguna baru (misal baru masuk lewat Google OAuth) belum memiliki baris `shops`,
    toko & katalog harga standar akan dibuat secara otomatis di bawah RLS milik user tersebut.
    """
    shop, _, _ = ensure_shop_for_user(
        supabase=current_user.supabase,
        user_id=current_user.user_id,
        shop_name=current_user.default_shop_name,
        update_if_exists=False,
    )
    return ShopContext(user=current_user, shop=shop)
