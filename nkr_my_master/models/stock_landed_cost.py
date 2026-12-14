from odoo import api, fields, models


class StockLandedCost(models.Model):
    _inherit = "stock.landed.cost"

    include_grn_transfer = fields.Boolean(
        string="Include GRN Transfer",
        default=True,
        help="Enable to show ONLY incoming (GRN) transfers. Disable to show ALL transfers.",
    )
