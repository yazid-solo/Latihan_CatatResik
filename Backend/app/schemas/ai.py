from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


DocType = Literal["ORDER_LAUNDRY", "PENGELUARAN", "BUKTI_BAYAR"]
TransactionType = Literal["PEMASUKAN", "PENGELUARAN"]
PaymentStatus = Literal["LUNAS", "BELUM_BAYAR"]
PaymentMethod = Literal["TUNAI", "QRIS", "TRANSFER"]
SourceType = Literal["SUARA", "FOTO_NOTA", "FOTO_STRUK", "BUKTI_QRIS", "MANUAL"]
ServiceUnit = Literal["kg", "pcs", "trip"]


# ---------------------------------------------------------------------------
# 1. Skema Structured Output Murni untuk Gemini (`gemini-4-hydrogen`)
#    PENTING: Gemini DILARANG menghitung total akhir order laundry.
# ---------------------------------------------------------------------------


class AIOrderItem(BaseModel):
    """Satu item layanan laundry yang diekstrak oleh AI (tanpa subtotal)."""

    matched_service_id: str | None = Field(
        default=None,
        description=(
            "UUID layanan yang paling cocok dari daftar harga aktif toko, "
            "atau null jika item tidak ada di katalog (custom fallback)."
        ),
    )
    raw_label: str = Field(
        min_length=1,
        description="Nama atau singkatan layanan seperti yang disebut/tertulis (misal 'R1', 'bed cover', 'jas').",
    )
    qty: float = Field(
        gt=0,
        description="Jumlah berat/satuan/trip dalam angka desimal positif (misal 3.5 untuk 3,5 kg, 1 untuk 1 pcs).",
    )
    unit: ServiceUnit = Field(
        default="pcs",
        description="Satuan item: 'kg', 'pcs', atau 'trip'.",
    )
    explicit_unit_price: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Harga SATUAN per kg/pcs/trip dalam Rupiah HANYA jika disebutkan secara eksplisit "
            "oleh pembicara atau tertulis di nota (misal 'sprei 12 ribu' -> 12000). "
            "WAJIB null jika tidak disebutkan secara eksplisit!"
        ),
    )


class AIExpenseItem(BaseModel):
    """Satu baris pengeluaran bahan/operasional toko (total per baris, BUKAN harga satuan)."""

    name: str = Field(
        min_length=1,
        description="Nama barang/keperluan pengeluaran (misal 'Pewangi', 'Plastik packing', 'Deterjen').",
    )
    qty_note: str | None = Field(
        default=None,
        description="Catatan jumlah/kemasan untuk informasi saja (misal '2 jerigen', '1 pack').",
    )
    line_total_idr: int = Field(
        ge=0,
        description=(
            "TOTAL harga untuk baris pengeluaran ini dalam Rupiah (BUKAN harga satuan). "
            "Contoh: 'Beli pewangi 2 jerigen 70 ribu' -> line_total_idr = 70000."
        ),
    )


class GeminiExtractionOutput(BaseModel):
    """Skema Structured Output resmi dari Gemini 4 Hydrogen (Pydantic v2)."""

    doc_type: DocType = Field(
        description=(
            "Klasifikasi input: 'ORDER_LAUNDRY' untuk order/nota cucian pelanggan, "
            "'PENGELUARAN' untuk beli bahan/struk belanja operasional, "
            "'BUKTI_BAYAR' untuk screenshot bukti transfer/QRIS pelunasan."
        ),
    )
    transcript_or_summary: str = Field(
        min_length=1,
        description="Transkrip verbatim bahasa Indonesia untuk suara, atau ringkasan isi nota/struk/bukti bayar.",
    )
    customer_name: str | None = Field(
        default=None,
        description="Nama pelanggan atau pengirim transfer jika ada (misal 'Mas Andi', 'Mbak Nisa').",
    )
    customer_wa: str | None = Field(
        default=None,
        description="Nomor WhatsApp/HP pelanggan jika tertulis di nota atau diucapkan, else null.",
    )
    items: list[AIOrderItem] = Field(
        default_factory=list,
        description="Daftar item cucian (hanya diisi jika doc_type = 'ORDER_LAUNDRY').",
    )
    expense_items: list[AIExpenseItem] = Field(
        default_factory=list,
        description="Daftar baris pengeluaran dengan line_total_idr (hanya diisi jika doc_type = 'PENGELUARAN').",
    )
    written_total_idr: int | None = Field(
        default=None,
        ge=0,
        description="Total angka manual yang tertulis di foto nota/struk kertas jika terbaca, else null.",
    )
    payment_amount_idr: int | None = Field(
        default=None,
        ge=0,
        description="Nominal pembayaran yang terbaca pada screenshot bukti transfer/QRIS (doc_type = 'BUKTI_BAYAR').",
    )
    sender_name: str | None = Field(
        default=None,
        description="Nama pengirim pada screenshot bukti transfer/QRIS jika berbeda/terbaca jelas.",
    )
    payment_status: PaymentStatus | None = Field(
        default=None,
        description="'LUNAS' jika sudah dibayar, 'BELUM_BAYAR' jika belum dibayar, null jika tidak disebutkan.",
    )
    payment_method: PaymentMethod | None = Field(
        default=None,
        description="'TUNAI', 'QRIS', atau 'TRANSFER' jika disebutkan/terlihat, else null.",
    )
    matched_unpaid_transaction_id: str | None = Field(
        default=None,
        description=(
            "UUID transaksi BELUM_BAYAR yang paling cocok dari daftar konteks saat doc_type = 'BUKTI_BAYAR', "
            "atau null jika tidak ada yang cocok."
        ),
    )
    match_confidence: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Tingkat keyakinan AI (0.0 sampai 1.0) untuk kecocokan bukti bayar dengan tagihan lama.",
    )
    warning_note: str | None = Field(
        default=None,
        description="Catatan peringatan singkat jika suara kurang jelas, harga rentang belum disebut, atau nota buram.",
    )


