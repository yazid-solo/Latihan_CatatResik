import re
from typing import Any

from app.schemas.ai import (
    AIOrderItem,
    GeminiExtractionOutput,
    PricedExpenseItem,
    PricedOrderItem,
    ServicePriceCatalogItem,
)
from app.schemas.transactions import ExpenseItemCreate, OrderItemCreate


def format_rupiah(amount: int) -> str:
    """Format nominal integer ke string Rupiah Indonesia (misal 58000 -> 'Rp58.000')."""
    formatted = f"{amount:,}".replace(",", ".")
    return f"Rp{formatted}"


def _normalize_label(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]+", " ", text.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def resolve_catalog_service(
    item: AIOrderItem,
    catalog: list[ServicePriceCatalogItem],
) -> ServicePriceCatalogItem | None:
    """Cari layanan aktif di katalog toko: ID exact match dulu, lalu fallback nama/alias."""
    active_services = [s for s in catalog if s.is_active]

    if item.matched_service_id:
        target_id = item.matched_service_id.strip().lower()
        for service in active_services:
            if service.id.strip().lower() == target_id:
                return service

    # Fallback deterministik jika AI mengembalikan label/alias alih-alih UUID
    candidates = [_normalize_label(item.raw_label)]
    if item.matched_service_id:
        candidates.append(_normalize_label(item.matched_service_id))

    for candidate in candidates:
        if not candidate:
            continue
        for service in active_services:
            if _normalize_label(service.name) == candidate:
                return service
            for alias in service.aliases:
                if _normalize_label(alias) == candidate:
                    return service

    return None


def _build_quick_prices(service: ServicePriceCatalogItem) -> list[int]:
    if service.quick_prices:
        return sorted(set(service.quick_prices))
    if service.min_price_idr is not None and service.max_price_idr is not None:
        if service.min_price_idr == service.max_price_idr:
            return [service.min_price_idr]
        return [service.min_price_idr, service.max_price_idr]
    return []


