from datetime import datetime, timezone
import re

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.auth import ShopContext, get_current_shop
from app.schemas.ai import PaymentStatus, TransactionType
from app.schemas.transactions import (
    LaundryStatus,
    TransactionCreateRequest,
    TransactionPayRequest,
    TransactionResponse,
    TransactionStatusRequest,
)
from app.services.pricing_engine import compute_confirmed_transaction

router = APIRouter(prefix="/transactions", tags=["Transactions"])

_RECEIPT_CODE_RE = re.compile(r"^#CR-(\d+)$", re.IGNORECASE)


def _validate_shop_storage_path(path: str | None, shop_id: str, field_name: str) -> str | None:
    """Pastikan path file di private bucket `receipts` milik shop aktif dan bebas path traversal."""
    if path is None:
        return None
    cleaned = path.strip()
    if not cleaned:
        return None
    if ".." in cleaned or cleaned.startswith("/") or "\\" in cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Format {field_name} tidak valid.",
        )
    if not cleaned.startswith(f"{shop_id}/"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"{field_name} harus berada di dalam folder toko sendiri ({shop_id}/...).",
        )
    return cleaned


def _generate_next_receipt_code(ctx: ShopContext) -> str:
    """Bangkitkan kode nota berurutan per toko (`#CR-001`, `#CR-002`, ...)."""
    response = (
        ctx.user.supabase.table("transactions")
        .select("receipt_code")
        .eq("shop_id", ctx.shop.id)
        .order("created_at", desc=True)
        .limit(50)
        .execute()
    )
    max_seq = 0
    for row in response.data or []:
        code = str(row.get("receipt_code", ""))
        match = _RECEIPT_CODE_RE.match(code.strip())
        if match:
            max_seq = max(max_seq, int(match.group(1)))
    return f"#CR-{max_seq + 1:03d}"


@router.get(
    "",
    response_model=list[TransactionResponse],
    summary="Daftar Transaksi Toko (RLS Aktif)",
)
def list_transactions(
    type: TransactionType | None = Query(default=None),
    payment_status: PaymentStatus | None = Query(default=None),
    laundry_status: LaundryStatus | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    ctx: ShopContext = Depends(get_current_shop),
) -> list[TransactionResponse]:
    try:
        query = (
            ctx.user.supabase.table("transactions")
            .select("*")
            .eq("shop_id", ctx.shop.id)
        )
        if type is not None:
            query = query.eq("type", type)
        if payment_status is not None:
            query = query.eq("payment_status", payment_status)
        if laundry_status is not None:
            query = query.eq("laundry_status", laundry_status)

        response = query.order("created_at", desc=True).limit(limit).execute()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gagal memuat daftar transaksi: {exc}",
        ) from exc

    return [TransactionResponse.model_validate(row) for row in (response.data or [])]


@router.post(
    "",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Simpan Transaksi Baru (Hitung Ulang Total di Server + Audit Log AI)",
)
def create_transaction(
    payload: TransactionCreateRequest,
    ctx: ShopContext = Depends(get_current_shop),
) -> TransactionResponse:
    receipt_image_path = _validate_shop_storage_path(
        payload.receipt_image_path, ctx.shop.id, "receipt_image_path"
    )
    payment_proof_path = _validate_shop_storage_path(
        payload.payment_proof_path, ctx.shop.id, "payment_proof_path"
    )
    items_json, server_total_idr = compute_confirmed_transaction(
        transaction_type=payload.type,
        order_items=payload.items,
        expense_items=payload.expense_items,
        override_total_idr=payload.override_total_idr,
    )

    now_iso = datetime.now(timezone.utc).isoformat()
    paid_at = now_iso if payload.payment_status == "LUNAS" else None
    completed_at = now_iso if payload.laundry_status == "SELESAI" else None

    created_row: dict | None = None
    last_error: Exception | None = None

    # Retry ringan jika terjadi tabrakan UNIQUE(shop_id, receipt_code) bersamaan
    for attempt in range(3):
        receipt_code = _generate_next_receipt_code(ctx)
        if attempt > 0:
            # Naikkan suffix angka bila ada insert paralel
            seq = int(receipt_code.replace("#CR-", "")) + attempt
            receipt_code = f"#CR-{seq:03d}"

        record = {
            "shop_id": ctx.shop.id,
            "receipt_code": receipt_code,
            "type": payload.type,
            "customer_name": payload.customer_name,
            "customer_wa": payload.customer_wa,
            "items_json": items_json,
            "total_idr": server_total_idr,
            "payment_status": payload.payment_status,
            "payment_method": payload.payment_method,
            "laundry_status": payload.laundry_status,
            "source_type": payload.source_type,
            "ai_transcript": payload.ai_transcript,
            "receipt_image_path": receipt_image_path,
            "payment_proof_path": payment_proof_path,
            "completed_at": completed_at,
            "paid_at": paid_at,
        }
        try:
            res = ctx.user.supabase.table("transactions").insert(record).execute()
            if res.data:
                created_row = res.data[0]
                break
        except Exception as exc:
            last_error = exc
            if "duplicate key" in str(exc).lower() or "23505" in str(exc):
                continue
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Gagal menyimpan transaksi ke Supabase: {exc}",
            ) from exc

    if created_row is None:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gagal menyimpan transaksi setelah beberapa percobaan: {last_error}",
        )

    # Catat log audit AI jika transaksi berasal dari ekstraksi AI
    if payload.ai_audit is not None:
        try:
            ctx.user.supabase.table("ai_audit_logs").insert(
                {
                    "shop_id": ctx.shop.id,
                    "transaction_id": created_row["id"],
                    "source_type": payload.source_type,
                    "raw_ai_json": payload.ai_audit.raw_ai_json,
                    "was_edited": payload.ai_audit.was_edited,
                    "latency_ms": payload.ai_audit.latency_ms,
                }
            ).execute()
        except Exception:
            # Kegagalan audit log tidak boleh membatalkan transaksi yang sudah tersimpan
            pass

    return TransactionResponse.model_validate(created_row)


