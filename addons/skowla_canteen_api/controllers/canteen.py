import hmac

from odoo import http
from odoo.http import request


class SkowlaCanteenAPI(http.Controller):

    @http.route(
        '/api/skowla/canteen/menu',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False
    )
    def get_canteen_menu(
        self,
        warehouse_id=None,
        pos_config_id=None,
        **kwargs
    ):

        # API authentication
        expected_key = request.env[
            'ir.config_parameter'
        ].sudo().get_param('skowla_canteen.api_key')

        provided_key = request.httprequest.headers.get(
            'X-Api-Key', ''
        )

        if not expected_key or not hmac.compare_digest(
            expected_key, provided_key
        ):
            return request.make_json_response({
                'success': False,
                'message': 'Unauthorized'
            }, status=401)

        # Validate parameters
        try:
            warehouse_id = int(warehouse_id)
            pos_config_id = int(pos_config_id)

            if warehouse_id <= 0 or pos_config_id <= 0:
                raise ValueError

        except (TypeError, ValueError):
            return request.make_json_response({
                'success': False,
                'message': 'Invalid warehouse_id or pos_config_id'
            }, status=400)

        # Find warehouse
        warehouse = request.env[
            'stock.warehouse'
        ].sudo().browse(warehouse_id).exists()

        if not warehouse:
            return request.make_json_response({
                'success': False,
                'message': 'Warehouse not found'
            }, status=404)

        # Find POS configuration
        pos_config = request.env[
            'pos.config'
        ].sudo().browse(pos_config_id).exists()

        if not pos_config:
            return request.make_json_response({
                'success': False,
                'message': 'POS configuration not found'
            }, status=404)

        # Validate POS belongs to warehouse
        if (
            pos_config.picking_type_id.warehouse_id.id
            != warehouse.id
            or pos_config.company_id.id
            != warehouse.company_id.id
        ):
            return request.make_json_response({
                'success': False,
                'message': 'POS does not belong to this warehouse'
            }, status=400)

        # Retrieve stock for selected canteen
        quants = request.env['stock.quant'].sudo().search([
            ('location_id', 'child_of', warehouse.lot_stock_id.id),
            ('location_id.usage', '=', 'internal'),
            ('company_id', '=', warehouse.company_id.id),
            ('product_id.active', '=', True),
            ('product_id.product_tmpl_id.active', '=', True),
            ('product_id.product_tmpl_id.available_in_pos', '=', True),
        ])

        products = {}

        for quant in quants:

            product = quant.product_id

            if product.id not in products:

                # Retrieve product image from Odoo
                image = product.image_512

                if isinstance(image, bytes):
                    image = image.decode('utf-8')

                products[product.id] = {
                    'product_id': product.id,
                    'product_template_id': product.product_tmpl_id.id,
                    'name': product.display_name,
                    'price': float(product.lst_price),
                    'image': image or None,
                    'stock_quantity': 0.0,
                    'reserved_quantity': 0.0,
                    'available_quantity': 0.0,
                    'is_available': False,
                }

            products[product.id]['stock_quantity'] += quant.quantity

            products[product.id]['reserved_quantity'] += (
                quant.reserved_quantity
            )

        # Calculate available quantity
        for item in products.values():

            item['available_quantity'] = max(
                0,
                item['stock_quantity'] - item['reserved_quantity']
            )

            item['is_available'] = (
                item['available_quantity'] > 0
            )

        return request.make_json_response({
            'success': True,
            'canteen': {
                'warehouse_id': warehouse.id,
                'pos_config_id': pos_config.id,
                'name': warehouse.name,
            },
            'products': list(products.values())
        })