from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, status
from supabase import create_client
from supabase.lib.client_options import SyncClientOptions

from app.core.auth import (
    ShopContext,
    create_anon_supabase_client,
    create_user_scoped_supabase_client,
    get_current_shop,
)
from app.core.config import Settings, get_settings
from app.schemas.shop import (
    AuthLoginRequest,
    AuthMeResponse,
    AuthRefreshRequest,
    AuthRegisterRequest,
    AuthSessionResponse,
    GoogleOAuthUrlResponse,
    ShopInfo,
)
from app.services.onboarding_service import ensure_shop_for_user

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Daftar Akun Pemilik Laundry Baru (Supabase Auth + Auto-Setup Toko)",
    description=(
        "Mendaftarkan akun pemilik laundry nyata ke Supabase Auth. "
        "Jika sesi langsung aktif, profil toko (`shops`) dan daftar harga standar "
        "otomatis dibuatkan di bawah RLS milik akun tersebut."
    ),
)
def register_owner(
    payload: AuthRegisterRequest,
    settings: Settings = Depends(get_settings),
) -> AuthSessionResponse:
    client = create_anon_supabase_client(settings)
    try:
        auth_res = client.auth.sign_up(
            {
                "email": payload.email,
                "password": payload.password,
                "options": {
                    "data": {
                        "shop_name": payload.shop_name,
                    }
                },
            }
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Pendaftaran akun gagal di Supabase Auth: {exc}",
        ) from exc

    user = getattr(auth_res, "user", None)
    session = getattr(auth_res, "session", None)
    if user is None or not getattr(user, "id", None):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Supabase Auth tidak mengembalikan data pengguna baru.",
        )

    access_token = getattr(session, "access_token", None) if session else None
    shop: ShopInfo | None = None
    if access_token:
        user_client = create_user_scoped_supabase_client(settings, access_token)
        shop, _, _ = ensure_shop_for_user(
            supabase=user_client,
            user_id=str(user.id),
            shop_name=payload.shop_name,
            wa_number=payload.wa_number,
            update_if_exists=True,
        )

    return AuthSessionResponse(
        access_token=access_token,
        refresh_token=getattr(session, "refresh_token", None) if session else None,
        token_type="bearer",
        expires_in=getattr(session, "expires_in", None) if session else None,
        user_id=str(user.id),
        email=str(getattr(user, "email", payload.email)),
        shop=shop,
        requires_email_confirmation=access_token is None,
    )


@router.post(
    "/login",
    response_model=AuthSessionResponse,
    summary="Masuk Akun Pemilik Laundry (Email & Sandi via Supabase Auth)",
    description=(
        "Login nyata ke Supabase Auth memakai email & sandi pemilik laundry. "
        "Salin `access_token` ke tombol **Authorize** untuk mengakses seluruh endpoint terproteksi RLS."
    ),
)
def login_owner(
    payload: AuthLoginRequest,
    settings: Settings = Depends(get_settings),
) -> AuthSessionResponse:
    client = create_anon_supabase_client(settings)
    try:
        auth_res = client.auth.sign_in_with_password(
            {
                "email": payload.email,
                "password": payload.password,
            }
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Email atau kata sandi salah: {exc}",
        ) from exc

    session = getattr(auth_res, "session", None)
    user = getattr(auth_res, "user", None)
    if session is None or user is None or not getattr(session, "access_token", None):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Supabase Auth tidak mengembalikan sesi login aktif.",
        )

    metadata = getattr(user, "user_metadata", None) or {}
    default_shop_name = metadata.get("shop_name") or metadata.get("business_name")
    user_client = create_user_scoped_supabase_client(settings, session.access_token)
    shop, _, _ = ensure_shop_for_user(
        supabase=user_client,
        user_id=str(user.id),
        shop_name=str(default_shop_name).strip() if default_shop_name else None,
        update_if_exists=False,
    )

    return AuthSessionResponse(
        access_token=session.access_token,
        refresh_token=getattr(session, "refresh_token", None),
        token_type="bearer",
        expires_in=getattr(session, "expires_in", None),
        user_id=str(user.id),
        email=str(getattr(user, "email", payload.email)),
        shop=shop,
        requires_email_confirmation=False,
    )


