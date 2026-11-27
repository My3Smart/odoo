from odoo.exceptions import AccessError
from odoo import api, models, _
from contextvars import ContextVar

import logging
import traceback

_logger = logging.getLogger(__name__)

_skoola_price_compute = ContextVar(
    "skoola_price_compute",
    default=None,
)


class PosOrder(models.Model):
    _inherit = "pos.order"

    def _compute_prices(self):
        token = _skoola_price_compute.set(
            (self.env.cr, frozenset(self.ids))
        )

        try:
            return super()._compute_prices()
        finally:
            _skoola_price_compute.reset(token)

    def write(self, vals):
        if self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            # Protect the paid amount from arbitrary modifications.
            # Odoo POS legitimately recomputes it from payment records.
            if "amount_paid" in vals:
                for order in self:
                    order.check_access("write")

                    if order.state in ("paid", "done", "invoiced"):
                        expected_amount = order._compute_amount_paid()
                        requested_amount = vals["amount_paid"]

                        if order.currency_id.compare_amounts(
                            requested_amount, expected_amount
                        ) != 0:
                            raise AccessError(_(
                                "You cannot manually modify the paid amount "
                                "of a finalized POS order."
                            ))

            # Allow Odoo to recompute change from payment records.
            # Prevent arbitrary changes to finalized orders.
            if "amount_return" in vals:
                for order in self:
                    order.check_access("write")

                    if order.state in ("paid", "done", "invoiced"):
                        expected_return = -sum(
                            payment.amount
                            for payment in order.payment_ids
                            if payment.amount < 0
                        )

                        requested_return = vals["amount_return"]

                        if order.currency_id.compare_amounts(
                            requested_return, expected_return
                        ) != 0:
                            raise AccessError(_(
                                "You cannot manually modify the change "
                                "amount of a finalized POS order."
                            ))

            trusted_compute = _skoola_price_compute.get()

            if (
                trusted_compute is not None
                and trusted_compute[0] is self.env.cr
                and set(self.ids).issubset(trusted_compute[1])
                and set(vals).issubset({
                    "amount_tax",
                    "amount_total",
                    "amount_difference",
                })
            ):
                for order in self:
                    order.check_access("write")

                return super().write(vals)

            protected_fields = {
                "name",
                "pos_reference",
                "lines",
                "amount_total",
                "amount_tax",
                "config_id",
                "session_id",
                "company_id",
                "partner_id",
                "pricelist_id",
                "fiscal_position_id",
            }

            if protected_fields.intersection(vals):
                _logger.warning(
                    "SKOOLA POS WRITE CHECK | user=%s | order_ids=%s | fields=%s",
                    self.env.user.id,
                    self.ids,
                    list(vals.keys()),
                )

                for order in self:
                    order.check_access("write")

                    if order.state in ("paid", "done", "invoiced"):

                        # Identify the exact protected fields being blocked.
                        _logger.warning(
                            "SKOOLA BLOCKED WRITE | order=%s | state=%s | fields=%s",
                            order.id,
                            order.state,
                            sorted(protected_fields.intersection(vals)),
                        )

                        # Identify the Odoo function triggering the write.
                        _logger.warning(
                            "SKOOLA BLOCKED STACK:\n%s",
                            "".join(traceback.format_stack(limit=20)),
                        )

                        raise AccessError(
                            _(
                                "You cannot modify sales details "
                                "of a finalized POS order."
                            )
                        )

        return super().write(vals)


    def unlink(self):
        if self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            for order in self:
                order.check_access("unlink")

                if order.state in ("paid", "done", "invoiced"):
                    raise AccessError(
                        _(
                            "You cannot delete a finalized POS order."
                        )
                    )

        return super().unlink()

    def _create_order_picking(self):
        self.ensure_one()

        user = self.env.user

        if not user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            return super()._create_order_picking()

        warehouse = user.skoola_warehouse_id

        if not warehouse:
            raise AccessError(
                _("No canteen warehouse is assigned to your account.")
            )

        if self.config_id.warehouse_id.id != warehouse.id:
            raise AccessError(
                _("You cannot process POS stock for another canteen.")
            )

        if self.session_id.config_id.id != self.config_id.id:
            raise AccessError(
                _("The POS session does not match this canteen.")
            )

        if self.picking_ids:
            return

        # Use the actual superuser identity for the validated
        # POS stock workflow.
        return super(
            PosOrder,
            self.with_user(1)
        )._create_order_picking()


class PosPayment(models.Model):
    _inherit = "pos.payment"

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            order_id = vals.get("pos_order_id")
            order = self.env["pos.order"].browse(order_id) if order_id else False

            _logger.warning(
                "SKOOLA PAYMENT CREATE CHECK | user=%s | order_id=%s | state=%s | amount=%s",
                self.env.user.id,
                order_id,
                order.state if order and order.exists() else "not yet available",
                vals.get("amount"),
            )

            _logger.warning(
                "SKOOLA PAYMENT CREATE STACK:\n%s",
                "".join(traceback.format_stack(limit=12)),
            )

        return super().create(vals_list)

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

class PosMakePayment(models.TransientModel):
    _inherit = "pos.make.payment"

    def check(self):
        self.ensure_one()

        if self.env.user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            order_id = self.env.context.get("active_id")
            order = self.env["pos.order"].browse(order_id).exists()

            if not order:
                raise AccessError(_("POS order not found."))

            order.check_access("write")

            if order.state not in ("draft",):
                raise AccessError(
                    _(
                        "You cannot add payments to a finalized POS order."
                    )
                )

        return super().check()
