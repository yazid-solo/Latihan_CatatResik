# Skrip Catatan Tugas Awal Tim TechVibe — CatatResik

**Dokumen Acuan Utama:** `catatresik_sprint_blueprint.md` (wajib dibaca AI di laptop masing-masing sebelum mulai ngoding)  
**Target Latihan Awal (*Vertical Slice*):** HP/Browser (`Frontend/`) → Rekam suara 5 detik → FastAPI + Gemini (`Backend/`) → Simpan aman via RLS (`Supabase/`) → Tampil kembali di layar & lulus tes HTTPS di HP.

---

## 0. Aturan Kerja Bersama (Wajib untuk Semua 3 Orang)

1. **Batas Folder Mutlak (Anti Konflik Git):**
   * **Tim Database (`feat/database`):** hanya mengedit folder **`Supabase/`**
   * **Tim Backend (`feat/backend`):** hanya mengedit folder **`Backend/`**
   * **Tim Frontend (`feat/frontend`):** hanya mengedit folder **`Frontend/`**
2. **Alur Git Harian:**
   ```powershell
   # Setelah git clone, masuk folder lalu pindah ke branch peran masing-masing:
   git checkout -b feat/database   # atau feat/backend / feat/frontend

   # Setelah selesai 1 fitur kecil yang sudah dites jalan:
   git add .
   git commit -m "feat(<peran>): deskripsi singkat"
   git push -u origin feat/<peran>

   # Gabungkan ke main lewat Pull Request di GitHub, lalu ambil update teman:
   git pull origin main
   ```
3. **Larangan Keras `.env`:** Jangan pernah men-commit `.env`, `.env.local`, `GEMINI_API_KEY`, atau password ke GitHub. Bagikan kredensial hanya lewat grup privat tim.
4. **Prompt Pembuka Wajib untuk AI Editor:**
   > *"Baca `catatresik_sprint_blueprint.md` terlebih dahulu. Saya hanya mengerjakan bagian `[Database / Backend / Frontend]` di folder `[Supabase/ / Backend/ / Frontend/]`. Patuhi skema SQL, kontrak API, model `gemini-4-hydrogen` (`store=False`), dan aturan desain Clean Utility Ledger di blueprint."*

---

## 1. Peran 1 — Tim Database (`Supabase/` · Branch: `feat/database`)

> **Prioritas #1 (selesai paling awal ~20–30 menit)** karena Tim Backend & Frontend membutuhkan `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, dan kredensial akun demo.

### A. Persiapan Proyek Supabase & Google OAuth
1. **Kosongkan Slot & Buat Proyek Supabase:**
   * Login ke Supabase Dashboard (`yazid-solo's Org`) → *pause* sementara 1 proyek lama (`Sistem_Booking_Lap.Badminton` atau `CashNote`) karena Free Plan maksimal 2 proyek aktif.
   * Buat proyek baru **`catatresik`** di region **`ap-southeast-1` (Singapura)**.
2. **Ambil Kunci API Supabase:**
   * Buka **Project Settings → API / API Keys** → salin **`Project URL`** (`SUPABASE_URL`) dan **`Publishable Key`** (`sb_publishable_...`). *(Jangan bagikan `service_role` / secret key ke Frontend!)*
3. **Atur Login Email & Google OAuth 2.0:**
   * Di **Authentication → Providers → Email**: matikan sementara **Confirm Email** agar pendaftaran email langsung aktif saat latihan & demo.
   * Di **Google Cloud Console**: buat **OAuth Client ID (*Web application*)** → isi *Authorized redirect URI*:
     `https://<project-ref>.supabase.co/auth/v1/callback`
   * Tempel **Client ID** & **Client Secret** ke Supabase → **Authentication → Providers → Google**.
   * Di Supabase → **Authentication → URL Configuration → Redirect URLs**, tambahkan:
     * `http://localhost:3000/auth/callback`
     * `https://<domain-vercel-frontend>/auth/callback` *(diisi setelah deploy Vercel)*
   * **WAJIB:** Di Google Cloud Console → **OAuth Consent Screen**, klik **Publish App** (ubah status `Testing` → **`In Production`**) agar teman tim & juri bisa mencoba Login Google tanpa error `403: access_denied`.