# ---------------------------------------------------------------------------
# 2. Model Katalog & Tagihan Internal (Data Nyata dari Supabase RLS)
# ---------------------------------------------------------------------------


class ServicePriceCatalogItem(BaseModel):
    """Representasi baris tabel `public.service_prices` milik toko."""

    model_config = ConfigDict(extra="ignore")

    id: str
    name: str
    category: str
    unit: str
    pricing_type: Literal["fixed", "range"]
    price_idr: int | None = None
    min_price_idr: int | None = None
    max_price_idr: int | None = None
    quick_prices: list[int] = Field(default_factory=list)
    aliases: list[str] = Field(default_factory=list)
    is_active: bool = True

    @field_validator("quick_prices", mode="before")
    @classmethod
    def _coerce_quick_prices(cls, value: Any) -> list[int]:
        if value is None:
            return []
        return [int(v) for v in value]

    @field_validator("aliases", mode="before")
    @classmethod
    def _coerce_aliases(cls, value: Any) -> list[str]:
        if value is None:
            return []
        return [str(v) for v in value]


class UnpaidTransactionCandidate(BaseModel):
    """Ringkasan transaksi BELUM_BAYAR untuk konteks Smart QRIS Auto-Matcher."""

    model_config = ConfigDict(extra="ignore")

    id: str
    receipt_code: str
    customer_name: str | None = None
    customer_wa: str | None = None
    total_idr: int
    created_at: str


# ---------------------------------------------------------------------------
# 3. Output Deterministik Pricing Engine & Smart QRIS Matcher (Response API)
# ---------------------------------------------------------------------------


class PricedOrderItem(BaseModel):
    """Item order laundry yang tarif & subtotalnya dihitung murni oleh Python."""

    service_id: str | None = None
    service_name: str
    raw_label: str
    category: str
    unit: str
    qty: float
    pricing_type: Literal["fixed", "range", "custom"]
    unit_price_idr: int | None = None
    subtotal_idr: int = 0
    needs_price_pick: bool = False
    min_price_idr: int | None = None
    max_price_idr: int | None = None
    quick_prices: list[int] = Field(default_factory=list)
    is_custom_item: bool = False
    price_note: str | None = None


class PricedExpenseItem(BaseModel):
    """Baris pengeluaran bahan/operasional yang dijumlahkan murni oleh Python."""

    name: str
    qty_note: str | None = None
    line_total_idr: int


class QRISMatchCandidate(BaseModel):
    """Kandidat tagihan BELUM_BAYAR yang cocok dengan bukti transfer/QRIS."""

    transaction_id: str
    receipt_code: str
    customer_name: str | None = None
    customer_wa: str | None = None
    total_idr: int
    created_at: str
    confidence: float = Field(ge=0.0, le=1.0)
    amount_diff_idr: int
    match_reasons: list[str] = Field(default_factory=list)


class QRISMatchResult(BaseModel):
    """Hasil pencocokan Smart QRIS Auto-Matcher (anti omzet ganda)."""

    detected_amount_idr: int | None = None
    detected_sender_name: str | None = None
    best_match: QRISMatchCandidate | None = None
    candidates: list[QRISMatchCandidate] = Field(default_factory=list)
    recommended_action: Literal["PAY_EXISTING", "CREATE_NEW"] = "CREATE_NEW"


class AIExtractResponse(BaseModel):
    """Response final `POST /api/v1/ai/extract` siap konsumsi ConfirmationSheet 1-Tap."""

    doc_type: DocType
    transaction_type: TransactionType
    source_type: Literal["SUARA", "FOTO_NOTA", "FOTO_STRUK", "BUKTI_QRIS"]
    transcript_or_summary: str
    customer_name: str | None = None
    customer_wa: str | None = None
    customer_wa_source: Literal["extracted", "history_lookup"] | None = None
    items: list[PricedOrderItem] = Field(default_factory=list)
    expense_items: list[PricedExpenseItem] = Field(default_factory=list)
    calculated_total_idr: int = Field(ge=0)
    written_total_idr: int | None = None
    has_total_mismatch: bool = False
    total_mismatch_message: str | None = None
    has_unresolved_prices: bool = False
    payment_status: PaymentStatus
    payment_method: PaymentMethod | None = None
    qris_match: QRISMatchResult | None = None
    warnings: list[str] = Field(default_factory=list)
    model_used: str
    latency_ms: int = Field(ge=0)
    raw_ai_json: dict[str, Any]

