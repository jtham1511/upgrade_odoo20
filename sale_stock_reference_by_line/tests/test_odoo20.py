# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from unittest.mock import patch

from odoo import Command

from odoo.addons.sale_stock.tests.common import TestSaleStockCommon


class TestStockReferenceByLineOdoo20(TestSaleStockCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.storable = cls._create_product(name="Storable", is_storable=True)

    def _create_order(self, quantities=(1, 2)):
        return self.env["sale.order"].create(
            {
                "partner_id": self.partner_a.id,
                "order_line": [
                    Command.create(
                        {"product_id": self.storable.id, "product_uom_qty": qty}
                    )
                    for qty in quantities
                ],
            }
        )

    def test_reference_linked_to_order(self):
        order = self._create_order()
        order.action_confirm()
        reference = order.order_line.stock_reference_id
        self.assertEqual(len(reference), 1)
        self.assertEqual(order.stock_reference_ids, reference)
        self.assertEqual(order.picking_ids.reference_ids, reference)
        self.assertEqual(order.picking_ids.sale_id, order)

    def test_salesman_confirms(self):
        user = self.env["res.users"].create(
            {
                "name": "Plain Salesman",
                "login": "ref_by_line_salesman",
                "company_id": self.env.company.id,
                "company_ids": [Command.set(self.env.company.ids)],
                "group_ids": [
                    Command.set(
                        self.env.ref("sales_team.group_sale_salesman_all_leads").ids
                    )
                ],
            }
        )
        order = self._create_order()
        order.with_user(user).action_confirm()
        self.assertEqual(len(order.picking_ids), 1)
        self.assertTrue(order.order_line.stock_reference_id)

    def test_orders_confirmed_together(self):
        """A key shared by two orders must not make them share a reference."""
        orders = self._create_order() + self._create_order()
        with patch.object(
            self.env.registry["sale.order.line"],
            "_get_stock_reference_key",
            lambda line: (99, "same key"),
        ):
            orders.action_confirm()
        for order in orders:
            self.assertEqual(order.order_line.stock_reference_id.sale_ids, order)
            self.assertEqual(order.picking_ids.move_ids.sale_line_id.order_id, order)
