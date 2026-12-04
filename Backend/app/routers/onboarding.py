from fastapi import APIRouter, Depends

from app.core.auth import AuthenticatedUser, ShopContext, get_current_shop, get_current_user
from app.schemas.shop import ShopInfo, ShopSetupRequest, ShopSetupResponse
from app.services.onboarding_service import ensure_shop_for_user

router = APIRouter(prefix="/shops", tags=["Shops & Onboarding"])


@router.post(
    "/setup",
    response_model=ShopSetupResponse,
    summary="Setup / Perbarui Profil Toko & Katalog Awal Otomatis",
    description=(
        "Idempotent (1 akun = 1 toko). Dipanggil setelah pendaftaran Google OAuth / Email "
        "untuk mengatur nama usaha & nomor WA toko serta mengisi tarif standar laundry "
        "secara otomatis jika katalog masih kosong."
    ),
)
def setup_shop(
    payload: ShopSetupRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ShopSetupResponse:
    shop, created, prices_initialized = ensure_shop_for_user(
        supabase=current_user.supabase,
        user_id=current_user.user_id,
        shop_name=payload.shop_name,
        wa_number=payload.wa_number,
        update_if_exists=True,
    )
    return ShopSetupResponse(
        shop=shop,
        created=created,
        prices_initialized=prices_initialized,
    )


@router.get(
    "/me",
    response_model=ShopInfo,
    summary="Ambil Profil Toko Milik Akun Aktif",
)
def get_my_shop(
    ctx: ShopContext = Depends(get_current_shop),
) -> ShopInfo:
    return ctx.shop

