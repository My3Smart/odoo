{
    "name": "Skoola Branch Security",
    "version": "19.0.1.0.0",
    "category": "Inventory",
    "summary": "Warehouse and POS access control for Skoola canteens",
    "description": """
        Branch-specific inventory and POS security
        for Musleh Gombak central kitchen and canteens.
    """,
    "author": "Skoola",
    "license": "LGPL-3",
    "depends": [
        "base",
        "stock",
        "point_of_sale",
    ],
     
    "data": [
        "security/security_groups.xml",
        "security/warehouse_rules.xml",
        "security/stock_location_rules.xml",
        "security/stock_quant_rules.xml",
        "security/stock_move_rules.xml",
        "security/stock_move_line_rules.xml",
        "security/stock_picking_rules.xml",
        "security/pos_config_rules.xml",
        "security/pos_session_rules.xml",
        "security/pos_order_rules.xml",
        "security/pos_payment_rules.xml",
        "security/account_payment_rules.xml",
        "security/pos_order_line_rules.xml",
        "security/stock_picking_type_rules.xml",
        "security/ir.model.access.csv",
        "views/res_users_views.xml",
    ],

    "installable": True,
    "application": False,
    "auto_install": False,
}
