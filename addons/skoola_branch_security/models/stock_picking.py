
from odoo import api, models, _
from odoo.exceptions import AccessError
import logging
import traceback

_logger = logging.getLogger(__name__)


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def _check_skoola_branch_picking(self, vals=None):
        user = self.env.user

        if not user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            return

        warehouse = user.skoola_warehouse_id

        if not warehouse:
            raise AccessError(
                _("No canteen warehouse is assigned to your account.")
            )

        Location = self.env["stock.location"].sudo()
        allowed_ids = set(Location.search([
            ("id", "child_of", warehouse.lot_stock_id.id)
        ]).ids)

        for picking in self:
            current = picking.sudo()

            source_id = current.location_id.id
            dest_id = current.location_dest_id.id

            if vals:
                source_id = vals.get("location_id", source_id)
                dest_id = vals.get("location_dest_id", dest_id)

            for location_id in (source_id, dest_id):
                location = Location.browse(location_id)

                if (
                    location.usage == "internal"
                    and location_id not in allowed_ids
                ):
                    raise AccessError(
                        _(
                            "You cannot modify stock transfers "
                            "involving another warehouse."
                        )
                    )

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            for vals in vals_list:
                picking = self.new(vals)
                picking._check_skoola_branch_picking()

                # POS-linked pickings must not be created directly.
                # The standard POS workflow creates the picking
                # before linking it to the order.
                if "pos_order_id" in vals or "pos_session_id" in vals:
                    raise AccessError(
                        _(
                            "Branch workers cannot directly create "
                            "POS-linked stock pickings."
                        )
                    )

        return super().create(vals_list)

    def write(self, vals):
        self._check_skoola_branch_picking(vals)

        if self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            if {"pos_order_id", "pos_session_id"}.intersection(vals):
                _logger.error(
                    "SKOOLA BLOCKED POS LINK | user=%s | picking_ids=%s | vals=%s\n%s",
                    self.env.user.id,
                    self.ids,
                    vals,
                    "".join(traceback.format_stack(limit=12)),
                )
                raise AccessError(
                    _(
                        "Branch workers cannot directly modify "
                        "POS picking links."
                    )
                )

        return super().write(vals)

    def unlink(self):
        self._check_skoola_branch_picking()
        return super().unlink()

        
    
