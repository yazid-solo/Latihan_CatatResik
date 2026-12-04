-- ============================================================================
-- Migration 001: Skema Inti Database, Indeks Performa, dan View Laporan Kas
-- Proyek      : CatatResik (Tim Database - TechVibe)
-- Target DBMS : PostgreSQL 17 (Supabase)
-- Sumber Acuan: catatresik_sprint_blueprint.md (Bab 2, Bab 5, Bab 7, Bab 8)
-- ============================================================================
-- Mencakup:
--   1. Tabel public.shops
--   2. Tabel public.service_prices
--   3. Tabel public.transactions
--   4. Tabel public.ai_audit_logs
--   5. Indeks performa sesuai pola query aplikasi & cakupan Foreign Key
--   6. View public.v_daily_cashflow WITH (security_invoker = true)
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1. Tabel public.shops
-- Profil toko laundry multi-tenant (1 akun pengguna = 1 toko).
-- ----------------------------------------------------------------------------
CREATE TABLE public.shops (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL UNIQUE REFERENCES auth.users(id) ON DELETE CASCADE,
  shop_name text NOT NULL DEFAULT 'Laundry Saya',
  wa_number text,
  created_at timestamptz NOT NULL DEFAULT now(),

  CONSTRAINT chk_shops_name_not_blank CHECK (btrim(shop_name) <> '')
);

COMMENT ON TABLE public.shops IS
  'Profil toko laundry multi-tenant per pemilik usaha (1 user = 1 toko).';

-- ----------------------------------------------------------------------------
-- 2. Tabel public.service_prices
-- Katalog layanan dan daftar harga per toko (mendukung harga tetap, harga
-- rentang dengan tombol pilih cepat quick_prices, serta aliases untuk AI).
-- ----------------------------------------------------------------------------
CREATE TABLE public.service_prices (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  shop_id uuid NOT NULL REFERENCES public.shops(id) ON DELETE CASCADE,
  name text NOT NULL,
  category text NOT NULL,
  unit text NOT NULL,
  pricing_type text NOT NULL DEFAULT 'fixed',
  price_idr integer,
  min_price_idr integer,
  max_price_idr integer,
  quick_prices integer[] NOT NULL DEFAULT '{}',
  aliases text[] NOT NULL DEFAULT '{}',
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),

  -- Mencegah duplikasi nama layanan dalam satu toko sekaligus mendukung seed idempotent
  CONSTRAINT uq_service_prices_shop_name UNIQUE (shop_id, name),

  CONSTRAINT chk_service_prices_name_not_blank CHECK (btrim(name) <> ''),
  CONSTRAINT chk_service_prices_category CHECK (
    category IN ('kiloan', 'satuan', 'express', 'antar_jemput', 'lainnya')
  ),
  CONSTRAINT chk_service_prices_unit CHECK (
    unit IN ('kg', 'pcs', 'trip')
  ),
  CONSTRAINT chk_service_prices_pricing_type CHECK (
    pricing_type IN ('fixed', 'range')
  ),
  CONSTRAINT chk_service_prices_price_non_negative CHECK (
    price_idr IS NULL OR price_idr >= 0
  ),
  CONSTRAINT chk_service_prices_min_non_negative CHECK (
    min_price_idr IS NULL OR min_price_idr >= 0
  ),
  CONSTRAINT chk_service_prices_max_ge_min CHECK (
    max_price_idr IS NULL OR (min_price_idr IS NOT NULL AND max_price_idr >= min_price_idr)
  ),

  -- Validasi konsistensi tarif berdasarkan pricing_type:
  -- * fixed aktif  : wajib mengisi price_idr, dilarang mengisi min/max rentang.
  -- * range aktif  : wajib mengisi min_price_idr & max_price_idr (max >= min),
  --                  dilarang mengisi price_idr.
  -- * draft (is_active = false): nominal boleh seluruhnya NULL untuk layanan yang
  --   tarif resminya masih menunggu konfirmasi lapangan (mis. Antar-Jemput), dan
  --   tidak dapat diaktifkan sebelum tarif resminya diisi secara konsisten.
  CONSTRAINT chk_service_prices_pricing_consistency CHECK (
    (
      pricing_type = 'fixed'
      AND min_price_idr IS NULL
      AND max_price_idr IS NULL
      AND (is_active = false OR price_idr IS NOT NULL)
    )
    OR (
      pricing_type = 'range'
      AND price_idr IS NULL
      AND (
        (min_price_idr IS NOT NULL AND max_price_idr IS NOT NULL AND max_price_idr >= min_price_idr)
        OR (is_active = false AND min_price_idr IS NULL AND max_price_idr IS NULL)
      )
    )
  )
);

