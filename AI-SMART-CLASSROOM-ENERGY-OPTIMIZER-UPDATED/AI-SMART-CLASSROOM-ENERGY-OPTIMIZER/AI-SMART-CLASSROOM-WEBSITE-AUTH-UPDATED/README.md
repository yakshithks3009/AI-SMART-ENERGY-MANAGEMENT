# AI Smart Classroom Energy Optimizer

A runnable Flask + SQLite application with a public landing page, account registration, existing sign-in page, classroom sensor monitoring and energy analytics. The landing page includes an animated Three.js energy background.

## Run on Windows
```powershell
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000 for the public home page. Use Create Account to register as a student or faculty member, then sign in. Existing seeded accounts are still available.

## Initial accounts
- Admin: `admin@classroom.local` / `Admin@123`
- Faculty: `faculty@classroom.local` / `Faculty@123`
- Student: `student@classroom.local` / `Student@123`

Change these credentials and SECRET_KEY before deployment. Initial dashboard readings are clearly marked as starter readings; connect ESP32 for live data.

## Sensor API
POST `/api/telemetry` with JSON:
```json
{
  "classroom_id": 1,
  "pir": 1,
  "temperature": 27.2,
  "humidity": 58,
  "ldr": 620,
  "voltage": 230.1,
  "current": 0.31,
  "power": 71.3,
  "energy": 0.0012,
  "light_relay": 1,
  "fan_relay": 1
}
```
If `DEVICE_API_TOKEN` is configured, include header `X-Device-Token: your-token`.
Fields map to PIR occupancy, DHT11 temperature/humidity, LDR light level and INA219 voltage/current/power/energy. INA219 is a DC power monitor; it is not suitable for directly measuring mains AC. Use a properly rated, isolated AC energy meter for mains circuits.

## Render
- Runtime: Python
- Root Directory: leave blank (app.py and requirements.txt are in repository root)
- Build: `pip install -r requirements.txt`
- Start: `gunicorn app:app --bind 0.0.0.0:$PORT`
Use PostgreSQL for durable cloud data or attach a persistent disk and configure DATABASE_PATH. SQLite on an ephemeral service filesystem is not durable.

## Hardware safety
Do not connect mains voltage directly to ESP32, INA219, breadboard, or hobby relay terminals. Use an appropriately rated isolated power/relay module and have mains wiring installed by a qualified electrician. The included app stores appliance commands; actual relay actuation needs a secured ESP32 command channel.


## Dashboard customization
- Dashboard-only styles: `static/dashboard.css`
- Dashboard-only interactions and charts: `static/dashboard.js`
- Dashboard markup: `templates/dashboard.html`
- Shared/login styles remain in `static/style.css`; the login template and its design are unchanged.
- Appliance toggles save requested state in SQLite. Real fan/light operation still requires a secured ESP32 relay command channel.


## Public website and accounts
- `/` — animated public landing page with feature overview and Login / Create Account links.
- `/login` — existing login page design and authentication flow (kept unchanged).
- `/register` — registration for Student and Faculty roles. Admin role is intentionally not selectable in public signup.
- New account passwords are stored as Werkzeug password hashes, not plain text. Passwords must be at least 8 characters.
- Landing page animation loads Three.js from jsDelivr CDN; the rest of the site works if the CDN is unavailable.
