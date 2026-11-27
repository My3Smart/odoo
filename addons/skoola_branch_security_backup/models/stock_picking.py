
from odoo import api, models, _
from odoo.exceptions import AccessError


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

                if "pos_order_id" in vals or "pos_session_id" in vals:
                    raise AccessError(
                        _(
                            "Branch workers cannot directly create "
                            "stock pickings linked to POS orders."
                        )
                    )

        return super().create(vals_list)

    def write(self, vals):
        self._check_skoola_branch_picking(vals)

        if self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            protected_fields = {
                "pos_order_id",
                "pos_session_id",
            }

            if protected_fields.intersection(vals):
                raise AccessError(
                    _(
                        "You cannot manually change the POS order or session "
                        "linked to a stock picking."
                    )
                )

        return super().write(vals)

    def unlink(self):
        self._check_skoola_branch_picking()
        return super().unlink()

        
    @api.model
    def _prepare_picking_vals(
        self, partner, picking_type, location_id, location_dest_id
    ):
        vals = super()._prepare_picking_vals(
            partner, picking_type, location_id, location_dest_id
        )

        user = self.env.user

        if not user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            return vals

        order_id = self.env.context.get("skoola_pos_order_id")

        if not order_id:
            return vals

        order = self.env["pos.order"].browse(order_id)
        order.check_access("read")

        warehouse = user.skoola_warehouse_id

        if (
            not order.exists()
            or not warehouse
            or order.config_id.warehouse_id.id != warehouse.id
            or order.session_id.config_id.id != order.config_id.id
        ):
            raise AccessError(
                _("This POS order does not belong to your canteen.")
            )

        normal_type = order.config_id.picking_type_id
        return_type = normal_type.return_picking_type_id or normal_type

        is_sale = (
            picking_type.id == normal_type.id
            and location_id == warehouse.lot_stock_id.id
            and self.env["stock.location"].browse(
                location_dest_id
            ).usage == "customer"
        )

        
        is_refund = (
            order.is_refund
            and bool(order.refunded_order_id)
            and order.refunded_order_id.config_id.warehouse_id.id
                == warehouse.id
            and picking_type.id == return_type.id
            and self.env["stock.location"].browse(
                location_id
            ).usage == "customer"
            and location_dest_id == warehouse.lot_stock_id.id
            and bool(order.lines)
            and all(
                line.qty < 0
                and line.refunded_orderline_id
                and line.refunded_orderline_id.order_id.id
                    == order.refunded_order_id.id
                and line.product_id.id
                    == line.refunded_orderline_id.product_id.id
                for line in order.lines
            )
        )


        if not (is_sale or is_refund):
            raise AccessError(
                _("This POS stock movement is not authorized.")
            )

        vals["pos_order_id"] = order.id
        vals["pos_session_id"] = order.session_id.id

        return vals