COMMENT ON TABLE public.service_prices IS
  'Katalog layanan dan harga laundry tiap toko (fixed & range + quick_prices + aliases AI).';

-- ----------------------------------------------------------------------------
-- 3. Tabel public.transactions
-- Transaksi pembukuan pemasukan & pengeluaran dengan pemisahan ketat antara
-- status pembayaran (payment_status) dan status cucian (laundry_status), serta
-- path terpisah untuk foto nota/struk dan bukti pembayaran di Private Storage.
-- ----------------------------------------------------------------------------
CREATE TABLE public.transactions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  shop_id uuid NOT NULL REFERENCES public.shops(id) ON DELETE CASCADE,
  receipt_code text NOT NULL,
  type text NOT NULL,
  customer_name text,
  customer_wa text,
  items_json jsonb NOT NULL DEFAULT '[]'::jsonb,
  total_idr integer NOT NULL,
  payment_status text NOT NULL,
  payment_method text,
  laundry_status text,
  source_type text NOT NULL,
  ai_transcript text,
  receipt_image_path text,
  payment_proof_path text,
  created_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz,
  paid_at timestamptz,

  -- Kode nota unik per toko (mis. CR-001)
  CONSTRAINT uq_transactions_shop_receipt_code UNIQUE (shop_id, receipt_code),

  CONSTRAINT chk_transactions_receipt_code_not_blank CHECK (btrim(receipt_code) <> ''),
  CONSTRAINT chk_transactions_type CHECK (
    type IN ('PEMASUKAN', 'PENGELUARAN')
  ),
  CONSTRAINT chk_transactions_items_json_array CHECK (
    jsonb_typeof(items_json) = 'array'
  ),
  CONSTRAINT chk_transactions_total_non_negative CHECK (
    total_idr >= 0
  ),
  CONSTRAINT chk_transactions_payment_status CHECK (
    payment_status IN ('LUNAS', 'BELUM_BAYAR')
  ),
  CONSTRAINT chk_transactions_payment_method CHECK (
    payment_method IS NULL OR payment_method IN ('TUNAI', 'QRIS', 'TRANSFER')
  ),
  CONSTRAINT chk_transactions_laundry_status CHECK (
    laundry_status IS NULL OR laundry_status IN ('DIPROSES', 'SELESAI', 'DIAMBIL')
  ),
  CONSTRAINT chk_transactions_source_type CHECK (
    source_type IN ('SUARA', 'FOTO_NOTA', 'FOTO_STRUK', 'BUKTI_QRIS', 'MANUAL')
  ),

  -- Pemisahan domain status cucian: wajib ada untuk PEMASUKAN, wajib NULL untuk PENGELUARAN
  CONSTRAINT chk_transactions_type_laundry_status CHECK (
    (type = 'PEMASUKAN' AND laundry_status IS NOT NULL)
    OR (type = 'PENGELUARAN' AND laundry_status IS NULL)
  ),

  -- Konsistensi pembayaran pemasukan agar rekonsiliasi kas (tunai vs non-tunai) akurat:
  -- * PEMASUKAN BELUM_BAYAR belum memiliki metode bayar maupun waktu pelunasan.
  -- * PEMASUKAN LUNAS wajib mencatat metode bayar (TUNAI / QRIS / TRANSFER).
  -- * PENGELUARAN tetap fleksibel (NULL diperlakukan sebagai TUNAI pada view arus kas).
  CONSTRAINT chk_transactions_payment_consistency CHECK (
    type = 'PENGELUARAN'
    OR (payment_status = 'BELUM_BAYAR' AND payment_method IS NULL AND paid_at IS NULL)
    OR (payment_status = 'LUNAS' AND payment_method IS NOT NULL)
  )
);

