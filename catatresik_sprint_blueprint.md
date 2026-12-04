# Master Blueprint Teknis & Eksekusi Sprint: CatatResik (Tim TechVibe)

> [!IMPORTANT]
> **Event:** Jogja AI Innovation Sprint 2026 (Telkom AI Center of Excellence & Danantara Indonesia)  
> **Jadwal Sprint:** Sabtu–Minggu, 5–6 Desember 2026 (2 Hari)  
> **Produk:** **CatatResik** — Web App Mobile-First (PWA) pembukuan berbasis AI untuk **seluruh UMKM Laundry di Yogyakarta**, dengan **UMKM Laundry WF Express** sebagai studi kasus & *pilot user* pertama.  
> **Dokumen Ide Acuan:** [TechVibe](https://docs.google.com/document/d/1o1-sgmx41Xg6WUeHxygFKJZ7-TxJx24k6tpkMnL6TtQ/edit)

---

## 1. Pemetaan Masalah Tantangan → Solusi Teknis → Bobot Penilaian Juri

| Kriteria Penilaian | Bobot | Masalah Nyata yang Dijawab | Bukti Teknis di CatatResik |
| :--- | :---: | :--- | :--- |
| **Relevansi Problem Statement** | **20%** | Tangan basah/sibuk setrika, nota hilang, tarif campuran rumit, status bayar & laba tidak terlacak, pelanggan sering chat tanya cucian. | Divalidasi langsung dari **Katalog WA Business resmi WF Express** (`R1`, `R2`, `Express Subuh`, harga rentang `Sprei`/`Bed Cover`) & berlaku multi-tenant untuk seluruh laundry Jogja. |
| **Kreativitas & Orisinalitas** | **20%** | Aplikasi kasir POS terlalu rumit dan butuh mengetik di tengah jam ramai. | 2 tombol utama (*Suara* & *Foto*), **Smart QRIS Auto-Matcher** (cegah omzet ganda), **Range Price 1-Tap Picker**, dan **Tutup Kas Harian** (Laci Tunai vs QRIS). |
| **Pemanfaatan AI Tepat Guna** | **25%** | Suara sehari-hari + singkatan + tulisan tangan nota + *screenshot* QRIS tidak bisa dibaca form biasa. | **AI Multimodal (`gemini-4-hydrogen`)** dengan *Structured Output*, *noise suppression* mikrofon, **Deterministic Pricing Engine** (kode menghitung, bukan AI), & **Human-in-the-Loop 1-Tap**. |
| **Kualitas Eksekusi** | **25%** | Solusi harus *mudah dipakai di HP tanpa pelatihan*, *bisa dicoba besok*, dan *aman untuk data usaha*. | Live PWA di **HTTPS Vercel**, **Supabase PostgreSQL + RLS ketat + Private Storage**, *signed URL*, audit `get_advisors`, + **QR Code demo** yang bisa dicoba langsung di HP juri. |
| **Presentasi** | **10%** | Menunjukkan dampak nyata dalam waktu singkat. | Live demo 3 menit memakai tarif asli WF Express, bukti katalog asli, + video demo cadangan 60 detik. |

---

## 2. Data Validasi Lapangan: Katalog Asli UMKM Laundry WF Express

![Katalog Resmi Laundry WF Express](C:/Users/hp/.gemini/antigravity/brain/176784f0-f070-4e9c-85bf-2bfbf63660e1/.user_uploaded/media_1796377249720_8a1f5aad.jpg)

| Layanan Asli WF Express | Kategori | Satuan | Tarif Asli | Jenis Harga | Alias / Singkatan untuk AI |
| :--- | :--- | :---: | :--- | :---: | :--- |
| **One day (R1)** | `kiloan` | `kg` | **Rp8.000** | Tetap | `R1`, `one day`, `1 hari`, `sehari`, `besok jadi` |
| **Two Day (R2)** | `kiloan` | `kg` | **Rp7.000** | Tetap | `R2`, `two day`, `2 hari`, `reguler`, `cuci setrika reguler`, `biasa` |
| **Express Subuh** | `express` | `kg` | **Rp15.000** | Tetap | `express subuh`, `subuh`, `express`, `kilat` |
| **Hanger** | `satuan` | `pcs` | **Rp10.000** | Tetap | `hanger`, `gantung`, `gantungan` |
| **Sprei** | `satuan` | `pcs` | **Rp8.000 – Rp15.000** | **Rentang** | `sprei`, `seprei` *(opsi cepat: 8K, 10K, 12K, 15K)* |
| **Bed Cover** | `satuan` | `pcs` | **Rp25.000 – Rp40.000** | **Rentang** | `bed cover`, `bc`, `bedcover` *(opsi cepat: 25K, 30K, 35K, 40K)* |

**3 Wawasan Emas dari Validasi Ini:**
1. **Kode lokal tiap laundry berbeda:** WF Express memakai **`R1`**, **`R2`**, **`Express Subuh`** — sehingga tabel harga wajib memiliki kolom `aliases` yang bisa diatur setiap toko.
2. **Harga tidak selalu tunggal (Harga Rentang):** `Sprei (8K–15K)` dan `Bed Cover (25K–40K)` bergantung ukuran — sehingga sistem menyediakan **tombol pilih cepat 1-tap** di Kartu Konfirmasi jika nominal belum disebutkan di suara.
3. **Sudah menggunakan WhatsApp Business:** memvalidasi fitur tombol **1-Klik Kirim Nota / Kabar Selesai ke WA (`wa.me`)** tanpa mengubah kebiasaan toko dan tanpa biaya WhatsApp Business API.

> [!NOTE]
> **2 Data Validasi Lapangan Tambahan yang Perlu Dilengkapi dari WF Express (Untuk Slide *Before–After*):**
> 1) **Angka operasional nyata:** rata-rata jumlah order/nota per hari, lama waktu rekap malam hari saat ini, dan apakah tarif **Antar-Jemput** gratis atau berbayar (sehingga klaim *"memangkas rekap 1–2 jam menjadi beberapa menit"* berdasar data asli, bukan estimasi).  
> 2) **1 foto contoh nota tulis tangan / buku catatan asli** *(nama & nomor pelanggan disensor)* untuk bukti *Before–After* saat presentasi.

---

## 3. Langkah 0 — Checklist Persiapan Lengkap Sebelum Sprint Dimulai

### A. Perangkat & Tools di Laptop Tim
* **Frontend:** **Node.js LTS** (`v20` atau `v22`) & **npm / pnpm**
* **Backend:** **Python 3.11 / 3.12** (`venv` atau `uv`) + **FastAPI / Uvicorn**
* **Git** + akun **GitHub** (buat 1 monorepo tim `catatresik` berisi folder `web/` & `api/`, atau 2 repo terpisah `catatresik` & `catatresik-api`; pastikan `.env` dan `.env.local` masuk `.gitignore`)
* **2 HP Uji Coba (Android + iPhone jika ada):** untuk mengetes mikrofon (`audio/webm` vs `audio/mp4`), kamera, Google Login, dan instalasi PWA (*Add to Home Screen*) — **jangan hanya tes di laptop!**

### B. Akun, Layanan Cloud, Google OAuth & API Key yang Wajib Disiapkan

| Kebutuhan | Sumber & Status | Hal yang Perlu Disiapkan |
| :--- | :--- | :--- |
| **AI Multimodal API Key** | Google AI Studio (`aistudio.google.com/apikey`) | Buat **`GEMINI_API_KEY`** utama + **1 key cadangan** dari akun anggota tim lain (jaga-jaga rate limit saat demo). Model: **`gemini-4-hydrogen`** via SDK Python `google-genai >= 3.5.0` *(fallback cepat: `gemini-3.5-flash-lite`)*. |
| **Database, Auth & Storage** | **Supabase** (`yazid-solo's Org` — ✅ Terhubung MCP) | ⚠️ **Free Plan kuota aktif penuh (2/2):** *pause* sementara salah satu proyek aktif (`Sistem_Booking_Lap.Badminton` atau `CashNote`), lalu buat proyek **`catatresik`** di region **`ap-southeast-1` (Singapura)** agar latensi tercepat dari Jogja. |
| **Google Login (OAuth 2.0)** | Google Cloud Console → Supabase Auth | 1) Buat OAuth Client ID (*Web application*) di Google Cloud Console.<br>2) Isi *Authorized redirect URI*: `https://<project-ref>.supabase.co/auth/v1/callback`.<br>3) Tempel **Client ID & Client Secret** ke **Supabase Dashboard → Authentication → Providers → Google**.<br>4) Tambahkan `http://localhost:3000/auth/callback` & `https://catatresik.vercel.app/auth/callback` di *Redirect URLs* Supabase.<br>5) **⚠️ Wajib *Publish App*:** di *OAuth Consent Screen*, ubah status dari `Testing` ke **`In Production`** agar juri bisa mencoba Login Google tanpa error `403: access_denied` *(scope dasar `email` & `profile` langsung aktif tanpa review panjang)*. |
| **Hosting HTTPS & CI/CD** | **Vercel** (`yazid-solo` — ✅ Terhubung MCP & GitHub) | Deploy 2 komponen (bisa 2 proyek Vercel seperti `catatresik` + `catatresik-api`, atau digabung lewat Vercel Services). **HTTPS wajib** agar browser HP mengizinkan mikrofon (`getUserMedia`), kamera, Google OAuth, dan PWA. |

