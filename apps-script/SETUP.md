# Google Drive & Sheet Setup (One-Time)

**Important:** Do every step below while signed into **the Google account that owns your `Readings` folder**.

---

## 1. Create the Control Google Sheet (~2 min)
1. In Google Drive (signed in as the account that owns `Readings`), click **+ New → Google Sheets**.
2. Name the sheet **`Sensor Analyzer Control`**.
3. Rename Tab 1 to **`Access`** and put these headers in Row 1:
   - `email` | `name` | `role` | `active` | `sensors`
   - Row 2: add your own Gmail, your name, `admin`, `yes`, and leave `sensors` blank (blank = sees every sensor; comma list like `Jackie Stairwell, Garage` = sees only those).
4. Click **`+`** to add Tab 2 named **`Settings`** with Row 1 headers:
   - `key` | `value`
5. Open your **`Readings`** folder in Google Drive and copy its Folder ID from the URL (the part after `/folders/`).
6. In the **`Settings`** tab, add Row 2:
   - `readings_folder_id` | *(paste your Readings Folder ID)*

---

## 2. Create an Identity-Only Google Client ID (~3 min)
*(Still signed into the Google account that owns `Readings`.)*

1. Open [console.cloud.google.com](https://console.cloud.google.com/).
2. Top-left project picker → **New Project** → name it `Sensor Analyzer` → **Create** → select it.
3. Left menu → **Google Auth Platform → Get Started**:
   - App name: `Sensor Analyzer`, Support email: your Gmail → **Next**
   - Audience: **External** → **Next**
   - Contact email: your Gmail → **Next** → check box → **Create**
4. Left menu → **Branding** (required to enable *Publish App*):
   - **App name:** `Sensor Analyzer`
   - **User support email:** your Gmail
   - **App domain → Application home page:** `https://platts-ac.github.io/sensor-analyzer/`
   - **Authorized domains → + Add domain:** `github.io` *(top-level domain only, not `platts-ac.github.io`)*
   - **Developer contact information:** your Gmail
   - Click **Save**.
5. Left menu → **Audience** → click **Publish App** → **Confirm**.
   *(Instant — no Google security review needed because we request only basic sign-in identity, never Drive access.)*
6. Left menu → **Clients → + Create Client**:
   - Application type: **Web application**
   - Name: `Sensor Analyzer Web`
   - Under **Authorized JavaScript origins**, click **+ Add URI** → enter `https://platts-ac.github.io`
   - Click **Create** → copy the **Client ID** (ends in `.apps.googleusercontent.com`).
7. Back in your **`Sensor Analyzer Control`** Sheet → **`Settings`** tab, add Row 3:
   - `google_client_id` | *(paste your Client ID)*

---

## 3. Deploy `Code.gs` (~2 min)
1. Inside **`Sensor Analyzer Control`** Sheet → top menu **Extensions → Apps Script**.
2. Delete the starter code and paste the full contents of [`apps-script/Code.gs`](https://raw.githubusercontent.com/Platts-AC/sensor-analyzer/main/apps-script/Code.gs) *(nothing to edit in the script — it reads both IDs from your `Settings` tab)*.
3. Click **Save** (floppy disk icon).
4. Click **Deploy → New deployment** → click the gear icon next to *Select type* → **Web app**:
   - Execute as: **Me**
   - Who has access: **Anyone**
   - Click **Deploy** → **Authorize access** → pick your account → **Allow**.
5. Copy the **Web app URL** (`https://script.google.com/macros/s/.../exec`).

---

## 4. Connect `index.html` (~1 min)
In `index.html`, find `SETTINGS.googleBackend` near the top of `<script>` and paste:
- `clientId`: your Google Client ID
- `webAppUrl`: your Apps Script Web app URL

Commit & push to `main` (or tell me both values and I'll add them). Neither grants data access on its own — `Code.gs` rejects anyone not on your `Access` tab.

---

## Optional `Settings` Tab Overrides (Sheet First, Code as Fallback)
Add any `key` | `value` row to the **`Settings`** tab to override defaults in `index.html` without editing code:

| key | example value |
| --- | --- |
| `units.temp` | `F` or `C` |
| `gap.listMinMinutes` | `5` |
| `defaults.rangePreset` | `1W` |
| `comfort.tempF` | `68,76` |
| `comfort.rh` | `40,60` |
| `comfort.vpdKpa` | `0.8,1.2` |
| `sensorNames.Jackie Stairwell` | `Stairwell` |
| `text.title` | `Platts Sensor Analyzer` |

---

## Updating `Code.gs` Later
When a future update changes `apps-script/Code.gs`:
1. Open the raw file: https://raw.githubusercontent.com/Platts-AC/sensor-analyzer/main/apps-script/Code.gs and copy all.
2. In your Sheet → **Extensions → Apps Script** → replace all text with the new code → click **Save**.
3. Click **Deploy → Manage deployments** → click the **edit (pencil)** icon → under **Version**, choose **New version** → click **Deploy**.
