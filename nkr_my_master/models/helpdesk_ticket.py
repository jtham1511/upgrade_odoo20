from odoo import models, fields
 
class HelpdeskTicket(models.Model):
    _inherit = 'helpdesk.ticket'

    brand_id = fields.Many2one('nkr.brand', string='Brand')