### C. Daftar Environment Variables (Dipisah: Frontend Next.js vs Backend FastAPI)

**1. Frontend (`web/.env.local` & Vercel Frontend Project):**
```env
NEXT_PUBLIC_SUPABASE_URL="https://<project-ref>.supabase.co"
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY="sb_publishable_..."
NEXT_PUBLIC_API_BASE_URL="https://catatresik-api.vercel.app"
NEXT_PUBLIC_APP_URL="https://catatresik.vercel.app"
```

**2. Backend Python FastAPI (`api/.env` & Vercel Backend Project — RAHASIA SERVER-ONLY):**
```env
SUPABASE_URL="https://<project-ref>.supabase.co"
SUPABASE_PUBLISHABLE_KEY="sb_publishable_..."
GEMINI_API_KEY="AIza..."
GEMINI_MODEL="gemini-4-hydrogen"
ALLOWED_ORIGINS="http://localhost:3000,https://catatresik.vercel.app"
DEMO_ACCOUNT_EMAIL="demo@wfexpress.id"
DEMO_ACCOUNT_PASSWORD="<password-khusus-demo>"
```

> [!CAUTION]
> **Jangan pernah** menaruh `GEMINI_API_KEY` atau `SUPABASE_SECRET_KEY` di Frontend (`NEXT_PUBLIC_*`) dan **jangan pernah** men-commit file `.env` / `.env.local` ke GitHub. Semua pemanggilan AI dan validasi perhitungan **wajib lewat Backend Python FastAPI**.

### D. Golden Test Pack (Siapkan di Galeri HP Sebelum Hari H)
1. **5 skrip suara uji coba:**
   * Order campuran + kode lokal + harga rentang: *"Mas Andi tiga setengah kilo R1 sama bed cover satu, belum bayar."*
   * Order sebut harga eksplisit + lunas QRIS: *"Mbak Nisa 4 kilo R2 sama sprei 12 ribu, sudah bayar QRIS."*
   * Order express: *"Mas Bagus 2 kilo express subuh sama 2 hanger, tunai lunas."*
   * Pengeluaran bahan: *"Beli pewangi 2 jerigen 70 ribu sama plastik packing 25 ribu."*
   * Uji bising: ucapkan skrip #1 dekat kipas/suara mesin untuk mengetes *noise suppression*.
2. **3 foto nota tulis tangan** (tulisan agak cepat/miring, mencampur kiloan & satuan).
3. **2 foto struk belanja** (struk minimarket/toko kimia deterjen/pewangi).
4. **2 *screenshot* bukti transfer/QRIS** (nominal tepat sama dengan tagihan `BELUM_BAYAR`, misal **Rp58.000** atas nama Andi, untuk mendemokan *Smart QRIS Auto-Matcher*).

---

## 4. Pemilihan Bahasa Pemrograman & Tech Stack Lengkap

Menggunakan arsitektur terpisah yang bersih dan sudah akrab di lingkungan deploy Vercel (`catatresik` + `catatresik-api`): **Frontend TypeScript (Next.js PWA)** + **Backend Python (FastAPI)** + **Supabase (Auth Google & Email, PostgreSQL RLS, Private Storage)**.

| Lapisan | Bahasa & Teknologi | Alasan Teknis Memilih Ini |
| :--- | :--- | :--- |
| **Frontend (UI & PWA)** | **TypeScript** + **Next.js (App Router)** + **React** + **Tailwind CSS** + **Lucide Icons** | Render cepat di HP, komponen *Clean Utility Ledger* mobile-first dengan *bottom navigation*, autentikasi **Google OAuth + Email** via `@supabase/ssr`, dan installable **PWA** (`manifest.ts`). |
| **Input Audio & Kamera (Browser Native — Gratis)** | **`MediaDevices.getUserMedia`** (`noiseSuppression: true`, `echoCancellation: true`, `autoGainControl: true`), **`MediaRecorder`** (`audio/webm` Android / `audio/mp4` iPhone), & **Canvas Image Resize** | 100% gratis bawaan browser, bekerja lintas Android & iOS. Kompresi foto di browser ke maks `1280px` (~200–400 KB) membuat upload kilat dan **menghindari batas payload `4.5 MB` Vercel Functions**. |
| **Backend API** | **Python 3.12** + **FastAPI** + **Pydantic v2** + **`python-multipart`** + **`supabase`** (Python SDK) | Sangat kuat untuk pemrosesan AI/data, validasi skema otomatis lewat **Pydantic v2**, dokumentasi Swagger (`/docs`) otomatis untuk QA tim, dan didukung native oleh **Vercel Python Functions**. |
| **AI Multimodal Engine** | **Google Gemini API** — SDK Python resmi **`google-genai >= 3.5.0`** memakai **Interactions API** (`client.interactions.create`) & model **`gemini-4-hydrogen`** (`store=False`) | 1 model menangani **Audio langsung** (bahasa Indonesia sehari-hari + singkatan + kode `R1/R2`) **dan Gambar** (nota tulis tangan, struk, bukti QRIS) dengan *Structured JSON Output*. Opsi `store=False` mencegah retensi data keuangan UMKM di server AI. |
| **Database, Auth & Storage** | **Supabase** (PostgreSQL 17, Auth **Google OAuth + Email/Sandi**, Private Storage Bucket, Row Level Security) | Multi-tenant aman per akun pemilik laundry, autentikasi 1-klik Google yang akrab bagi pengguna web modern, dan dapat diaudit otomatis via **Supabase MCP (`get_advisors`)**. |
| **Integrasi WhatsApp** | **WhatsApp Deep-Link (`https://wa.me/62...`)** + Web Clipboard API | Gratis selamanya, legal, langsung bisa dicoba besok tanpa verifikasi Meta maupun biaya per pesan WhatsApp Business API. |
| **Hosting & Observabilitas** | **Vercel** (Frontend Next.js + Backend FastAPI Python Functions — HTTPS otomatis & Runtime Logs) | Deploy cepat dari GitHub/Vercel MCP, otomatis HTTPS untuk mic/kamera HP & Google OAuth. |

---

## 5. Arsitektur Sistem, Alur Data & Kontrak API

### A. Diagram Arsitektur Menyeluruh
```mermaid
flowchart TD
    U["Penjaga Laundry di HP (PWA Next.js)"]
    U -->|"Login Google OAuth / Email / Demo WF"| AUTH["Supabase Auth (JWT Access Token)"]
    U -->|"1a. Rekam Suara (noiseSuppression)"| REC["MediaRecorder (webm Android / mp4 iOS)"]
    U -->|"1b. Foto Nota / Struk / Bukti QRIS"| CAM["Kamera / Galeri + Kompresi Canvas (<500 KB)"]

    REC -->|"POST multipart + Bearer JWT"| API["Python FastAPI Backend (/api/v1/ai/extract)"]
    CAM -->|"POST multipart + Bearer JWT"| API

    AUTH -->|"Verifikasi JWT get_user(token) & Forward ke RLS"| API
    DB[("Supabase PostgreSQL + RLS")] -->|"Daftar Harga Toko + Daftar BELUM_BAYAR"| API

    API -->|"Audio/Gambar + Konteks + Pydantic Schema (store=False)"| AI["Gemini 4 Hydrogen (google-genai Python)"]
    AI -->|"Structured JSON (Items, Qty, Nominal, Status)"| LOGIC["Python Engine: Deterministic Pricing & Smart QRIS Matcher"]

    LOGIC --> HITL["Kartu Konfirmasi 1-Tap (Human-in-the-Loop + Range Price Picker)"]
    HITL -->|"Edit Cepat / Rekam Ulang"| HITL
    HITL -->|"Simpan Baru / Lunasi Tagihan"| SAVE["FastAPI Simpan & Storage Privat (receipts)"]

    SAVE --> DB
    SAVE --> STG[("Supabase Private Storage (Signed URL)")]

    DB --> T1["Tab 1: Ringkasan Hari Ini & Riwayat"]
    DB --> T2["Tab 2: Daftar Belum Bayar + Flag >3 Hari + WA 1-Klik (wa.me)"]
    DB --> T3["Tab 3: Tutup Kas Harian/Mingguan (Tunai vs QRIS) + Edit Harga"]
```

### B. Alur Anti Omzet Ganda: Smart QRIS Auto-Matcher
```mermaid
sequenceDiagram
    participant P as Penjaga Laundry (Next.js PWA)
    participant API as Python FastAPI (/api/v1/ai/extract)
    participant DB as Supabase (RLS aktif via User JWT)
    participant AI as Gemini 4 Hydrogen

    P->>API: Upload foto bukti QRIS (Rp58.000, Andi) + Bearer JWT
    API->>DB: SELECT transaksi status BELUM_BAYAR milik toko
    DB-->>API: [ { id: tx_1, nama: "Mas Andi", total: 58000 } ]
    API->>AI: Ekstrak nominal, nama pengirim, metode & kandidat tagihan cocok
    AI-->>API: { doc_type: "BUKTI_BAYAR", amount: 58000, sender: "Andi", matched_tx_id: "tx_1", confidence: 0.96 }
    API-->>P: Tampilkan Kartu Konfirmasi: "Cocok tagihan Mas Andi Rp58.000"
    P->>API: 1-Tap [Lunasi Tagihan Mas Andi] -> PATCH /api/v1/transactions/tx_1/pay
    API->>DB: UPDATE transactions SET payment_status='LUNAS', payment_method='QRIS', paid_at=NOW(), payment_proof_path=...
    DB-->>P: Tagihan lunas, saldo QRIS +Rp58.000, omzet TIDAK ganda!
```

