from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.auth import ShopContext, get_current_shop
from app.schemas.shop import CashflowSummaryResponse, DailyCashflowBreakdown

router = APIRouter(prefix="/reports", tags=["Reports & Cashflow"])

WIB_TZ = timezone(timedelta(hours=7))


@router.get(
    "/summary",
    response_model=CashflowSummaryResponse,
    summary="Ringkasan Tutup Kas Harian / Mingguan (Berbasis Kas + Piutang Aktif)",
    description=(
        "Mengambil data arus kas nyata dari view `v_daily_cashflow` (`security_invoker = true`) "
        "berdasarkan `paid_at` (WIB) untuk memisahkan Saldo Laci Tunai vs QRIS/Transfer, "
        "serta menghitung snapshot Total Piutang Aktif (`BELUM_BAYAR`)."
    ),
)
def get_cashflow_summary(
    period: Literal["daily", "weekly"] = Query(
        default="daily",
        description="'daily' untuk hari ini (WIB), 'weekly' untuk 7 hari terakhir (WIB).",
    ),
    ctx: ShopContext = Depends(get_current_shop),
) -> CashflowSummaryResponse:
    today_wib = datetime.now(WIB_TZ).date()
    start_date = today_wib if period == "daily" else today_wib - timedelta(days=6)
    start_str = start_date.isoformat()
    end_str = today_wib.isoformat()

    try:
        cashflow_res = (
            ctx.user.supabase.table("v_daily_cashflow")
            .select(
                "tanggal_wib, masuk_tunai, masuk_non_tunai, keluar_tunai, "
                "keluar_non_tunai, total_pengeluaran, saldo_laci_tunai, laba_bersih_kas"
            )
            .eq("shop_id", ctx.shop.id)
            .gte("tanggal_wib", start_str)
            .lte("tanggal_wib", end_str)
            .order("tanggal_wib", desc=False)
            .execute()
        )
        unpaid_res = (
            ctx.user.supabase.table("transactions")
            .select("total_idr")
            .eq("shop_id", ctx.shop.id)
            .eq("payment_status", "BELUM_BAYAR")
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gagal memuat laporan tutup kas dari Supabase: {exc}",
        ) from exc

    breakdown = [
        DailyCashflowBreakdown(
            tanggal_wib=str(row["tanggal_wib"]),
            masuk_tunai=int(row.get("masuk_tunai") or 0),
            masuk_non_tunai=int(row.get("masuk_non_tunai") or 0),
            keluar_tunai=int(row.get("keluar_tunai") or 0),
            keluar_non_tunai=int(row.get("keluar_non_tunai") or 0),
            total_pengeluaran=int(row.get("total_pengeluaran") or 0),
            saldo_laci_tunai=int(row.get("saldo_laci_tunai") or 0),
            laba_bersih_kas=int(row.get("laba_bersih_kas") or 0),
        )
        for row in (cashflow_res.data or [])
    ]

    masuk_tunai = sum(d.masuk_tunai for d in breakdown)
    masuk_non_tunai = sum(d.masuk_non_tunai for d in breakdown)
    keluar_tunai = sum(d.keluar_tunai for d in breakdown)
    keluar_non_tunai = sum(d.keluar_non_tunai for d in breakdown)
    total_pengeluaran = sum(d.total_pengeluaran for d in breakdown)
    saldo_laci_tunai = masuk_tunai - keluar_tunai
    total_pemasukan_lunas = masuk_tunai + masuk_non_tunai
    laba_bersih_kas = total_pemasukan_lunas - total_pengeluaran

    unpaid_rows = unpaid_res.data or []
    total_piutang_aktif = sum(int(r.get("total_idr") or 0) for r in unpaid_rows)
    jumlah_belum_bayar = len(unpaid_rows)

    return CashflowSummaryResponse(
        period=period,
        start_date_wib=start_str,
        end_date_wib=end_str,
        masuk_tunai=masuk_tunai,
        masuk_non_tunai=masuk_non_tunai,
        total_pemasukan_lunas=total_pemasukan_lunas,
        keluar_tunai=keluar_tunai,
        keluar_non_tunai=keluar_non_tunai,
        total_pengeluaran=total_pengeluaran,
        saldo_laci_tunai=saldo_laci_tunai,
        laba_bersih_kas=laba_bersih_kas,
        total_piutang_aktif=total_piutang_aktif,
        jumlah_belum_bayar=jumlah_belum_bayar,
        daily_breakdown=breakdown,
    )