@router.get(
    "/google/url",
    response_model=GoogleOAuthUrlResponse,
    summary="Ambil URL Login Google OAuth 2.0 (Supabase Auth)",
    description=(
        "Menghasilkan URL login Google OAuth 2.0 resmi dari Supabase Auth. "
        "Setelah user login Google dan diarahkan kembali ke `redirect_to` (`/auth/callback`), "
        "token JWT Supabase yang dihasilkan langsung diterima seluruh endpoint Backend dengan RLS aktif."
    ),
)
def get_google_oauth_url(
    redirect_to: str | None = Query(
        default=None,
        description=(
            "URL callback Frontend (wajib berasal dari ALLOWED_ORIGINS, "
            "default `<origin_pertama>/auth/callback`)."
        ),
    ),
    settings: Settings = Depends(get_settings),
) -> GoogleOAuthUrlResponse:
    allowed_origins = settings.allowed_origins_list
    if redirect_to is None:
        if not allowed_origins:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="ALLOWED_ORIGINS belum dikonfigurasi di Backend/.env.",
            )
        resolved_redirect = f"{allowed_origins[0]}/auth/callback"
    else:
        parsed = urlparse(redirect_to.strip())
        origin = f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
        if parsed.scheme not in ("http", "https") or origin not in allowed_origins:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "redirect_to harus berasal dari origin resmi yang terdaftar di ALLOWED_ORIGINS."
                ),
            )
        resolved_redirect = redirect_to.strip()

    if not settings.is_supabase_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Supabase belum dikonfigurasi. Isi SUPABASE_URL dan "
                "SUPABASE_PUBLISHABLE_KEY di Backend/.env terlebih dahulu."
            ),
        )

    # Gunakan flow_type='implicit' untuk URL stateless dari server agar tidak
    # menghasilkan PKCE code_challenge yatim tanpa code_verifier di browser.
    # (Di Frontend Next.js `@supabase/ssr`, PKCE dikelola langsung oleh cookie browser.)
    oauth_client = create_client(
        settings.SUPABASE_URL.strip(),
        settings.SUPABASE_PUBLISHABLE_KEY.strip(),
        options=SyncClientOptions(
            flow_type="implicit",
            auto_refresh_token=False,
            persist_session=False,
        ),
    )
    try:
        oauth_res = oauth_client.auth.sign_in_with_oauth(
            {
                "provider": "google",
                "options": {
                    "redirect_to": resolved_redirect,
                },
            }
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gagal membuat URL Google OAuth dari Supabase Auth: {exc}",
        ) from exc

    url = getattr(oauth_res, "url", None)
    if not url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase Auth tidak mengembalikan URL Google OAuth.",
        )

    return GoogleOAuthUrlResponse(
        provider="google",
        url=str(url),
        redirect_to=resolved_redirect,
    )


@router.post(
    "/refresh",
    response_model=AuthSessionResponse,
    summary="Perbarui Access Token JWT (Refresh Session)",
)
def refresh_auth_session(
    payload: AuthRefreshRequest,
    settings: Settings = Depends(get_settings),
) -> AuthSessionResponse:
    client = create_anon_supabase_client(settings)
    try:
        auth_res = client.auth.refresh_session(payload.refresh_token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Refresh token tidak valid atau kedaluwarsa: {exc}",
        ) from exc

    session = getattr(auth_res, "session", None)
    user = getattr(auth_res, "user", None)
    if session is None or user is None or not getattr(session, "access_token", None):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Supabase Auth gagal memperbarui sesi.",
        )

    user_client = create_user_scoped_supabase_client(settings, session.access_token)
    shop, _, _ = ensure_shop_for_user(
        supabase=user_client,
        user_id=str(user.id),
        update_if_exists=False,
    )

    return AuthSessionResponse(
        access_token=session.access_token,
        refresh_token=getattr(session, "refresh_token", None),
        token_type="bearer",
        expires_in=getattr(session, "expires_in", None),
        user_id=str(user.id),
        email=str(getattr(user, "email", "")),
        shop=shop,
        requires_email_confirmation=False,
    )


@router.get(
    "/me",
    response_model=AuthMeResponse,
    summary="Profil Akun & Toko Aktif (Verifikasi Bearer JWT + RLS)",
)
def get_authenticated_profile(
    ctx: ShopContext = Depends(get_current_shop),
) -> AuthMeResponse:
    return AuthMeResponse(
        user_id=ctx.user.user_id,
        email=ctx.user.email,
        shop=ctx.shop,
    )

