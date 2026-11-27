from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    # Inherit field. #T7005
    order_type = fields.Selection(
        selection_add=[("pre_order", "Pre Order")],
        ondelete={"pre_order": "set default"},
    )
