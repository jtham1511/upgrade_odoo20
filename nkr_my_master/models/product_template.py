from odoo import models, fields, api


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    standard_price = fields.Float(tracking=True)
    foreign_trade_id = fields.Many2one('foreign.trade', string="Tariff No")
    hs_code = fields.Char(string="HS Code", compute="_compute_hs_code", store=True, readonly=False)
    is_price_readonly_user = fields.Boolean(
        compute='_compute_is_price_readonly_user'
    )

    @api.depends('foreign_trade_id')
    def _compute_hs_code(self):
        for product in self:
            product.hs_code = product.foreign_trade_id.hs_code if product.foreign_trade_id else ''

    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)

        if "l10n_my_edi_classification_code" in fields_list:
            valid_codes = dict(self._fields["l10n_my_edi_classification_code"].selection).keys()
            if "022" in valid_codes:
                defaults["l10n_my_edi_classification_code"] = "022"

        return defaults

    @api.depends('name', 'default_code', 'product_dimension')
    def _compute_display_name(self):
        for template in self:
            template.display_name = False if not template.name else (
                '{}{}{}'.format(
                    '[%s] ' % template.default_code if template.default_code else '',
                    template.name,
                    ' [%s]' % template.product_dimension if template.product_dimension else ''
                )
            )

    @api.depends_context('uid')
    def _compute_is_price_readonly_user(self):
        for record in self:
            record.is_price_readonly_user = self.env.user.has_group('nkr_my_master.product_price_view_only')
