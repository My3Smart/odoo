
from odoo import api, models, _
from odoo.exceptions import AccessError


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    def _check_skoola_branch_move_line(self, vals=None):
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

        for line in self:
            current = line.sudo()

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
                            "You cannot modify stock move lines "
                            "involving another warehouse."
                        )
                    )

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            for vals in vals_list:
                line = self.new(vals)
                line._check_skoola_branch_move_line()

        return super().create(vals_list)

    def write(self, vals):
        self._check_skoola_branch_move_line(vals)
        return super().write(vals)

    def unlink(self):
        self._check_skoola_branch_move_line()
        return super().unlink()

    
    def _synchronize_quant(self, quantity, location, **kwargs):
        user = self.env.user

        if not user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            return super()._synchronize_quant(
                quantity, location, **kwargs
            )

        warehouse = user.skoola_warehouse_id

        if not warehouse:
            raise AccessError(
                _("No canteen warehouse is assigned to your account.")
            )

        Location = self.env["stock.location"].sudo()

        allowed_ids = set(Location.search([
            ("id", "child_of", warehouse.lot_stock_id.id)
        ]).ids)

        for line in self:
            current = line.sudo()

            source = current.location_id
            destination = current.location_dest_id
            picking = current.picking_id

            is_sale = (
                source.id in allowed_ids
                and source.usage == "internal"
                and destination.usage == "customer"
            )

            is_refund = (
                source.usage == "customer"
                and destination.id in allowed_ids
                and destination.usage == "internal"
            )

            

            if not (is_sale or is_refund):
                raise AccessError(
                    _("Stock movement is not permitted for your canteen.")
                )

            if not picking or picking.picking_type_id.code != "outgoing":
                raise AccessError(
                    _("Only authorized POS transfers are permitted.")
                )

            if (
                picking.picking_type_id.warehouse_id.id != warehouse.id
            ):
                raise AccessError(
                    _("This POS transfer belongs to another canteen.")
                )

            pos_order = picking.sudo().pos_order_id

            if not pos_order:
                raise AccessError(
                    _("POS order must be linked before stock synchronization.")
                )

            if (
                pos_order.config_id.warehouse_id.id != warehouse.id
                or pos_order.config_id.picking_type_id.id
                    != picking.picking_type_id.id
            ):
                raise AccessError(
                    _("POS order does not belong to your canteen.")
                )

            if is_refund and not any(
                order_line.qty < 0
                for order_line in pos_order.lines
            ):
                raise AccessError(
                    _("Customer returns require a refund POS order.")
                )

            if location.id not in allowed_ids and location.id not in (
                source.id, destination.id
            ):
                raise AccessError(
                    _("This stock location is not permitted.")
                )

        return super(
            StockMoveLine,
            self.sudo()
        )._synchronize_quant(quantity, location, **kwargs)

