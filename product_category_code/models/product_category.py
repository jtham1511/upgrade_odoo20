# Copyright 2021 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ProductCategory(models.Model):
    _inherit = "product.category"

    code = fields.Char(
        default="/",
        index=True,
    )
    description = fields.Char()

    def copy_data(self, default=None):
        default = dict(default or {})
        vals_list = super().copy_data(default=default)
        if "code" not in default:
            for category, vals in zip(self, vals_list):
                vals["code"] = (category.code or "") + self.env._("-copy")
        return vals_list
