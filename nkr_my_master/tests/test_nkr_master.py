from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestNkrMaster(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env["res.partner"].create({
            "name": "NKR Customer",
            "ref": "C001",
            "vat": "C1234567890",
            "l10n_my_identification_type": "BRN",
            "l10n_my_identification_number": "202001000001",
        })

    def test_partner_display_name(self):
        self.assertEqual(self.customer.display_name, "NKR Customer (C001)")
        self.assertEqual(
            self.customer.with_context(hide_partner_ref=True).display_name, "NKR Customer"
        )
        delivery = self.env["res.partner"].create({
            "name": "Shop 1", "type": "other", "nkr_delivery_code": "D9", "parent_id": self.customer.id,
        })
        self.assertTrue(delivery.display_name.startswith("[D9] "))

    def test_stock_location_display_name(self):
        location = self.env["stock.location"].create({"name": "Bay", "location_code": "B1"})
        self.assertEqual(location.display_name, "Bay (B1)")
        location.location_code = False
        self.assertEqual(location.display_name, "Bay")

    def test_foreign_trade_display_name(self):
        tariff = self.env["foreign.trade"].create({
            "tariff_no": 8471, "name": "Computers", "hs_code": "8471.30",
        })
        self.assertEqual(tariff.display_name, "8471 Computers - 8471.30")

    def test_brand_order(self):
        brands = self.env["nkr.brand"].create([
            {"name": "Zeta", "sequence": 1}, {"name": "Alpha", "sequence": 5},
        ])
        self.assertEqual(self.env["nkr.brand"].search([("id", "in", brands.ids)]).mapped("name"), ["Zeta", "Alpha"])

    def test_sale_order_requires_tin_and_nric(self):
        partner = self.env["res.partner"].create({"name": "No TIN"})
        with self.assertRaises(ValidationError):
            self.env["sale.order"].create({"partner_id": partner.id})
        order = self.env["sale.order"].create({"partner_id": self.customer.id})
        self.assertEqual(order.partner_status, self.customer.partner_status)

    def test_sale_order_confirm_renames_quotation(self):
        product = self.env["product.product"].create({"name": "Service", "list_price": 10})
        order = self.env["sale.order"].create({
            "partner_id": self.customer.id,
            "order_line": [(0, 0, {"product_id": product.id, "product_uom_qty": 1})],
        })
        quotation_name = order.name
        order.action_confirm()
        self.assertEqual(order.name, quotation_name.replace("Q", "O"))

    def test_purchase_order_type_on_invoice(self):
        if "purchase.order.type" not in self.env:
            self.skipTest("purchase_order_type is not installed")
        order_type = self.env["purchase.order.type"].create({"name": "Local"})
        product = self.env["product.product"].create({"name": "Part", "standard_price": 10})
        order = self.env["purchase.order"].create({
            "partner_id": self.customer.id,
            "order_type_id": order_type.id,
            "order_line": [(0, 0, {"product_id": product.id, "product_qty": 1, "price_unit": 10})],
        })
        self.assertEqual(order._prepare_invoice()["purchase_order_type_id"], order_type.id)
