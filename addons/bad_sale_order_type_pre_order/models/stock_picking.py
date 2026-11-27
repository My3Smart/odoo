from odoo import _, models
from odoo.exceptions import ValidationError


class Picking(models.Model):
    _inherit = "stock.picking"

    def button_validate(self):
        """Inherit method for raise validation when validate the picking
        if the related sale order's type is pre-order and pre-payment is not
        done.#T7005"""
        if (
            self.sale_id.order_type == "pre_order"
            and not self.sale_id.transaction_ids.filtered(
                lambda trans: trans.state == "done"
            )
        ):
            raise ValidationError(
                _("Payment not received!, You cannot validate this order.")
            )
        return super().button_validate()