### C. Struktur Folder Proyek (Monorepo `web/` & `api/` — Bersih untuk Tim Paralel)
```text
catatresik/
├── web/                                   # FRONTEND: Next.js App Router (TypeScript PWA)
│   ├── public/
│   │   ├── icons/ (icon-192.png, icon-512.png, apple-touch-icon.png)
│   │   └── demo-samples/ (contoh nota & QRIS untuk pengujian cepat)
│   └── src/
│       ├── app/
│       │   ├── manifest.ts                # Konfigurasi PWA (installable di HP)
│       │   ├── layout.tsx                 # Font Plus Jakarta Sans + metadata mobile
│       │   ├── login/page.tsx             # Google Login + Email/Sandi + "Coba Demo WF Express"
│       │   ├── auth/callback/route.ts     # Handler callback OAuth Google Supabase
│       │   ├── onboarding/page.tsx        # Setup 10 Detik (Nama Toko + Auto-Preset Harga)
│       │   └── (dashboard)/
│       │       ├── layout.tsx             # Shell 3-Tab Bottom Nav + Split-View Desktop
│       │       ├── page.tsx               # Tab 1: Catat (2 Tombol Besar + Ringkasan)
│       │       ├── tunggakan/page.tsx     # Tab 2: Belum Bayar, Status Cucian & WA 1-Klik
│       │       └── laporan/page.tsx       # Tab 3: Tutup Kas Harian/Mingguan & Daftar Harga
│       ├── components/
│       │   ├── VoiceRecorderButton.tsx    # MediaRecorder + noiseSuppression + bar rekaman
│       │   ├── PhotoCaptureButton.tsx     # Kamera/Galeri + kompresi Canvas (<500 KB)
│       │   ├── ConfirmationSheet.tsx      # Bottom Sheet 1-Tap + Range Picker + QRIS Match
│       │   ├── TransactionCard.tsx        # Kartu riwayat + tombol WA 1-Klik & Salin
│       │   └── DailyCloseCard.tsx         # Ringkasan Saldo Laci Tunai vs QRIS vs Laba Bersih
│       └── lib/
│           ├── supabase/ (client.ts, server.ts, middleware.ts)
│           ├── api-client.ts              # Wrapper fetch ke FastAPI (otomatis sisipkan Bearer JWT)
│           └── whatsapp.ts                # Generator link wa.me + template pesan sopan
│
├── api/                                   # BACKEND: Python FastAPI (Vercel Python Functions)
│   ├── requirements.txt                   # fastapi, uvicorn, pydantic, google-genai>=3.5.0, supabase, python-multipart
│   ├── vercel.json                        # Konfigurasi routing FastAPI di Vercel
│   └── app/
│       ├── main.py                        # Inisialisasi FastAPI + CORSMiddleware ketat + Routers
│       ├── core/
│       │   ├── config.py                  # Pydantic Settings (.env)
│       │   ├── auth.py                    # Dependency verify Bearer JWT + user-scoped Supabase client (RLS!)
│       │   └── rate_limit.py              # Rate limiter ringan untuk endpoint AI
│       ├── schemas/
│       │   ├── ai.py                      # Pydantic v2 Structured Output schema (Gemini)
│       │   ├── transactions.py            # Request/Response schema transaksi & pelunasan
│       │   └── shop.py                    # Schema onboarding, daftar harga & tutup kas
│       ├── services/
│       │   ├── gemini_service.py          # Pemanggilan google-genai (gemini-4-hydrogen, store=False)
│       │   ├── pricing_engine.py          # Deterministic Pricing Engine (murni Python)
│       │   ├── qris_matcher.py            # Fuzzy matching nominal & nama tagihan BELUM_BAYAR
│       │   └── onboarding_service.py      # Auto-create toko + copy preset harga standar laundry
│       └── routers/
│           ├── auth_demo.py               # POST /api/v1/auth/demo & reset demo WF Express
│           ├── onboarding.py              # POST /api/v1/shops/setup (setelah Google/Email signup)
│           ├── ai.py                      # POST /api/v1/ai/extract (Audio / Foto)
│           ├── transactions.py            # GET/POST /api/v1/transactions, PATCH pay & status
│           ├── prices.py                  # CRUD /api/v1/prices (tetap/rentang + aliases)
│           └── reports.py                 # GET /api/v1/reports/summary?period=daily|weekly
│
└── supabase/migrations/                   # File SQL skema 4 tabel, RLS, storage & seed WF Express
```

### D. Kontrak API Backend FastAPI Utama (`/api/v1/...`)

| Method & Endpoint | Fungsi | Keamanan & Validasi |
| :--- | :--- | :--- |
| `POST /api/v1/shops/setup` | Dipanggil otomatis setelah daftar (Google OAuth / Email) jika toko belum ada: buat `shops` + salin **preset harga standar generik laundry** (tanpa kode khusus WF Express). | Wajib `Bearer JWT`, idempotent (1 user = 1 toko). |
| `POST /api/v1/ai/extract` | Terima `multipart/form-data` (audio/foto maks 4 MB), panggil `gemini-4-hydrogen` (`store=False`), hitung tarif dengan `pricing_engine.py`, cari kandidat cocok di `qris_matcher.py`. | Wajib `Bearer JWT`, validasi MIME & ukuran file, rate-limit per user. |
| `GET / POST /api/v1/transactions` | Ambil daftar transaksi toko / simpan transaksi baru setelah konfirmasi 1-tap + simpan `ai_audit_logs` + `receipt_image_path` (jika dari foto nota/struk). | Validasi **Pydantic v2**, hitung ulang total di server Python, RLS aktif lewat JWT user. |
| `PATCH /api/v1/transactions/{id}/pay` | Melunasi tagihan `BELUM_BAYAR` → `LUNAS`, mencatat `payment_method`, `paid_at`, & `payment_proof_path` (bukti QRIS, tanpa menimpa foto nota awal). | Cek status sebelumnya `BELUM_BAYAR` (idempotent, anti lunas ganda), RLS `USING + WITH CHECK`. |
| `PATCH /api/v1/transactions/{id}/status` | Ubah status cucian (`DIPROSES` → `SELESAI` [otomatis isi `completed_at`] → `DIAMBIL`). | Enum validation Pydantic + RLS toko. |
| `GET / POST / PUT / DELETE /api/v1/prices` | Kelola daftar harga layanan toko (tetap maupun rentang `min–max` + `aliases`). | Multi-tenant: tiap toko bebas atur harga sendiri. |
| `GET /api/v1/reports/summary` | Query `?period=daily` / `weekly` — hitung Tutup Kas berbasis kas (**Saldo Laci Tunai = Masuk Tunai − Keluar Tunai**, Masuk/Keluar QRIS & Transfer, Total Pengeluaran, Laba Bersih Kas via `paid_at`) + snapshot **Total Piutang Aktif** (`BELUM_BAYAR`). | Query view `v_daily_cashflow` (`security_invoker = true`) + partial index `idx_tx_shop_unpaid`. |
| `POST /api/v1/auth/demo` | Login 1-klik akun demo WF Express (plus endpoint `POST /api/v1/auth/demo/reset` berproteksi JWT demo untuk merapikan data sebelum presentasi). | Terbatas hanya untuk akun demo resmi WF Express. |

---

## 6. Desain AI Layer Profesional (Python `google-genai` — Anti-Halusinasi)

### 4 Lapisan Pengaman Akurasi AI
1. **Lapisan Audio & Gambar (Client Next.js):** aktifkan `noiseSuppression: true`, `echoCancellation: true`, `autoGainControl: true`, batas durasi suara 30 detik, dan kompres foto nota/struk di browser ke `< 500 KB` sebelum dikirim ke FastAPI.
2. **Lapisan Konteks Dinamis (Python Prompt Builder):** setiap panggilan ke `gemini-4-hydrogen` via `google-genai` otomatis menyisipkan:
   * Daftar harga aktif milik toko yang sedang login (termasuk `aliases` seperti `R1`, `R2`, `Express Subuh`, `bc`, `antar jemput`, dan rentang harga `Sprei`/`Bed Cover`).
   * Daftar 20 transaksi `BELUM_BAYAR` terakhir (hanya `id`, `receipt_code`, `customer_name`, `total_idr`, `created_at`) jika input berupa foto bukti transfer/QRIS.
   * **Auto-lookup nomor WA pelanggan:** jika `customer_name` terdeteksi, backend mencari `customer_wa` terakhir dari riwayat transaksi toko tersebut agar pelanggan langganan cukup dicatat nomornya sekali saja *(tanpa perlu tabel kontak baru)*.
   * Parameter **`store=False`** agar percakapan, audio, dan foto bukti bayar UMKM tidak disimpan di server AI.
