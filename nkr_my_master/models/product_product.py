from odoo import models, fields, api


class ProductProduct(models.Model):
    _inherit = 'product.product'
 
    brand_id = fields.Many2one('nkr.brand', string='Brand')
    last_nkr_movement_date = fields.Date()

    is_price_readonly_user = fields.Boolean(
        compute='_compute_is_price_readonly_user'
    )

    @api.depends_context('uid')
    def _compute_is_price_readonly_user(self):
        for record in self:
            record.is_price_readonly_user = self.env.user.has_group('nkr_my_master.product_price_view_only')

