from odoo import api, fields, models, _

class NkrContactModel(models.Model):
    _inherit = "res.partner"

from odoo import api, fields, models, _


class NKRMyPartner(models.Model):
    _inherit = 'res.partner'

    misc_code = fields.Char(string='MISC Code')
    product_category = fields.Char(string='Product Category')
    product_type = fields.Char(string='Product Type')
    partner_status = fields.Selection([('active', 'Active'), ('inactive', 'Inactive'), ('bad_payer', 'Bad Payer'),
                                       ('not_in_use', 'Not In Use')], string='Partner Status')
    partner_region = fields.Many2one('nkr.partner.region', string='Region')
    partner_block = fields.Many2one('nkr.partner.block', string='Block')
    partner_lob = fields.Many2one('nkr.partner.lob', string='Line of Business')
    partner_type = fields.Many2one('nkr.partner.type', string='Customer Type')
    partner_franchisee_code = fields.Many2one('nkr.partner.franchisee.code', string='Franchisee Code')
    nkr_delivery_code = fields.Char(string='Delivery Code')
    assigned_sales_persion_id = fields.Many2one('hr.employee', string='Assigned Sales Person')
    attention = fields.Text(string='Attn. (Finance/Account)')

    @api.depends("name", "ref", "type")
    @api.depends_context("hide_partner_ref")
    def _compute_display_name(self):
        for rec in self:
            if rec._context.get('hide_partner_ref',False):
                rec.display_name = rec.name or ''
            elif rec.ref:
                rec.display_name = "{} ({})".format(rec.name, rec.ref)

            else:
                rec.display_name = rec.name or ''
            if rec.nkr_delivery_code:
                if (rec.type == 'other'):
                    rec.display_name = "[{}] {}".format(rec.nkr_delivery_code, rec.display_name)
            if rec._context.get('show_address'):
                display_name = rec.display_name or ""
                rec.display_name = "{}\n{}".format(display_name, rec._display_address(without_company=True))
                # rec.display_name = (rec.display_name+ "\n" + rec._display_address(without_company=True))


class NKRMyPartnerRegion(models.Model):
    _name = 'nkr.partner.region'
    _description = 'NKR Partner Region'

    name = fields.Char()
    description = fields.Char()


class NKRMyPartnerBlock(models.Model):
    _name = 'nkr.partner.block'
    _description = 'NKR Partner Block'

    name = fields.Char()
    description = fields.Char()


class NKRMyPartnerBlock(models.Model):
    _name = 'nkr.partner.lob'
    _description = 'NKR Partner Line of Business'

    name = fields.Char(string='Code')
    description = fields.Char(string='Name')


class NKRMyPartnerType(models.Model):
    _name = 'nkr.partner.type'
    _description = 'NKR Partner Type'

    name = fields.Char()
    description = fields.Char()


class NKRMyPartnerFranchiseeCode(models.Model):
    _name = 'nkr.partner.franchisee.code'
    _description = 'NKR Partner Franchisee Code'

    name = fields.Char()
    description = fields.Char()
