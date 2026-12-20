# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from lxml import etree

from odoo.addons.base.tests.common import BaseCommon


class TestSupplierinfoCodeOdoo20(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.template"].create({"name": "Code Product"})
        cls.other = cls.env["product.template"].create({"name": "No Vendor"})
        cls.seller = cls.env["product.supplierinfo"].create(
            {
                "product_tmpl_id": cls.product.id,
                "partner_id": cls.partner.id,
                "product_code": "ABC-100",
                "sequence": 5,
            }
        )

    def test_no_vendor(self):
        self.assertFalse(self.other.supplier_product_code)

    def test_recomputed_when_vendor_changes(self):
        self.assertEqual(self.product.supplier_product_code, "ABC-100")
        # vendor pricelists are maintained by product managers
        self.seller.sudo().product_code = "ABC-200"
        self.assertEqual(self.product.supplier_product_code, "ABC-200")
        self.env["product.supplierinfo"].sudo().create(
            {
                "product_tmpl_id": self.product.id,
                "partner_id": self.partner.id,
                "product_code": "FIRST",
                "sequence": 1,
            }
        )
        self.assertEqual(self.product.supplier_product_code, "FIRST")
        self.product.seller_ids.sudo().unlink()
        self.assertFalse(self.product.supplier_product_code)

    def test_search_operators(self):
        Product = self.env["product.template"]
        self.assertIn(self.product, Product.search([("supplier_product_code", "ilike", "abc")]))
        self.assertNotIn(self.other, Product.search([("supplier_product_code", "ilike", "abc")]))
        self.assertIn(
            self.product, Product.search([("supplier_product_code", "in", ["ABC-100", "X"])])
        )
        self.assertNotIn(
            self.product, Product.search([("supplier_product_code", "=", "NOPE")])
        )

    def test_variant_inherits_field(self):
        variant = self.product.product_variant_id
        self.assertEqual(variant.supplier_product_code, "ABC-100")
        self.assertIn(
            variant,
            self.env["product.product"].search([("supplier_product_code", "=", "ABC-100")]),
        )

    def test_views_show_field(self):
        views = self.env["product.template"].get_views(
            [(False, "form"), (False, "list"), (False, "kanban"), (False, "search")]
        )["views"]
        for vtype in ("list", "kanban", "search"):
            arch = etree.fromstring(views[vtype]["arch"])
            self.assertTrue(
                arch.xpath("//field[@name='supplier_product_code']"),
                f"supplier_product_code missing from the {vtype} view",
            )
        # The Purchase page of the core form is hidden until the purchase app
        # unhides it, so check the combined arch rather than the user's view.
        form = self.env.ref(
            "product.product_template_form_view"
        ).sudo()._get_combined_arch()
        self.assertTrue(
            form.xpath("//group[@name='bill']/field[@name='supplier_product_code']")
        )

    def test_read_as_internal_user(self):
        user = self.env["res.users"].sudo().create(
            {
                "name": "Product Reader",
                "login": "psc_reader",
                "group_ids": [(6, 0, [self.env.ref("base.group_user").id])],
            }
        )
        product = self.product.with_user(user)
        self.assertEqual(product.supplier_product_code, "ABC-100")
