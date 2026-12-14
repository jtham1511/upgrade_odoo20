from odoo import api, fields, models, _


class NkrProjectTask(models.Model):
    _inherit = 'project.task'

    maintenance_note = fields.Text()
    brand_id = fields.Many2one('nkr.brand', string='Brand')
    incident_report_time = fields.Datetime(string='Incident Report Time')
    responded_time = fields.Datetime(string='Responded Time')
    resolution_time = fields.Datetime(string='Resolution Time')
    # product_id = fields.Many2one('product.product')
    # product_serial_no = fields.Many2one('stock.lot', domain="[('product_id','=', product_id)]")
    # model_id = fields.Many2one('nkr.product.model', string='Model')
    # warranty_start_date = fields.Date(related='product_serial_no.warranty_start_date')
    # warranty_end_date = fields.Date(related='product_serial_no.warranty_end_date')
    product_onsite_ids = fields.One2many('nkr.product.onsite', 'project_task_id')
    assigned_technician = fields.Many2many('hr.employee')


class NkrProductOnSite(models.Model):
    _name = 'nkr.product.onsite'
    _description = 'NKR Product Onsite'

    brand_id = fields.Many2one('nkr.brand', string='Brand')
    product_id = fields.Many2one('product.product')
    product_serial_no = fields.Many2one('stock.lot', domain="[('product_id','=', product_id)]")
    model_id = fields.Many2one('nkr.product.model', string='Model')
    warranty_start_date = fields.Date(related='product_serial_no.warranty_start_date')
    warranty_end_date = fields.Date(related='product_serial_no.warranty_end_date')
    project_task_id = fields.Many2one('project.task')
    sequence = fields.Integer()
    old_serial_number = fields.Text(String="Old Serial Number")