3. **Lapisan Deterministik (Kode Python — `api/app/services/pricing_engine.py`):**
   * AI **tidak menentukan total tagihan akhir**. Untuk `ORDER_LAUNDRY`, AI hanya mengembalikan `matched_service_id`, `qty`, `explicit_unit_price` (jika pengguna menyebut harga secara lisan/tertulis), serta `written_total_idr` (khusus jika foto nota kertas mencantumkan total manual) tervalidasi oleh **Pydantic v2**.
   * **Skema Khusus `PENGELUARAN` (`expense_items`):** untuk suara/struk belanja bahan (misal *"Beli pewangi 2 jerigen 70 ribu sama plastik packing 25 ribu"*), AI mengembalikan array `expense_items` berisi `name` + **`line_total_idr`** (total per baris, **bukan** harga satuan agar *"2 jerigen 70 ribu"* tidak salah dikali menjadi `140.000`!) dan `payment_method` (default `'TUNAI'` dari laci jika tidak disebut, bisa diganti 1-tap ke `QRIS`/`TRANSFER`). Kode Python menjumlahkan `total_idr = sum(line_total_idr)`.
   * **Dukungan Item Non-Katalog (*Custom Fallback*):** jika suara/nota menyebut item di luar katalog toko (misal *"jas 1 harga 20 ribu"* atau *"selimut 15 ribu"*), `matched_service_id` bernilai `null` dan sistem tetap menerimanya memakai `explicit_unit_price` atau input 1-tap tanpa error.
   * Kode Python menghitung `subtotal = round(qty * unit_price)` dan `calculated_total = sum(subtotals)`.
   * **Deteksi Selisih Total Nota Kertas:** jika foto nota mencantumkan `written_total_idr` yang berbeda dari `calculated_total`, sistem menampilkan peringatan selisih halus (*"Di nota tertulis Rp25.000, hitungan katalog Rp28.000"*) agar pemilik dapat memilih angka yang benar dalam 1 tap.
   * Untuk layanan **harga rentang** (`Sprei 8K–15K`, `Bed Cover 25K–40K`, `Antar-Jemput`): jika `explicit_unit_price` kosong, sistem menandai `needs_price_pick = True` sehingga Kartu Konfirmasi menampilkan tombol pilih cepat 1-tap (`[25rb] [30rb] [35rb] [40rb]`).
4. **Lapisan Human-in-the-Loop:** penjaga selalu melihat **Kartu Konfirmasi 1-Tap** (beserta teks transkrip suara & usulan nomor WA) sebelum menekan **`Simpan`**, **`Edit`**, atau **`Rekam Ulang`**.

### Contoh Struktur Output JSON AI (*Structured Output*)
```json
{
  "doc_type": "ORDER_LAUNDRY | PENGELUARAN | BUKTI_BAYAR",
  "transcript_or_summary": "Mas Andi 3,5 kilo R1 sama bed cover satu, belum bayar",
  "customer_name": "Mas Andi",
  "items": [
    {
      "matched_service_id": "uuid-r1",
      "raw_label": "R1",
      "qty": 3.5,
      "unit": "kg",
      "explicit_unit_price": null
    },
    {
      "matched_service_id": "uuid-bed-cover",
      "raw_label": "bed cover",
      "qty": 1,
      "unit": "pcs",
      "explicit_unit_price": null
    }
  ],
  "expense_items": [],
  "written_total_idr": null,
  "payment_status": "BELUM_BAYAR",
  "payment_method": null,
  "matched_unpaid_transaction_id": null,
  "match_confidence": null,
  "warning_note": "Ukuran bed cover belum disebutkan, pilih tarif Rp25.000 - Rp40.000"
}
```

---

## 7. Skema Database PostgreSQL Lengkap (Supabase — Siap Migrasi)

### Diagram Relasi Tabel (ERD)
```mermaid
erDiagram
    SHOPS ||--o{ SERVICE_PRICES : "memiliki daftar harga"
    SHOPS ||--o{ TRANSACTIONS : "mencatat transaksi"
    SHOPS ||--o{ AI_AUDIT_LOGS : "menyimpan log AI"
    TRANSACTIONS ||--o| AI_AUDIT_LOGS : "dievaluasi oleh"

    SHOPS {
        uuid id PK
        uuid user_id FK
        text shop_name
        text wa_number
        timestamptz created_at
    }
    SERVICE_PRICES {
        uuid id PK
        uuid shop_id FK
        text name
        text category
        text unit
        text pricing_type
        int price_idr
        int min_price_idr
        int max_price_idr
        text[] aliases
        boolean is_active
    }
    TRANSACTIONS {
        uuid id PK
        uuid shop_id FK
        text receipt_code
        text type
        text customer_name
        text customer_wa
        jsonb items_json
        int total_idr
        text payment_status
        text payment_method
        text laundry_status
        text source_type
        text ai_transcript
        text receipt_image_path
        text payment_proof_path
        timestamptz created_at
        timestamptz completed_at
        timestamptz paid_at
    }
    AI_AUDIT_LOGS {
        uuid id PK
        uuid shop_id FK
        uuid transaction_id FK
        text source_type
        jsonb raw_ai_json
        boolean was_edited
        int latency_ms
        timestamptz created_at
    }
```

### SQL Skema Inti + Indeks + View Aman (`security_invoker`)
```sql
-- 1. Profil Toko Laundry (Multi-Tenant per Pemilik UMKM; batas peringatan cucian tetap >3 hari)
CREATE TABLE public.shops (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL UNIQUE REFERENCES auth.users(id) ON DELETE CASCADE,
  shop_name text NOT NULL DEFAULT 'Laundry Saya',
  wa_number text,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- 2. Daftar Harga Layanan (Mendukung Harga Tetap & Harga Rentang + Aliases)
CREATE TABLE public.service_prices (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  shop_id uuid NOT NULL REFERENCES public.shops(id) ON DELETE CASCADE,
  name text NOT NULL,
  category text NOT NULL CHECK (category IN ('kiloan', 'satuan', 'express', 'antar_jemput', 'lainnya')),
  unit text NOT NULL CHECK (unit IN ('kg', 'pcs', 'trip')),
  pricing_type text NOT NULL DEFAULT 'fixed' CHECK (pricing_type IN ('fixed', 'range')),
  price_idr integer CHECK (price_idr >= 0),
  min_price_idr integer CHECK (min_price_idr >= 0),
  max_price_idr integer CHECK (max_price_idr >= min_price_idr),
  quick_prices integer[] NOT NULL DEFAULT '{}',
  aliases text[] NOT NULL DEFAULT '{}',
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- 3. Transaksi Pembukuan (Pemasukan & Pengeluaran + Kode Nota Anti-Tertukar)
CREATE TABLE public.transactions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  shop_id uuid NOT NULL REFERENCES public.shops(id) ON DELETE CASCADE,
  receipt_code text NOT NULL,
  type text NOT NULL CHECK (type IN ('PEMASUKAN', 'PENGELUARAN')),
  customer_name text,
  customer_wa text,
  items_json jsonb NOT NULL DEFAULT '[]'::jsonb,
  total_idr integer NOT NULL CHECK (total_idr >= 0),
  payment_status text NOT NULL CHECK (payment_status IN ('LUNAS', 'BELUM_BAYAR')),
  payment_method text CHECK (payment_method IN ('TUNAI', 'QRIS', 'TRANSFER')),
  laundry_status text CHECK (laundry_status IN ('DIPROSES', 'SELESAI', 'DIAMBIL')),
  source_type text NOT NULL CHECK (source_type IN ('SUARA', 'FOTO_NOTA', 'FOTO_STRUK', 'BUKTI_QRIS', 'MANUAL')),
  ai_transcript text,
  receipt_image_path text,
  payment_proof_path text,
  created_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz,
  paid_at timestamptz,
  UNIQUE (shop_id, receipt_code),
  CHECK (
    (type = 'PEMASUKAN' AND laundry_status IS NOT NULL)
    OR (type = 'PENGELUARAN' AND laundry_status IS NULL)
  )
);

-- 4. Log Audit AI (Bukti Akurasi & Human-in-the-Loop)
CREATE TABLE public.ai_audit_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  shop_id uuid NOT NULL REFERENCES public.shops(id) ON DELETE CASCADE,
  transaction_id uuid REFERENCES public.transactions(id) ON DELETE SET NULL,
  source_type text NOT NULL,
  raw_ai_json jsonb NOT NULL,
  was_edited boolean NOT NULL DEFAULT false,
  latency_ms integer,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- Indeks Performa (Harian/Mingguan, Tunggakan, Cucian Selesai >3 Hari & Auto-Lookup WA)
CREATE INDEX idx_prices_shop_active ON public.service_prices (shop_id, is_active);
CREATE INDEX idx_tx_shop_created ON public.transactions (shop_id, created_at DESC);
CREATE INDEX idx_tx_shop_unpaid ON public.transactions (shop_id, payment_status)
  WHERE payment_status = 'BELUM_BAYAR';
CREATE INDEX idx_tx_shop_unpicked ON public.transactions (shop_id, COALESCE(completed_at, created_at))
  WHERE laundry_status = 'SELESAI';
CREATE INDEX idx_tx_shop_paid ON public.transactions (shop_id, paid_at DESC)
  WHERE payment_status = 'LUNAS';
CREATE INDEX idx_tx_shop_cust_wa ON public.transactions (shop_id, lower(customer_name), created_at DESC)
  WHERE customer_wa IS NOT NULL;

-- View Arus Kas Harian Aman (Basis Kas: paid_at + Pisah Keluar Tunai vs Non-Tunai!)
-- Wajib security_invoker = true agar TIDAK bypass RLS!
-- Catatan: Piutang aktif (BELUM_BAYAR lintas hari) dihitung terpisah via idx_tx_shop_unpaid.
CREATE VIEW public.v_daily_cashflow WITH (security_invoker = true) AS
SELECT
  shop_id,
  (COALESCE(paid_at, created_at) AT TIME ZONE 'Asia/Jakarta')::date AS tanggal_wib,
  COALESCE(SUM(total_idr) FILTER (
    WHERE type = 'PEMASUKAN' AND payment_status = 'LUNAS' AND payment_method = 'TUNAI'
  ), 0) AS masuk_tunai,
  COALESCE(SUM(total_idr) FILTER (
    WHERE type = 'PEMASUKAN' AND payment_status = 'LUNAS' AND payment_method IN ('QRIS', 'TRANSFER')
  ), 0) AS masuk_non_tunai,
  COALESCE(SUM(total_idr) FILTER (
    WHERE type = 'PENGELUARAN' AND COALESCE(payment_method, 'TUNAI') = 'TUNAI'
  ), 0) AS keluar_tunai,
  COALESCE(SUM(total_idr) FILTER (
    WHERE type = 'PENGELUARAN' AND payment_method IN ('QRIS', 'TRANSFER')
  ), 0) AS keluar_non_tunai,
  COALESCE(SUM(total_idr) FILTER (WHERE type = 'PENGELUARAN'), 0) AS total_pengeluaran,
  COALESCE(SUM(total_idr) FILTER (
    WHERE type = 'PEMASUKAN' AND payment_status = 'LUNAS' AND payment_method = 'TUNAI'
  ), 0) - COALESCE(SUM(total_idr) FILTER (
    WHERE type = 'PENGELUARAN' AND COALESCE(payment_method, 'TUNAI') = 'TUNAI'
  ), 0) AS saldo_laci_tunai,
  COALESCE(SUM(total_idr) FILTER (WHERE type = 'PEMASUKAN' AND payment_status = 'LUNAS'), 0)
    - COALESCE(SUM(total_idr) FILTER (WHERE type = 'PENGELUARAN'), 0) AS laba_bersih_kas
FROM public.transactions
WHERE type = 'PENGELUARAN' OR payment_status = 'LUNAS'
GROUP BY shop_id, (COALESCE(paid_at, created_at) AT TIME ZONE 'Asia/Jakarta')::date;
```

