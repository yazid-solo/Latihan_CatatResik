import base64
from dataclasses import dataclass
import json
import mimetypes
import time
from typing import Literal

from fastapi import HTTPException, status
from google import genai

from app.core.config import Settings
from app.schemas.ai import (
    GeminiExtractionOutput,
    ServicePriceCatalogItem,
    UnpaidTransactionCandidate,
)

MediaKind = Literal["audio", "image"]

# Pemetaan MIME browser/HP (Android webm, iPhone Safari audio/mp4, kamera jpg/heic)
# ke MIME resmi yang diterima Gemini Interactions API (`google-genai >= 3.5.0`).
AUDIO_MIME_MAP: dict[str, str] = {
    "audio/webm": "audio/webm",
    "audio/mp4": "audio/m4a",
    "audio/x-m4a": "audio/m4a",
    "audio/m4a": "audio/m4a",
    "audio/mpeg": "audio/mpeg",
    "audio/mp3": "audio/mp3",
    "audio/wav": "audio/wav",
    "audio/x-wav": "audio/wav",
    "audio/wave": "audio/wav",
    "audio/ogg": "audio/ogg",
    "audio/opus": "audio/opus",
    "audio/aac": "audio/aac",
    "audio/flac": "audio/flac",
    "audio/aiff": "audio/aiff",
}

IMAGE_MIME_MAP: dict[str, str] = {
    "image/jpeg": "image/jpeg",
    "image/jpg": "image/jpeg",
    "image/png": "image/png",
    "image/webp": "image/webp",
    "image/heic": "image/heic",
    "image/heif": "image/heif",
}

SYSTEM_INSTRUCTION = """Kamu adalah mesin ekstraksi data pembukuan profesional untuk aplikasi CatatResik (UMKM Laundry di Yogyakarta).
Tugasmu mengubah rekaman suara bahasa Indonesia/Jawa sehari-hari, foto nota cucian tulis tangan/cetak, foto struk belanja bahan, atau screenshot bukti transfer/QRIS menjadi JSON terstruktur sesuai schema.

ATURAN WAJIB (ANTI-HALUSINASI):
1. Klasifikasi `doc_type`:
   - `ORDER_LAUNDRY`: order cucian baru/nota cucian pelanggan.
   - `PENGELUARAN`: pembelian bahan/operasional toko (deterjen, pewangi, plastik, listrik, gas, dll.) atau foto struk belanja.
   - `BUKTI_BAYAR`: screenshot bukti transfer bank, QRIS, e-wallet (GoPay/OVO/Dana/ShopeePay), atau mobile banking pelunasan pelanggan.
2. DILARANG menghitung atau mengarang total tagihan `ORDER_LAUNDRY`!
   - Untuk setiap item cucian di `items`, cocokkan ke `matched_service_id` (UUID persis dari daftar harga toko) menggunakan nama maupun `aliases` (contoh: `R1`, `R2`, `Express Subuh`, `bc`, `seprei`, `antar jemput`).
   - Ekstrak `qty` sebagai angka desimal positif (misal "tiga setengah kilo" -> `3.5`, "setengah kilo" -> `0.5`, "satu" -> `1`).
   - Isi `explicit_unit_price` HANYA jika pembicara atau nota secara eksplisit menyebut nominal harga SATUAN (misal "sprei 12 ribu" -> `12000`, "jas 1 harga 20 ribu" -> `20000`).
   - WAJIB isi `explicit_unit_price = null` untuk layanan harga rentang (seperti Sprei, Bed Cover, Antar-Jemput) apabila nominal tidak disebutkan. JANGAN pernah menebak harga!
   - Jika item tidak ada di katalog toko (misal "jas", "sepatu", "boneka"), isi `matched_service_id = null`, `raw_label` sesuai ucapan/tulisan, dan `explicit_unit_price` jika disebut.
   - Jika foto nota kertas mencantumkan total manual, tulis angka persisnya pada `written_total_idr`.
3. Untuk `PENGELUARAN`:
   - Isi `expense_items` (biarkan `items` kosong `[]`).
   - `line_total_idr` adalah TOTAL Rupiah untuk satu baris item tersebut, BUKAN harga per satuan! Contoh: "Beli pewangi 2 jerigen 70 ribu sama plastik packing 25 ribu" -> `[{"name": "Pewangi", "qty_note": "2 jerigen", "line_total_idr": 70000}, {"name": "Plastik packing", "qty_note": null, "line_total_idr": 25000}]`.
   - Jika metode bayar pengeluaran tidak disebutkan, isi `payment_method = null`.
4. Untuk `BUKTI_BAYAR`:
   - Isi `payment_amount_idr` (integer Rupiah tanpa titik), `sender_name` (nama pengirim jika terbaca), dan `payment_method` (`QRIS` atau `TRANSFER`).
   - Bandingkan dengan daftar transaksi `BELUM_BAYAR` yang diberikan di konteks. Jika cocok dengan salah satu tagihan, isi `matched_unpaid_transaction_id` (UUID persis) dan `match_confidence` (0.0-1.0). Jika tidak ada yang cocok, isi `null`.
5. `transcript_or_summary` wajib akurat dan ringkas dalam bahasa Indonesia. Jika audio bising/kurang jelas atau harga rentang belum disebut, tuliskan peringatan singkat di `warning_note`.
"""