def price_extraction_result(
    extraction: GeminiExtractionOutput,
    catalog: list[ServicePriceCatalogItem],
) -> dict[str, Any]:
    """Deterministic Pricing Engine (100% Python, bebas halusinasi matematika AI).

    Menghitung subtotal dan total untuk `ORDER_LAUNDRY`, `PENGELUARAN`, dan `BUKTI_BAYAR`,
    mendeteksi layanan harga rentang (`needs_price_pick`), mendukung item non-katalog,
    serta mendeteksi selisih `written_total_idr` pada foto nota kertas.
    """
    priced_items: list[PricedOrderItem] = []
    priced_expenses: list[PricedExpenseItem] = []
    warnings: list[str] = []

    if extraction.warning_note:
        warnings.append(extraction.warning_note.strip())

    if extraction.doc_type == "ORDER_LAUNDRY":
        for raw_item in extraction.items:
            service = resolve_catalog_service(raw_item, catalog)

            if service is not None:
                quick_prices = _build_quick_prices(service)

                if service.pricing_type == "range":
                    if raw_item.explicit_unit_price is not None:
                        unit_price = raw_item.explicit_unit_price
                        subtotal = round(raw_item.qty * unit_price)
                        price_note: str | None = None
                        if (
                            service.min_price_idr is not None
                            and unit_price < service.min_price_idr
                        ) or (
                            service.max_price_idr is not None
                            and unit_price > service.max_price_idr
                        ):
                            range_label = (
                                f"{format_rupiah(service.min_price_idr or 0)}–"
                                f"{format_rupiah(service.max_price_idr or 0)}"
                            )
                            price_note = (
                                f"Tarif eksplisit {format_rupiah(unit_price)} berada di luar "
                                f"rentang katalog ({range_label})."
                            )
                            warnings.append(price_note)

                        priced_items.append(
                            PricedOrderItem(
                                service_id=service.id,
                                service_name=service.name,
                                raw_label=raw_item.raw_label,
                                category=service.category,
                                unit=service.unit,
                                qty=raw_item.qty,
                                pricing_type="range",
                                unit_price_idr=unit_price,
                                subtotal_idr=subtotal,
                                needs_price_pick=False,
                                min_price_idr=service.min_price_idr,
                                max_price_idr=service.max_price_idr,
                                quick_prices=quick_prices,
                                is_custom_item=False,
                                price_note=price_note,
                            )
                        )
                    else:
                        range_label = (
                            f"{format_rupiah(service.min_price_idr or 0)}–"
                            f"{format_rupiah(service.max_price_idr or 0)}"
                        )
                        note = (
                            f"Tarif '{service.name}' belum disebutkan — "
                            f"pilih cepat {range_label}."
                        )
                        warnings.append(note)
                        priced_items.append(
                            PricedOrderItem(
                                service_id=service.id,
                                service_name=service.name,
                                raw_label=raw_item.raw_label,
                                category=service.category,
                                unit=service.unit,
                                qty=raw_item.qty,
                                pricing_type="range",
                                unit_price_idr=None,
                                subtotal_idr=0,
                                needs_price_pick=True,
                                min_price_idr=service.min_price_idr,
                                max_price_idr=service.max_price_idr,
                                quick_prices=quick_prices,
                                is_custom_item=False,
                                price_note=note,
                            )
                        )
                else:
                    # Layanan harga tetap ('fixed')
                    if raw_item.explicit_unit_price is not None:
                        unit_price = raw_item.explicit_unit_price
                        price_note = None
                        if (
                            service.price_idr is not None
                            and unit_price != service.price_idr
                        ):
                            price_note = (
                                f"Menggunakan tarif eksplisit {format_rupiah(unit_price)} "
                                f"(tarif katalog: {format_rupiah(service.price_idr)})."
                            )
                            warnings.append(price_note)
                        subtotal = round(raw_item.qty * unit_price)
                        needs_pick = False
                    elif service.price_idr is not None:
                        unit_price = service.price_idr
                        subtotal = round(raw_item.qty * unit_price)
                        needs_pick = False
                        price_note = None
                    else:
                        unit_price = None
                        subtotal = 0
                        needs_pick = True
                        price_note = (
                            f"Tarif katalog '{service.name}' belum diatur — masukkan tarif manual."
                        )
                        warnings.append(price_note)

                    priced_items.append(
                        PricedOrderItem(
                            service_id=service.id,
                            service_name=service.name,
                            raw_label=raw_item.raw_label,
                            category=service.category,
                            unit=service.unit,
                            qty=raw_item.qty,
                            pricing_type="fixed",
                            unit_price_idr=unit_price,
                            subtotal_idr=subtotal,
                            needs_price_pick=needs_pick,
                            min_price_idr=service.min_price_idr,
                            max_price_idr=service.max_price_idr,
                            quick_prices=quick_prices,
                            is_custom_item=False,
                            price_note=price_note,
                        )
                    )
            else:
                # Item non-katalog (Custom Fallback)
                label = raw_item.raw_label.strip()
                if raw_item.explicit_unit_price is not None:
                    unit_price = raw_item.explicit_unit_price
                    subtotal = round(raw_item.qty * unit_price)
                    needs_pick = False
                    price_note = "Item di luar katalog toko (memakai tarif yang disebutkan)."
                else:
                    unit_price = None
                    subtotal = 0
                    needs_pick = True
                    price_note = (
                        f"Item '{label}' belum ada di katalog dan tarifnya belum disebutkan — "
                        "isi harga satuan 1-tap."
                    )
                    warnings.append(price_note)

                priced_items.append(
                    PricedOrderItem(
                        service_id=None,
                        service_name=label,
                        raw_label=label,
                        category="lainnya",
                        unit=raw_item.unit,
                        qty=raw_item.qty,
                        pricing_type="custom",
                        unit_price_idr=unit_price,
                        subtotal_idr=subtotal,
                        needs_price_pick=needs_pick,
                        min_price_idr=None,
                        max_price_idr=None,
                        quick_prices=[],
                        is_custom_item=True,
                        price_note=price_note,
                    )
                )

        calculated_total = sum(item.subtotal_idr for item in priced_items)
        has_unresolved_prices = any(item.needs_price_pick for item in priced_items)

    elif extraction.doc_type == "PENGELUARAN":
        # Pengeluaran menjumlahkan line_total_idr murni (TIDAK pernah dikali qty!)
        for exp in extraction.expense_items:
            priced_expenses.append(
                PricedExpenseItem(
                    name=exp.name.strip(),
                    qty_note=exp.qty_note.strip() if exp.qty_note else None,
                    line_total_idr=exp.line_total_idr,
                )
            )
        calculated_total = sum(exp.line_total_idr for exp in priced_expenses)
        if not priced_expenses and extraction.written_total_idr is not None:
            calculated_total = extraction.written_total_idr
            warnings.append(
                "Rincian item pengeluaran tidak terdeteksi — total diambil dari angka struk."
            )
        has_unresolved_prices = False

    else:
        # BUKTI_BAYAR
        calculated_total = (
            extraction.payment_amount_idr
            if extraction.payment_amount_idr is not None
            else (extraction.written_total_idr or 0)
        )
        has_unresolved_prices = False

    # Deteksi selisih total tertulis pada nota/struk kertas
    has_total_mismatch = False
    total_mismatch_message: str | None = None
    if (
        extraction.doc_type in ("ORDER_LAUNDRY", "PENGELUARAN")
        and extraction.written_total_idr is not None
        and not has_unresolved_prices
        and extraction.written_total_idr != calculated_total
    ):
        has_total_mismatch = True
        label_calc = "hitungan katalog" if extraction.doc_type == "ORDER_LAUNDRY" else "jumlah rincian"
        total_mismatch_message = (
            f"Di nota tertulis {format_rupiah(extraction.written_total_idr)}, "
            f"{label_calc} {format_rupiah(calculated_total)}."
        )
        warnings.append(total_mismatch_message)

    # Deduplikasi warning sambil mempertahankan urutan
    unique_warnings = list(dict.fromkeys(w for w in warnings if w))

    return {
        "items": priced_items,
        "expense_items": priced_expenses,
        "calculated_total_idr": calculated_total,
        "has_unresolved_prices": has_unresolved_prices,
        "has_total_mismatch": has_total_mismatch,
        "total_mismatch_message": total_mismatch_message,
        "warnings": unique_warnings,
    }