@router.patch(
    "/{transaction_id}/pay",
    response_model=TransactionResponse,
    summary="Lunasi Tagihan BELUM_BAYAR (Idempotent, Anti Omzet Ganda)",
)
def pay_transaction(
    transaction_id: str,
    payload: TransactionPayRequest,
    ctx: ShopContext = Depends(get_current_shop),
) -> TransactionResponse:
    existing_res = (
        ctx.user.supabase.table("transactions")
        .select("*")
        .eq("id", transaction_id)
        .eq("shop_id", ctx.shop.id)
        .limit(1)
        .execute()
    )
    rows = existing_res.data or []
    if not rows:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaksi tidak ditemukan pada toko ini.",
        )

    existing = rows[0]
    if existing.get("payment_status") == "LUNAS":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Tagihan {existing.get('receipt_code')} sudah berstatus LUNAS.",
        )

    update_fields: dict[str, object] = {
        "payment_status": "LUNAS",
        "payment_method": payload.payment_method,
        "paid_at": datetime.now(timezone.utc).isoformat(),
    }
    if payload.payment_proof_path:
        # Simpan di kolom terpisah agar TIDAK menimpa `receipt_image_path`
        update_fields["payment_proof_path"] = _validate_shop_storage_path(
            payload.payment_proof_path, ctx.shop.id, "payment_proof_path"
        )

    updated = (
        ctx.user.supabase.table("transactions")
        .update(update_fields)
        .eq("id", transaction_id)
        .eq("shop_id", ctx.shop.id)
        .eq("payment_status", "BELUM_BAYAR")
        .execute()
    )
    if not updated.data:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Tagihan sudah dilunasi oleh permintaan lain.",
        )

    return TransactionResponse.model_validate(updated.data[0])


@router.patch(
    "/{transaction_id}/status",
    response_model=TransactionResponse,
    summary="Ubah Status Cucian (DIPROSES -> SELESAI -> DIAMBIL)",
)
def update_laundry_status(
    transaction_id: str,
    payload: TransactionStatusRequest,
    ctx: ShopContext = Depends(get_current_shop),
) -> TransactionResponse:
    existing_res = (
        ctx.user.supabase.table("transactions")
        .select("id, type, completed_at")
        .eq("id", transaction_id)
        .eq("shop_id", ctx.shop.id)
        .limit(1)
        .execute()
    )
    rows = existing_res.data or []
    if not rows:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaksi tidak ditemukan pada toko ini.",
        )

    existing = rows[0]
    if existing.get("type") != "PEMASUKAN":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status cucian hanya berlaku untuk transaksi PEMASUKAN (order laundry).",
        )

    update_fields: dict[str, object] = {"laundry_status": payload.laundry_status}
    if payload.laundry_status == "SELESAI" and not existing.get("completed_at"):
        update_fields["completed_at"] = datetime.now(timezone.utc).isoformat()

    updated = (
        ctx.user.supabase.table("transactions")
        .update(update_fields)
        .eq("id", transaction_id)
        .eq("shop_id", ctx.shop.id)
        .execute()
    )
    if not updated.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gagal memperbarui status cucian.",
        )

    return TransactionResponse.model_validate(updated.data[0])
