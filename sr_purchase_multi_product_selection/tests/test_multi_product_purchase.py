from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestMultiProductPurchase(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.vendor = cls.env["res.partner"].create({"name": "Vendor"})
        cls.uom_dozen = cls.env.ref("uom.product_uom_dozen")
        cls.products = cls.env["product.product"].create([
            {"name": "Nut", "standard_price": 2.0},
            {"name": "Screw", "standard_price": 3.5, "uom_id": cls.uom_dozen.id},
        ])

    def test_add_products_to_purchase_order(self):
        order = self.env["purchase.order"].create({"partner_id": self.vendor.id})
        wizard = self.env["sr.multi.product.purchase"].with_context(
            active_id=order.id, active_model="purchase.order"
        ).create({"product_ids": [(6, 0, self.products.ids)]})
        wizard.add_product()
        self.assertEqual(order.order_line.product_id, self.products)
        for line in order.order_line:
            self.assertEqual(line.product_qty, 1)
            self.assertEqual(line.price_unit, line.product_id.standard_price)
            self.assertEqual(line.uom_id, line.product_id.uom_id)
        self.assertAlmostEqual(order.amount_untaxed, 5.5)

    def test_create_rfq_from_products(self):
        wizard = self.env["sr.create.request.for.quotation"].with_context(
            active_ids=self.products.ids, active_model="product.product"
        ).create({"partner_id": self.vendor.id})
        action = wizard.create_request_for_quotation()
        order = self.env["purchase.order"].browse(action["res_id"])
        self.assertEqual(order.partner_id, self.vendor)
        self.assertEqual(order.state, "draft")
        self.assertEqual(order.order_line.product_id, self.products)
        self.assertEqual(order.order_line.mapped("product_qty"), [1, 1])
        self.assertEqual(
            action["views"], [(self.env.ref("purchase.purchase_order_form").id, "form")]
        )
