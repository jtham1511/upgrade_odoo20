from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPurchaseOrderSequence(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.vendor = cls.env["res.partner"].create({"name": "Vendor"})
        cls.product = cls.env["product.product"].create({"name": "Bolt", "standard_price": 5})

    def _create_orders(self, count=1):
        return self.env["purchase.order"].create([{
            "partner_id": self.vendor.id,
            "order_line": [(0, 0, {"product_id": self.product.id, "product_qty": 1, "price_unit": 5})],
        } for _i in range(count)])

    def test_rfq_uses_quotation_sequence(self):
        orders = self._create_orders(2)
        for order in orders:
            self.assertTrue(order.name.startswith("RFQ"), order.name)
            self.assertEqual(order.sequence_name, order.name)
        self.assertNotEqual(orders[0].name, orders[1].name)

    def test_explicit_sequence_name_is_kept(self):
        order = self.env["purchase.order"].create({
            "partner_id": self.vendor.id, "name": "MANUAL-1", "sequence_name": "MANUAL-1",
        })
        self.assertEqual(order.name, "MANUAL-1")

    def test_confirm_assigns_purchase_order_number(self):
        orders = self._create_orders(2)
        rfq_names = orders.mapped("name")
        orders.button_confirm()
        expected_prefix = self.env["ir.sequence"].search(
            [("code", "=", "purchase.order")], limit=1
        ).prefix or ""
        for order, rfq_name in zip(orders, rfq_names):
            self.assertIn(order.state, ("purchase", "to approve"))
            self.assertNotEqual(order.name, rfq_name)
            self.assertTrue(order.name.startswith(expected_prefix), order.name)
            self.assertEqual(order.sequence_name, rfq_name, "the RFQ number stays available")
        self.assertNotEqual(orders[0].name, orders[1].name)