COMMENT ON TABLE public.transactions IS
  'Transaksi pemasukan & pengeluaran laundry dengan pemisahan status bayar dan status cucian.';

-- ----------------------------------------------------------------------------
-- 4. Tabel public.ai_audit_logs
-- Catatan audit pemrosesan AI multimodal (bukti akurasi & Human-in-the-Loop).
-- Catatan kardinalitas: transaction_id sengaja TIDAK diberi UNIQUE karena satu
-- transaksi dapat memiliki lebih dari satu proses AI (mis. order via SUARA/
-- FOTO_NOTA lalu pelunasan via BUKTI_QRIS) serta log pra-simpan dapat bernilai NULL.
-- ----------------------------------------------------------------------------
CREATE TABLE public.ai_audit_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  shop_id uuid NOT NULL REFERENCES public.shops(id) ON DELETE CASCADE,
  transaction_id uuid REFERENCES public.transactions(id) ON DELETE SET NULL,
  source_type text NOT NULL,
  raw_ai_json jsonb NOT NULL,
  was_edited boolean NOT NULL DEFAULT false,
  latency_ms integer,
  created_at timestamptz NOT NULL DEFAULT now(),

  CONSTRAINT chk_ai_audit_logs_source_not_blank CHECK (btrim(source_type) <> ''),
  CONSTRAINT chk_ai_audit_logs_latency_non_negative CHECK (
    latency_ms IS NULL OR latency_ms >= 0
  )
);

COMMENT ON TABLE public.ai_audit_logs IS
  'Log audit pemrosesan AI (raw output, koreksi human-in-the-loop, dan latensi).';

-- ----------------------------------------------------------------------------
-- 5. Indeks Performa
-- Disusun berdasarkan pola akses aplikasi dalam blueprint & cakupan Foreign Key.
-- Catatan:
--   * shops(user_id), service_prices(shop_id, name), dan
--     transactions(shop_id, receipt_code) sudah memiliki indeks unik otomatis
--     dari constraint UNIQUE masing-masing.
-- ----------------------------------------------------------------------------

-- Daftar harga aktif per toko (Prompt Builder AI & Tab Daftar Harga)
CREATE INDEX idx_prices_shop_active
  ON public.service_prices (shop_id, is_active);

-- Daftar riwayat transaksi terbaru per toko (Tab 1: Catat & Laporan)
CREATE INDEX idx_tx_shop_created
  ON public.transactions (shop_id, created_at DESC);

-- Tagihan belum bayar per toko (Tab 2: Belum Bayar, Piutang Aktif, & Smart QRIS Matcher 20 terakhir)
CREATE INDEX idx_tx_shop_unpaid
  ON public.transactions (shop_id, payment_status, created_at DESC)
  WHERE payment_status = 'BELUM_BAYAR';

-- Cucian selesai yang belum diambil >3 hari (Tab 2: Auto-Flag Merah)
CREATE INDEX idx_tx_shop_unpicked
  ON public.transactions (shop_id, COALESCE(completed_at, created_at))
  WHERE laundry_status = 'SELESAI';

-- Filter cucian yang sedang diproses (Tab 2: Filter Diproses)
CREATE INDEX idx_tx_shop_processing
  ON public.transactions (shop_id, created_at DESC)
  WHERE laundry_status = 'DIPROSES';

-- Transaksi lunas berbasis waktu pelunasan (View v_daily_cashflow & Tutup Kas Harian/Mingguan)
CREATE INDEX idx_tx_shop_paid
  ON public.transactions (shop_id, paid_at DESC)
  WHERE payment_status = 'LUNAS';

-- Auto-lookup nomor WhatsApp pelanggan terakhir berdasarkan nama pelanggan per toko
CREATE INDEX idx_tx_shop_cust_wa
  ON public.transactions (shop_id, lower(customer_name), created_at DESC)
  WHERE customer_wa IS NOT NULL;

