# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import datetime, timedelta

from lxml import etree, html

from odoo import Command
from odoo.tests import Form, tagged

from odoo.addons.sale.tests.common import SaleCommon


@tagged("post_install", "-at_install")
class TestSaleOrderLineDateOdoo20(SaleCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.date = datetime.now().replace(microsecond=0) + timedelta(days=30)

    def test_form_view(self):
        arch = etree.fromstring(
            self.env["sale.order"].get_view(
                self.env.ref("sale.view_order_form").id, "form"
            )["arch"]
        )
        lines = arch.xpath("//field[@name='order_line']")[0]
        names = [
            node.get("name")
            for node in lines.xpath("./list/*[self::field or self::column]")
        ]
        self.assertEqual(
            names.index("commitment_date"), names.index("price_unit") + 1
        )
        self.assertTrue(lines.xpath("./form//field[@name='commitment_date']"))

    def test_order_date_fills_lines(self):
        """Existing empty lines and new lines take the order delivery date."""
        with Form(self.sale_order) as form:
            form.commitment_date = self.date
        self.assertEqual(
            self.sale_order.order_line.mapped("commitment_date"), [self.date] * 2
        )

    def _report_rows(self, order):
        content = self.env["ir.actions.report"]._render_qweb_html(
            "sale.report_saleorder", order.ids
        )[0]
        table = html.fromstring(content).xpath(
            "//table[contains(@class, 'o_main_table')]"
        )[0]
        header = table.xpath("./thead/tr/th")
        return header, table.xpath("./tbody/tr")

    def _assert_aligned(self, header, row):
        width = sum(int(cell.get("colspan", 1)) for cell in row.xpath("./td"))
        self.assertEqual(width, len(header), row.get("name"))

    def test_report_columns(self):
        """Every kind of row spans the table, including the added column."""
        combo = self.env["product.combo"].sudo().create(
            {
                "name": "Combo",
                "combo_item_ids": [Command.create({"product_id": self.product.id})],
            }
        )
        combo_product = self.env["product.product"].sudo().create(
            {
                "name": "Combo Product",
                "type": "combo",
                "combo_ids": [Command.link(combo.id)],
            }
        )
        order = self.env["sale.order"].create({"partner_id": self.partner.id})
        self.env["sale.order.line"].create(
            [
                {
                    "order_id": order.id,
                    "display_type": "line_section",
                    "name": "Open section",
                },
                {
                    "order_id": order.id,
                    "product_id": self.product.id,
                    "commitment_date": self.date,
                },
                {
                    "order_id": order.id,
                    "product_id": combo_product.id,
                    "commitment_date": self.date,
                },
                {
                    "order_id": order.id,
                    "display_type": "line_section",
                    "name": "Collapsed section",
                    "collapse_composition": True,
                },
                {"order_id": order.id, "product_id": self.product.id},
            ]
        )
        header, rows = self._report_rows(order)
        names = [cell.get("name") for cell in header]
        self.assertEqual(
            names[:3], ["th_description", "th_commitment_date", "th_quantity"]
        )
        kinds = {row.xpath("./td")[-1].get("name") for row in rows}
        self.assertEqual(
            kinds,
            {
                "td_section_price",
                "td_product_subtotal",
                "td_combo_price",
                "td_section_group_total",
            },
        )
        for row in rows:
            self._assert_aligned(header, row)
