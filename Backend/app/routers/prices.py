from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import ValidationError

from app.core.auth import ShopContext, get_current_shop
from app.schemas.shop import (
    ServicePriceCreateRequest,
    ServicePriceResponse,
    ServicePriceUpdateRequest,
)

router = APIRouter(prefix="/prices", tags=["Service Prices"])


@router.get(
    "",
    response_model=list[ServicePriceResponse],
    summary="Daftar Harga Layanan Toko (Tetap & Rentang + Aliases)",
)
def list_prices(
    include_inactive: bool = Query(default=False),
    ctx: ShopContext = Depends(get_current_shop),
) -> list[ServicePriceResponse]:
    try:
        query = (
            ctx.user.supabase.table("service_prices")
            .select("*")
            .eq("shop_id", ctx.shop.id)
        )
        if not include_inactive:
            query = query.eq("is_active", True)
        res = query.order("created_at", desc=False).execute()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gagal memuat daftar harga toko: {exc}",
        ) from exc

    return [ServicePriceResponse.model_validate(row) for row in (res.data or [])]


@router.post(
    "",
    response_model=ServicePriceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Tambah Layanan Harga Baru (Langsung Aktif untuk AI)",
)
def create_price(
    payload: ServicePriceCreateRequest,
    ctx: ShopContext = Depends(get_current_shop),
) -> ServicePriceResponse:
    record = {
        "shop_id": ctx.shop.id,
        **payload.model_dump(),
    }
    try:
        res = ctx.user.supabase.table("service_prices").insert(record).execute()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gagal menambah layanan harga: {exc}",
        ) from exc

    if not res.data:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase tidak mengembalikan layanan yang baru dibuat.",
        )
    return ServicePriceResponse.model_validate(res.data[0])


@router.put(
    "/{price_id}",
    response_model=ServicePriceResponse,
    summary="Perbarui Layanan, Tarif Tetap/Rentang, atau Aliases",
)
def update_price(
    price_id: str,
    payload: ServicePriceUpdateRequest,
    ctx: ShopContext = Depends(get_current_shop),
) -> ServicePriceResponse:
    existing_res = (
        ctx.user.supabase.table("service_prices")
        .select("*")
        .eq("id", price_id)
        .eq("shop_id", ctx.shop.id)
        .limit(1)
        .execute()
    )
    rows = existing_res.data or []
    if not rows:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Layanan harga tidak ditemukan pada toko ini.",
        )

    existing = rows[0]
    patch = payload.model_dump(exclude_unset=True)
    merged = {
        "name": patch.get("name", existing["name"]),
        "category": patch.get("category", existing["category"]),
        "unit": patch.get("unit", existing["unit"]),
        "pricing_type": patch.get("pricing_type", existing["pricing_type"]),
        "price_idr": patch.get("price_idr", existing.get("price_idr")),
        "min_price_idr": patch.get("min_price_idr", existing.get("min_price_idr")),
        "max_price_idr": patch.get("max_price_idr", existing.get("max_price_idr")),
        "quick_prices": patch.get("quick_prices", existing.get("quick_prices") or []),
        "aliases": patch.get("aliases", existing.get("aliases") or []),
        "is_active": patch.get("is_active", existing.get("is_active", True)),
    }

    try:
        validated = ServicePriceCreateRequest.model_validate(merged)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=exc.errors(),
        ) from exc

    try:
        updated_res = (
            ctx.user.supabase.table("service_prices")
            .update(validated.model_dump())
            .eq("id", price_id)
            .eq("shop_id", ctx.shop.id)
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gagal memperbarui layanan harga: {exc}",
        ) from exc

    if not updated_res.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Layanan harga tidak ditemukan saat pembaruan.",
        )
    return ServicePriceResponse.model_validate(updated_res.data[0])


@router.delete(
    "/{price_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Hapus Layanan dari Daftar Harga Toko",
)
def delete_price(
    price_id: str,
    ctx: ShopContext = Depends(get_current_shop),
) -> Response:
    try:
        deleted_res = (
            ctx.user.supabase.table("service_prices")
            .delete()
            .eq("id", price_id)
            .eq("shop_id", ctx.shop.id)
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gagal menghapus layanan harga: {exc}",
        ) from exc

    if not deleted_res.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Layanan harga tidak ditemukan pada toko ini.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)

