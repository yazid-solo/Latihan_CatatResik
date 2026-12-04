import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.ai import PaymentMethod, PaymentStatus, SourceType, TransactionType

LaundryStatus = Literal["DIPROSES", "SELESAI", "DIAMBIL"]


def normalize_wa_number(raw: str | None) -> str | None:
    """Sanitasi nomor WA ke format internasional Indonesia 628... (tanpa + atau spasi)."""
    if raw is None:
        return None
    digits = re.sub(r"\D+", "", raw.strip())
    if not digits:
        return None
    if digits.startswith("0"):
        digits = "62" + digits[1:]
    elif digits.startswith("8"):
        digits = "62" + digits
    if len(digits) < 9 or len(digits) > 16:
        raise ValueError("Nomor WhatsApp tidak valid (panjang harus 9-16 digit).")
    return digits


class OrderItemCreate(BaseModel):
    """Item pemasukan yang dikonfirmasi user di Kartu Konfirmasi 1-Tap."""

    service_id: str | None = None
    service_name: str = Field(min_length=1, max_length=120)
    category: str = Field(default="lainnya", max_length=40)
    unit: Literal["kg", "pcs", "trip"] = "pcs"
    qty: float = Field(gt=0)
    unit_price_idr: int = Field(ge=0)


class ExpenseItemCreate(BaseModel):
    """Baris pengeluaran bahan/operasional (total per baris)."""

    name: str = Field(min_length=1, max_length=160)
    qty_note: str | None = Field(default=None, max_length=60)
    line_total_idr: int = Field(ge=0)


class AIAuditMetadata(BaseModel):
    """Opsional: metadata dari `/api/v1/ai/extract` untuk disimpan ke `ai_audit_logs`."""

    raw_ai_json: dict[str, Any]
    was_edited: bool = False
    latency_ms: int | None = Field(default=None, ge=0)


class TransactionCreateRequest(BaseModel):
    """Payload `POST /api/v1/transactions` (total dihitung ulang di server Python!)."""

    type: TransactionType
    customer_name: str | None = Field(default=None, max_length=120)
    customer_wa: str | None = Field(default=None, max_length=30)
    items: list[OrderItemCreate] = Field(default_factory=list)
    expense_items: list[ExpenseItemCreate] = Field(default_factory=list)
    override_total_idr: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Opsional: dipakai HANYA jika pemilik memilih memakai angka total nota kertas "
            "yang berbeda dari hitungan katalog, atau untuk entri manual tanpa rincian item."
        ),
    )
    payment_status: PaymentStatus = "BELUM_BAYAR"
    payment_method: PaymentMethod | None = None
    laundry_status: LaundryStatus | None = None
    source_type: SourceType = "SUARA"
    ai_transcript: str | None = None
    receipt_image_path: str | None = Field(default=None, max_length=500)
    payment_proof_path: str | None = Field(default=None, max_length=500)
    ai_audit: AIAuditMetadata | None = None

    @field_validator("customer_wa")
    @classmethod
    def _validate_wa(cls, value: str | None) -> str | None:
        return normalize_wa_number(value)

    @field_validator("customer_name")
    @classmethod
    def _strip_customer_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def _validate_business_rules(self) -> "TransactionCreateRequest":
        if self.type == "PEMASUKAN":
            if not self.items and self.override_total_idr is None:
                raise ValueError(
                    "Transaksi PEMASUKAN wajib menyertakan minimal 1 item layanan "
                    "atau override_total_idr."
                )
            if self.laundry_status is None:
                self.laundry_status = "DIPROSES"
            if self.payment_status == "LUNAS" and self.payment_method is None:
                self.payment_method = "TUNAI"
            if self.payment_status == "BELUM_BAYAR":
                self.payment_method = None
        else:
            if not self.expense_items and self.override_total_idr is None:
                raise ValueError(
                    "Transaksi PENGELUARAN wajib menyertakan minimal 1 expense_item "
                    "atau override_total_idr."
                )
            # Sesuai CHECK constraint tabel transactions: PENGELUARAN wajib laundry_status = NULL
            self.laundry_status = None
            self.payment_status = "LUNAS"
            if self.payment_method is None:
                self.payment_method = "TUNAI"
        return self


class TransactionPayRequest(BaseModel):
    """Payload `PATCH /api/v1/transactions/{id}/pay` (pelunasan tagihan)."""

    payment_method: PaymentMethod = "QRIS"
    payment_proof_path: str | None = Field(
        default=None,
        max_length=500,
        description="Path bukti bayar di private bucket `receipts` (tidak menimpa `receipt_image_path`).",
    )


class TransactionStatusRequest(BaseModel):
    """Payload `PATCH /api/v1/transactions/{id}/status`."""

    laundry_status: LaundryStatus


class TransactionResponse(BaseModel):
    """Representasi baris tabel `public.transactions`."""

    model_config = ConfigDict(extra="ignore")

    id: str
    shop_id: str
    receipt_code: str
    type: TransactionType
    customer_name: str | None = None
    customer_wa: str | None = None
    items_json: list[dict[str, Any]] = Field(default_factory=list)
    total_idr: int
    payment_status: PaymentStatus
    payment_method: PaymentMethod | None = None
    laundry_status: LaundryStatus | None = None
    source_type: SourceType
    ai_transcript: str | None = None
    receipt_image_path: str | None = None
    payment_proof_path: str | None = None
    created_at: str
    completed_at: str | None = None
    paid_at: str | None = None

