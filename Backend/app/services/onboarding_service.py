from typing import Any

from fastapi import HTTPException, status
from supabase import Client

from app.schemas.shop import ShopInfo

# Preset tarif standar generik UMKM laundry (Blueprint Bab 7 — multi-tenant otomatis).
# Setiap pemilik toko bebas mengubah, menambah, atau menghapus lewat `/api/v1/prices`.
STANDARD_LAUNDRY_PRICES: list[dict[str, Any]] = [
    {
        "name": "Cuci Setrika Reguler",
        "category": "kiloan",
        "unit": "kg",
        "pricing_type": "fixed",
        "price_idr": 7000,
        "min_price_idr": None,
        "max_price_idr": None,
        "quick_prices": [],
        "aliases": ["reguler", "cuci setrika", "cuci setrika reguler", "kiloan", "biasa"],
        "is_active": True,
    },
    {
        "name": "Cuci Express",
        "category": "express",
        "unit": "kg",
        "pricing_type": "fixed",
        "price_idr": 12000,
        "min_price_idr": None,
        "max_price_idr": None,
        "quick_prices": [],
        "aliases": ["express", "kilat", "cepat", "sehari", "one day"],
        "is_active": True,
    },
    {
        "name": "Selimut / Sprei",
        "category": "satuan",
        "unit": "pcs",
        "pricing_type": "range",
        "price_idr": None,
        "min_price_idr": 10000,
        "max_price_idr": 15000,
        "quick_prices": [10000, 12000, 15000],
        "aliases": ["sprei", "seprei", "selimut"],
        "is_active": True,
    },
    {
        "name": "Bed Cover",
        "category": "satuan",
        "unit": "pcs",
        "pricing_type": "range",
        "price_idr": None,
        "min_price_idr": 25000,
        "max_price_idr": 40000,
        "quick_prices": [25000, 30000, 35000, 40000],
        "aliases": ["bed cover", "bc", "bedcover"],
        "is_active": True,
    },
    {
        "name": "Jas / Satuan",
        "category": "satuan",
        "unit": "pcs",
        "pricing_type": "fixed",
        "price_idr": 20000,
        "min_price_idr": None,
        "max_price_idr": None,
        "quick_prices": [],
        "aliases": ["jas", "satuan", "blazer", "jaket"],
        "is_active": True,
    },
    {
        "name": "Antar-Jemput",
        "category": "antar_jemput",
        "unit": "trip",
        "pricing_type": "range",
        "price_idr": None,
        "min_price_idr": 0,
        "max_price_idr": 10000,
        "quick_prices": [0, 5000, 10000],
        "aliases": ["antar jemput", "antar", "jemput", "ongkir", "delivery"],
        "is_active": True,
    },
]


def _initialize_standard_prices_if_empty(
    supabase: Client,
    shop_id: str,
) -> int:
    """Isi tarif standar generik laundry hanya jika katalog toko masih kosong (idempotent)."""
    existing_prices = (
        supabase.table("service_prices")
        .select("id")
        .eq("shop_id", shop_id)
        .limit(1)
        .execute()
    )
    if existing_prices.data:
        return 0

    rows_to_insert = [{**item, "shop_id": shop_id} for item in STANDARD_LAUNDRY_PRICES]
    inserted = supabase.table("service_prices").insert(rows_to_insert).execute()
    return len(inserted.data or [])


def ensure_shop_for_user(
    *,
    supabase: Client,
    user_id: str,
    shop_name: str | None = None,
    wa_number: str | None = None,
    update_if_exists: bool = False,
) -> tuple[ShopInfo, bool, int]:
    """Pastikan user terautentikasi memiliki 1 baris `shops` + katalog harga awal (RLS aktif).

    Idempotent: aman dipanggil saat registrasi, login, onboarding Google OAuth,
    maupun otomatis saat request API pertama.
    """
    try:
        existing_res = (
            supabase.table("shops")
            .select("id, user_id, shop_name, wa_number, created_at")
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gagal memuat profil toko dari Supabase: {exc}",
        ) from exc

    rows = existing_res.data or []
    created = False

    if rows:
        shop = ShopInfo.model_validate(rows[0])
        if update_if_exists:
            update_payload: dict[str, Any] = {}
            if shop_name and shop_name.strip():
                update_payload["shop_name"] = shop_name.strip()
            if wa_number is not None:
                update_payload["wa_number"] = wa_number
            if update_payload:
                try:
                    updated_res = (
                        supabase.table("shops")
                        .update(update_payload)
                        .eq("id", shop.id)
                        .eq("user_id", user_id)
                        .execute()
                    )
                    if updated_res.data:
                        shop = ShopInfo.model_validate(updated_res.data[0])
                except Exception as exc:
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail=f"Gagal memperbarui profil toko: {exc}",
                    ) from exc
    else:
        resolved_name = (shop_name or "").strip() or "Laundry Saya"
        insert_payload: dict[str, Any] = {
            "user_id": user_id,
            "shop_name": resolved_name,
            "wa_number": wa_number,
        }
        try:
            inserted_res = supabase.table("shops").insert(insert_payload).execute()
            if not inserted_res.data:
                raise ValueError("Insert tabel shops tidak mengembalikan data.")
            shop = ShopInfo.model_validate(inserted_res.data[0])
            created = True
        except Exception as exc:
            # Tangani race condition UNIQUE(user_id) saat dua request datang bersamaan
            if "duplicate key" in str(exc).lower() or "23505" in str(exc):
                retry_res = (
                    supabase.table("shops")
                    .select("id, user_id, shop_name, wa_number, created_at")
                    .eq("user_id", user_id)
                    .limit(1)
                    .execute()
                )
                if retry_res.data:
                    shop = ShopInfo.model_validate(retry_res.data[0])
                else:
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail=f"Gagal memuat ulang profil toko: {exc}",
                    ) from exc
            else:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Gagal membuat profil toko baru di Supabase: {exc}",
                ) from exc

    try:
        prices_initialized = _initialize_standard_prices_if_empty(supabase, shop.id)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Profil toko terbuat, namun gagal menginisialisasi daftar harga awal: {exc}",
        ) from exc

    return shop, created, prices_initialized

