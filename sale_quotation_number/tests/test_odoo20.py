# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.addons.sale.tests.common import SaleCommon


class TestQuotationNumberOdoo20(SaleCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.keep_name_so = False

    def _create_quotation(self, **values):
        return self.env["sale.order"].create({"partner_id": self.partner.id, **values})

    def test_same_enumeration(self):
        self.env.company.sudo().keep_name_so = True
        order = self._create_quotation()
        name = order.name
        self.assertFalse(name.startswith("SQ"))
        order.action_confirm()
        self.assertEqual(order.name, name)
        self.assertFalse(order.origin)

    def test_duplicate_several_orders(self):
        """The list view duplicates every selected order in one copy() call."""
        order1 = self._create_quotation()
        order2 = self._create_quotation(origin="Web")
        copies = (order1 + order2).copy()
        self.assertEqual(
            copies.mapped("origin"), [order1.name, f"Web, {order2.name}"]
        )
        self.assertEqual(len({*copies.mapped("name"), order1.name, order2.name}), 4)

    def test_copy_does_not_change_defaults(self):
        default = {"client_order_ref": "REF"}
        copy = self._create_quotation().copy(default)
        self.assertEqual(copy.client_order_ref, "REF")
        self.assertEqual(default, {"client_order_ref": "REF"})

    def test_reconfirm_keeps_sale_order_number(self):
        order = self._create_quotation()
        quotation_name = order.name
        order.action_confirm()
        order_name = order.name
        order._action_cancel()
        order.action_draft()
        order.action_confirm()
        self.assertEqual(order.name, order_name)
        self.assertEqual(order.origin, quotation_name)

    def test_settings(self):
        settings = self.env["res.config.settings"].sudo().create({})
        self.assertFalse(settings.keep_name_so)
        settings.keep_name_so = True
        settings.execute()
        self.assertTrue(self.env.company.keep_name_so)
