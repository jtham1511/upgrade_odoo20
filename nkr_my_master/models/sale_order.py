from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    ext_doc_ref = fields.Char(string='External Doc No.')
    partner_status = fields.Selection(related='partner_id.partner_status')
    partner_region = fields.Many2one(related='partner_id.partner_region')
    partner_block = fields.Many2one(related='partner_id.partner_block')
    partner_lob = fields.Many2one(related='partner_id.partner_lob')
    partner_type = fields.Many2one(related='partner_id.partner_type')
    partner_franchisee_code = fields.Many2one(related='partner_id.partner_franchisee_code')
    # user_id = fields.Many2one(readonly=True)
    assigned_sales_persion_id = fields.Many2one(related='partner_id.assigned_sales_persion_id', string='Assigned Sales Person')
    sale_coordination_id = fields.Many2one('res.users', string='Sales Coordination')
    attention = fields.Text(string='Attn')

    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()
        invoice_vals['sale_type_id'] = self.type_id.id
        all_coordinations = self.env['sale.order'].sudo().browse(self.env.context.get('active_ids')).mapped('sale_coordination_id')
        invoice_vals['sale_coordination_ids'] = all_coordinations.ids
        if self.assigned_sales_persion_id:
            invoice_vals['assigned_sales_persion_id'] = self.assigned_sales_persion_id.id
        invoice_vals['attention'] = self.attention
        return invoice_vals

    @api.depends('assigned_sales_persion_id')
    def _compute_user_id(self):
        for order in self:
            order.user_id = order.assigned_sales_persion_id.user_id.id

    def _get_missing_required_fields(self, partner):
        """Helper method to check missing required fields"""
        missing_fields = []
        if not partner.vat:
            missing_fields.append('Tax ID (TIN)')
        if not partner.l10n_my_identification_type:
            missing_fields.append('Identification (NRIC)')
        return missing_fields

    @api.onchange('partner_id')
    def _onchange_partner_validation(self):
        if self.partner_id:
            missing_fields = self._get_missing_required_fields(self.partner_id)
            
            if missing_fields:
                return {
                    'warning': {
                        'title': 'Missing Required Information',
                        'message': (
                            f'The selected customer is missing required information: '
                            f'{" and ".join(missing_fields)}. \n'
                            f'Please update the customer record before proceeding.'
                        )
                    }
                }

    @api.constrains('partner_id')
    def _check_tin_nric(self):
        for order in self:
            if order.partner_id:
                missing_fields = self._get_missing_required_fields(order.partner_id)
                if missing_fields:
                    raise ValidationError(
                        f'The following information is required for the customer:\n'
                        f'{" and ".join(missing_fields)}\n'
                        f'Please update the customer record before proceeding.'
                    )

    def write(self, vals):
        # sale_order_revision enforces unique(unrevisioned_name, revision_number,
        # company_id). When an order is renamed (manually, or Q -> O on confirm)
        # the old unrevisioned_name stays behind and blocks the sequence from
        # reusing that number in the same company, so keep it in sync.
        if (
            "name" in vals
            and "unrevisioned_name" not in vals
            and "unrevisioned_name" in self._fields
        ):
            originals = self.filtered(lambda o: not o.revision_number)
            if originals:
                super(SaleOrder, originals).write(
                    dict(vals, unrevisioned_name=vals["name"])
                )
            if self - originals:
                super(SaleOrder, self - originals).write(vals)
            return True
        return super().write(vals)

    def action_confirm(self):
        res = super().action_confirm()
        for rec in self:
            rec.name = rec.name.replace('Q', 'O')
        return res


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    hs_code = fields.Char(string="HS Code", compute="_compute_hs_code", store=True, readonly=False)
    sale_location = fields.Many2one(related='product_id.location_id', readonly=False, store=True)
    maintenance_note = fields.Text(related='task_id.maintenance_note')
    franchisee_code = fields.Char()
    partner_shipping_id = fields.Many2one(
        string="Delivery Address",
        related='order_id.partner_shipping_id',
    )
    is_price_readonly_user = fields.Boolean(
        compute='_compute_is_price_readonly_user'
    )

    @api.depends('product_template_id')
    def _compute_hs_code(self):
        for rec in self:
            rec.hs_code = rec.product_template_id.hs_code

    def _prepare_invoice_line(self, **optional_values):
        res = super()._prepare_invoice_line(**optional_values)
        res['hs_code'] = self.hs_code
        res['margin'] = self.margin
        res['margin_percent'] = self.margin_percent
        res['purchase_price'] = self.purchase_price
        return res

    @api.depends_context('uid')
    def _compute_is_price_readonly_user(self):
        for record in self:
            record.is_price_readonly_user = self.env.user.has_group('nkr_my_master.product_price_view_only')