### Seed Data Asli Katalog Laundry WF Express (Akun Demo) vs Preset Standar Tenant Baru
```sql
-- A) Akun Demo Studi Kasus WF Express: 6 paket asli Katalog WA Business + 1 entri Antar-Jemput (opsional sesuai konfirmasi tarif)
INSERT INTO public.service_prices
  (shop_id, name, category, unit, pricing_type, price_idr, min_price_idr, max_price_idr, quick_prices, aliases)
VALUES
  ('<wf_shop_id>', 'One day (R1)',   'kiloan',       'kg',   'fixed', 8000,  NULL,  NULL,  '{}',                          ARRAY['r1','one day','1 hari','sehari','besok jadi']),
  ('<wf_shop_id>', 'Two Day (R2)',   'kiloan',       'kg',   'fixed', 7000,  NULL,  NULL,  '{}',                          ARRAY['r2','two day','2 hari','reguler','cuci setrika reguler','cuci reguler','biasa']),
  ('<wf_shop_id>', 'Express Subuh',  'express',      'kg',   'fixed', 15000, NULL,  NULL,  '{}',                          ARRAY['express subuh','subuh','express','kilat']),
  ('<wf_shop_id>', 'Hanger',         'satuan',       'pcs',  'fixed', 10000, NULL,  NULL,  '{}',                          ARRAY['hanger','gantung','gantungan']),
  ('<wf_shop_id>', 'Sprei',          'satuan',       'pcs',  'range', NULL,  8000,  15000, ARRAY[8000,10000,12000,15000],  ARRAY['sprei','seprei']),
  ('<wf_shop_id>', 'Bed Cover',      'satuan',       'pcs',  'range', NULL,  25000, 40000, ARRAY[25000,30000,35000,40000], ARRAY['bed cover','bc','bedcover']),
  ('<wf_shop_id>', 'Antar-Jemput',   'antar_jemput', 'trip', 'range', NULL,  0,     15000, ARRAY[0,5000,10000],            ARRAY['antar jemput','antar','jemput','ongkir','delivery']);

-- B) Preset Generik untuk Tenant Baru (via POST /api/v1/shops/setup — TANPA kode lokal R1/R2 milik WF Express):
--    Cuci Setrika Reguler (kiloan/kg, Rp7.000) · Cuci Express (express/kg, Rp12.000) ·
--    Selimut / Sprei (satuan/pcs, rentang Rp10.000–Rp15.000) · Bed Cover (satuan/pcs, rentang Rp25.000–Rp40.000) ·
--    Jas / Satuan (satuan/pcs, Rp20.000) · Antar-Jemput (antar_jemput/trip, rentang Rp0–Rp10.000)
```

---

## 8. Arsitektur Keamanan Data Usaha (7 Lapisan Nyata)

Kriteria panitia secara eksplisit menuntut **"Aman untuk data usaha (menjaga data pelanggan dan keuangan UMKM)"**. Berikut implementasi keamanan nyata yang memenuhi seluruh *Security Checklist* resmi Supabase & praktik terbaik aplikasi web modern:

1. **Row Level Security (RLS) Ketat di Semua Tabel:**
   * Semua 4 tabel di schema `public` wajib `ENABLE ROW LEVEL SECURITY`.
   * Policy memakai klausa **`TO authenticated`** + **`(select auth.uid())`** *(tidak menggunakan `auth.role()` yang sudah deprecated dan tidak menggunakan `user_metadata` untuk otorisasi)*.
   * Semua policy `UPDATE` wajib memiliki **`USING` dan `WITH CHECK`** agar tidak ada celah IDOR/pemindahan `shop_id`.
2. **Private Storage Bucket (`receipts`) + Signed URL Sementara:**
   * Foto nota kertas/struk belanja (`{shop_id}/{transaction_id}_receipt.jpg`) dan *screenshot* bukti transfer/QRIS (`{shop_id}/{transaction_id}_payment.jpg`) disimpan terpisah di bucket **privat** — tidak bisa dibuka publik via URL acak, dan pelunasan QRIS **tidak pernah menimpa** foto nota awal.
   * Aplikasi meminta *signed URL* berdurasi singkat (misal 5 menit) hanya untuk pemilik toko terautentikasi, dengan policy Storage lengkap (`SELECT`, `INSERT`, `UPDATE`) agar fitur ganti foto berjalan mulus.
3. **Zero Client-Side Secret Exposure:**
   * `GEMINI_API_KEY` dan kredensial sensitif hanya hidup di **Backend Python FastAPI**. Frontend Next.js hanya menggunakan `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` dan `NEXT_PUBLIC_API_BASE_URL`.
4. **Privasi Data pada AI (`store=False`):**
   * Panggilan ke Gemini Interactions API di Python (`google-genai`) menyetel `store=False`, sehingga rekaman suara, foto nota, dan bukti QRIS pelanggan UMKM tidak disimpan di server AI.
5. **Autentikasi Google OAuth + Email & JWT Forwarding ke RLS (Anti Bypass):**
   * Frontend menangani login **Google OAuth**, **Email/Sandi**, dan **1-Tap Demo WF Express** via Supabase Auth (`@supabase/ssr`), lalu meneruskan `Authorization: Bearer <access_token>` ke FastAPI.
   * FastAPI memverifikasi token lewat `supabase.auth.get_user(token)` dan menjalankan seluruh query database dengan **klien ber-JWT user tersebut** (tidak memakai `service_role` bypass!), sehingga **RLS PostgreSQL tetap 100% aktif**.
   * `CORSMiddleware` di FastAPI dibatasi ketat hanya untuk origin Frontend (`http://localhost:3000` & `https://catatresik.vercel.app`).
6. **Validasi Input Ketat (Pydantic v2) & Perlindungan Kuota:**
   * Validasi skema **Pydantic v2** di semua endpoint FastAPI, cek MIME type & batas upload (`4 MB` agar aman di Vercel Functions), sanitasi nomor WA, serta *rate limit* ringan pada `/api/v1/ai/extract`.
7. **Audit Keamanan Otomatis Sebelum Deploy:**
   * Menjalankan **Supabase MCP `get_advisors`** (cek celah RLS, view tanpa `security_invoker`, dan indeks hilang) serta review kode via subagent **`code-reviewer`** sebelum *Feature Freeze*.

