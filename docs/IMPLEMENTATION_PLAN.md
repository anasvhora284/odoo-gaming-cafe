# 🎮 Gaming Café — Odoo 19 Implementation Plan

> **Client:** Small local gaming café (3 PS5 stations)  
> **Stack:** Odoo 19 CE · PostgreSQL · Cloudflare Tunnel  
> **Module:** `gaming_cafe`  
> **Estimated Effort:** ~40–50 hours  

---

## Table of Contents

1. [Business Summary](#1-business-summary)
2. [Architecture Overview](#2-architecture-overview)
3. [Phase 1 — Foundation & Environment](#phase-1--foundation--environment)
4. [Phase 2 — Data Models & Business Logic](#phase-2--data-models--business-logic)
5. [Phase 3 — Booking & Session Lifecycle](#phase-3--booking--session-lifecycle)
6. [Phase 4 — Payments & Snacks](#phase-4--payments--snacks)
7. [Phase 5 — Supervisor Dashboard & Timer UI](#phase-5--supervisor-dashboard--timer-ui)
8. [Phase 6 — Reports & Analytics](#phase-6--reports--analytics)
9. [Phase 7 — Inventory, Vendors & Expenses](#phase-7--inventory-vendors--expenses)
10. [Phase 8 — Security, Users & Deployment](#phase-8--security-users--deployment)
11. [Module File Structure](#module-file-structure)
12. [Model Specifications](#model-specifications)
13. [UI/UX Wireframes](#uiux-wireframes)

---

## 1. Business Summary

### What the business is
A PlayStation gaming café with **3 screens/stations**:

| Station | Equipment | 30 min | 1 hour |
|---------|-----------|--------|--------|
| PS5-01 | PS5 + normal controller | ₹100 | ₹150 |
| PS5-02 | PS5 + normal controller | ₹100 | ₹150 |
| PS5-RACING | PS5 + racing wheel + gearbox | ₹100 | ₹200 |

### Core workflow
```
Customer arrives → Chooses station → Books/walks-in → Pays advance (Cash/UPI)
→ Session starts → Timer runs → Snacks added during session
→ Timer ends → Alert fires → Post-payment for remaining → Session closed
```

### Key business rules
- **Walk-ins** allowed only if station is vacant
- **Pre-payment** required (full or partial advance)
- **Post-payment** for remaining balance + snacks
- **Multiplayer** adds ₹50/extra player
- **Cancellation** — supervisor decides refund manually
- **Snacks** sold during session, tracked with inventory
- **Payment methods** — Cash or UPI (tracked separately)
- **No GST** for now
- **Customer data** — Name + Phone stored

---

## 2. Architecture Overview

### Odoo Apps to Install (Standard)
```
base, contacts, product, stock, purchase, account, board
```

### Custom Module Dependency Chain
```
gaming_cafe
├── depends: base, contacts, product, stock, purchase, account
├── models/
│   ├── gaming_station.py        → Station master data
│   ├── gaming_rate.py           → Pricing rules
│   ├── gaming_session.py        → Core booking/session record
│   ├── gaming_session_snack.py  → Snack lines on session
│   ├── gaming_payment.py        → Payment records (Cash/UPI)
│   └── gaming_expense.py        → Expense tracking
├── views/                       → Form/Tree/Kanban/Dashboard
├── wizards/                     → Quick booking, walk-in, end-session
├── static/src/                  → OWL dashboard, timer, alerts
├── security/                    → Access rights & record rules
├── data/                        → Default stations, rates, sequences
└── report/                      → PDF + screen reports
```

### System Diagram
```
┌─────────────────────────────────────────────────────────┐
│                    ODOO 19 CE                           │
│                                                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ Contacts │  │ Products │  │ Inventory│              │
│  │(Customers│  │ (Snacks) │  │ (Stock)  │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
│       │              │              │                    │
│  ┌────▼──────────────▼──────────────▼────┐              │
│  │         gaming_cafe (CUSTOM)          │              │
│  │                                       │              │
│  │  Station ◄── Rate                     │              │
│  │     │                                 │              │
│  │  Session ◄── Snack Lines              │              │
│  │     │    ◄── Payment Lines            │              │
│  │     │                                 │              │
│  │  Dashboard (OWL)                      │              │
│  │     ├── Live station cards            │              │
│  │     ├── Timer + audio alert           │              │
│  │     └── Quick actions                 │              │
│  │                                       │              │
│  │  Reports                              │              │
│  │     ├── Daily / Monthly / Yearly      │              │
│  │     ├── Station-wise revenue          │              │
│  │     └── Cash vs UPI breakdown         │              │
│  └───────────────────────────────────────┘              │
│                                                         │
│  ┌──────────┐  ┌──────────┐                             │
│  │ Purchase │  │ Account  │                             │
│  │(Vendors) │  │(Expenses)│                             │
│  └──────────┘  └──────────┘                             │
│                                                         │
├─────────────────────────────────────────────────────────┤
│  PostgreSQL │ localhost:8069 │ Cloudflare Tunnel        │
└─────────────────────────────────────────────────────────┘
```

---

## Phase 1 — Foundation & Environment

> **Goal:** Odoo 19 running locally with dev environment ready

### Tasks

| # | Task | Details |
|---|------|---------|
| 1.1 | Verify Odoo 19 source | Confirm `/home/anshv/odoo/odoo-19.0` is functional |
| 1.2 | Create/verify PostgreSQL database | `gaming_cafe_db` |
| 1.3 | Create custom addon directory | `/home/anshv/Anas/19.0/Custom/Gaming Cafe/gaming_cafe/` |
| 1.4 | Scaffold module | `__manifest__.py`, `__init__.py`, directory structure |
| 1.5 | Configure addons path | Include custom addon path in Odoo config |
| 1.6 | Install base apps | `contacts`, `product`, `stock`, `purchase`, `account` |
| 1.7 | Git init | Initialize repo for version control |

### Deliverables
- [ ] Odoo 19 boots with `gaming_cafe` module installable
- [ ] All standard dependencies installed
- [ ] Git repo initialized

---

## Phase 2 — Data Models & Business Logic

> **Goal:** Core models created with proper fields, constraints, and relations

### 2.1 — `gaming.station` (Station Master)

```
Fields:
  name            Char        "PS5-01" / "PS5-02" / "PS5-RACING"
  code            Char        Unique identifier
  station_type    Selection   [('normal', 'Normal PS5'), ('racing', 'Racing Setup')]
  equipment       Text        "PS5 + normal controller" etc.
  active          Boolean     Default True
  state           Selection   [('available','Available'),('playing','Playing'),('booked','Booked'),('maintenance','Maintenance')]
  current_session_id  M2O     gaming.session (current active session)
  color           Integer     For kanban

Computed:
  session_count   Integer     Total sessions played on this station

Methods:
  _compute_state()            Based on active sessions
  action_set_maintenance()    Mark station under maintenance
```

### 2.2 — `gaming.rate` (Pricing Rules)

```
Fields:
  name            Char        Auto-computed "Normal PS5 - 30 min"
  station_type    Selection   [('normal','Normal PS5'),('racing','Racing Setup')]
  duration_minutes Integer    30 / 60 / custom
  price           Float       ₹100 / ₹150 / ₹200
  extra_player    Float       ₹50 (multiplayer surcharge per extra player)
  active          Boolean     Default True
  currency_id     M2O         res.currency

Constraints:
  duration_minutes > 0
  price > 0
```

### 2.3 — `gaming.session` (Core Record — Booking + Session)

```
Fields:
  name              Char        Sequence "GS/2026/0001"
  customer_id       M2O         res.partner (required)
  customer_phone    Char        Related to customer
  station_id        M2O         gaming.station (required)
  rate_id           M2O         gaming.rate
  
  # Timing
  date              Date        Session date
  start_time        Datetime    Actual start
  end_time          Datetime    Scheduled end
  actual_end_time   Datetime    When session actually ended
  duration_planned  Float       Planned duration in minutes
  duration_actual   Float       Computed actual duration
  extra_time        Float       Computed overtime in minutes
  
  # Players
  num_players       Integer     Default 1
  extra_player_charge Float     Computed (num_players - 1) × rate.extra_player
  
  # Amounts
  gaming_amount     Float       Base gaming charge
  snack_amount      Float       Computed sum of snack lines
  extra_time_amount Float       Computed overtime charge
  total_amount      Float       gaming + snacks + extra_time + extra_player
  paid_amount       Float       Computed sum of payments
  balance_amount    Float       total - paid
  
  # Payment tracking
  payment_ids       O2M         gaming.payment
  snack_ids         O2M         gaming.session.snack
  
  # Status
  state             Selection   [('draft','Draft'), ('booked','Booked'), 
                                 ('playing','Playing'), ('overtime','Overtime'),
                                 ('pending_payment','Pending Payment'),
                                 ('done','Completed'), ('cancelled','Cancelled')]
  
  # Cancellation
  cancel_reason     Text
  refund_amount     Float
  
  # Source
  source            Selection   [('booking','Booking'), ('walkin','Walk-in')]
  
  notes             Text

Constraints:
  _check_station_availability()   No overlapping sessions on same station
  _check_start_end()              end_time > start_time

Methods:
  action_book()           Draft → Booked
  action_start()          Booked → Playing (set actual start_time)
  action_end()            Playing → Pending Payment
  action_complete()       Pending Payment → Done (all paid)
  action_cancel()         Any → Cancelled
  action_extend(minutes)  Extend session end_time
  
  _compute_amounts()      Recalculate all amounts
  _compute_duration()     Actual duration from timestamps
  _compute_balance()      Total - Paid
  _check_overtime()       Cron: mark sessions past end_time as 'overtime'
  
  _get_available_stations(date, start, end)  Class method for availability check
```

### 2.4 — `gaming.session.snack` (Snack Lines)

```
Fields:
  session_id      M2O       gaming.session
  product_id      M2O       product.product (domain: snack category)
  quantity        Float     Default 1
  unit_price      Float     From product
  subtotal        Float     Computed qty × price
  added_time      Datetime  When snack was added

Methods:
  _onchange_product_id()   Fill unit_price from product
```

### 2.5 — `gaming.payment` (Payment Records)

```
Fields:
  session_id      M2O       gaming.session
  amount          Float     Payment amount
  method          Selection [('cash','Cash'), ('upi','UPI')]
  payment_type    Selection [('prepayment','Pre-payment'), ('postpayment','Post-payment'), ('refund','Refund')]
  date            Datetime  Payment timestamp
  reference       Char      UPI ref / receipt number
  notes           Text

Constraints:
  amount > 0 (except refunds)
```

### 2.6 — `gaming.expense` (Simple Expense Tracker)

```
Fields:
  name            Char        Description
  category        Selection   [('rent','Rent'), ('maintenance','Maintenance'), 
                               ('vendor','Vendor Payment'), ('utility','Utility'),
                               ('other','Other')]
  amount          Float
  date            Date
  partner_id      M2O         res.partner (landlord/vendor)
  method          Selection   [('cash','Cash'), ('upi','UPI'), ('bank','Bank Transfer')]
  reference       Char
  notes           Text
  attachment_ids  M2M         ir.attachment (bills/receipts)
```

### Tasks

| # | Task | Details |
|---|------|---------|
| 2.1 | Create `gaming_station.py` | Model + views + menu |
| 2.2 | Create `gaming_rate.py` | Model + views + default data |
| 2.3 | Create `gaming_session.py` | Core model with full lifecycle |
| 2.4 | Create `gaming_session_snack.py` | Snack line model |
| 2.5 | Create `gaming_payment.py` | Payment tracking model |
| 2.6 | Create `gaming_expense.py` | Expense model |
| 2.7 | Create sequences | `gaming.session` sequence |
| 2.8 | Create default data | 3 stations, 4 rates |
| 2.9 | Write `ir.model.access.csv` | Access rights for all models |

### Deliverables
- [ ] All 6 models created and functional
- [ ] Default data loads on install (3 stations, 4 rates)
- [ ] Sequence generates `GS/YYYY/XXXX`
- [ ] Basic CRUD works for all models

---

## Phase 3 — Booking & Session Lifecycle

> **Goal:** Complete booking → session → completion workflow

### State Machine
```
                    ┌──────────┐
                    │  DRAFT   │
                    └────┬─────┘
                         │ action_book()
                    ┌────▼─────┐
              ┌─────│  BOOKED  │─────┐
              │     └────┬─────┘     │
              │          │           │ action_cancel()
              │          │ action_start()
              │     ┌────▼─────┐     │
              │     │ PLAYING  │     │
              │     └────┬─────┘     │
              │          │           │
              │    ┌─────┼─────┐     │
              │    │           │     │
              │    │ Timer     │     │
              │    │ expires   │     │
              │    │           │     │
              │  ┌─▼────────┐  │     │
              │  │ OVERTIME  │  │     │
              │  └─┬────────┘  │     │
              │    │           │     │
              │    └─────┬─────┘     │
              │          │ action_end()
              │     ┌────▼─────────┐ │
              │     │   PENDING    │ │
              │     │   PAYMENT    │ │
              │     └────┬─────────┘ │
              │          │ action_complete()
              │     ┌────▼─────┐     │
              │     │   DONE   │     │
              │     └──────────┘     │
              │                      │
              │     ┌──────────┐     │
              └────►│CANCELLED │◄────┘
                    └──────────┘
```

### Tasks

| # | Task | Details |
|---|------|---------|
| 3.1 | Implement state transitions | All `action_*` methods with validation |
| 3.2 | Availability check | `_check_station_availability()` — prevent double-booking |
| 3.3 | Walk-in flow | Quick session creation (skip booking, go straight to playing) |
| 3.4 | Overtime detection | Scheduled action (cron) every 1 minute to check expired sessions |
| 3.5 | Session extension | `action_extend()` — add 30/60 min to running session |
| 3.6 | Cancellation flow | Cancel + optional refund amount + reason |
| 3.7 | Auto-compute amounts | Gaming + snacks + extra time + extra players |
| 3.8 | Form view with statusbar | Full session form with all fields |
| 3.9 | Tree/list view | Sessions list with filters & grouping |
| 3.10 | Kanban view | Card view grouped by state |

### Availability Logic (Server-side)
```python
def _check_station_availability(self):
    """Prevent overlapping sessions on the same station."""
    for session in self:
        if session.state in ('cancelled', 'done'):
            continue
        domain = [
            ('station_id', '=', session.station_id.id),
            ('id', '!=', session.id),
            ('state', 'not in', ['cancelled', 'done']),
            ('start_time', '<', session.end_time),
            ('end_time', '>', session.start_time),
        ]
        if self.search_count(domain):
            raise ValidationError(
                _('Station %s is already booked during this time!') 
                % session.station_id.name
            )
```

### Deliverables
- [ ] Full session lifecycle works end-to-end
- [ ] Double-booking prevented server-side
- [ ] Walk-in creates instant session
- [ ] Overtime auto-detected by cron
- [ ] Cancellation with manual refund

---

## Phase 4 — Payments & Snacks

> **Goal:** Payment tracking (Cash/UPI) and snack management within sessions

### 4.1 — Payment Flow
```
Session created
  │
  ├── Pre-payment (required)
  │     Amount: ₹___
  │     Method: Cash / UPI
  │
  ├── During session: snacks added
  │     Coke ₹40, Kurkure ₹10
  │
  ├── Session ends
  │     Gaming:  ₹150
  │     Snacks:  ₹50
  │     Total:   ₹200
  │     Paid:    ₹150
  │     Balance: ₹50
  │
  └── Post-payment
        Amount: ₹50
        Method: Cash
        
  → Balance: ₹0 → Mark Complete
```

### 4.2 — Snack Products Setup
```
Product Category: "Snacks"

Products:
  ₹5 Chips        → ₹5
  ₹10 Chips       → ₹10
  ₹5 Kurkure      → ₹5
  ₹10 Kurkure     → ₹10
  Cold Drink Can   → ₹40 (or actual price)
```

### Tasks

| # | Task | Details |
|---|------|---------|
| 4.1 | Payment model views | Inline tree on session form |
| 4.2 | Add payment wizard | Quick "Add Payment" button on session |
| 4.3 | Snack line views | Inline tree on session form |
| 4.4 | Add snack wizard | Quick "Add Snack" button with product selector |
| 4.5 | Auto-complete check | Session can only be marked done when balance = 0 |
| 4.6 | Snack product data | Default snack products on module install |
| 4.7 | Inventory deduction | When snack added to session → reduce stock |
| 4.8 | Payment summary | Computed fields: total_cash, total_upi on session |

### Deliverables
- [ ] Payments recorded per session (Cash/UPI split)
- [ ] Snacks added to active sessions
- [ ] Balance auto-calculated
- [ ] Session completion requires zero balance
- [ ] Snack stock decremented on addition

---

## Phase 5 — Supervisor Dashboard & Timer UI

> **Goal:** Single-screen OWL dashboard for real-time station monitoring

### 5.1 — Dashboard Layout
```
┌──────────────────────────────────────────────────────────────────┐
│  🎮 GAMING CAFÉ DASHBOARD                        18 Aug 2026    │
│                                                                  │
│  ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐ │
│  │    🟢 PS5-01     │ │    🔴 PS5-02     │ │   🟡 RACING     │ │
│  │                  │ │                  │ │                  │ │
│  │   AVAILABLE      │ │   PLAYING        │ │   BOOKED         │ │
│  │                  │ │   Rahul          │ │   Amit           │ │
│  │                  │ │   07:00 - 08:00  │ │   Starts 08:30   │ │
│  │                  │ │                  │ │                  │ │
│  │                  │ │   ┌──────────┐   │ │                  │ │
│  │                  │ │   │  12:34   │   │ │                  │ │
│  │                  │ │   │ remaining│   │ │                  │ │
│  │                  │ │   └──────────┘   │ │                  │ │
│  │                  │ │                  │ │                  │ │
│  │  [+ New Session] │ │  [Add Snack]     │ │  [Start Session] │ │
│  │                  │ │  [End Session]   │ │  [Cancel]        │ │
│  └──────────────────┘ └──────────────────┘ └──────────────────┘ │
│                                                                  │
│  ── Upcoming Bookings ──────────────────────────────────────── │
│  08:30  →  Amit      →  Racing    →  1 hour  →  ₹200          │
│  09:00  →  Jay       →  PS5-01    →  30 min  →  ₹100          │
│                                                                  │
│  ── Today's Summary ────────────────────────────────────────── │
│  Sessions: 12  │  Revenue: ₹3,450  │  Cash: ₹1,450  │  UPI: ₹2,000  │
└──────────────────────────────────────────────────────────────────┘
```

### 5.2 — Timer System
```
OWL Component: GamingTimer

- Reads session.end_time from server
- Client-side countdown (setInterval 1s)
- Color changes:
    > 10 min remaining  → Green
    5-10 min remaining  → Yellow  
    < 5 min remaining   → Red (pulsing)
    0 min (expired)     → Red + Audio Alert 🔊

- Audio alert: browser Audio API
  - Plays a notification sound when timer hits 0
  - Repeats every 30 seconds until supervisor acknowledges
```

### 5.3 — Quick Actions from Dashboard
```
Available station  → [+ New Session]  → Opens quick booking wizard
Playing station    → [Add Snack]      → Opens snack wizard
                   → [End Session]    → Triggers end flow
                   → [Extend +30m]    → Extends session
Booked station     → [Start]          → Starts the session
                   → [Cancel]         → Cancels booking
```

### Tasks

| # | Task | Details |
|---|------|---------|
| 5.1 | Create OWL dashboard component | `GamingDashboard` with station cards |
| 5.2 | Station card component | `StationCard` — shows status, customer, timer |
| 5.3 | Timer component | `GamingTimer` — countdown with color states |
| 5.4 | Audio alert system | Browser Audio API for session-end notification |
| 5.5 | Quick booking wizard | Wizard opened from dashboard |
| 5.6 | Quick snack wizard | Add snack to active session |
| 5.7 | Upcoming bookings list | Next 5 bookings shown on dashboard |
| 5.8 | Today's summary stats | Revenue, sessions, cash/UPI totals |
| 5.9 | Auto-refresh | Poll server every 30s for state changes |
| 5.10 | Register as client action | Dashboard accessible from menu |

### OWL Component Tree
```
GamingDashboard
├── StationCard (×3)
│   ├── GamingTimer
│   └── QuickActionButtons
├── UpcomingBookings
└── TodaySummary
```

### Deliverables
- [ ] Live dashboard showing all 3 stations
- [ ] Real-time countdown timer per station
- [ ] Audio alert when session expires
- [ ] Quick actions (book, snack, end, extend) from dashboard
- [ ] Today's revenue summary on dashboard
- [ ] Auto-refresh every 30 seconds

---

## Phase 6 — Reports & Analytics

> **Goal:** Day/month/year reports with station-wise and payment-method breakdowns

### 6.1 — Report Types

#### A. Daily Revenue Report
```
┌─────────────────────────────────────────────┐
│  Daily Report — 18 Aug 2026                 │
│                                             │
│  Gaming Revenue                             │
│    PS5-01:     ₹850   (6 sessions)          │
│    PS5-02:     ₹900   (7 sessions)          │
│    Racing:     ₹1,100 (5 sessions)          │
│    Subtotal:   ₹2,850                       │
│                                             │
│  Snack Revenue                              │
│    Coke:       ₹280   (7 sold)              │
│    Kurkure:    ₹120   (12 sold)             │
│    Chips:      ₹50    (10 sold)             │
│    Subtotal:   ₹450                         │
│                                             │
│  Extra Players: ₹150  (3 sessions)          │
│                                             │
│  Total Revenue: ₹3,450                      │
│                                             │
│  Payment Breakdown                          │
│    Cash:  ₹1,450                            │
│    UPI:   ₹2,000                            │
│                                             │
│  Expenses Today: ₹200                       │
│  Net Profit:     ₹3,250                     │
└─────────────────────────────────────────────┘
```

#### B. Monthly/Yearly Summary
- Same structure aggregated by month/year
- Trend comparison (this month vs last month)

#### C. Station Performance Report
- Revenue per station over time
- Average session duration per station
- Most popular time slots

#### D. Customer Report
- Top customers by visits
- Top customers by spend
- Customer frequency

### 6.2 — Implementation Approach

| Report | Method |
|--------|--------|
| Daily/Monthly/Yearly | `read_group` on `gaming.session` with date filters |
| Station-wise | `read_group` grouped by `station_id` |
| Cash vs UPI | `read_group` on `gaming.payment` grouped by `method` |
| Expenses | `read_group` on `gaming.expense` grouped by `category` |
| Customer stats | `read_group` on `gaming.session` grouped by `customer_id` |

### Tasks

| # | Task | Details |
|---|------|---------|
| 6.1 | Session analysis view | Pivot + Graph views on `gaming.session` |
| 6.2 | Revenue report wizard | Date range selector → generates report |
| 6.3 | Station performance view | Graph view grouped by station |
| 6.4 | Payment breakdown view | Pivot view on payments |
| 6.5 | Expense summary view | Pivot + Graph on expenses |
| 6.6 | Customer stats view | Top customers list |
| 6.7 | Dashboard KPI tiles | Key numbers on main dashboard |
| 6.8 | PDF report (optional) | QWeb PDF for daily summary |

### Deliverables
- [ ] Pivot/graph views for sessions, payments, expenses
- [ ] Date-filtered revenue report
- [ ] Station-wise performance analysis
- [ ] Cash vs UPI breakdown
- [ ] Customer visit/spend history

---

## Phase 7 — Inventory, Vendors & Expenses

> **Goal:** Snack stock tracking, vendor purchases, and expense management

### 7.1 — Snack Inventory
```
Uses standard Odoo Inventory (stock module)

Product Category: "Gaming Café Snacks"

Workflow:
  Purchase from vendor → Receive in stock → Sell via session snack lines → Stock decremented

Low stock alert:
  Reordering rule on each snack product
  e.g., Coke: min = 10, max = 50
```

### 7.2 — Vendor Management
```
Uses standard Odoo Contacts + Purchase

Vendors:
  - Snack distributor (Coke, chips, Kurkure)
  
Workflow:
  Create vendor contact → Create purchase order → Receive products → Pay vendor
```

### 7.3 — Expense Categories
```
Rent          → Monthly landlord payment
Maintenance   → AC repair, console repair, cleaning
Utilities     → Electricity, internet
Vendor        → Snack purchases (linked to purchase orders)
Other         → Miscellaneous
```

### Tasks

| # | Task | Details |
|---|------|---------|
| 7.1 | Configure product category | "Gaming Café Snacks" |
| 7.2 | Create snack products | With stock tracking enabled |
| 7.3 | Set reordering rules | Low stock alerts |
| 7.4 | Stock deduction on snack sale | Override `create()` on snack line |
| 7.5 | Expense model views | Form + tree + filters |
| 7.6 | Expense categories | Selection field with predefined categories |
| 7.7 | Monthly expense summary | Grouped by category |

### Deliverables
- [ ] Snack products with inventory tracking
- [ ] Stock auto-decremented when snack added to session
- [ ] Low stock warnings
- [ ] Expense tracking with categories
- [ ] Vendor purchase workflow

---

## Phase 8 — Security, Users & Deployment

> **Goal:** Proper access control, user accounts, and public deployment

### 8.1 — User Roles

| Role | Access | Users |
|------|--------|-------|
| **Owner** | Full access to everything | Business owner |
| **Supervisor** | Sessions, payments, snacks, dashboard. No settings/expenses | Café staff |

### 8.2 — Security Groups
```xml
gaming_cafe.group_supervisor    → Supervisor
gaming_cafe.group_owner         → Owner (inherits supervisor)
```

### 8.3 — Access Rights Matrix

| Model | Supervisor | Owner |
|-------|-----------|-------|
| gaming.station | Read | Full |
| gaming.rate | Read | Full |
| gaming.session | Full | Full |
| gaming.session.snack | Full | Full |
| gaming.payment | Full | Full |
| gaming.expense | Read | Full |

### 8.4 — Record Rules
```
Supervisors can only see today's sessions (optional — discuss with client)
Owner sees everything
```

### 8.5 — Deployment

```
Local Machine (Your PC)
├── Odoo 19 CE
├── PostgreSQL
├── gaming_cafe module
│
├── Cloudflare Named Tunnel
│   ├── Domain: gamingcafe.yourdomain.com (or similar)
│   ├── HTTPS enforced
│   └── Access policies (optional)
│
└── Backup
    ├── Daily PostgreSQL dump (cron)
    └── Stored in separate directory
```

### Tasks

| # | Task | Details |
|---|------|---------|
| 8.1 | Create security groups | Owner + Supervisor |
| 8.2 | Write `ir.model.access.csv` | All models × all groups |
| 8.3 | Write record rules | If needed |
| 8.4 | Create user accounts | Owner + Supervisor(s) |
| 8.5 | Configure Cloudflare Tunnel | Named tunnel with domain |
| 8.6 | Set up daily backup | Cron job for pg_dump |
| 8.7 | Odoo production config | `--workers`, `--proxy-mode`, etc. |
| 8.8 | Test from external device | Verify tunnel access works |

### Deliverables
- [ ] Owner and Supervisor roles configured
- [ ] Access rights prevent unauthorized access
- [ ] Cloudflare tunnel provides public HTTPS access
- [ ] Daily database backups automated
- [ ] System accessible from owner's phone/laptop

---

## Module File Structure

```
gaming_cafe/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   ├── gaming_station.py
│   ├── gaming_rate.py
│   ├── gaming_session.py
│   ├── gaming_session_snack.py
│   ├── gaming_payment.py
│   └── gaming_expense.py
├── wizards/
│   ├── __init__.py
│   ├── quick_booking_wizard.py
│   ├── add_snack_wizard.py
│   ├── add_payment_wizard.py
│   └── end_session_wizard.py
├── views/
│   ├── gaming_station_views.xml
│   ├── gaming_rate_views.xml
│   ├── gaming_session_views.xml
│   ├── gaming_payment_views.xml
│   ├── gaming_expense_views.xml
│   ├── wizard_views.xml
│   └── menu_views.xml
├── security/
│   ├── gaming_cafe_security.xml
│   └── ir.model.access.csv
├── data/
│   ├── gaming_station_data.xml
│   ├── gaming_rate_data.xml
│   ├── gaming_sequence_data.xml
│   └── gaming_snack_data.xml
├── report/
│   ├── gaming_report_views.xml
│   └── gaming_daily_report_template.xml
├── static/
│   └── src/
│       ├── js/
│       │   ├── gaming_dashboard.js
│       │   ├── station_card.js
│       │   ├── gaming_timer.js
│       │   └── audio_alert.js
│       ├── xml/
│       │   ├── gaming_dashboard.xml
│       │   ├── station_card.xml
│       │   └── gaming_timer.xml
│       ├── css/
│       │   └── gaming_dashboard.css
│       └── audio/
│           └── session_alert.mp3
└── description/
    ├── index.html
    └── icon.png
```

---

## Model Specifications — Quick Reference

```
┌─────────────────────┐     ┌─────────────────────┐
│   gaming.station    │     │    gaming.rate       │
│─────────────────────│     │─────────────────────│
│ name                │     │ station_type         │
│ code                │◄────│ duration_minutes     │
│ station_type        │     │ price                │
│ equipment           │     │ extra_player         │
│ state (computed)    │     └─────────────────────┘
│ current_session_id  │
└────────┬────────────┘
         │
         │ station_id
         │
┌────────▼────────────┐
│   gaming.session    │
│─────────────────────│
│ name (sequence)     │
│ customer_id ────────┼──► res.partner
│ station_id          │
│ rate_id             │
│ start_time          │
│ end_time            │
│ num_players         │
│ state               │
│ gaming_amount       │
│ snack_amount        │
│ total_amount        │
│ paid_amount         │
│ balance_amount      │
│ source              │
├─────────────────────┤
│ snack_ids ──────────┼──► gaming.session.snack
│ payment_ids ────────┼──► gaming.payment
└─────────────────────┘

┌─────────────────────┐     ┌─────────────────────┐
│gaming.session.snack │     │  gaming.payment      │
│─────────────────────│     │─────────────────────│
│ session_id          │     │ session_id           │
│ product_id ─────────┼──►  │ amount               │
│ quantity            │  product.product │ method (cash/upi)  │
│ unit_price          │     │ payment_type         │
│ subtotal            │     │ date                 │
└─────────────────────┘     │ reference            │
                            └─────────────────────┘

┌─────────────────────┐
│  gaming.expense     │
│─────────────────────│
│ name                │
│ category            │
│ amount              │
│ date                │
│ partner_id ─────────┼──► res.partner (vendor/landlord)
│ method              │
│ reference           │
└─────────────────────┘
```

---

## UI/UX Wireframes

### Main Menu Structure
```
🎮 Gaming Café
├── 📊 Dashboard              → OWL gaming dashboard
├── 🎮 Sessions
│   ├── All Sessions          → Tree/Kanban view
│   ├── Active Sessions       → Filtered: playing/overtime
│   └── Today's Sessions      → Filtered: today
├── 📅 Bookings
│   ├── Upcoming Bookings     → Filtered: booked state
│   └── New Booking           → Quick booking wizard
├── 🖥️ Stations               → Station list/kanban
├── 💰 Payments               → Payment list with filters
├── 🍿 Snacks                 → Snack products
├── 💸 Expenses
│   ├── All Expenses          → Expense list
│   └── New Expense           → Quick create
├── 📈 Reports
│   ├── Revenue Analysis      → Pivot/Graph
│   ├── Station Performance   → Graph by station
│   ├── Payment Analysis      → Cash vs UPI
│   └── Expense Summary       → By category
└── ⚙️ Configuration
    ├── Stations              → Station setup
    ├── Rates                 → Pricing rules
    └── Settings              → Module settings
```

---

## Implementation Timeline

```
Week 1 (Days 1-3):  Phase 1 + Phase 2
                     Environment + All models + Default data

Week 1 (Days 4-5):  Phase 3
                     Session lifecycle + Availability check

Week 2 (Days 1-2):  Phase 4
                     Payments + Snacks + Wizards

Week 2 (Days 3-5):  Phase 5
                     OWL Dashboard + Timer + Audio alert

Week 3 (Days 1-2):  Phase 6
                     Reports + Analytics views

Week 3 (Days 3-4):  Phase 7
                     Inventory + Vendors + Expenses

Week 3 (Day 5):     Phase 8
                     Security + Deployment + Testing

Week 4 (Days 1-2):  Bug fixes + Polish + Client demo
```

**Total: ~3-4 weeks** (working part-time alongside other work)

---

## Next Steps

1. **Agree scope with the client**
2. **Set up Odoo 19 environment** (Phase 1)
3. **Start building models** (Phase 2)
4. **Iterate and test** each phase before moving to next

---

> **Note:** This plan is designed to be modular. Each phase produces working, testable output. The client can see progress at every stage, and the module can be extended later for additional features or other gaming cafés.
