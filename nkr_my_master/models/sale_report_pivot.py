from odoo import fields, models

class SaleReport(models.Model):
    _inherit = "sale.report"

    assigned_sales_persion_id = fields.Many2one('hr.employee', string='Assigned Sales Person')
    sale_coordination_id = fields.Many2one('res.users', string='Sales Coordination')

    def _select_sale(self):
        res = super()._select_sale()
        res += """
            , partner.assigned_sales_persion_id AS assigned_sales_persion_id
            , s.sale_coordination_id AS sale_coordination_id
        """
        return res

    def _group_by_sale(self):
        res = super()._group_by_sale()
        res += ", partner.assigned_sales_persion_id, s.sale_coordination_id"
        return res
