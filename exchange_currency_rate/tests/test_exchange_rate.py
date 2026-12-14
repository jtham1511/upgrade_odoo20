from odoo.tests import Form, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestManualExchangeRate(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Partner"})
        cls.product = cls.env["product.product"].create({
            "name": "Widget", "list_price": 10.0, "standard_price": 4.0,
        })

    def test_sale_order_manual_rate(self):
        with Form(self.env["sale.order"]) as order_form:
            order_form.partner_id = self.partner
            order_form.is_exchange = True
            order_form.rate = 3.0
            with order_form.order_line.new() as line:
                line.product_id = self.product
        order = order_form.record
        self.assertEqual(order.rate, 3.0)
        self.assertAlmostEqual(order.order_line.price_unit, 30.0)

    def test_sale_order_without_manual_rate(self):
        with Form(self.env["sale.order"]) as order_form:
            order_form.partner_id = self.partner
            with order_form.order_line.new() as line:
                line.product_id = self.product
        order = order_form.record
        self.assertFalse(order.is_exchange)
        self.assertEqual(order.rate, 1.0)
        self.assertAlmostEqual(order.order_line.price_unit, 10.0)

    def test_purchase_order_manual_rate(self):
        with Form(self.env["purchase.order"]) as order_form:
            order_form.partner_id = self.partner
            order_form.is_exchange = True
            order_form.rate = 2.5
            with order_form.order_line.new() as line:
                line.product_id = self.product
        order = order_form.record
        self.assertEqual(order.rate, 2.5)
        self.assertAlmostEqual(order.order_line.price_unit, 10.0)

    def test_invoice_manual_rate(self):
        for move_type, expected in (("out_invoice", 20.0), ("in_invoice", 8.0)):
            with self.subTest(move_type=move_type):
                with Form(self.env["account.move"].with_context(default_move_type=move_type)) as move_form:
                    move_form.partner_id = self.partner
                    move_form.is_exchange = True
                    move_form.rate = 2.0
                    with move_form.invoice_line_ids.new() as line:
                        line.product_id = self.product
                move = move_form.record
                self.assertEqual(move.rate, 2.0)
                self.assertAlmostEqual(move.invoice_line_ids.price_unit, expected)
