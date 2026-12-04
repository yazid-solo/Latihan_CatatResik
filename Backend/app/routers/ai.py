from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from starlette.concurrency import run_in_threadpool

from app.core.auth import ShopContext, get_current_shop
from app.core.config import Settings, get_settings
from app.core.rate_limit import SlidingWindowRateLimiter
from app.schemas.ai import (
    AIExtractResponse,
    DocType,
    PaymentMethod,
    PaymentStatus,
    ServicePriceCatalogItem,
    TransactionType,
    UnpaidTransactionCandidate,
)
from app.schemas.transactions import normalize_wa_number
from app.services.gemini_service import (
    MediaKind,
    extract_with_gemini,
    normalize_and_validate_media,
)
from app.services.pricing_engine import price_extraction_result
from app.services.qris_matcher import match_qris_payment

router = APIRouter(prefix="/ai", tags=["AI Extraction"])

_settings_for_limiter = get_settings()
ai_rate_limiter = SlidingWindowRateLimiter(
    max_requests=_settings_for_limiter.AI_RATE_LIMIT_REQUESTS,
    window_seconds=_settings_for_limiter.AI_RATE_LIMIT_WINDOW_SECONDS,
)


def _derive_source_type(
    media_kind: MediaKind,
    doc_type: DocType,
) -> Literal["SUARA", "FOTO_NOTA", "FOTO_STRUK", "BUKTI_QRIS"]:
    if media_kind == "audio":
        return "SUARA"
    if doc_type == "PENGELUARAN":
        return "FOTO_STRUK"
    if doc_type == "BUKTI_BAYAR":
        return "BUKTI_QRIS"
    return "FOTO_NOTA"


def _fetch_active_catalog(ctx: ShopContext) -> list[ServicePriceCatalogItem]:
    response = (
        ctx.user.supabase.table("service_prices")
        .select(
            "id, name, category, unit, pricing_type, price_idr, "
            "min_price_idr, max_price_idr, quick_prices, aliases, is_active"
        )
        .eq("shop_id", ctx.shop.id)
        .eq("is_active", True)
        .order("created_at", desc=False)
        .execute()
    )
    return [ServicePriceCatalogItem.model_validate(row) for row in (response.data or [])]


def _fetch_recent_unpaid(ctx: ShopContext) -> list[UnpaidTransactionCandidate]:
    response = (
        ctx.user.supabase.table("transactions")
        .select("id, receipt_code, customer_name, customer_wa, total_idr, created_at")
        .eq("shop_id", ctx.shop.id)
        .eq("payment_status", "BELUM_BAYAR")
        .order("created_at", desc=True)
        .limit(20)
        .execute()
    )
    return [
        UnpaidTransactionCandidate.model_validate(row) for row in (response.data or [])
    ]


def _lookup_customer_wa_from_history(
    ctx: ShopContext,
    customer_name: str,
) -> str | None:
    """Auto-lookup nomor WA terakhir dari riwayat transaksi toko (indeks `idx_tx_shop_cust_wa`)."""
    cleaned_name = customer_name.strip()
    if not cleaned_name:
        return None
    escaped_name = (
        cleaned_name.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    )
    try:
        response = (
            ctx.user.supabase.table("transactions")
            .select("customer_wa")
            .eq("shop_id", ctx.shop.id)
            .ilike("customer_name", escaped_name)
            .not_.is_("customer_wa", "null")
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        rows = response.data or []
        if rows and rows[0].get("customer_wa"):
            return str(rows[0]["customer_wa"])
    except Exception:
        return None
    return None


async def _read_upload_bounded(file: UploadFile, max_bytes: int) -> bytes:
    """Baca upload per chunk agar payload > 4 MB ditolak segera tanpa membebani memori."""
    chunks: list[bytes] = []
    total_size = 0
    chunk_size = 64 * 1024

    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        total_size += len(chunk)
        if total_size > max_bytes:
            max_mb = max_bytes / (1024 * 1024)
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"Ukuran file melebihi batas maksimal {max_mb:.0f} MB.",
            )
        chunks.append(chunk)

    if total_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File upload kosong (0 byte). Unggah rekaman suara atau foto yang valid.",
        )

    return b"".join(chunks)


