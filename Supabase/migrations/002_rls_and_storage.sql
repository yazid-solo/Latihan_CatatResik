-- ============================================================================
-- Migration 002: Row Level Security (RLS) dan Supabase Private Storage
-- Proyek      : CatatResik (Tim Database - TechVibe)
-- Target DBMS : PostgreSQL 17 (Supabase)
-- Sumber Acuan: catatresik_sprint_blueprint.md (Bab 7 & Bab 8)
-- Prasyarat   : 001_schema_and_views.sql sudah dijalankan
-- ============================================================================
-- Mencakup:
--   1. Aktivasi RLS pada 4 tabel utama (shops, service_prices, transactions, ai_audit_logs)
--   2. Pencabutan hak akses publik/anon yang tidak diperlukan (least privilege)
--   3. Policy RLS ketat TO authenticated + (SELECT auth.uid()), termasuk proteksi
--      lintas-toko pada Foreign Key dan USING + WITH CHECK pada seluruh UPDATE
--   4. Bucket private 'receipts' + policy SELECT, INSERT, UPDATE pada storage.objects
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1. Aktifkan Row Level Security pada keempat tabel schema public
-- ----------------------------------------------------------------------------
ALTER TABLE public.shops ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.service_prices ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_audit_logs ENABLE ROW LEVEL SECURITY;

-- ----------------------------------------------------------------------------
-- 2. Prinsip Least Privilege: Cabut akses anon/PUBLIC, berikan ke authenticated
-- ----------------------------------------------------------------------------
REVOKE ALL ON TABLE public.shops FROM PUBLIC, anon;
REVOKE ALL ON TABLE public.service_prices FROM PUBLIC, anon;
REVOKE ALL ON TABLE public.transactions FROM PUBLIC, anon;
REVOKE ALL ON TABLE public.ai_audit_logs FROM PUBLIC, anon;
REVOKE ALL ON TABLE public.v_daily_cashflow FROM PUBLIC, anon;

GRANT SELECT, INSERT, UPDATE ON TABLE public.shops TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.service_prices TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.transactions TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.ai_audit_logs TO authenticated;
GRANT SELECT ON TABLE public.v_daily_cashflow TO authenticated;

GRANT ALL ON TABLE public.shops TO service_role;
GRANT ALL ON TABLE public.service_prices TO service_role;
GRANT ALL ON TABLE public.transactions TO service_role;
GRANT ALL ON TABLE public.ai_audit_logs TO service_role;
GRANT SELECT ON TABLE public.v_daily_cashflow TO service_role;

-- ----------------------------------------------------------------------------
-- 3. Policy RLS: public.shops
-- Pemilik hanya dapat melihat, membuat, dan mengubah profil tokonya sendiri.
-- Policy DELETE sengaja tidak dibuka agar toko tidak terhapus secara tidak
-- sengaja dari klien (yang akan memicu ON DELETE CASCADE seluruh data usaha).
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "shops_select_own" ON public.shops;
CREATE POLICY "shops_select_own"
  ON public.shops
  FOR SELECT
  TO authenticated
  USING ((SELECT auth.uid()) = user_id);

DROP POLICY IF EXISTS "shops_insert_own" ON public.shops;
CREATE POLICY "shops_insert_own"
  ON public.shops
  FOR INSERT
  TO authenticated
  WITH CHECK ((SELECT auth.uid()) = user_id);

DROP POLICY IF EXISTS "shops_update_own" ON public.shops;
CREATE POLICY "shops_update_own"
  ON public.shops
  FOR UPDATE
  TO authenticated
  USING ((SELECT auth.uid()) = user_id)
  WITH CHECK ((SELECT auth.uid()) = user_id);

