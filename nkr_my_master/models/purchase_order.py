from odoo import models, fields, api
from odoo.exceptions import ValidationError


class NkrPurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    requestor_name = fields.Char('Requestor')
    for_customer = fields.Char('For Customer')
    order_type_id = fields.Many2one(
        comodel_name="purchase.order.type",
        string="Order Type",
    )


    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()
        invoice_vals['purchase_order_type_id'] = self.order_type_id.id
        return invoice_vals


class NkrPurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    purchase_hs_code = fields.Char(related='product_id.hs_code')
    purchase_location = fields.Many2one(related='product_id.location_id', readonly=False, store=True)

    def _prepare_account_move_line(self, **kwargs):
        res = super()._prepare_account_move_line(**kwargs)
        res.update({
            'hs_code': self.purchase_hs_code,
        })
        return res
