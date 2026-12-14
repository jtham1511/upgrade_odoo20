from odoo import models, fields

class ResCompany(models.Model):
    _inherit = 'res.company'

    sales_tax_reg_no = fields.Char(string="Sales Tax Reg No")
