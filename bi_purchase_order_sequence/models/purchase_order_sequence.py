# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    sequence_name = fields.Char(string="Sequence", default='New')
    is_number = fields.Boolean(string="Is Number")

    @api.model_create_multi
    def create(self, vals_list):
        # context = self.env.context
        # if context.get('default_is_number'):
        for vals in vals_list:
            if vals.get('sequence_name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('purchase.quotation') or '/'
                vals['sequence_name'] = vals['name']
        return super().create(vals_list)

    def button_confirm(self):
        res = super().button_confirm()
        for order in self:
            order.name = self.env['ir.sequence'].next_by_code('purchase.order') or self.env._('New')
        return res
