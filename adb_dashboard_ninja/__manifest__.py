# -*- coding: utf-8 -*-
{
    'name': 'ADB Dashboard Ninja',
    'version': '18.0.1.0.2',
    'summary': 'Interactive drag-and-drop business dashboards with charts, KPI tiles, and real-time data',
    'author': 'Anitha Das B.',
    'description': """
ADB Dashboard Ninja
==================
Build beautiful, interactive dashboards for any Odoo model.

Features
--------
* KPI tiles with period comparison and targets
* Charts: Line, Bar, Horizontal Bar, Area, Pie, Doughnut, Polar, Radar, Scatter, Funnel
* List view and To-Do dashboard items
* Drag-and-drop responsive grid layout
* 20+ predefined date filters and custom date range
* Auto-refresh with configurable intervals
* Multi-dashboard support with menu and group access control
* Export / Import dashboards (JSON)
* Duplicate dashboards and items
* Multiple color themes (Light, Dark, Ocean, Corporate, Sunset)
* Predefined Sales and CRM starter dashboards
    """,
    'category': 'Productivity',
    'currency': 'USD',
    'price': 150.0,
    'depends': ['base', 'web', 'bus', 'sale', 'crm'],
    'data': [
        'security/adb_dashboard_security.xml',
        'security/ir.model.access.csv',
        'data/adb_dashboard_menus.xml',
        'views/adb_dashboard_board_views.xml',
        'views/adb_dashboard_item_views.xml',
        'views/adb_dashboard_wizard_views.xml',
        'data/adb_dashboard_templates.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'adb_dashboard_ninja/static/lib/css/gridstack.min.css',
            'adb_dashboard_ninja/static/lib/js/chart.umd.min.js',
            'adb_dashboard_ninja/static/lib/js/gridstack-all.min.js',
            'adb_dashboard_ninja/static/src/scss/adb_dashboard_ninja.scss',
            'adb_dashboard_ninja/static/src/xml/adb_dashboard_templates.xml',
            'adb_dashboard_ninja/static/src/js/st_chart_renderer.js',
            'adb_dashboard_ninja/static/src/js/adb_dashboard_item.js',
            'adb_dashboard_ninja/static/src/js/adb_dashboard_action.js',
        ],
    },
    'images': ['static/description/banner.png'],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