@dataclass(frozen=True)
class GeminiExtractionRun:
    extraction: GeminiExtractionOutput
    model_used: str
    latency_ms: int
    raw_text: str


def normalize_and_validate_media(
    content_type: str | None,
    filename: str | None,
) -> tuple[MediaKind, str]:
    """Validasi & normalisasi MIME type upload audio/gambar."""
    base_mime = (content_type or "").split(";")[0].strip().lower()

    if base_mime in ("", "application/octet-stream") and filename:
        guessed, _ = mimetypes.guess_type(filename)
        if guessed:
            base_mime = guessed.lower()
        elif filename.lower().endswith(".webm"):
            base_mime = "audio/webm"
        elif filename.lower().endswith(".m4a"):
            base_mime = "audio/m4a"
        elif filename.lower().endswith(".heic"):
            base_mime = "image/heic"

    if base_mime in AUDIO_MIME_MAP:
        return "audio", AUDIO_MIME_MAP[base_mime]
    if base_mime in IMAGE_MIME_MAP:
        return "image", IMAGE_MIME_MAP[base_mime]

    raise HTTPException(
        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        detail=(
            f"Format file '{content_type or filename or 'unknown'}' tidak didukung. "
            "Gunakan audio (webm, m4a, mp4, mp3, wav, ogg, aac) atau "
            "gambar (jpg, png, webp, heic)."
        ),
    )


def build_dynamic_prompt(
    shop_name: str,
    media_kind: MediaKind,
    catalog: list[ServicePriceCatalogItem],
    unpaid_transactions: list[UnpaidTransactionCandidate],
    hint: str | None = None,
) -> str:
    """Bangun konteks dinamis katalog toko & tagihan BELUM_BAYAR untuk Gemini."""
    catalog_payload = [
        {
            "id": item.id,
            "name": item.name,
            "category": item.category,
            "unit": item.unit,
            "pricing_type": item.pricing_type,
            "price_idr": item.price_idr,
            "min_price_idr": item.min_price_idr,
            "max_price_idr": item.max_price_idr,
            "aliases": item.aliases,
        }
        for item in catalog
        if item.is_active
    ]

    sections = [
        f"Nama Toko: {shop_name}",
        f"Jenis Input: {'REKAMAN SUARA' if media_kind == 'audio' else 'FOTO / GAMBAR'}",
        "Daftar Harga Aktif Toko (cocokkan ke field `id` yang tepat):",
        json.dumps(catalog_payload, ensure_ascii=False),
    ]

    if unpaid_transactions:
        unpaid_payload = [
            {
                "id": tx.id,
                "receipt_code": tx.receipt_code,
                "customer_name": tx.customer_name,
                "total_idr": tx.total_idr,
                "created_at": tx.created_at,
            }
            for tx in unpaid_transactions[:20]
        ]
        sections.extend(
            [
                "Daftar Maksimal 20 Tagihan BELUM_BAYAR Aktif Toko (gunakan untuk mencocokkan BUKTI_BAYAR):",
                json.dumps(unpaid_payload, ensure_ascii=False),
            ]
        )

    if hint and hint.strip():
        sections.append(f"Catatan Tambahan Pengguna: {hint.strip()}")

    sections.append(
        "Ekstrak input media terlampir menjadi JSON sesuai response_format schema."
    )
    return "\n\n".join(sections)