### Contoh SQL Policy RLS Siap Pakai (Patuh Checklist Keamanan Supabase)
```sql
ALTER TABLE public.shops ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.service_prices ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_audit_logs ENABLE ROW LEVEL SECURITY;

-- Policy tabel shops (SELECT, INSERT, UPDATE dengan USING + WITH CHECK)
CREATE POLICY "shops_select_own" ON public.shops
  FOR SELECT TO authenticated
  USING ((SELECT auth.uid()) = user_id);

CREATE POLICY "shops_insert_own" ON public.shops
  FOR INSERT TO authenticated
  WITH CHECK ((SELECT auth.uid()) = user_id);

CREATE POLICY "shops_update_own" ON public.shops
  FOR UPDATE TO authenticated
  USING ((SELECT auth.uid()) = user_id)
  WITH CHECK ((SELECT auth.uid()) = user_id);

-- Policy tabel transactions (terisolasi per shop milik auth.uid())
CREATE POLICY "tx_select_own" ON public.transactions
  FOR SELECT TO authenticated
  USING (shop_id IN (SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())));

CREATE POLICY "tx_insert_own" ON public.transactions
  FOR INSERT TO authenticated
  WITH CHECK (shop_id IN (SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())));

CREATE POLICY "tx_update_own" ON public.transactions
  FOR UPDATE TO authenticated
  USING (shop_id IN (SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())))
  WITH CHECK (shop_id IN (SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())));

CREATE POLICY "tx_delete_own" ON public.transactions
  FOR DELETE TO authenticated
  USING (shop_id IN (SELECT id FROM public.shops WHERE user_id = (SELECT auth.uid())));

-- Pola identik diterapkan pada service_prices dan ai_audit_logs
```

---

## 9. Spesifikasi Lengkap Fitur & Automations (3 Tab HP)

| Layar / Tab | Elemen Antarmuka Utama | Automations di Balik Layar |
| :--- | :--- | :--- |
| **Login, Daftar Google/Email & Onboarding** | • **Tombol 1-Klik "Coba Demo Laundry WF Express"** (paling atas untuk juri + opsi Reset Demo).<br>• **Tombol "Lanjutkan dengan Google"** (OAuth 2.0 Supabase).<br>• **Tab Daftar / Masuk Email & Sandi** (cukup 3 kolom: Nama Usaha, Email, Sandi — *Confirm Email* dimatikan saat sprint). | Untuk pendaftar baru via **Google Login**, langsung tampil layar **Onboarding 10 Detik** (isi Nama Usaha Laundry) → FastAPI otomatis membuat baris `shops` & menyalin preset daftar harga laundry Jogja sehingga langsung bisa rekam suara tanpa layar kosong. |
| **Tab 1: Catat (Beranda)** | • **1 Kartu Ringkas Terpadu Hari Ini** (*Laba Bersih Kas + split Masuk/Keluar + bar pintas Belum Bayar*).<br>• **2 Tombol Besar** mudah dijangkau jempol: 🎙️ **Rekam Suara** & 📷 **Foto Nota/QRIS**.<br>• Daftar transaksi hari ini. | • *Noise suppression* + deteksi codec Android/iPhone.<br>• Kompresi gambar otomatis di browser.<br>• **Kartu Konfirmasi 1-Tap:** tampilkan transkrip, kalkulasi otomatis kode sistem (termasuk pilihan sumber dana `Tunai` vs `QRIS/Transfer` untuk pengeluaran), **Range Price Picker** (`[25rb][30rb][35rb][40rb]`), dan banner **Smart QRIS Match** (`[Lunasi Tagihan]` vs `[Transaksi Baru]`). |
| **Tab 2: Belum Bayar & Status** | • Filter independen: *Belum Bayar* (`BELUM_BAYAR`, termasuk yang sudah diambil), *Belum Diambil >3 Hari* (`SELESAI` >3 hari sejak `completed_at` meski sudah `LUNAS`), & *Diproses*.<br>• Tiap kartu menampilkan **kode nota `#CR-001`**, umur cucian, serta tombol: ✅ **Tandai Lunas**, 📦 **Tandai Selesai / Diambil**, 💬 **Kirim WA**, & 📋 **Salin Pesan**. | • **Auto-Flag Merah** terpisah untuk tunggakan bayar maupun cucian selesai yang belum diambil >3 hari.<br>• Saat tombol **Tandai Selesai** ditekan, sistem mengisi `completed_at` & menawarkan 1-tap *Kabar Selesai ke WA*.<br>• **Generator WA 1-Klik (`wa.me`) dengan Fallback:** jika `customer_wa` ada → `wa.me/62...`; jika kosong (input suara) → **`wa.me/?text=...`** (langsung pilih kontak di WA!). Menyediakan 3 template otomatis: *Nota Digital (`#CR-001`)*, *Kabar Ambil (Sudah Lunas)*, & *Kabar Selesai + Pengingat Bayar*. |
| **Tab 3: Laporan & Daftar Harga** | • **Kartu Tutup Kas Harian / Mingguan** *(Saldo Laci Tunai = Masuk Tunai − Keluar Tunai, Masuk/Keluar QRIS & Transfer, Total Pengeluaran, Laba Bersih Kas, & Total Piutang Aktif)*.<br>• Filter **Hari Ini / 7 Hari (Mingguan)**.<br>• **Manajemen Daftar Harga Toko** (tambah/edit harga tetap, rentang, dan `aliases`). | • Perubahan harga atau penambahan `aliases` di tab ini **langsung berlaku detik itu juga** pada panggilan AI berikutnya tanpa perlu ubah kode! |

---

## 10. Senjata Rahasia Antigravity (Connectors, MCP, Subagents & Workflows)

| Fase Kerja | Connector / Tool Antigravity | Status | Cara Pemakaian Maksimal untuk Tim TechVibe |
| :--- | :--- | :---: | :--- |
| **1. Referensi UI Mobile** | **Mobbin MCP** (`mobbin_mobbin`) & **Figma MCP** (`figma_figma`) | ✅ Terpasang | Cari pola *bottom sheet*, tombol rekam suara, dan kartu kas terbaik agar UI terasa seperti produk komersial. |
| **2. Logo & Ikon PWA** | **Subagent `image-generator`** | ✅ Siap pakai | Generate ikon aplikasi **CatatResik** (`192×192`, `512×512`) dan aset visual bersih untuk pitch deck. |
| **3. Docs SDK Terbaru** | **Context7 MCP** + **Skill `gemini-api-dev`** + **Skill `supabase`** | ✅ Terpasang | Memastikan sintaks Next.js, **FastAPI**, Python **`google-genai >= 3.5.0`** (`gemini-4-hydrogen`), dan `@supabase/ssr` 100% versi terbaru tanpa bug deprecations. |
| **4. Database & Audit Keamanan** | **Supabase MCP** (`supabase_mcp`) | ✅ Terpasang | Buat proyek/tabel via `execute_sql`, terapkan RLS, jalankan **`get_advisors`** (audit keamanan otomatis), & **`generate_typescript_types`**. |
| **5. Kerja Paralel Cepat** | **Slash Command `/plan`** & **`/teamwork`** | ✅ Tersedia | `/plan` untuk mengunci detail sebelum ngoding; `/teamwork` menjalankan agen Frontend PWA, Backend AI/DB, dan QA secara paralel. |
| **6. Testing HP & Review Kode** | **Subagent `browser` / Chrome DevTools** (`a11y-debugging`) & **Subagent `code-reviewer`** | ✅ Siap pakai | Uji layout viewport HP (`390×844`), cek error konsol & aksesibilitas, audit bug lewat CodeRabbit, dan ambil *screenshot* rapi untuk slide. |
| **7. Deploy HTTPS & Logs** | **Vercel MCP** (`vercel-plugin`) | ✅ Terpasang | Deploy otomatis ke HTTPS, atur Environment Variables, dan inspeksi *runtime logs* jika muncul error saat tes HP. |
| **8. Pitch Deck & Ekspor** | **Google Slides (`gslides`)**, **Canva MCP**, & **Google Sheets (`gsheets`)** | ✅ Terpasang | Susun deck presentasi 7–8 slide langsung di Google Slides/Canva + contoh laporan pembukuan di Google Sheets. |
| **9. Simulasi Uji Juri** | **Slash Command `/grill-me`** & **`/boost`** | ✅ Tersedia | `/boost` untuk menuntaskan logika krusial; `/grill-me` untuk simulasi dicecar pertanyaan kritis juri sebelum presentasi. |

---

## 11. Runbook Eksekusi Sprint 2 Hari (5–6 Desember) & Pembagian Peran Tim

### Rekomendasi Pembagian Peran (Jika 2–3 Orang)
* **Peran 1 (Frontend Next.js & PWA):** Layout 3-Tab HP (*Clean Utility Ledger*), halaman Login (**Google OAuth + Email + Demo WF Express**), Onboarding 10 Detik, `VoiceRecorderButton`, `PhotoCaptureButton` (kompresi Canvas), `ConfirmationSheet` (*Range Price Picker* & *QRIS Match*), dan PWA `manifest.ts`.
* **Peran 2 (Backend Python FastAPI, AI & Supabase):** Setup Supabase + SQL Migrasi + RLS + Google OAuth Provider + Private Storage, Backend FastAPI (`google-genai` `gemini-4-hydrogen` `store=False`, `pricing_engine.py`, `qris_matcher.py`, JWT Bearer auth), dan Deploy Vercel (`catatresik-api`).
* **Peran 3 (QA, Validasi & Pitch Deck — atau dikerjakan bersama di Hari 2):** Uji *Golden Test Pack* & Google Login di Android & iPhone, rekam video demo cadangan 60 detik, susun Pitch Deck + QR Code demo.

### Jadwal Blok Waktu Sprint