@router.post(
    "/extract",
    response_model=AIExtractResponse,
    summary="Ekstrak Suara / Foto Nota / Struk / Bukti QRIS (Gemini 4 Hydrogen)",
    description=(
        "Menerima upload audio atau gambar (maks 4 MB), mengirim ke `gemini-4-hydrogen` "
        "dengan `store=False` + konteks katalog harga aktif milik toko (via RLS JWT), "
        "lalu menghitung seluruh subtotal & total secara deterministik di Python "
        "(`pricing_engine.py`) serta mencocokkan bukti QRIS ke tagihan `BELUM_BAYAR` "
        "(`qris_matcher.py`)."
    ),
)
async def extract_media_endpoint(
    file: UploadFile = File(
        ...,
        description="File suara (webm/m4a/mp4/mp3/wav/ogg) atau foto (jpg/png/webp/heic), maks 4 MB.",
    ),
    hint: str | None = Form(
        default=None,
        max_length=240,
        description="Opsional: catatan singkat tambahan untuk membantu konteks ekstraksi.",
    ),
    ctx: ShopContext = Depends(get_current_shop),
    settings: Settings = Depends(get_settings),
) -> AIExtractResponse:
    ai_rate_limiter.check(ctx.user.user_id)

    media_kind, normalized_mime = normalize_and_validate_media(
        file.content_type, file.filename
    )
    media_bytes = await _read_upload_bounded(file, settings.MAX_UPLOAD_BYTES)

    # 1. Muat konteks dinamis toko nyata dari Supabase (RLS aktif lewat JWT user!)
    try:
        catalog = await run_in_threadpool(_fetch_active_catalog, ctx)
        unpaid_transactions = (
            await run_in_threadpool(_fetch_recent_unpaid, ctx)
            if media_kind == "image"
            else []
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gagal memuat katalog atau tagihan toko dari Supabase: {exc}",
        ) from exc

    # 2. Panggil Gemini 4 Hydrogen (`store=False`, Structured Output Pydantic v2)
    ai_run = await run_in_threadpool(
        extract_with_gemini,
        settings=settings,
        media_bytes=media_bytes,
        media_kind=media_kind,
        mime_type=normalized_mime,
        shop_name=ctx.shop.shop_name,
        catalog=catalog,
        unpaid_transactions=unpaid_transactions,
        hint=hint,
    )
    extraction = ai_run.extraction

    # 3. Deterministic Pricing Engine (100% Python, AI dilarang menentukan total akhir!)
    priced = price_extraction_result(extraction, catalog)

    # 4. Smart QRIS Auto-Matcher jika dokumen adalah BUKTI_BAYAR
    qris_match = None
    if extraction.doc_type == "BUKTI_BAYAR":
        if not unpaid_transactions:
            # Jika misalnya user menyebut/mengirim bukti bayar via jalur audio
            try:
                unpaid_transactions = await run_in_threadpool(_fetch_recent_unpaid, ctx)
            except Exception:
                unpaid_transactions = []
        qris_match = match_qris_payment(extraction, unpaid_transactions)

    # 5. Sanitasi & Auto-lookup nomor WA pelanggan dari riwayat transaksi toko
    customer_wa: str | None = None
    customer_wa_source: Literal["extracted", "history_lookup"] | None = None
    if extraction.customer_wa:
        try:
            customer_wa = normalize_wa_number(extraction.customer_wa)
            if customer_wa:
                customer_wa_source = "extracted"
        except ValueError:
            customer_wa = None

    if customer_wa is None and extraction.customer_name:
        looked_up = await run_in_threadpool(
            _lookup_customer_wa_from_history, ctx, extraction.customer_name
        )
        if looked_up:
            customer_wa = looked_up
            customer_wa_source = "history_lookup"

    # 6. Normalisasi status bayar, metode bayar, dan jenis transaksi
    transaction_type: TransactionType = (
        "PENGELUARAN" if extraction.doc_type == "PENGELUARAN" else "PEMASUKAN"
    )
    source_type = _derive_source_type(media_kind, extraction.doc_type)

    if extraction.doc_type == "PENGELUARAN":
        payment_status: PaymentStatus = "LUNAS"
        payment_method: PaymentMethod | None = extraction.payment_method or "TUNAI"
    elif extraction.doc_type == "BUKTI_BAYAR":
        payment_status = "LUNAS"
        payment_method = extraction.payment_method or "QRIS"
    else:
        payment_status = extraction.payment_status or "BELUM_BAYAR"
        if payment_status == "LUNAS":
            payment_method = extraction.payment_method or "TUNAI"
        else:
            payment_method = None

    return AIExtractResponse(
        doc_type=extraction.doc_type,
        transaction_type=transaction_type,
        source_type=source_type,
        transcript_or_summary=extraction.transcript_or_summary,
        customer_name=extraction.customer_name,
        customer_wa=customer_wa,
        customer_wa_source=customer_wa_source,
        items=priced["items"],
        expense_items=priced["expense_items"],
        calculated_total_idr=priced["calculated_total_idr"],
        written_total_idr=extraction.written_total_idr,
        has_total_mismatch=priced["has_total_mismatch"],
        total_mismatch_message=priced["total_mismatch_message"],
        has_unresolved_prices=priced["has_unresolved_prices"],
        payment_status=payment_status,
        payment_method=payment_method,
        qris_match=qris_match,
        warnings=priced["warnings"],
        model_used=ai_run.model_used,
        latency_ms=ai_run.latency_ms,
        raw_ai_json=extraction.model_dump(mode="json"),
    )
