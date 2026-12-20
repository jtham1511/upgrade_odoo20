# Copyright 2021 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    supplier_product_code = fields.Char(
        compute="_compute_supplier_product_code",
        help="This is the supplier product code from Main Supplier.",
        compute_sudo=False,
        search="_search_supplier_product_code",
        readonly=True,
    )

    @api.depends("seller_ids.product_code", "seller_ids.sequence")
    def _compute_supplier_product_code(self):
        for prod in self:
            # sort by the model order: the cached one2many keeps records in
            # creation order, so seller_ids[0] is not always the main vendor
            seller = prod.seller_ids.sorted()[:1]
            prod.supplier_product_code = seller.product_code or False

    @api.model
    def _search_supplier_product_code(self, operator, value):
        return [("seller_ids.product_code", operator, value)]