### B. Eksekusi Migrasi SQL, RLS, Storage & Seed WF Express
Simpan sebagai 3 file di `Supabase/migrations/` lalu jalankan berurutan di **Supabase SQL Editor**:
4. **`Supabase/migrations/001_schema_and_views.sql`:**
   * Buat 4 tabel: `shops`, `service_prices` (tetap & rentang + `quick_prices` + `aliases`), `transactions` (`receipt_code` unik per toko, `receipt_image_path`, `payment_proof_path`, `completed_at`, `paid_at`, & `CHECK` pemasukan vs pengeluaran), serta `ai_audit_logs`.
   * Buat 6 indeks performa (`idx_prices_shop_active`, `idx_tx_shop_created`, `idx_tx_shop_unpaid`, `idx_tx_shop_unpicked` memakai `COALESCE(completed_at, created_at)`, `idx_tx_shop_paid`, `idx_tx_shop_cust_wa`).
   * Buat view `v_daily_cashflow` **`WITH (security_invoker = true)`** berbasis `paid_at` dengan pemisahan `masuk_tunai`, `masuk_non_tunai`, `keluar_tunai`, `keluar_non_tunai`, `saldo_laci_tunai` (`masuk_tunai - keluar_tunai`), dan `laba_bersih_kas`.
5. **`Supabase/migrations/002_rls_and_storage.sql`:**
   * Aktifkan `ENABLE ROW LEVEL SECURITY` di seluruh 4 tabel.
   * Pasang policy `TO authenticated` + `(SELECT auth.uid())`, serta wajib **`USING` + `WITH CHECK`** pada seluruh policy `UPDATE`.
   * Buat **Private Storage Bucket** bernama **`receipts`** *(bukan public)* lengkap dengan policy Storage (`SELECT`, `INSERT`, `UPDATE`) khusus pemilik toko.
6. **`Supabase/migrations/003_seed_wf_express.sql`:**
   * Buat akun demo di **Authentication → Users**: `demo@wfexpress.id` + password khusus demo.
   * Buat baris `shops` (`Laundry WF Express`) lalu *seed* **6 paket asli Katalog WF Express** (`One day (R1)` 8K/kg, `Two Day (R2)` 7K/kg dengan alias `cuci setrika reguler`, `Express Subuh` 15K/kg, `Hanger` 10K/pcs, `Sprei` 8K–15K/pcs, `Bed Cover` 25K–40K/pcs) + `Antar-Jemput` (rentang 0–15K).

