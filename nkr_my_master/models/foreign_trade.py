from odoo import models, fields, api

class ForeignTrade(models.Model):
    _name = 'foreign.trade'
    _description = 'Foreign Trade Tariff Information'
    _rec_name = 'display_name'

    tariff_no = fields.Integer(string="Tariff No", required=True)
    name = fields.Char(string="Description Taxable Goods", required=True)
    supp_unit = fields.Selection([('yes', 'Yes'), ('no', 'No')], string="Supplementary Unit")
    hs_code = fields.Char(string="HS Code", required=True)
    display_name = fields.Char(compute="_compute_display_name", store=True)

    @api.depends('tariff_no', 'name', 'hs_code')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"{record.tariff_no} {record.name} - {record.hs_code}"
