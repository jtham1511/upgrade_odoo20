# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestPurchaseRfqNumberOdoo20(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.write({"keep_name_po": False, "auto_attachment_rfq": False})
        cls.partner = cls.env["res.partner"].create({"name": "Test Vendor"})

    def _create_rfq(self, **values):
        return self.env["purchase.order"].create(
            {"partner_id": self.partner.id, **values}
        )

    def _get_attachments(self, order):
        return self.env["ir.attachment"].search(
            [("res_model", "=", "purchase.order"), ("res_id", "=", order.id)]
        )

    def test_same_enumeration(self):
        self.company.write({"keep_name_po": True, "auto_attachment_rfq": True})
        order = self._create_rfq()
        name = order.name
        self.assertFalse(name.startswith("RFQ"))
        order.button_confirm()
        self.assertEqual(order.name, name)
        self.assertEqual(order.rfq_number, "New")
        self.assertFalse(self._get_attachments(order))

    def test_attachment_as_purchase_user(self):
        self.company.auto_attachment_rfq = True
        user = new_test_user(
            self.env, login="rfq_user", groups="purchase.group_purchase_user"
        )
        order = self._create_rfq().with_user(user)
        rfq_name = order.name
        order.button_confirm()
        attachment = self._get_attachments(order)
        self.assertEqual(attachment.name, f"{rfq_name}.pdf")
        self.assertIn(rfq_name.encode(), attachment.raw.content)

    def test_no_attachment(self):
        order = self._create_rfq()
        order.button_confirm()
        self.assertFalse(self._get_attachments(order))

    def test_reset_to_draft_keeps_both_numbers(self):
        order = self._create_rfq()
        rfq_name = order.name
        order.button_confirm()
        po_name = order.name
        order.button_cancel()
        order.button_draft()
        self.assertEqual(order.name, rfq_name)
        order.button_confirm()
        self.assertEqual(order.name, po_name)
        self.assertEqual(order.rfq_number, rfq_name)

    def test_duplicate_confirmed_order(self):
        order = self._create_rfq()
        order.button_confirm()
        copy = order.copy()
        self.assertTrue(copy.name.startswith("RFQ"))
        self.assertNotEqual(copy.name, order.rfq_number)
        self.assertEqual(copy.rfq_number, "New")
        self.assertEqual(copy.po_number, "New")

    def test_double_validation(self):
        self.company.write(
            {"po_double_validation": "two_step", "po_double_validation_amount": 0}
        )
        user = new_test_user(
            self.env, login="rfq_user", groups="purchase.group_purchase_user"
        )
        order = self._create_rfq()
        rfq_name = order.name
        order.with_user(user).button_confirm()
        self.assertEqual(order.state, "to approve")
        po_name = order.name
        order.button_approve()
        self.assertEqual(order.state, "purchase")
        self.assertEqual(order.name, po_name)
        self.assertEqual(order.rfq_number, rfq_name)

    def test_sequences_of_the_order_company(self):
        """Numbers come from the order's company, not from the active one."""
        company = self.env["res.company"].create(
            {"name": "Other Company", "keep_name_po": False}
        )
        self.env["ir.sequence"].create(
            [
                {
                    "name": code,
                    "code": code,
                    "prefix": prefix,
                    "company_id": company.id,
                }
                for code, prefix in [
                    ("purchase.rfq", "OTHER-RFQ"),
                    ("purchase.order", "OTHER-PO"),
                ]
            ]
        )
        order = self._create_rfq(company_id=company.id).with_company(self.company)
        self.assertTrue(order.name.startswith("OTHER-RFQ"))
        order.button_confirm()
        self.assertTrue(order.name.startswith("OTHER-PO"))

    def test_quotation_report_number(self):
        order = self._create_rfq()
        rfq_name = order.name
        order.button_confirm()
        html = self.env["ir.actions.report"]._render_qweb_html(
            "purchase.report_purchasequotation", order.ids
        )[0]
        self.assertIn(rfq_name.encode(), html)

    def test_settings(self):
        settings = self.env["res.config.settings"].create({})
        self.assertFalse(settings.keep_name_po)
        settings.write({"keep_name_po": True, "auto_attachment_rfq": True})
        settings.execute()
        self.assertTrue(self.company.keep_name_po)
        self.assertTrue(self.company.auto_attachment_rfq)


@tagged("post_install", "-at_install")
class TestPurchaseRfqNumberUi(HttpCase):
    def test_rfq_number_on_form(self):
        self.env.company.keep_name_po = False
        partner = self.env["res.partner"].create({"name": "Vendor UI"})
        order = self.env["purchase.order"].create({"partner_id": partner.id})
        order.button_confirm()
        self.browser_js(
            f"/odoo/action-purchase.purchase_rfq/{order.id}",
            """
            const deadline = Date.now() + 30000;
            const check = () => {
                const input = document.querySelector(
                    ".o_field_widget[name='rfq_number'] input"
                );
                const field = document.querySelector(
                    ".o_field_widget[name='rfq_number']"
                );
                const value = input ? input.value : field && field.textContent;
                if (value === "%s") {
                    console.log("test successful");
                } else if (Date.now() > deadline) {
                    console.error("RFQ number not displayed: " + value);
                } else {
                    setTimeout(check, 200);
                }
            };
            check();
            """
            % order.rfq_number,
            login="admin",
        )
