# -*- coding: utf-8 -*-
{
    'name': 'Gaming Café Management',
    'version': '19.0.1.0.0',
    'category': 'Services',
    'summary': 'Complete PlayStation gaming café management with sessions, bookings, payments, snacks & expenses',
    'description': """
Gaming Café Management
======================
A complete management solution for PlayStation gaming cafés.

Features
--------
* **Station Management** – Track PS5 stations (Normal / Racing), maintenance mode
* **Session Lifecycle** – Draft → Booked → Playing → Overtime → Pending Payment → Done
* **Walk-in & Booking** – Quick booking wizard with new customer creation
* **Flexible Pricing** – Per-station-type rates, duration-based, extra player charges
* **Snack Sales** – Sell snacks during sessions with automatic stock deduction
* **Payment Tracking** – Cash & UPI payments, pre/post payment, refunds
* **Expense Management** – Track rent, maintenance, vendor, utility expenses
* **Overtime Detection** – Automatic cron-based overtime detection
* **Reports & Analysis** – Pivot/graph views for revenue, payments, expenses
    """,
    'author': 'Anas Vhora',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'contacts',
        'product',
        'stock',
        'purchase',
        'purchase_stock',
        'account',
        'mail',
    ],
    'data': [
        # Security
        'security/gaming_cafe_security.xml',
        'security/ir.model.access.csv',
        # Data
        'data/gaming_sequence_data.xml',
        'data/gaming_station_data.xml',
        'data/gaming_rate_data.xml',
        'data/gaming_snack_data.xml',
        # Demo records are loaded after the master data they reference.
        'demo/gaming_cafe_demo.xml',
        # Views
        'views/gaming_dashboard_views.xml',
        'views/wizard_views.xml',
        'views/gaming_station_views.xml',
        'views/gaming_rate_views.xml',
        'views/gaming_session_views.xml',
        'views/gaming_payment_views.xml',
        'views/gaming_expense_views.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'gaming_cafe/static/src/js/gaming_dashboard.js',
            'gaming_cafe/static/src/xml/gaming_dashboard.xml',
            'gaming_cafe/static/src/css/gaming_dashboard.css',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
