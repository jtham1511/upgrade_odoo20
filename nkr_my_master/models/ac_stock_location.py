# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class NKRMyStockLocation(models.Model):
    _inherit = 'stock.location'

    location_code = fields.Char(string='Location Code')

    @api.depends('location_code')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f'{record.name}'
            if record.location_code:
                record.display_name = f'{record.name} ({record.location_code})'
