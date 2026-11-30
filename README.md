# Gaming Cafe for Odoo

Session-based billing and floor management for a PlayStation gaming café, built as an Odoo 19 addon (`gaming_cafe`).

It tracks stations, hourly rate cards, timed sessions, snack sales, cash/UPI payments and running expenses, with a live supervisor dashboard on top.

I built this module and proposed it to a real gaming café that recently opened near my home town. It is a proposal and a working prototype, not a production deployment, and the café is intentionally not named here.

## Screenshots

| | |
|---|---|
| ![Live dashboard](docs/screenshots/dashboard.webp) | ![Quick booking wizard](docs/screenshots/quick-booking.webp) |
| Live dashboard: station cards, countdown timer, today's takings, upcoming bookings | Quick booking / walk-in wizard |
| ![Session with snacks](docs/screenshots/session-snacks.webp) | ![Session payments](docs/screenshots/session-payments.webp) |
| Session form: charges, balance, snack lines | Payments tab with cash / UPI split |
| ![Sessions list](docs/screenshots/sessions-list.webp) | ![Stations kanban](docs/screenshots/stations-kanban.webp) |
| Sessions list with status badges and totals | Station kanban |
| ![Expenses](docs/screenshots/expenses.webp) | ![Revenue analysis](docs/screenshots/revenue-graph.webp) |
| Expenses | Revenue analysis (graph; pivot also available) |

More in [`docs/screenshots/`](docs/screenshots): add-snack wizard, revenue pivot, payment and expense analysis. All data shown is fictional demo data.

## Features

- **Stations**: Normal PS5 and Racing setups, with maintenance mode and a live status (available / playing / booked / maintenance) computed from sessions.
- **Rate cards**: price per station type and duration, plus an extra-player charge for multiplayer.
- **Session lifecycle**: Draft, Booked, Playing, Overtime, Pending Payment, Done, Cancelled. A cron job flags sessions that run past their scheduled end.
- **Double-booking protection**: overlapping sessions on one station are rejected server-side.
- **Quick booking wizard**: walk-in (starts now) or booking for later, creates the customer on the fly and takes an optional advance payment.
- **Billing**: gaming amount + extra players + snacks + overtime (pro-rated from the rate card) = total; balance is computed from payments.
- **Snacks**: sold during a session, with an inventory move created for each line.
- **Payments**: cash or UPI, pre-payment, post-payment and refund; per-session cash/UPI split.
- **End session wizard**: closes the session and collects the balance; a session cannot complete with an outstanding balance unless an owner force-completes it.
- **Expenses**: rent, maintenance, vendor, utility and other, with payee, method and receipts.
- **Dashboard** (OWL): per-station cards with countdown / overtime timer, KPIs for today, upcoming bookings, auto-refresh every 30 s.
- **Reports**: pivot and graph views for sessions (revenue), payments and expenses.
- **Roles**: Supervisor (run the floor) and Owner / Manager (also configuration, expenses and reports).

## Models

| Model | Purpose |
|---|---|
| `gaming.station` | A console / racing setup; computed status and current session |
| `gaming.rate` | Price and extra-player charge for a station type and duration |
| `gaming.session` | The core record: customer, station, timing, charges, state machine (with chatter) |
| `gaming.session.snack` | Snack line on a session; creates the stock move |
| `gaming.payment` | Cash / UPI payment, pre / post / refund, linked to a session |
| `gaming.expense` | Café running cost |
| `gaming.quick.booking.wizard`, `gaming.add.snack.wizard` (+ line), `gaming.add.payment.wizard`, `gaming.end.session.wizard` | Transient models behind the four wizards |

```mermaid
erDiagram
    STATION ||--o{ SESSION : hosts
    RATE ||--o{ SESSION : prices
    PARTNER ||--o{ SESSION : plays
    SESSION ||--o{ SNACK : has
    SESSION ||--o{ PAYMENT : receives
    PRODUCT ||--o{ SNACK : sold_as
    PARTNER ||--o{ EXPENSE : paid_to
```

