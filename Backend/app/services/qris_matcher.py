from difflib import SequenceMatcher
import re

from app.schemas.ai import (
    GeminiExtractionOutput,
    QRISMatchCandidate,
    QRISMatchResult,
    UnpaidTransactionCandidate,
)

HONORIFICS = {
    "mas",
    "mbak",
    "mba",
    "pak",
    "bapak",
    "bu",
    "ibu",
    "kak",
    "kakak",
    "bang",
    "om",
    "tante",
    "sdr",
    "sdri",
    "tn",
    "ny",
}


def _normalize_person_name(name: str | None) -> str:
    if not name:
        return ""
    tokens = re.findall(r"[a-z0-9]+", name.lower())
    filtered = [t for t in tokens if t not in HONORIFICS]
    return " ".join(filtered) if filtered else " ".join(tokens)


def _name_similarity(a: str | None, b: str | None) -> float:
    norm_a = _normalize_person_name(a)
    norm_b = _normalize_person_name(b)
    if not norm_a or not norm_b:
        return 0.0
    if norm_a == norm_b:
        return 1.0

    tokens_a = set(norm_a.split())
    tokens_b = set(norm_b.split())
    if tokens_a and tokens_b:
        if tokens_a.issubset(tokens_b) or tokens_b.issubset(tokens_a):
            return 0.92
        overlap = len(tokens_a & tokens_b) / max(len(tokens_a), len(tokens_b))
        if overlap > 0:
            return max(overlap * 0.85, SequenceMatcher(None, norm_a, norm_b).ratio())

    return SequenceMatcher(None, norm_a, norm_b).ratio()


def match_qris_payment(
    extraction: GeminiExtractionOutput,
    unpaid_transactions: list[UnpaidTransactionCandidate],
) -> QRISMatchResult:
    """Smart QRIS Auto-Matcher (anti omzet ganda).

    Mencocokkan nominal & nama pengirim bukti transfer/QRIS terhadap daftar
    tagihan `BELUM_BAYAR` aktif milik toko.
    """
    detected_amount = (
        extraction.payment_amount_idr
        if extraction.payment_amount_idr is not None
        else extraction.written_total_idr
    )
    detected_sender = extraction.sender_name or extraction.customer_name

    if not unpaid_transactions:
        return QRISMatchResult(
            detected_amount_idr=detected_amount,
            detected_sender_name=detected_sender,
            best_match=None,
            candidates=[],
            recommended_action="CREATE_NEW",
        )

    scored: list[QRISMatchCandidate] = []
    ai_picked_id = (
        extraction.matched_unpaid_transaction_id.strip().lower()
        if extraction.matched_unpaid_transaction_id
        else None
    )

    for tx in unpaid_transactions:
        score = 0.0
        reasons: list[str] = []
        amount_diff = (
            abs(tx.total_idr - detected_amount) if detected_amount is not None else tx.total_idr
        )

        # 1. Kecocokan nominal (faktor terkuat)
        if detected_amount is not None:
            if amount_diff == 0:
                score += 0.65
                reasons.append(f"Nominal persis sama (Rp{tx.total_idr:,})".replace(",", "."))
            elif amount_diff <= 1000:
                score += 0.30
                reasons.append(
                    f"Nominal sangat dekat (selisih Rp{amount_diff:,})".replace(",", ".")
                )

        # 2. Fuzzy matching nama pengirim vs nama pelanggan tagihan
        name_sim = _name_similarity(detected_sender, tx.customer_name)
        if name_sim >= 0.85:
            score += 0.30
            reasons.append(f"Nama pengirim cocok dengan '{tx.customer_name}'")
        elif name_sim >= 0.55:
            score += 0.18
            reasons.append(f"Nama pengirim mirip dengan '{tx.customer_name}'")

        # 3. Konfirmasi tambahan dari kandidat AI
        if ai_picked_id and tx.id.strip().lower() == ai_picked_id:
            ai_boost = 0.12 * (extraction.match_confidence or 0.8)
            score += ai_boost
            reasons.append("Dipilih sebagai kandidat utama oleh AI")

        confidence = round(min(score, 0.99), 2)
        if confidence >= 0.50:
            scored.append(
                QRISMatchCandidate(
                    transaction_id=tx.id,
                    receipt_code=tx.receipt_code,
                    customer_name=tx.customer_name,
                    customer_wa=tx.customer_wa,
                    total_idr=tx.total_idr,
                    created_at=tx.created_at,
                    confidence=confidence,
                    amount_diff_idr=amount_diff,
                    match_reasons=reasons,
                )
            )

    scored.sort(key=lambda c: (-c.confidence, c.amount_diff_idr, c.created_at))
    top_candidates = scored[:3]
    best_match = top_candidates[0] if top_candidates and top_candidates[0].confidence >= 0.65 else None

    return QRISMatchResult(
        detected_amount_idr=detected_amount,
        detected_sender_name=detected_sender,
        best_match=best_match,
        candidates=top_candidates,
        recommended_action="PAY_EXISTING" if best_match is not None else "CREATE_NEW",
    )

