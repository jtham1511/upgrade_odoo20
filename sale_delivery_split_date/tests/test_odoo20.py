# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from datetime import datetime, timedelta

from odoo import Command

from odoo.addons.sale_stock.tests.common import TestSaleStockCommon


class TestSplitDateOdoo20(TestSaleStockCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.storable = cls._create_product(name="Storable", is_storable=True)
        cls.date1 = datetime(2030, 1, 10, 8)
        cls.date2 = cls.date1 + timedelta(days=5)

    def _create_order(self, *dates):
        return self.env["sale.order"].create(
            {
                "partner_id": self.partner_a.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.storable.id,
                            "product_uom_qty": 1,
                            "commitment_date": date,
                        }
                    )
                    for date in dates
                ],
            }
        )

    def test_orders_confirmed_together(self):
        """Orders due on the same dates keep their own deliveries."""
        orders = self._create_order(self.date1, self.date2) + self._create_order(
            self.date1, self.date2
        )
        orders.action_confirm()
        for order in orders:
            self.assertEqual(len(order.picking_ids), 2)
            self.assertEqual(order.picking_ids.move_ids.sale_line_id.order_id, order)
            self.assertEqual(
                sorted(order.picking_ids.mapped("scheduled_date")),
                [self.date1, self.date2],
            )

    def test_line_added_after_confirmation(self):
        order = self._create_order(self.date1, self.date2)
        order.action_confirm()
        order.order_line = [
            Command.create(
                {
                    "product_id": self.storable.id,
                    "product_uom_qty": 3,
                    "commitment_date": self.date2,
                }
            )
        ]
        self.assertEqual(len(order.picking_ids), 2)
        self.assertEqual(
            order.order_line[2].stock_reference_id,
            order.order_line[1].stock_reference_id,
        )

    def test_quantity_change_after_confirmation(self):
        order = self._create_order(self.date1, self.date2)
        order.action_confirm()
        order.order_line[1].product_uom_qty = 4
        self.assertEqual(len(order.picking_ids), 2)
        self.assertEqual(
            order.order_line.mapped("move_ids.product_uom_qty"), [1, 4]
        )