def _is_retryable_gemini_error(exc: Exception) -> bool:
    status_code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if status_code in (429, 500, 502, 503, 504):
        return True
    message = str(exc).lower()
    return any(
        token in message
        for token in ("429", "rate limit", "resource_exhausted", "quota", "unavailable", "503")
    )


def extract_with_gemini(
    *,
    settings: Settings,
    media_bytes: bytes,
    media_kind: MediaKind,
    mime_type: str,
    shop_name: str,
    catalog: list[ServicePriceCatalogItem],
    unpaid_transactions: list[UnpaidTransactionCandidate],
    hint: str | None = None,
) -> GeminiExtractionRun:
    """Ekstraksi multimodal nyata via `google-genai >= 3.5.0` Interactions API.

    WAJIB `store=False` agar audio/foto nota/bukti QRIS UMKM tidak disimpan di server AI.
    """
    api_keys = settings.gemini_api_keys
    if not api_keys:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "GEMINI_API_KEY belum dikonfigurasi di Backend/.env. "
                "Buat API key di Google AI Studio (aistudio.google.com/apikey)."
            ),
        )

    prompt_text = build_dynamic_prompt(
        shop_name=shop_name,
        media_kind=media_kind,
        catalog=catalog,
        unpaid_transactions=unpaid_transactions,
        hint=hint,
    )
    encoded_media = base64.b64encode(media_bytes).decode("ascii")
    media_block = {
        "type": media_kind,
        "data": encoded_media,
        "mime_type": mime_type,
    }
    response_format = {
        "type": "text",
        "mime_type": "application/json",
        "schema": GeminiExtractionOutput.model_json_schema(),
    }

    # Urutan eksekusi: (key utama, gemini-4-hydrogen) -> (key cadangan, gemini-4-hydrogen)
    # -> fallback cepat gemini-3.5-flash-lite jika rate-limit / unavailable.
    attempts: list[tuple[str, str]] = []
    primary_model = settings.GEMINI_MODEL.strip() or "gemini-4-hydrogen"
    fallback_model = settings.GEMINI_FALLBACK_MODEL.strip()
    for key in api_keys:
        attempts.append((key, primary_model))
    if fallback_model and fallback_model != primary_model:
        for key in api_keys:
            attempts.append((key, fallback_model))

    last_error: Exception | None = None
    started_at = time.perf_counter()

    for idx, (api_key, model_name) in enumerate(attempts):
        try:
            client = genai.Client(api_key=api_key)
            interaction = client.interactions.create(
                model=model_name,
                store=False,
                system_instruction=SYSTEM_INSTRUCTION,
                input=[
                    {"type": "text", "text": prompt_text},
                    media_block,
                ],
                response_format=response_format,
                generation_config={"temperature": 0.1},
            )
            raw_text = (interaction.output_text or "").strip()
            if not raw_text:
                raise ValueError("Gemini mengembalikan output kosong.")

            parsed = GeminiExtractionOutput.model_validate_json(raw_text)
            latency_ms = max(1, int((time.perf_counter() - started_at) * 1000))
            return GeminiExtractionRun(
                extraction=parsed,
                model_used=model_name,
                latency_ms=latency_ms,
                raw_text=raw_text,
            )
        except Exception as exc:
            last_error = exc
            has_next = idx < len(attempts) - 1
            if has_next and _is_retryable_gemini_error(exc):
                continue
            break

    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Gagal mengekstrak media dengan Gemini API: {last_error}",
    ) from last_error

