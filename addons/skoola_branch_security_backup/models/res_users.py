
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ResUsers(models.Model):
    _inherit = "res.users"

    skoola_warehouse_id = fields.Many2one(
        comodel_name="stock.warehouse",
        string="Assigned Canteen Warehouse",
        help="Warehouse assigned to this canteen worker.",
        ondelete="set null",
        groups="base.group_system",
    )

    @api.constrains("skoola_warehouse_id", "company_ids")
    def _check_skoola_warehouse_company(self):
        for user in self:
            warehouse = user.skoola_warehouse_id

            if warehouse and warehouse.company_id not in user.company_ids:
                raise ValidationError(
                    _(
                        "The assigned canteen warehouse must belong "
                        "to one of the user's allowed companies."
                    )
                )