| Waktu | Target Milestone (Definition of Done) |
| :--- | :--- |
| **Hari 1: 09.00 – 11.00** | *Pause* 1 proyek Supabase lama → buat DB `catatresik` (`ap-southeast-1`) → jalankan migrasi 4 tabel + RLS + seed katalog WF Express → aktifkan **Google OAuth** di Supabase → inisialisasi `web/` (Next.js) & `api/` (FastAPI) + Login Google/Email/Demo jalan. |
| **Hari 1: 11.00 – 14.30** | **Jalur Suara End-to-End:** Rekam suara di HP (`noiseSuppression`) → `POST /api/v1/ai/extract` (FastAPI + `gemini-4-hydrogen`, `store=False`) → `pricing_engine.py` + *Range Price Picker* → Kartu Konfirmasi 1-Tap → tersimpan ke DB via JWT RLS. |
| **Hari 1: 14.30 – 17.30** | **Jalur Foto + Smart QRIS Matcher:** Kompresi gambar `<500 KB` → upload foto nota/struk/QRIS ke Private Storage → `qris_matcher.py` cocokkan daftar `BELUM_BAYAR` → tombol **`Lunasi Tagihan`** jalan tanpa omzet ganda. |
| **Hari 1: 17.30 – 20.00** | Tes seluruh *Golden Test Pack*, perbaiki *prompt* & *edge case* error, deploy versi awal `catatresik` & `catatresik-api` ke **Vercel HTTPS** untuk uji langsung di HP sungguhan. |
| **Hari 2: 08.30 – 11.00** | **Tab Belum Bayar & Status (`Tandai Selesai/Diambil`) + WA 1-Klik (`wa.me`)** + **Tab Laporan Tutup Kas Harian/Mingguan (`Saldo Laci Tunai` vs QRIS)** + **Edit Daftar Harga Toko** (buktikan multi-tenant). |
| **Hari 2: 11.00 – 12.30** | Jalankan audit keamanan **`supabase get_advisors`** & **`code-reviewer`**, uji penuh di HP Android & iPhone (mic, kamera, PWA install), cetak **QR Code Demo**. |
| **Hari 2: 12.30 – 14.00** | **🛑 FEATURE FREEZE!** Rekam **video demo cadangan 60 detik**, finalisasi Pitch Deck 7–8 slide, & latihan presentasi + Q&A berdurasi pas. |

---

## 12. Skenario Live Demo 3 Menit & Bank Jawaban 6 Pertanyaan Juri

### A. Skenario Live Demo (Memakai Tarif Asli WF Express)
1. **Hook (30 detik):** Tampilkan **Katalog WA Business resmi WF Express** (`R1`, `R2`, `Express Subuh`, harga rentang `Sprei`/`Bed Cover`) & masalah nyata pencatatan manual saat tangan basah.
2. **Demo 1 — Suara + Kode Lokal + Harga Rentang (45 detik):** Tekan 🎙️ di HP, ucapkan: *"Mas Andi 3,5 kilo **R1** sama **bed cover** satu, belum bayar."* Tunjukkan AI mengenali `R1 = Rp8.000/kg` (`Rp28.000`) + memunculkan tombol pilih cepat Bed Cover (`[25rb] [30rb] [35rb] [40rb]`) → tap **`30rb`** → total otomatis **`Rp58.000`** → klik **Simpan**.
3. **Demo 2 — Smart QRIS Matcher Anti Omzet Ganda (45 detik):** Tekan 📷, pilih *screenshot* bukti QRIS Mas Andi **`Rp58.000`** → CatatResik otomatis mendeteksi tagihan **Belum Bayar Mas Andi** → tap **`Lunasi Tagihan`** → saldo QRIS bertambah Rp58.000, tunggakan lunas, omzet **tidak ganda**.
4. **Demo 3 — Foto Struk Pengeluaran + Tutup Kas + WA 1-Klik (40 detik):** Foto struk pewangi Rp70.000 → buka Tab Laporan (*Tutup Kas*: Tunai vs QRIS vs Laba Bersih langsung berubah *real-time*) → klik **Kirim Kabar Selesai ke WA (`wa.me`)**.
5. **Penutup (20 detik):** Tampilkan **QR Code** di layar — *"Silakan Bapak/Ibu juri scan sekarang untuk langsung mencoba akun demo WF Express di HP masing-masing."*

### B. Bank Jawaban 6 Pertanyaan Terkeras Juri
1. ***"Bagaimana kalau kondisi laundry bising oleh mesin cuci sehingga AI salah dengar?"***  
   → Kami mengaktifkan **`noiseSuppression` & `echoCancellation`** bawaan browser saat merekam, ditambah **Kartu Konfirmasi 1-Tap (*Human-in-the-Loop*)** yang menampilkan transkrip dan angka sebelum disimpan — penjaga cukup tap **Edit** atau **Rekam Ulang** 3 detik, dan perkalian total dihitung oleh kode sistem (bukan LLM).
2. ***"Bagaimana mencegah pencatatan omzet ganda saat pelanggan membayar belakangan lewat QRIS?"***  
   → Saat bukti transfer/QRIS difoto, sistem mencocokkan nominal & nama dengan daftar tagihan `BELUM_BAYAR` aktif milik toko, lalu menawarkan **`Lunasi Tagihan Lama`** (`UPDATE` status) alih-alih membuat transaksi pemasukan baru.
3. ***"Di katalog WF Express, harga Sprei & Bed Cover berupa rentang (8K–15K & 25K–40K). Bagaimana AI menebak harganya?"***  
   → AI tidak menebak sembarangan: jika penjaga menyebut ukuran/harga di suara, langsung terisi; jika tidak, sistem memunculkan tombol pilih cepat 1-tap sesuai rentang katalog toko (`[25rb] [30rb] [35rb] [40rb]`).
4. ***"Apa bukti nyata data pelanggan & keuangan UMKM benar-benar aman?"***  
   → Setiap tabel di Supabase mengaktifkan **Row Level Security (RLS)** ketat per pemilik akun, foto nota/struk dan bukti bayar QRIS masuk **Private Storage Bucket** terpisah (`_receipt.jpg` vs `_payment.jpg`) dengan *signed URL* sementara, API key AI hanya ada di server FastAPI, dan panggilan Gemini menggunakan **`store=False`** agar data keuangan tidak disimpan di server AI.
5. ***"Apakah aplikasi ini cuma bisa dipakai Laundry WF Express saja?"***  
   → Tidak — CatatResik dirancang **multi-tenant** untuk seluruh UMKM laundry di Yogyakarta. Setiap pemilik baru yang mendaftar langsung mendapat preset harga standar generik laundry dan bebas mengatur nama toko, daftar harga (tetap/rentang), serta singkatan lokal masing-masing; WF Express menjadi studi kasus dan pengguna uji coba pertama kami.
6. ***"Di kriteria panitia ada dukungan bahasa sehari-hari hingga bahasa Jawa, mengapa contoh utama memakai Bahasa Indonesia sehari-hari?"***  
   → Kami mengikuti kebiasaan nyata studi kasus WF Express di kawasan kos mahasiswa yang memakai Bahasa Indonesia santai dan kode lokal seperti `R1`, `R2`, dan `bc`. Namun karena kami menggunakan Gemini multimodal + kolom `aliases` yang bisa diatur tiap toko, istilah Jawa sehari-hari yang umum dipakai penjaga laundry lain di Jogja tetap dapat dipahami secara alami tanpa melatih ulang model.

---

## 13. Sistem Desain & Spesifikasi UI/UX Anti-Vibecode (*Clean Utility Ledger*)

Agar **CatatResik** langsung menonjol di depan juri sebagai **produk nyata kelas komersial** — bukan tampilan generik hasil *vibecode* — seluruh pengembangan UI wajib mematuhi sistem desain berikut:

### A. Aturan Keras "Anti-Template AI / Vibecode" (Dilarang Dipakai!)
* ❌ **Dilarang memakai *dark mode* gradasi ungu/neon-biru + *glassmorphism* buram:** kios laundry beroperasi di bawah lampu neon/cahaya siang yang terang; tampilan gelap justru silau dan melelahkan mata penjaga.
* ❌ **Dilarang memakai ikon bintang/sparkle (✨), label *"AI Magic"*, atau animasi *glow/pulse* berlebihan:** untuk urusan uang UMKM, tampilan harus terasa **tenang, jujur, tegas, dan tepercaya** seperti buku kas modern.
* ❌ **Dilarang menjejalkan dashboard desktop ke layar HP:** tidak ada grid 4 kotak kecil penuh angka, tidak ada grafik donat dekoratif tanpa aksi, dan tidak ada tabel lebar yang harus digeser kanan-kiri.
* ❌ **Dilarang memakai warna pelangi acak:** setiap warna wajib memiliki **arti finansial yang konsisten**.

### B. Design Tokens Resmi (*Daylight-First, High Contrast WCAG AA+*)