-- Cakupan Foreign Key & riwayat log audit AI per toko
CREATE INDEX idx_ai_audit_shop_created
  ON public.ai_audit_logs (shop_id, created_at DESC);

-- Cakupan Foreign Key transaction_id (audit per transaksi & efisiensi ON DELETE SET NULL)
CREATE INDEX idx_ai_audit_transaction_id
  ON public.ai_audit_logs (transaction_id);

-- ----------------------------------------------------------------------------
-- 6. View Laporan Arus Kas Harian: public.v_daily_cashflow
-- * Menggunakan WITH (security_invoker = true) agar SELALU menghormati RLS user.
-- * Berbasis kas (COALESCE(paid_at, created_at) dalam zona waktu Asia/Jakarta).
-- * Memisahkan masuk/keluar tunai vs non-tunai (QRIS & TRANSFER).
-- * Tagihan BELUM_BAYAR dikecualikan agar tidak dihitung sebagai omzet/kas masuk
--   sebelum benar-benar dilunasi; pelunasan tagihan lama meng-UPDATE baris yang
--   sama (paid_at) sehingga tidak pernah menimbulkan omzet ganda.
-- * Piutang aktif lintas hari dihitung terpisah melalui idx_tx_shop_unpaid.
-- ----------------------------------------------------------------------------
CREATE VIEW public.v_daily_cashflow
WITH (security_invoker = true) AS
SELECT
  shop_id,
  (COALESCE(paid_at, created_at) AT TIME ZONE 'Asia/Jakarta')::date AS tanggal_wib,
  COALESCE(
    SUM(total_idr) FILTER (
      WHERE type = 'PEMASUKAN'
        AND payment_status = 'LUNAS'
        AND payment_method = 'TUNAI'
    ),
    0
  ) AS masuk_tunai,
  COALESCE(
    SUM(total_idr) FILTER (
      WHERE type = 'PEMASUKAN'
        AND payment_status = 'LUNAS'
        AND payment_method IN ('QRIS', 'TRANSFER')
    ),
    0
  ) AS masuk_non_tunai,
  COALESCE(
    SUM(total_idr) FILTER (
      WHERE type = 'PENGELUARAN'
        AND COALESCE(payment_method, 'TUNAI') = 'TUNAI'
    ),
    0
  ) AS keluar_tunai,
  COALESCE(
    SUM(total_idr) FILTER (
      WHERE type = 'PENGELUARAN'
        AND payment_method IN ('QRIS', 'TRANSFER')
    ),
    0
  ) AS keluar_non_tunai,
  COALESCE(
    SUM(total_idr) FILTER (WHERE type = 'PENGELUARAN'),
    0
  ) AS total_pengeluaran,
  COALESCE(
    SUM(total_idr) FILTER (
      WHERE type = 'PEMASUKAN'
        AND payment_status = 'LUNAS'
        AND payment_method = 'TUNAI'
    ),
    0
  ) - COALESCE(
    SUM(total_idr) FILTER (
      WHERE type = 'PENGELUARAN'
        AND COALESCE(payment_method, 'TUNAI') = 'TUNAI'
    ),
    0
  ) AS saldo_laci_tunai,
  COALESCE(
    SUM(total_idr) FILTER (
      WHERE type = 'PEMASUKAN'
        AND payment_status = 'LUNAS'
    ),
    0
  ) - COALESCE(
    SUM(total_idr) FILTER (WHERE type = 'PENGELUARAN'),
    0
  ) AS laba_bersih_kas
FROM public.transactions
WHERE type = 'PENGELUARAN'
   OR payment_status = 'LUNAS'
GROUP BY
  shop_id,
  (COALESCE(paid_at, created_at) AT TIME ZONE 'Asia/Jakarta')::date;

COMMENT ON VIEW public.v_daily_cashflow IS
  'Rekap arus kas harian berbasis kas (WIB) per toko dengan security_invoker = true.';

COMMIT;
