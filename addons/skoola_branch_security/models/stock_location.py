from odoo import models, _
from odoo.exceptions import AccessError


class StockLocation(models.Model):
    _inherit = "stock.location"

    def write(self, vals):
        if self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            if "active" in vals:
                raise AccessError(
                    _("Branch workers cannot archive or unarchive stock locations.")
                )

        return super().write(vals)
