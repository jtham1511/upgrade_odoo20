from odoo import api, fields, models, _


class NkrBrand(models.Model):
    _name = 'nkr.brand'
    _description = 'Brand'
    _order = 'sequence, name'

    name = fields.Char(string='Brand Name', required=True)
    sequence = fields.Integer(string='Sequence', default=10)
    country_id = fields.Many2one('res.country', string='Country of Origin')


class NkrProductModel(models.Model):
    _name = "nkr.product.model"
    _description = 'Product Model'

    name = fields.Char(string='Name')
    description = fields.Char(string='Description')
