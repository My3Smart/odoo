
from collections import defaultdict

from odoo import models, _
from odoo.exceptions import AccessError


class PosOrder(models.Model):
    _inherit = "pos.order"

    def _create_order_picking(self):
        self.ensure_one()

        user = self.env.user

        if not user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            return super()._create_order_picking()

        warehouse = user.skoola_warehouse_id

        if (
            not warehouse
            or self.config_id.warehouse_id.id != warehouse.id
        ):
            raise AccessError(
                _("You cannot process POS stock for another canteen.")
            )

        # Pass POS order identity to picking creation.
        result = super(
            PosOrder,
            self.with_context(
                skoola_pos_order_id=self.id
            )
        )._create_order_picking()

        for picking in self.picking_ids:
            if picking.state in ("done", "cancel"):
                continue

            if (
                picking.picking_type_id.code != "outgoing"
                or picking.picking_type_id.id
                    != self.config_id.picking_type_id.id
                or picking.pos_order_id.id != self.id
            ):
                continue

            is_sale = (
                picking.location_id.id == warehouse.lot_stock_id.id
                and picking.location_dest_id.usage == "customer"
            )

            is_refund = (
                self.is_refund
                and self.refunded_order_id
                and picking.location_id.usage == "customer"
                and picking.location_dest_id.id == warehouse.lot_stock_id.id
                and any(line.qty < 0 for line in self.lines)
            )

            if is_sale or is_refund:

                expected = defaultdict(float)
                actual = defaultdict(float)

                # Calculate expected stock quantities.
                for line in self.lines:
                    if line.product_id.type == "service":
                        continue

                    if is_refund and (
                        line.qty >= 0
                        or not line.refunded_orderline_id
                        or line.refunded_orderline_id.order_id.id
                            != self.refunded_order_id.id
                        or line.product_id.id
                            != line.refunded_orderline_id.product_id.id
                    ):
                        raise AccessError(
                            _("Invalid POS refund line.")
                        )

                    expected[line.product_id.id] += abs(line.qty)

                # Calculate actual stock quantities.
                for move in picking.move_ids:
                    actual[move.product_id.id] += (
                        move.product_uom._compute_quantity(
                            move.quantity,
                            move.product_id.uom_id,
                        )
                    )

                # Validate stock quantities.
                if set(expected) != set(actual) or any(
                    abs(
                        expected[product_id]
                        - actual[product_id]
                    ) > 0.00001
                    for product_id in expected
                ):
                    raise AccessError(
                        _(
                            "POS stock quantities do not "
                            "match the order."
                        )
                    )

                # Complete validated stock picking.
                picking._action_done()

        return result


class PosPayment(models.Model):
    _inherit = "pos.payment"

    def unlink(self):
        if self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            for payment in self:
                payment.check_access("unlink")

                if payment.pos_order_id.state not in (
                    "draft",
                    "cancel",
                ):
                    raise AccessError(
                        _(
                            "You cannot delete a payment belonging "
                            "to a finalized POS order."
                        )
                    )

        return super().unlink()

    def write(self, vals):
        if self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            protected_fields = {
                "amount",
                "payment_method_id",
                "pos_order_id",
                "currency_id",
            }

            if protected_fields.intersection(vals):
                for payment in self:
                    payment.check_access("write")

                    if payment.pos_order_id.state in (
                        "paid",
                        "done",
                        "invoiced",
                    ):
                        raise AccessError(
                            _(
                                "You cannot modify financial details "
                                "of a finalized POS payment."
                            )
                        )

        return super().write(vals)
