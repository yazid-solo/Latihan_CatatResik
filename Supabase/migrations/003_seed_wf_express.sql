-- ============================================================================
-- Migration 003: Seed Katalog Layanan Asli UMKM Laundry WF Express (Akun Demo)
-- Proyek      : CatatResik (Tim Database - TechVibe)
-- Target DBMS : PostgreSQL 17 (Supabase)
-- Sumber Acuan: catatresik_sprint_blueprint.md (Bab 2 & Bab 7)
-- Prasyarat   :
--   1. 001_schema_and_views.sql dan 002_rls_and_storage.sql sudah dijalankan.
--   2. Akun demo 'demo@wfexpress.id' SUDAH dibuat secara resmi melalui
--      Supabase Auth Dashboard (seed tidak membuat akun otomatis dan tidak
--      menggunakan UUID hardcode).
-- ============================================================================
-- Kebijakan Data:
--   * Hanya memuat profil toko & katalog layanan asli WF Express.
--   * TIDAK memasukkan preset generik tenant baru (ditangani oleh Backend
--     melalui POST /api/v1/shops/setup).
--   * TIDAK memasukkan data dummy (pelanggan, WA palsu, transaksi, pengeluaran,
--     maupun ai_audit_logs).
--   * Layanan 'Antar-Jemput' belum memiliki konfirmasi tarif resmi di Bab 2
--     blueprint (apakah gratis atau berbayar), sehingga disemai sebagai draft
--     non-aktif (is_active = false) dengan seluruh kolom nominal NULL / '{}'
--     agar tidak menghasilkan informasi harga palsu.
--   * Idempotent: aman dijalankan berulang tanpa menggandakan toko/layanan dan
--     tidak menimpa perubahan operasional yang sudah diubah pengguna.
-- ============================================================================

BEGIN;

DO $$
DECLARE
  v_demo_email CONSTANT text := 'demo@wfexpress.id';
  v_user_id uuid;
  v_shop_id uuid;
BEGIN
  -- 1. Cari user_id dari auth.users berdasarkan email akun demo resmi
  SELECT id
  INTO v_user_id
  FROM auth.users
  WHERE lower(email) = lower(v_demo_email)
  ORDER BY created_at ASC
  LIMIT 1;

  IF v_user_id IS NULL THEN
    RAISE EXCEPTION
      'Seed dibatalkan: Akun demo "%" belum ditemukan di auth.users. Buat akun tersebut terlebih dahulu melalui Supabase Auth Dashboard sebelum menjalankan 003_seed_wf_express.sql.',
      v_demo_email;
  END IF;

  -- 2. Pastikan toko Laundry WF Express terdaftar untuk akun demo tersebut
  --    wa_number dibiarkan NULL karena nomor WhatsApp resmi toko belum tercantum
  --    di blueprint (dilarang mengisi nomor palsu).
  --    ON CONFLICT (user_id) DO NOTHING menjaga idempotency dan melindungi data
  --    operasional toko yang mungkin sudah diperbarui pemilik.
  INSERT INTO public.shops (user_id, shop_name, wa_number)
  VALUES (v_user_id, 'Laundry WF Express', NULL)
  ON CONFLICT (user_id) DO NOTHING;

  SELECT id
  INTO v_shop_id
  FROM public.shops
  WHERE user_id = v_user_id;

  IF v_shop_id IS NULL THEN
    RAISE EXCEPTION
      'Seed dibatalkan: Gagal memperoleh shop_id untuk akun demo "%" (user_id=%).',
      v_demo_email, v_user_id;
  END IF;

  -- 3. Seed 6 layanan resmi Katalog WA Business WF Express (is_active = true)
  --    + 1 entri draft 'Antar-Jemput' (is_active = false, tanpa tarif asumsi).
  --    ON CONFLICT (shop_id, name) DO NOTHING mencegah duplikasi layanan serta
  --    tidak menimpa harga/alias yang sudah disesuaikan pengguna.
  INSERT INTO public.service_prices (
    shop_id,
    name,
    category,
    unit,
    pricing_type,
    price_idr,
    min_price_idr,
    max_price_idr,
    quick_prices,
    aliases,
    is_active
  )
  VALUES
    -- 1) One day (R1): Rp8.000/kg (Tetap - terkonfirmasi Katalog WA Business)
    (
      v_shop_id,
      'One day (R1)',
      'kiloan',
      'kg',
      'fixed',
      8000,
      NULL,
      NULL,
      '{}',
      ARRAY['r1', 'one day', '1 hari', 'sehari', 'besok jadi'],
      true
    ),
    -- 2) Two Day (R2): Rp7.000/kg (Tetap - terkonfirmasi Katalog WA Business)
    (
      v_shop_id,
      'Two Day (R2)',
      'kiloan',
      'kg',
      'fixed',
      7000,
      NULL,
      NULL,
      '{}',
      ARRAY['r2', 'two day', '2 hari', 'reguler', 'cuci setrika reguler', 'cuci reguler', 'biasa'],
      true
    ),
    -- 3) Express Subuh: Rp15.000/kg (Tetap - terkonfirmasi Katalog WA Business)
    (
      v_shop_id,
      'Express Subuh',
      'express',
      'kg',
      'fixed',
      15000,
      NULL,
      NULL,
      '{}',
      ARRAY['express subuh', 'subuh', 'express', 'kilat'],
      true
    ),
    -- 4) Hanger: Rp10.000/pcs (Tetap - terkonfirmasi Katalog WA Business)
    (
      v_shop_id,
      'Hanger',
      'satuan',
      'pcs',
      'fixed',
      10000,
      NULL,
      NULL,
      '{}',
      ARRAY['hanger', 'gantung', 'gantungan'],
      true
    ),
    -- 5) Sprei: Rp8.000 - Rp15.000/pcs (Rentang - terkonfirmasi Katalog WA Business)
    (
      v_shop_id,
      'Sprei',
      'satuan',
      'pcs',
      'range',
      NULL,
      8000,
      15000,
      ARRAY[8000, 10000, 12000, 15000],
      ARRAY['sprei', 'seprei'],
      true
    ),
    -- 6) Bed Cover: Rp25.000 - Rp40.000/pcs (Rentang - terkonfirmasi Katalog WA Business)
    (
      v_shop_id,
      'Bed Cover',
      'satuan',
      'pcs',
      'range',
      NULL,
      25000,
      40000,
      ARRAY[25000, 30000, 35000, 40000],
      ARRAY['bed cover', 'bc', 'bedcover'],
      true
    ),
    -- 7) Antar-Jemput: BELUM TERKONFIRMASI (Bab 2 blueprint mencatat tarif masih
    --    perlu konfirmasi apakah gratis atau berbayar). Disimpan non-aktif tanpa
    --    nominal asumsi agar tidak menampilkan harga palsu; dapat diisi tarif
    --    resmi lalu diaktifkan (is_active = true) setelah validasi lapangan selesai.
    (
      v_shop_id,
      'Antar-Jemput',
      'antar_jemput',
      'trip',
      'range',
      NULL,
      NULL,
      NULL,
      '{}',
      ARRAY['antar jemput', 'antar', 'jemput', 'ongkir', 'delivery'],
      false
    )
  ON CONFLICT (shop_id, name) DO NOTHING;

  RAISE NOTICE
    'Seed WF Express selesai untuk akun "%" (shop_id=%). 6 layanan katalog aktif + 1 layanan draft Antar-Jemput (menunggu konfirmasi tarif).',
    v_demo_email, v_shop_id;
END;
$$;

COMMIT;
