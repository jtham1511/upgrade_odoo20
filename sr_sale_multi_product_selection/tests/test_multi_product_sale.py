from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestMultiProductSale(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env["res.partner"].create({"name": "Customer"})
        cls.products = cls.env["product.product"].create([
            {"name": "Desk", "list_price": 100.0},
            {"name": "Chair", "list_price": 40.0},
        ])

    def test_add_products_to_sale_order(self):
        order = self.env["sale.order"].create({"partner_id": self.customer.id})
        wizard = self.env["sr.multi.product"].with_context(
            active_id=order.id, active_model="sale.order"
        ).create({"product_ids": [(6, 0, self.products.ids)]})
        wizard.add_product()
        self.assertEqual(order.order_line.product_id, self.products)
        self.assertEqual(order.order_line.mapped("price_unit"), [100.0, 40.0])
        self.assertEqual(order.order_line.mapped("product_uom_qty"), [1.0, 1.0])

    def test_create_quotation_from_products(self):
        wizard = self.env["sr.create.quotation"].with_context(
            active_ids=self.products.ids, active_model="product.product"
        ).create({"partner_id": self.customer.id})
        action = wizard.create_quotation()
        order = self.env["sale.order"].browse(action["res_id"])
        self.assertEqual(order.partner_id, self.customer)
        self.assertEqual(order.state, "draft")
        self.assertEqual(order.order_line.product_id, self.products)
        self.assertEqual(action["views"], [(self.env.ref("sale.view_order_form").id, "form")])
