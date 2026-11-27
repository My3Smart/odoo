from odoo import models, _
from odoo.exceptions import AccessError


class PosSaleDetailsReport(models.AbstractModel):
    _inherit = "report.point_of_sale.report_saledetails"

    def get_sale_details(
        self,
        date_start=False,
        date_stop=False,
        config_ids=False,
        session_ids=False,
        **kwargs
    ):
        user = self.env.user

        if user.has_group(
            "skoola_branch_security.group_skoola_branch_worker"
        ):
            warehouse = user.skoola_warehouse_id

            if not warehouse:
                raise AccessError(
                    _("No warehouse is assigned to this branch worker.")
                )

            allowed_configs = self.env["pos.config"].search([
                ("picking_type_id.warehouse_id", "=", warehouse.id)
            ])

            if config_ids:
                requested_configs = self.env["pos.config"].browse(config_ids)

                if any(
                    config.id not in allowed_configs.ids
                    for config in requested_configs
                ):
                    raise AccessError(
                        _("You cannot generate reports for another branch.")
                    )

            if session_ids:
                requested_sessions = self.env["pos.session"].browse(session_ids)

                requested_sessions.check_access("read")

                if any(
                    session.config_id.id not in allowed_configs.ids
                    for session in requested_sessions
                ):
                    raise AccessError(
                        _("You cannot generate reports for another branch.")
                    )

            if not session_ids:
                config_ids = allowed_configs.ids

        return super().get_sale_details(
            date_start=date_start,
            date_stop=date_stop,
            config_ids=config_ids,
            session_ids=session_ids,
            **kwargs
        )
