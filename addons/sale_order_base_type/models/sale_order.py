from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    # New field. #T7004
    order_type = fields.Selection(
        string="Type",
        selection=[("normal_order", "Normal order")],
        default="normal_order",
        required=True,
    )