## Workflow

```
Customer arrives -> Quick Booking (walk-in or booking, optional advance)
  -> Start (Playing) -> add snacks / extend +30 / +60 min
  -> end time passes -> cron flags Overtime
  -> End Session (Pending Payment) -> collect balance (cash / UPI)
  -> Complete (Done)
```

## Installation

Requires **Odoo 19.0** (Community is enough). The module depends on `base`, `contacts`, `product`, `stock`, `purchase`, `purchase_stock`, `account` and `mail`.

```bash
# put the addon on your addons path
cp -r gaming_cafe /path/to/odoo/custom-addons/

# install into a database (add --without-demo=False to load the demo data)
odoo -d mydb -i gaming_cafe --without-demo=False
```

Open the **Gaming Cafe** app. The users `admin` and `root` get the Owner role; give staff the **Supervisor** role.

### Try it in Docker

```bash
docker network create gc-net
docker run -d --name gc-db --network gc-net -e POSTGRES_USER=odoo -e POSTGRES_PASSWORD=odoo -e POSTGRES_DB=postgres postgres:16-alpine
docker run --rm --network gc-net -e HOST=gc-db -e USER=odoo -e PASSWORD=odoo \
  -v "$PWD/gaming_cafe:/mnt/extra-addons/gaming_cafe:ro" odoo:19.0 \
  -d gcdb -i gaming_cafe --without-demo=False --stop-after-init
docker run -d --name gc-odoo --network gc-net -p 8079:8069 -e HOST=gc-db -e USER=odoo -e PASSWORD=odoo \
  -v "$PWD/gaming_cafe:/mnt/extra-addons/gaming_cafe:ro" odoo:19.0 -d gcdb --db-filter=gcdb
```

Then browse to <http://localhost:8079> (`admin` / `admin` on a fresh throwaway database).

### Tests

```bash
odoo -d testdb -i gaming_cafe --test-tags /gaming_cafe --test-enable --stop-after-init
```

Seven `TransactionCase` tests cover billing totals, the payment split and refunds, the balance check on completion, overlap rejection, station status, snack stock moves and the quick booking wizard. All pass on Odoo 19.0.

## Supported version

Odoo **19.0** only (it uses `res.groups.privilege`, `models.Constraint`, `<list>` views and `t-name="card"` kanban templates). Verified by installing and testing against the official `odoo:19.0` image.

## Status and roadmap

The full original plan is in [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md). Honest state against it:

**Implemented and verified on a fresh install**
- All six models, security groups and access rights, sequence (`GS/YYYY/NNNN`), master data (3 stations, 4 rates, snack catalogue).
- Full session lifecycle, overlap check, overtime cron, extension buttons, cancellation.
- Quick booking, add snack, add payment and end-session wizards.
- Live dashboard with countdown, KPIs and upcoming bookings.
- Pivot and graph reports for revenue, payments and expenses.
- Demo data and automated tests.

**Planned / not done yet**
- Audio alert when a session expires, and more quick actions on the dashboard cards.
- Billing for time added with the +30 / +60 buttons (today it only moves the end time, so the extra time is not charged).
- A proper refund flow on cancellation (fields exist, the supervisor handles refunds manually).
- Record rules (for example supervisors seeing only today's sessions).
- Customer history and spend report, daily PDF report, low-stock alerts, vendor purchase workflow.
- Deployment: public HTTPS (tunnel), automated backups.
- Station types are limited to Normal PS5 and Racing; PC or VR stations would need a wider selection.
- The manifest depends on `purchase`, `purchase_stock` and `account` for the planned vendor and accounting features; the current code only needs `stock`, `product`, `contacts` and `mail`.

## Licence

LGPL-3.0, the Odoo community norm. See [`LICENSE`](LICENSE).  
