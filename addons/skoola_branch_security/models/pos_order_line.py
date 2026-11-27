from odoo import models, _
from odoo.exceptions import AccessError


class PosOrderLine(models.Model):
    _inherit = "pos.order.line"

    def _check_branch_finalized_order(self, operation):
        if not self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            return

        for line in self:
            line.check_access(operation)

            if line.order_id.state in ("paid", "done", "invoiced"):
                raise AccessError(
                    _(
                        "You cannot modify or delete order lines "
                        "belonging to a finalized POS order."
                    )
                )

    def write(self, vals):
        protected_fields = {
            "qty",
            "price_unit",
            "discount",
            "product_id",
            "tax_ids",
            "order_id",
        }

        if protected_fields.intersection(vals):
            self._check_branch_finalized_order("write")

        return super().write(vals)

    def unlink(self):
        self._check_branch_finalized_order("unlink")
        return super().unlink()