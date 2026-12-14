from odoo.exceptions import AccessError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

WAIT = """
(async () => {
    const deadline = Date.now() + 30000;
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    async function waitFor(check, label) {
        while (!check()) {
            if (Date.now() > deadline) { throw new Error("Timeout waiting for " + label); }
            await sleep(200);
        }
        return check();
    }
    %s
    console.log("test successful");
})().catch((e) => console.error(e.message));
"""


@tagged("post_install", "-at_install")
class TestPurchaseOrderTypeAccess(TransactionCase):
    """ir.access entries converted from ir.model.access and ir.rule."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_b = cls.env["res.company"].create({"name": "Company B"})
        cls.Type = cls.env["purchase.order.type"]
        cls.shared_type = cls.Type.create({"name": "Shared", "company_id": False})
        cls.own_type = cls.Type.create({"name": "Own", "company_id": cls.env.company.id})
        cls.other_type = cls.Type.create({"name": "Other", "company_id": cls.company_b.id})
        cls.purchase_user = new_test_user(
            cls.env, login="pot_user", groups="base.group_user,purchase.group_purchase_user"
        )
        cls.purchase_manager = new_test_user(
            cls.env, login="pot_manager", groups="base.group_user,purchase.group_purchase_manager"
        )

    def test_purchase_user_reads_only(self):
        types = self.Type.with_user(self.purchase_user).search([])
        self.assertIn(self.shared_type, types)
        self.assertIn(self.own_type, types)
        with self.assertRaises(AccessError):
            self.own_type.with_user(self.purchase_user).write({"name": "changed"})
        with self.assertRaises(AccessError):
            self.Type.with_user(self.purchase_user).create({"name": "new"})

    def test_purchase_manager_manages(self):
        new_type = self.Type.with_user(self.purchase_manager).create({"name": "Managed"})
        new_type.with_user(self.purchase_manager).write({"name": "Managed 2"})
        new_type.with_user(self.purchase_manager).unlink()
        self.assertFalse(new_type.exists())

    def test_multi_company_rule(self):
        types = self.Type.with_user(self.purchase_manager).search([])
        self.assertNotIn(self.other_type, types, "types of other companies are hidden")
        self.assertIn(self.shared_type, types, "types without company are shared")
        with self.assertRaises(AccessError):
            self.other_type.with_user(self.purchase_manager).read(["name"])

    def test_no_access_without_purchase_rights(self):
        employee = new_test_user(self.env, login="pot_employee", groups="base.group_user")
        with self.assertRaises(AccessError):
            self.Type.with_user(employee).search([])


@tagged("post_install", "-at_install")
class TestPurchaseOrderTypeUi(HttpCase):

    def test_order_type_on_purchase_form(self):
        term = self.env.ref("account.account_payment_term_30days")
        self.env["purchase.order.type"].create({"name": "Imports", "payment_term_id": term.id})
        vendor = self.env["res.partner"].create({"name": "Vendor UI"})
        order = self.env["purchase.order"].create({
            "partner_id": vendor.id,
            "order_type": self.env["purchase.order.type"].search([("name", "=", "Imports")]).id,
        })
        checks = """
            await waitFor(() => document.querySelector(".o_form_view .o_field_widget[name='order_type']"), "order type field");
            const value = document.querySelector(".o_field_widget[name='order_type'] input").value;
            if (value !== "Imports") { throw new Error("unexpected order type " + value); }
            const term = document.querySelector(".o_field_widget[name='payment_term_id'] input").value;
            if (!term) { throw new Error("payment term not set from the order type"); }
        """
        self.browser_js(f"/odoo/action-purchase.purchase_rfq/{order.id}", WAIT % checks, login="admin")

    def test_order_type_list_and_settings(self):
        checks = """
            await waitFor(() => document.querySelector(".o_list_view"), "order type list");
        """
        self.browser_js(
            "/odoo/action-purchase_order_type.action_purchase_order_type_view", WAIT % checks, login="admin"
        )
        checks = """
            await waitFor(() => document.querySelector(".o_field_widget[name='purchase_order_type_required']"), "settings option");
        """
        self.browser_js("/odoo/settings#purchase", WAIT % checks, login="admin")
