# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class NKRLotSerial(models.Model):
    _inherit = 'stock.lot'

    warranty_start_date = fields.Date('Warranty Start Date')
    warranty_end_date = fields.Date('Warranty End Date')
    is_warranty = fields.Boolean(string='Warranty Included', default=False)