def compute_confirmed_transaction(
    transaction_type: str,
    order_items: list[OrderItemCreate],
    expense_items: list[ExpenseItemCreate],
    override_total_idr: int | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """Hitung ulang `items_json` & `total_idr` di server Python saat menyimpan transaksi."""
    if transaction_type == "PEMASUKAN":
        serialized: list[dict[str, Any]] = []
        total = 0
        for item in order_items:
            subtotal = round(item.qty * item.unit_price_idr)
            total += subtotal
            serialized.append(
                {
                    "service_id": item.service_id,
                    "service_name": item.service_name,
                    "category": item.category,
                    "unit": item.unit,
                    "qty": item.qty,
                    "unit_price_idr": item.unit_price_idr,
                    "subtotal_idr": subtotal,
                }
            )
        final_total = override_total_idr if override_total_idr is not None else total
        return serialized, final_total

    serialized_expenses: list[dict[str, Any]] = []
    expense_total = 0
    for exp in expense_items:
        expense_total += exp.line_total_idr
        serialized_expenses.append(
            {
                "name": exp.name,
                "qty_note": exp.qty_note,
                "line_total_idr": exp.line_total_idr,
            }
        )
    final_expense_total = (
        override_total_idr if override_total_idr is not None else expense_total
    )
    return serialized_expenses, final_expense_total