| Token | Nilai | Fungsi & Alasan Ergonomi |
| :--- | :--- | :--- |
| **Kanvas Utama (`--bg`)** | `#F7F8F6` *(Warm Paper Off-White)* | Terasa bersih seperti kertas nota baru, jauh lebih nyaman dilihat lama daripada putih pekat `#FFFFFF`. |
| **Permukaan Kartu (`--surface`)** | `#FFFFFF` + border `1px solid #E5E7E2` | Hirarki dibentuk lewat batas tipis rapi dan ruang napas (*whitespace*), bukan *drop-shadow* tebal. |
| **Brand Utama (`--primary`)** | `#0F766E` *(Deep Clean Teal / Resik)*, hover `#115E59`, tint `#F0FDFA` | Segar, bersih seperti cucian *resik*, berwibawa, dan jauh berbeda dari palet ungu/biru template AI. |
| **Teks Utama & Sekunder** | `#111827` *(Ink)* & `#525B65` *(Muted)* | Kontras tinggi (>12:1), sangat terbaca meski layar HP terkena pantulan lampu kios. |
| **Semantik Pemasukan / Lunas** | `#15803D` *(text)* / `#DCFCE7` *(pill bg)* | Seketika dikenali sebagai uang masuk / lunas. |
| **Semantik Belum Bayar / >3 Hari** | `#B45309` (`#FEF3C7` bg) & `#B91C1C` (`#FEE2E2` bg) | Amber untuk piutang normal, merah tenang khusus cucian/tunggakan lewat >3 hari. |
| **Semantik Pengeluaran** | `#334155` / aksen `#BE123C` halus | Tegas dibedakan dari pemasukan tanpa membuat layar terlihat "penuh error". |
| **Aksi WhatsApp** | `#16A34A` *(WA Green)* | Dikenali refleks oleh penjaga laundry dalam sepersekian detik. |
| **Font & Angka** | **`Plus Jakarta Sans`** + wajib **`tabular-nums`** pada semua Rupiah & kg | `Plus Jakarta Sans` terasa modern dan hangat untuk bahasa Indonesia; `tabular-nums` membuat seluruh nominal `Rp58.000` sejajar vertikal sempurna! |
| **Radius & Touch Target** | Kartu `14px`, Tombol `12px`, Pill `999px`; min sentuh `44px`, tombol utama **`56px`** | Nyaman disentuh cepat dengan satu tangan / jari lembap (*fat-finger friendly*). |

### C. Ergonomi Satu Tangan (*Thumb-Zone First*) & Tata Letak Komponen

Semua layar mobile dibagi menjadi **3 zona fisiologis**:
* **Zona Atas *(Baca Saja)*:** nama toko, tanggal, dan 1 kartu ringkas metrik utama.
* **Zona Tengah *(Scrollable Feed)*:** daftar transaksi gaya buku kas bersih (maks 3 potong informasi per baris agar bisa dipindai dalam 1 detik).
* **Zona Bawah *(Jangkauan Jempol)*:** seluruh tombol aksi utama diletakkan di bagian bawah layar, tepat di atas *Bottom Navigation Bar* (`64px` + `env(safe-area-inset-bottom)`).

#### Wireframe Penempatan Komponen — Tab 1 (`Catat`) & Bottom Sheet Konfirmasi
```text
┌────────────────────────────────────┐   ┌────────────────────────────────────┐
│  Laundry WF Express     [Tutup Kas]│   │ ═══ (Bottom Sheet Konfirmasi) ═══  │
│  Sabtu, 5 Des 2026                 │   │ 🎙️ "Mas Andi 3,5 kg R1 + bc..."    │
├────────────────────────────────────┤   │                         [Rekam Ul.]│
│  LABA BERSIH HARI INI              │   ├────────────────────────────────────┤
│  Rp 312.000                        │   │ [Banner jika QRIS cocok tagihan:]  │
│  ────────────────────────────────  │   │ ✓ Cocok: Mas Andi · Rp58.000       │
│  Masuk Rp382.000  │ Keluar Rp70rb  │   │ [ Lunasi Tagihan Ini ]  Baru saja  │
│  [ 3 Belum Bayar · Rp142.000  → ]  │   ├────────────────────────────────────┤
├────────────────────────────────────┤   │ Pelanggan: [ Mas Andi           ]  │
│  CATATAN HARI INI                  │   │ Status:  [ Lunas ] [●Belum Bayar]  │
│  ┌──────────────────────────────┐  │   ├────────────────────────────────────┤
│  │ 🎙️ Mas Andi        Rp 58.000 │  │   │ RINCIAN OTOMATIS (Katalog WF)      │
│  │ 3,5 kg R1 · 1 BC  [Blm Bayar]│  │   │ One day (R1)  3,5×8rb    Rp 28.000 │
│  ├──────────────────────────────┤  │   │ Bed Cover     1 pcs                │
│  │ 📷 Beli Pewangi   -Rp 70.000 │  │   │  Pilih tarif:                      │
│  │ Struk · 14.10   [Pengeluaran]│  │   │  [25rb] [●30rb] [35rb] [40rb]      │
│  └──────────────────────────────┘  │   ├────────────────────────────────────┤
│                                    │   │ Total Tagihan            Rp 58.000 │
│ ┌──────────────────┐ ┌───────────┐ │   │ ┌────────────────────────────────┐ │
│ │  🎙️ Rekam Suara  │ │  📷 Foto  │ │   │ │         Simpan Catatan         │ │
│ └──────────────────┘ └───────────┘ │   │ └────────────────────────────────┘ │
├──────────┬──────────────┬──────────┤   └────────────────────────────────────┘
│  Catat   │ Tunggakan(3) │ Laporan  │
└──────────┴──────────────┴──────────┘
```

#### Penempatan Komponen — Tab 2 (`Tunggakan`) & Tab 3 (`Laporan & Harga`)
* **Tab 2 (`Tunggakan & Status`):**
  * **Atas:** 3 *filter pill* horizontal (`Belum Bayar` · `Belum Diambil >3 Hari` · `Diproses`).
  * **Kartu Tagihan & Status:** Nama pelanggan + kode nota (`#CR-001`) + badge umur cucian (dihitung dari `completed_at` saat `SELESAI`, merah jika >3 hari) di kiri; nominal besar (`tabular-nums`) di kanan; rincian singkat di tengah; **baris aksi cepat di bawah kartu**: **`📦 Tandai Selesai / Diambil`** (menjawab masalah pelanggan tanya cucian & langsung menawarkan *Kabar Selesai ke WA*), **`✅ Tandai Lunas`** (tampil jika `BELUM_BAYAR`), dan **`💬 Kirim WA`** (hijau WA, mendukung *fallback* `wa.me/?text=...` jika nomor WA belum tercatat, dengan pilihan cepat *Kirim Nota* / *Kabar Ambil* / *Pengingat Bayar* / *Salin Teks*).
* **Tab 3 (`Laporan & Daftar Harga`):**
  * **Atas:** *Segmented switch* besar **`Tutup Kas`** | **`Daftar Harga`**.
  * **Mode `Tutup Kas`:** pemilih periode (`Hari Ini` · `7 Hari / Mingguan`) → **Kartu Rekonsiliasi Kas** berdesain seperti struk rapi (`border-dashed`) memisahkan dengan sangat jelas **💵 Saldo Laci Tunai (`Masuk Tunai − Keluar Tunai`)** vs **📱 Masuk & Keluar QRIS / Transfer**, lalu **Total Pengeluaran Bahan**, **Laba Bersih Kas**, dan **Total Piutang Aktif**.
  * **Mode `Daftar Harga`:** daftar 6 paket asli WF Express (`R1`, `R2`, `Express Subuh`, `Hanger`, `Sprei 8K–15K`, `Bed Cover 25K–40K`) + `Antar-Jemput` yang menampilkan chip alias/singkatan AI + tombol `+ Tambah Layanan` agar pemilik laundry mana pun bisa langsung menyesuaikan katalognya.

### D. Adaptasi Desktop / Layar Proyektor Presentasi
Agar tidak terlihat melompong saat dibuka di laptop atau diproyeksikan saat pitching:
* **Layar HP (`< 768px`):** full-width mobile PWA dengan *Bottom Navigation* & *Sticky Action Dock*.
* **Layar Desktop (`>= 1024px`):** gunakan **Split-View Terstruktur (`max-w-5xl` terpusat)** — kolom kiri (`380px`) sebagai **Panel Input Cepat (Rekam Suara, Foto, & Ringkasan Kas)**, kolom kanan sebagai **Daftar Transaksi / Tunggakan / Tutup Kas**, dengan navigasi samping tipis yang bersih.

### E. Micro-Interactions yang Membuat Aplikasi Terasa "Matang"
1. **Bar Rekaman Hidup yang Tenang:** saat tombol 🎙️ ditekan, Action Dock bertransformasi mulus menjadi bar rekaman berlatar `#0F766E` dengan *timer* (`00:04`), indikator gelombang suara halus (bukan berkedip agresif), tombol **Batal**, dan tombol besar **Selesai**.
2. **Progres AI Transparan (Bukan Spinner Polos):** tampilkan label status nyata: *"Mengunggah audio..."* → *"Mencocokkan tarif Laundry WF Express..."* sehingga jeda 2–3 detik terasa responsif.
3. **Post-Save Smart Toast (1-Tap Langsung Kirim WA):** setelah klik `Simpan Catatan`, muncul *toast* tipis selama 5 detik: **`Tersimpan · Mas Andi Rp58.000`** dengan tombol pintas **`Kirim Nota WA →`** agar penjaga langsung bisa mengirim nota tanpa berpindah tab.
4. **Empty State Membantu:** ketika daftar masih kosong, tampilkan pesan singkat 1 baris yang mengarahkan langsung ke tombol 🎙️ / 📷 di bawah (tanpa ilustrasi kartun besar yang menghabiskan layar HP).

