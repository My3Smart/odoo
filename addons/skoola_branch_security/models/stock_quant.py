
from odoo import api, models, _
from odoo.exceptions import AccessError


class StockQuant(models.Model):
    _inherit = "stock.quant"

    def _check_skoola_branch_location(self, location_ids):
        user = self.env.user

        # Trusted elevated operations, including validated POS
        # stock synchronization, are handled by Odoo.
        if self.env.su:
            return

        if not user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            return

        warehouse = user.skoola_warehouse_id

        if not warehouse:
            raise AccessError(
                _("No canteen warehouse is assigned to your account.")
            )

        allowed_location = warehouse.lot_stock_id

        allowed_ids = set(
            self.env["stock.location"].sudo().search([
                ("id", "child_of", allowed_location.id)
            ]).ids
        )

        location_ids = {
            int(location_id)
            for location_id in location_ids
            if location_id
        }

        if not location_ids.issubset(allowed_ids):
            raise AccessError(
                _(
                    "You cannot move stock quantities outside "
                    "your assigned canteen."
                )
            )

    @api.model_create_multi
    def create(self, vals_list):
        location_ids = [
            vals["location_id"]
            for vals in vals_list
            if vals.get("location_id")
        ]

        self._check_skoola_branch_location(location_ids)

        return super().create(vals_list)

    def action_apply_inventory(self, date=None):
        user = self.env.user

        if (
            not self.env.su
            and user.has_group(
                "skoola_branch_security.group_skoola_branch_worker"
            )
        ):
            self._check_skoola_branch_location(
                self.sudo().mapped("location_id").ids
            )

        return super().action_apply_inventory(date=date)

    def _apply_inventory(self, date=None):
        user = self.env.user

        if (
            self.env.su
            or not user.has_group(
                "skoola_branch_security.group_skoola_branch_worker"
            )
        ):
            return super()._apply_inventory(date=date)

        # Verify the worker can access every selected quant
        # before performing any elevated operation.
        self.check_access("write")

        # Verify every adjustment belongs to the
        # worker's assigned canteen.
        self._check_skoola_branch_location(
            self.sudo().mapped("location_id").ids
        )

        # Execute Odoo's standard inventory adjustment
        # after validating the warehouse.
        return super(
            StockQuant, self.sudo()
        )._apply_inventory(date=date)

    def write(self, vals):
        protected_fields = {
            "location_id",
            "quantity",
            "reserved_quantity",
            "product_id",
            "lot_id",
            "package_id",
            "owner_id",
            "company_id",
        }

        if protected_fields.intersection(vals):
            location_ids = self.sudo().mapped("location_id").ids

            if vals.get("location_id"):
                location_ids.append(vals["location_id"])

            self._check_skoola_branch_location(location_ids)

        return super().write(vals)