-- ----------------------------------------------------------------------------
-- 4. Policy RLS: public.service_prices
-- Terisolasi penuh per shop_id milik (SELECT auth.uid()).
-- Mendukung CRUD penuh (/api/v1/prices) serta mencegah pemindahan shop_id.
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "service_prices_select_own" ON public.service_prices;
CREATE POLICY "service_prices_select_own"
  ON public.service_prices
  FOR SELECT
  TO authenticated
  USING (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

DROP POLICY IF EXISTS "service_prices_insert_own" ON public.service_prices;
CREATE POLICY "service_prices_insert_own"
  ON public.service_prices
  FOR INSERT
  TO authenticated
  WITH CHECK (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

DROP POLICY IF EXISTS "service_prices_update_own" ON public.service_prices;
CREATE POLICY "service_prices_update_own"
  ON public.service_prices
  FOR UPDATE
  TO authenticated
  USING (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  )
  WITH CHECK (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

DROP POLICY IF EXISTS "service_prices_delete_own" ON public.service_prices;
CREATE POLICY "service_prices_delete_own"
  ON public.service_prices
  FOR DELETE
  TO authenticated
  USING (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

-- ----------------------------------------------------------------------------
-- 5. Policy RLS: public.transactions
-- Terisolasi penuh per shop_id milik (SELECT auth.uid()).
-- Policy UPDATE wajib USING + WITH CHECK untuk mencegah celah IDOR/pindah toko.
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "tx_select_own" ON public.transactions;
CREATE POLICY "tx_select_own"
  ON public.transactions
  FOR SELECT
  TO authenticated
  USING (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

DROP POLICY IF EXISTS "tx_insert_own" ON public.transactions;
CREATE POLICY "tx_insert_own"
  ON public.transactions
  FOR INSERT
  TO authenticated
  WITH CHECK (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

DROP POLICY IF EXISTS "tx_update_own" ON public.transactions;
CREATE POLICY "tx_update_own"
  ON public.transactions
  FOR UPDATE
  TO authenticated
  USING (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  )
  WITH CHECK (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

DROP POLICY IF EXISTS "tx_delete_own" ON public.transactions;
CREATE POLICY "tx_delete_own"
  ON public.transactions
  FOR DELETE
  TO authenticated
  USING (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

-- ----------------------------------------------------------------------------
-- 6. Policy RLS: public.ai_audit_logs
-- Selain memastikan shop_id milik pengguna, INSERT dan UPDATE juga memverifikasi
-- bahwa transaction_id (jika tidak NULL) benar-benar merujuk ke transaksi pada
-- shop_id yang sama agar relasi Foreign Key tidak dapat disalahgunakan lintas toko.
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "ai_audit_logs_select_own" ON public.ai_audit_logs;
CREATE POLICY "ai_audit_logs_select_own"
  ON public.ai_audit_logs
  FOR SELECT
  TO authenticated
  USING (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

DROP POLICY IF EXISTS "ai_audit_logs_insert_own" ON public.ai_audit_logs;
CREATE POLICY "ai_audit_logs_insert_own"
  ON public.ai_audit_logs
  FOR INSERT
  TO authenticated
  WITH CHECK (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
    AND (
      transaction_id IS NULL
      OR EXISTS (
        SELECT 1
        FROM public.transactions t
        WHERE t.id = ai_audit_logs.transaction_id
          AND t.shop_id = ai_audit_logs.shop_id
      )
    )
  );

DROP POLICY IF EXISTS "ai_audit_logs_update_own" ON public.ai_audit_logs;
CREATE POLICY "ai_audit_logs_update_own"
  ON public.ai_audit_logs
  FOR UPDATE
  TO authenticated
  USING (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  )
  WITH CHECK (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
    AND (
      transaction_id IS NULL
      OR EXISTS (
        SELECT 1
        FROM public.transactions t
        WHERE t.id = ai_audit_logs.transaction_id
          AND t.shop_id = ai_audit_logs.shop_id
      )
    )
  );

DROP POLICY IF EXISTS "ai_audit_logs_delete_own" ON public.ai_audit_logs;
CREATE POLICY "ai_audit_logs_delete_own"
  ON public.ai_audit_logs
  FOR DELETE
  TO authenticated
  USING (
    shop_id IN (
      SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

-- ----------------------------------------------------------------------------
-- 7. Supabase Storage: Private Bucket 'receipts'
-- Menyimpan foto nota/struk ({shop_id}/{transaction_id}_receipt.jpg) dan bukti
-- transfer/QRIS ({shop_id}/{transaction_id}_payment.jpg) secara terpisah dan privat.
-- PostgreSQL hanya menyimpan path file di receipt_image_path & payment_proof_path.
-- Akses file dilakukan melalui Signed URL berdurasi singkat (mis. 5 menit).
-- ----------------------------------------------------------------------------
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
  'receipts',
  'receipts',
  false,
  4194304, -- Batas 4 MB sesuai blueprint (aman terhadap batas payload Vercel Functions)
  ARRAY['image/jpeg', 'image/png', 'image/webp']
)
ON CONFLICT (id) DO UPDATE
SET
  public = EXCLUDED.public,
  file_size_limit = EXCLUDED.file_size_limit,
  allowed_mime_types = EXCLUDED.allowed_mime_types;

-- ----------------------------------------------------------------------------
-- 8. Policy Storage: storage.objects untuk bucket 'receipts'
-- Catatan: RLS pada storage.objects sudah aktif secara bawaan di Supabase dan
-- dimiliki oleh supabase_storage_admin, sehingga tidak perlu ALTER TABLE.
-- Struktur folder wajib tepat 1 level: {shop_id}/{filename}
-- (mencegah unggahan di root bucket, subfolder liar, maupun path traversal '..').
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "receipts_select_own" ON storage.objects;
CREATE POLICY "receipts_select_own"
  ON storage.objects
  FOR SELECT
  TO authenticated
  USING (
    bucket_id = 'receipts'
    AND array_length(storage.foldername(name), 1) = 1
    AND split_part(name, '/', 2) NOT IN ('', '.', '..')
    AND (storage.foldername(name))[1] IN (
      SELECT id::text FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

DROP POLICY IF EXISTS "receipts_insert_own" ON storage.objects;
CREATE POLICY "receipts_insert_own"
  ON storage.objects
  FOR INSERT
  TO authenticated
  WITH CHECK (
    bucket_id = 'receipts'
    AND array_length(storage.foldername(name), 1) = 1
    AND split_part(name, '/', 2) NOT IN ('', '.', '..')
    AND (storage.foldername(name))[1] IN (
      SELECT id::text FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

DROP POLICY IF EXISTS "receipts_update_own" ON storage.objects;
CREATE POLICY "receipts_update_own"
  ON storage.objects
  FOR UPDATE
  TO authenticated
  USING (
    bucket_id = 'receipts'
    AND array_length(storage.foldername(name), 1) = 1
    AND split_part(name, '/', 2) NOT IN ('', '.', '..')
    AND (storage.foldername(name))[1] IN (
      SELECT id::text FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  )
  WITH CHECK (
    bucket_id = 'receipts'
    AND array_length(storage.foldername(name), 1) = 1
    AND split_part(name, '/', 2) NOT IN ('', '.', '..')
    AND (storage.foldername(name))[1] IN (
      SELECT id::text FROM public.shops WHERE user_id = (SELECT auth.uid())
    )
  );

COMMIT;
