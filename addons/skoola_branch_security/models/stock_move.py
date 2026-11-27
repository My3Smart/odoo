
from odoo import api, models, _
from odoo.exceptions import AccessError


class StockMove(models.Model):
    _inherit = "stock.move"

    def _check_skoola_branch_move(self, vals=None):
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

        for move in self:
            source_id = (
                vals.get("location_id", move.location_id.id)
                if vals else move.location_id.id
            )
            dest_id = (
                vals.get("location_dest_id", move.location_dest_id.id)
                if vals else move.location_dest_id.id
            )

            # Block movements involving another warehouse's
            # internal stock locations.
            for location_id in (source_id, dest_id):
                location = Location.browse(location_id)

                if location.usage == "internal" and (
                    location_id not in allowed_ids
                ):
                    raise AccessError(
                        _(
                            "You cannot modify stock movements "
                            "involving another warehouse."
                        )
                    )

    @api.model_create_multi
    def create(self, vals_list):
        if (
            not self.env.su
            and self.env.user.has_group(
                "skoola_branch_security.group_skoola_branch_worker"
            )
        ):
            for vals in vals_list:
                move = self.new(vals)
                move._check_skoola_branch_move()

                if vals.get("is_inventory"):
                    raise AccessError(
                        _(
                            "Direct inventory stock movements are "
                            "not permitted for canteen workers."
                        )
                    )

        return super().create(vals_list)

    
    def write(self, vals):
        self._check_skoola_branch_move(vals)

        if (
            not self.env.su
            and self.env.user.has_group(
                "skoola_branch_security.group_skoola_branch_worker"
            )
            and "is_inventory" in vals
        ):
            raise AccessError(
                (
                "Canteen workers cannot modify "
                "the inventory movement flag."
                )
        )

        if self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            protected_fields = {
                "product_id",
                "product_uom_qty",
                "product_uom",
                "location_id",
                "location_dest_id",
                "picking_id",
            }

            if protected_fields.intersection(vals):
                for move in self:
                    picking = move.picking_id

                    if (
                        picking
                        and picking.pos_order_id
                        and picking.pos_order_id.state
                            in ("paid", "done", "invoiced")
                        and move.state == "done"
                    ):
                        raise AccessError(
                            _(
                                "You cannot modify stock movements "
                                "belonging to a completed POS transfer."
                            )
                        )

        return super().write(vals)

    
    def unlink(self):
        self._check_skoola_branch_move()

        if self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            for move in self:
                picking = move.picking_id

                if (
                    picking
                    and picking.pos_order_id
                    and picking.pos_order_id.state
                        in ("paid", "done", "invoiced")
                ):
                    raise AccessError(
                        _(
                            "You cannot delete stock movements "
                            "belonging to a finalized POS order."
                        )
                    )

        return super().unlink()