### C. Checklist Lulus Tim Database
- [ ] Kredensial dikirim ke grup privat tim (`SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `DEMO_ACCOUNT_EMAIL`, `DEMO_ACCOUNT_PASSWORD`).
- [ ] **Supabase Advisors** bersih (0 celah RLS, 0 view tanpa `security_invoker`).
- [ ] 3 file SQL ter-push di `feat/database` dan di-merge ke `main`.
- [ ] Lanjut siapkan **Golden Test Pack** (5 skrip suara, 3 foto nota tulis tangan, 2 foto struk belanja, 2 screenshot bukti QRIS) + bantu QA testing di HP.

---

## 2. Peran 2 — Tim Backend (`Backend/` · Branch: `feat/backend`)

> **Stack:** Python 3.11/3.12 + FastAPI + Pydantic v2 + `google-genai >= 3.5.0` (`gemini-4-hydrogen`, `store=False`) + `supabase`.

### A. Persiapan Lokal & API Key AI
1. Cek Python di terminal: `python --version` (pastikan 3.11 atau 3.12).
2. **Ambil Gemini API Key:**
   * Buka Google AI Studio (`aistudio.google.com/apikey`) → buat **`GEMINI_API_KEY` utama**.
   * Minta 1 anggota tim lain membuat **1 `GEMINI_API_KEY` cadangan** untuk mengantisipasi *rate limit* saat demo.
3. **Buat Virtual Environment & Install Dependensi:**
   ```powershell
   cd Backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install fastapi "uvicorn[standard]" pydantic pydantic-settings "google-genai>=3.5.0" supabase python-multipart
   ```
   Simpan ke `Backend/requirements.txt`.
4. Buat **`Backend/.env`** (jangan di-commit!) dan **`Backend/.env.example`** (template kosong untuk di-commit):
   ```env
   SUPABASE_URL="https://<project-ref>.supabase.co"
   SUPABASE_PUBLISHABLE_KEY="sb_publishable_..."
   GEMINI_API_KEY="AIza..."
   GEMINI_MODEL="gemini-4-hydrogen"
   ALLOWED_ORIGINS="http://localhost:3000"
   DEMO_ACCOUNT_EMAIL="demo@wfexpress.id"
   DEMO_ACCOUNT_PASSWORD="<password-khusus-demo>"
   ```

### B. Urutan Pembuatan Modul FastAPI
5. **`app/core/config.py` & `app/main.py`:** Load `.env` via Pydantic Settings, pasang **`CORSMiddleware`** ketat (`ALLOWED_ORIGINS`), dan endpoint `GET /health`.
6. **`app/core/auth.py` (JWT Guard + Anti-Bypass RLS):**
   * Ekstrak header `Authorization: Bearer <access_token>`.
   * Verifikasi via `supabase.auth.get_user(token)` lalu inisialisasi klien Supabase dengan **JWT user tersebut** (**JANGAN** bypass RLS dengan `service_role`).
7. **`app/schemas/ai.py` & `app/services/gemini_service.py` (AI Layer):**
   * Pakai SDK resmi `google-genai >= 3.5.0` → **`client.interactions.create`** dengan model **`gemini-4-hydrogen`** dan wajib **`store=False`**.
   * Structured Output Pydantic v2 untuk 3 tipe dokumen (`ORDER_LAUNDRY`, `PENGELUARAN`, `BUKTI_BAYAR`):
     * `items` (order laundry: `matched_service_id`, `raw_label`, `qty`, `unit`, `explicit_unit_price`).
     * `expense_items` (pengeluaran: `name` + **`line_total_idr`** — total baris, bukan harga satuan agar *"2 jerigen 70 ribu"* tidak salah dikali menjadi `140.000`).
     * `written_total_idr` (deteksi selisih total manual pada foto nota kertas).
   * Suntikkan konteks dinamis: daftar harga aktif toko (termasuk `aliases` `R1`/`R2`/`bc`), 20 tagihan `BELUM_BAYAR` terakhir (saat upload bukti QRIS), dan *auto-lookup* `customer_wa` dari riwayat nama pelanggan.
8. **`app/services/pricing_engine.py` & `app/services/qris_matcher.py`:**
   * **Deterministic Pricing Engine (Murni Python):** hitung `subtotal = round(qty * unit_price)` dan `calculated_total = sum(...)` — AI dilarang menghitung total akhir!
   * Tandai `needs_price_pick = True` untuk layanan harga rentang (`Sprei`, `Bed Cover`, `Antar-Jemput`) jika harga belum disebut.
   * Dukung item non-katalog (`matched_service_id = None`) & peringatan selisih `written_total_idr`.
   * **Smart QRIS Matcher:** cocokkan nominal & nama pengirim bukti transfer/QRIS dengan daftar `BELUM_BAYAR` aktif toko (anti omzet ganda).
9. **Bangun Routers `/api/v1/...`:**
   * **Prioritas Latihan Malam Ini:** `POST /api/v1/auth/demo`, `POST /api/v1/ai/extract` (validasi MIME, maks `4 MB`, rate-limit ringan), dan `GET/POST /api/v1/transactions` (auto kode `#CR-001` + `ai_audit_logs` + `receipt_image_path`).
   * **Lanjutan Sprint:** `POST /api/v1/shops/setup` (salin **preset harga standar generik laundry** untuk tenant baru, tanpa kode lokal WF Express), `PATCH /{id}/pay` (simpan `payment_proof_path` tanpa menimpa `receipt_image_path`), `PATCH /{id}/status` (isi `completed_at` saat `SELESAI`), `CRUD /api/v1/prices`, `GET /api/v1/reports/summary?period=daily|weekly` (query `v_daily_cashflow` + total piutang aktif), dan `POST /api/v1/auth/demo/reset` (berproteksi JWT demo).
10. **Siapkan `Backend/vercel.json`** untuk deploy Python Functions ke Vercel (`catatresik-api`).

### C. Checklist Lulus Tim Backend
- [ ] `uvicorn app.main:app --reload` berjalan bersih & Swagger UI (`http://localhost:8000/docs`) bisa diakses.
- [ ] Tes `POST /api/v1/ai/extract` dengan suara *"Mas Andi 3,5 kilo R1 sama bed cover satu, belum bayar"* → JSON valid (`R1 = Rp28.000`, `Bed Cover` `needs_price_pick: true`).
- [ ] `git status` bersih dari `.env` & `.venv/` → `commit` & `push -u origin feat/backend`.

---

## 3. Peran 3 — Tim Frontend (`Frontend/` · Branch: `feat/frontend`)

> **Stack:** TypeScript + Next.js (App Router) + Tailwind CSS + `lucide-react` + `@supabase/ssr` + PWA (`manifest.ts`).

### A. Persiapan Lokal & Environment
1. Cek Node.js LTS: `node -v` (`v20` / `v22`) & `npm -v`.
2. Inisialisasi Next.js di `Frontend/`:
   ```powershell
   cd Frontend
   npx create-next-app@latest . --typescript --tailwind --eslint --app --src-dir --import-alias "@/*"
   npm install @supabase/ssr @supabase/supabase-js lucide-react
   ```
3. Buat **`Frontend/.env.local`** (jangan di-commit!) dan **`Frontend/.env.example`**:
   ```env
   NEXT_PUBLIC_SUPABASE_URL="https://<project-ref>.supabase.co"
   NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY="sb_publishable_..."
   NEXT_PUBLIC_API_BASE_URL="http://localhost:8000"
   NEXT_PUBLIC_APP_URL="http://localhost:3000"
   ```
   *(⚠️ Jangan pernah menaruh `GEMINI_API_KEY` di Frontend!)*

### B. Urutan Pembuatan UI & Komponen (Wajib *Clean Utility Ledger* Bab 13)
4. **Design Tokens Anti-Vibecode & PWA (`layout.tsx`, `globals.css`, `manifest.ts`):**
   * Font **`Plus Jakarta Sans`** + class **`tabular-nums`** di semua nominal Rupiah & kg.
   * Warna resmi: kanvas `#F7F8F6`, kartu `#FFFFFF` + border `#E5E7E2`, brand `#0F766E` (Deep Clean Teal), WA `#16A34A`. **Dilarang** dark mode ungu/neon, ikon sparkle (`✨`), atau grafik dekoratif.
   * Konfigurasi `src/app/manifest.ts` + ikon PWA (`192×192`, `512×512`).
5. **Auth, OAuth Callback & Onboarding (`/login`, `/auth/callback/route.ts`, `/onboarding`):**
   * Pasang `@supabase/ssr` (`client.ts`, `server.ts`, `middleware.ts`).
   * Halaman `/login`: tombol paling atas **1-Klik "Coba Demo Laundry WF Express"**, diikuti **"Lanjutkan dengan Google"**, dan tab **Email/Sandi**.
   * Halaman `/onboarding`: input Nama Usaha Laundry (10 detik) → panggil `POST /api/v1/shops/setup`.
   * Buat `src/lib/api-client.ts`: otomatis menyisipkan `Authorization: Bearer <access_token>` ke setiap panggilan FastAPI.
6. **Komponen Rekam Suara (`VoiceRecorderButton.tsx` — *Noise Suppression* & Cross-Device):**
   * Wajib aktifkan peredam bising browser:
     ```ts
     navigator.mediaDevices.getUserMedia({
       audio: { noiseSuppression: true, echoCancellation: true, autoGainControl: true }
     })
     ```
   * Deteksi codec otomatis (`MediaRecorder.isTypeSupported`): `audio/webm` (Android/Chrome) & `audio/mp4` (iPhone/Safari), batas 30 detik.
   * Transformasi Action Dock menjadi bar rekaman tenang (`#0F766E` + timer + Batal/Selesai).
7. **Komponen Foto & Kompresi (`PhotoCaptureButton.tsx`):**
   * Kamera/galeri HP + **kompresi gambar via HTML `<canvas>` ke lebar maks `1280px` (`< 500 KB`)** sebelum upload ke FastAPI agar aman dari batas `4.5 MB` Vercel Functions.
8. **Bottom Sheet Konfirmasi 1-Tap (`ConfirmationSheet.tsx`):**
   * Transkrip + tombol **Rekam Ulang**, rincian hitungan otomatis, **Range Price Picker** (`[25rb][30rb][35rb][40rb]` / `[8rb][10rb][12rb][15rb]`), pilihan sumber dana `Tunai` vs `QRIS/Transfer` (pengeluaran), peringatan selisih total nota kertas, dan banner **Smart QRIS Match** (`[Lunasi Tagihan Ini]` vs `[Transaksi Baru]`).
   * Setelah klik **Simpan Catatan**, tampilkan *Post-Save Smart Toast* 5 detik dengan tombol pintas `Kirim Nota WA →`.
9. **3 Tab Utama (*Thumb-Zone* HP + Split-View Desktop):**
   * **Tab 1 (`Catat`):** 1 Kartu Ringkas Terpadu di atas, daftar transaksi hari ini di tengah (kode `#CR-001`), Sticky Action Dock (`Rekam Suara` & `Foto Nota`) di bawah tepat di atas *Bottom Nav*.
   * **Tab 2 (`Tunggakan & Status`):** 3 filter pill independen (`Belum Bayar`, `Belum Diambil >3 Hari`, `Diproses`), kartu menampilkan kode `#CR-001`, badge umur cucian merah jika >3 hari sejak `completed_at`, tombol **`Tandai Selesai / Diambil`** (menawarkan *Kabar Selesai ke WA*), **`Tandai Lunas`**, **`Kirim WA`** (`wa.me/62...` + fallback `wa.me/?text=...` jika nomor WA kosong + 3 template di `lib/whatsapp.ts`), & **`Salin Pesan`**.
   * **Tab 3 (`Laporan & Daftar Harga`):** Switch **`Tutup Kas`** (`Hari Ini` / `7 Hari`) menampilkan `Saldo Laci Tunai` vs `Masuk/Keluar QRIS & Transfer` vs `Pengeluaran` vs `Laba Bersih Kas` vs `Piutang Aktif`, serta **`Daftar Harga`** (CRUD layanan tetap/rentang + chip `aliases`).

### C. Checklist Lulus Tim Frontend
- [ ] `npm run dev` berjalan bersih di viewport HP (`390×844`) & Desktop (Split-View).
- [ ] Rekam suara & foto nota terhubung ke FastAPI lokal (`http://localhost:8000`) tanpa error CORS → Kartu Konfirmasi tampil rapi.
- [ ] `git status` bersih dari `.env.local` & `node_modules/` → `commit` & `push -u origin feat/frontend`.

---

## 4. Tahap Penggabungan & Tes HP Sungguhan (Semua 3 Orang)

1. **Merge ke `main` via Pull Request GitHub:** Database → Backend → Frontend.
2. **Deploy HTTPS ke Vercel (2 Proyek — Root Directory `Backend` dan `Frontend`):**
   * Isi semua *Environment Variables* di kedua proyek Vercel.
   * Perbarui `ALLOWED_ORIGINS` (Vercel Backend) dan `Redirect URLs` (Supabase Auth) dengan URL HTTPS Vercel Frontend.
3. **Verifikasi Akhir di HP Android & iPhone:**
   - [ ] Login Google (`In Production`) & 1-Klik Demo WF Express berhasil tanpa error.
   - [ ] Rekam suara dekat suara kipas (`noiseSuppression` aktif) tembus ke `gemini-4-hydrogen` (`store=False`) dan harga terhitung akurat.
   - [ ] Foto nota tulis tangan & screenshot bukti QRIS berhasil dikompres `< 500 KB` dan Smart QRIS Auto-Matcher menawarkan pelunasan tanpa omzet ganda.
   - [ ] Tombol **Kirim WA** (`wa.me`) membuka aplikasi WhatsApp di HP dengan teks pesan rapi.

---

## 5. Panduan Anti-Tabrakan Git & Cara Melihat Perubahan Tim Lain di VS Code

### A. 4 Aturan Emas Agar Kode Frontend, Backend & Database Tidak Pernah Bentrok
1. **Jangan pernah mengedit folder milik orang lain:**
   * Frontend → **hanya `Frontend/`** (di branch `feat/frontend`).
   * Backend → **hanya `Backend/`** (di branch `feat/backend`).
   * Database → **hanya `Supabase/`** (di branch `feat/database`).
2. **File di root (`.gitignore`, `catatresik_sprint_blueprint.md`, `TUGAS_AWAL_TIM.md`):** cukup **1 orang (Ketua Tim)** saja yang boleh mengubahnya di `main` agar tidak bentrok.
3. **Commit & push kecil-kecil setiap 30–60 menit** (tiap 1 fitur kecil selesai) — jangan menumpuk perubahan berjam-jam baru digabung di akhir.
4. **Cek daftar *Changes* sebelum commit (Wajib saat *vibecoding*!):**
   * Kadang AI tanpa sengaja ikut mengubah 1 file di luar folder peran Anda.
   * Tekan **`Ctrl + Shift + G`** di VS Code → cek daftar **Changes**. Jika Anda Tim Frontend tapi ada file dari `Backend/` ikut berubah, **klik kanan file tersebut → `Discard Changes`** sebelum commit!

### B. Rumus Tetap 5 Langkah Setiap Kali Mau Push (Anti Tabrakan!)
> **Catatan Penting Sebelum Menjalankan Git:**
> * Pastikan terminal selalu berada di **folder root proyek** (`Latihan_CatatResik>`), bukan di dalam subfolder `Backend>` atau `Frontend>` (gunakan `cd ..` jika sedang di dalam subfolder).
> * `git checkout -b feat/<peran>` hanya dipakai **1 kali** saat membuat branch baru. Jika branch sudah ada dan hanya ingin berpindah, gunakan `git checkout feat/<peran>` (tanpa `-b`).

Jalankan urutan 5 langkah ini **satu per satu** setiap kali selesai mengerjakan 1 fitur/perubahan:

1. **Cek posisi branch & file yang berubah:**
   ```powershell
   git branch
   git status
   ```
   *Pastikan tanda `*` ada di branch Anda sendiri (misal `* feat/backend`, **bukan `main`**) dan file yang berubah hanya di folder peran Anda (bukan folder teman).*
2. **Simpan (*commit*) perubahan lokal Anda dulu:**
   ```powershell
   git add .
   git commit -m "feat(<peran>): deskripsi singkat perubahan"
   ```
3. **Tarik update terbaru `main` milik teman SEBELUM push (kunci anti-tabrakan!):**
   ```powershell
   git fetch origin
   git merge origin/main
   ```
   *(Selama batas folder dipatuhi, kode `Frontend/`, `Backend/`, dan `Supabase/` akan tergabung otomatis 100% tanpa konflik!)*
4. **Push ke branch Anda sendiri (JANGAN `git push origin main`!):**
   ```powershell
   git push -u origin feat/<peran>
   ```
   *(Contoh: `git push -u origin feat/backend` atau `feat/frontend` atau `feat/database`. Untuk push ke-2 dan seterusnya di branch yang sama cukup ketik `git push`.)*
5. **Gabungkan ke `main` lewat GitHub Pull Request:**
   * Buka repo di browser GitHub → klik tombol kuning **"Compare & pull request"** → **"Create pull request"** → **"Merge pull request"**.
   * Kabari di grup WA tim:
     > *"Sudah merge fitur [...] ke `main`, teman-teman silakan jalankan `git fetch origin` lalu `git merge origin/main` ya!"*

### C. Cara Melihat Perubahan Tim Lain Langsung di VS Code
Anda punya **3 cara mudah** untuk memantau kerja teman tanpa mengganggu kode Anda sendiri:

1. **Lewat Panel Source Control VS Code (Paling Visual — Tanpa Hafal Perintah):**
   * Tekan **`Ctrl + Shift + G`** untuk membuka panel **Source Control** di sebelah kiri.
   * Klik ikon **`...` (More Actions)** di kanan atas panel → pilih **`Fetch`** (mengambil info terbaru semua branch teman dari GitHub tanpa mengubah kode lokal Anda).
   * Buka bagian **`GRAPH`** (bagian bawah panel Source Control) — Anda langsung bisa melihat seluruh riwayat commit dari `main`, `origin/feat/frontend`, `origin/feat/backend`, dan `origin/feat/database`.
   * **Klik salah satu commit milik teman → klik nama filenya** untuk melihat *diff* (garis merah = dihapus, garis hijau = ditambahkan) langsung di VS Code!
2. **Lewat Terminal VS Code (Cepat untuk Mengintip Branch Teman Sebelum Merge):**
   ```powershell
   git fetch origin
   git log origin/feat/frontend --oneline -n 5          # Lihat 5 commit terbaru tim Frontend
   git diff --stat origin/main..origin/feat/frontend    # Lihat daftar file yang diubah tim Frontend
   ```
   *(Ganti `feat/frontend` dengan `feat/backend` atau `feat/database` sesuai yang ingin dicek.)*
3. **Lewat Browser GitHub:** buka repo GitHub → klik dropdown branch kiri atas (`main`) → pilih branch teman (`feat/frontend`, dll.) untuk membaca kodenya langsung tanpa menyentuh laptop Anda.

### D. Kalau Terlanjur Kena *Merge Conflict* (Jangan Panik — 30 Detik Beres!)
Jika suatu saat ada 1 file yang kebetulan teredit 2 orang:
1. Di panel **Source Control (`Ctrl + Shift + G`)**, file yang bentrok bertanda huruf **`C`** merah.
2. Klik file tersebut — di atas bagian yang bentrok akan muncul 4 tombol klik:
   * **`Accept Current Change`** → pakai kode Anda.
   * **`Accept Incoming Change`** → pakai kode teman.
   * **`Accept Both Changes`** → gabungkan keduanya.
3. Klik pilihan yang benar → tekan **`Ctrl + S`** (Save) → jalankan:
   ```powershell
   git add .
   git commit -m "fix: selesaikan merge conflict"
   git push
   ```

