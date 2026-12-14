# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class NKRProductMaster(models.Model):
    _inherit = 'product.template'

    product_group_id = fields.Many2one('nkr.product.group', string='Part Group Code')
    gen_prod_posting_group_id = fields.Many2one('nkr.prod.posting.group', string='General Product Posting Group')
    service_item_group_id = fields.Many2one('nkr.service.item', string='Service Item Group')
    item_group_id = fields.Many2one('nkr.item.group', string='Item Group')
    item_type_id = fields.Many2one('nkr.item.type', string='Item Type')
    model_id = fields.Many2one('nkr.product.model', string='Model')
    foreign_trade_id = fields.Many2one('foreign.trade', string="Tariff No")
    hs_code = fields.Char(string="HS Code", compute="_compute_hs_code", store=True, readonly=False)
    product_dimension = fields.Char()  #for NKR to display together with Prouduct Ref

    @api.depends('foreign_trade_id')
    def _compute_hs_code(self):
        for product in self:
            product.hs_code = product.foreign_trade_id.hs_code if product.foreign_trade_id else ''


class NkrProductGroup(models.Model):
    _name = "nkr.product.group"
    _description = 'Part Group Code'

    name = fields.Char(string='Name')
    description = fields.Char()


class NkrGenProdPostingGroup(models.Model):
    _name = "nkr.prod.posting.group"
    _description = 'General Product Posting Group'

    name = fields.Char(string='Name')
    description = fields.Char()
    auto_insert_default = fields.Boolean()


class NkrServiceItem(models.Model):
    _name = "nkr.service.item"
    _description = 'Service Item Group'

    name = fields.Char(string='Name')
    description = fields.Char()


class NkrItemType(models.Model):
    _name = "nkr.item.type"
    _description = 'Item Type'

    name = fields.Char(string='Name')
    description = fields.Char()


class NkrItemGroup(models.Model):
    _name = "nkr.item.group"
    _description = 'Item Group'

    name = fields.Char(string='Name')
    description = fields.Char()

