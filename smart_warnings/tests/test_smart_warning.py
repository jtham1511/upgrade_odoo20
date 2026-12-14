from odoo.exceptions import AccessError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestSmartWarning(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Warning = cls.env["smart.warning"]
        cls.company_partner = cls.env["res.partner"].create({"name": "ACME Corp", "ref": "VIP"})
        cls.person = cls.env["res.partner"].create({"name": "John Doe"})
        cls.manager_group = cls.env.ref("smart_warnings.group_smart_warnings_manager")
        cls.basic_user = new_test_user(cls.env, login="sw_basic", groups="base.group_user")

    def _warning(self, **vals):
        return self.Warning.create({
            "name": "Alert", "description": "Text",
            "ir_model_id": self.env["ir.model"]._get_id("res.partner"), **vals,
        })

    def _names(self, partner, user=None):
        env = self.env(user=user) if user else self.env
        return [w["name"] for w in env["smart.warning"].action_return_warnings("res.partner", partner.id)]

    def test_model_compute_and_inverse(self):
        warning = self._warning(name="Model alert")
        self.assertEqual(warning.model, "res.partner")
        self.assertEqual(warning.domain, "[]")
        self.assertEqual(warning.ir_model_id.model, "res.partner")

    def test_unconditional_warning(self):
        self._warning(name="Everyone", css_class="info")
        result = self.Warning.action_return_warnings("res.partner", self.person.id)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["css_class"], "info")
        self.assertEqual(result[0]["description"], "Text")
        self.assertEqual(self.Warning.action_return_warnings("res.partner", False), [])
        self.assertEqual(self.Warning.action_return_warnings("res.users", self.env.uid), [])

    def test_domain_filters_records(self):
        warning = self._warning(name="VIP only")
        warning.domain = "[('ref', '=', 'VIP')]"
        self.assertEqual(self._names(self.company_partner), ["VIP only"])
        self.assertEqual(self._names(self.person), [])

    def test_invalid_domain_is_ignored(self):
        warning = self._warning(name="Broken")
        warning.domain = "[('no_such_field', '=', 1)]"
        with self.assertLogs("odoo.addons.smart_warnings.models.smart_warning", "WARNING"):
            self.assertEqual(self._names(self.person), [])

    def test_dynamic_placeholders(self):
        self._warning(name="Partner {{ object.name }}", description="Ref: {{ object.ref or 'none' }}")
        result = self.Warning.action_return_warnings("res.partner", self.person.id)
        self.assertEqual(result[0]["name"], "Partner John Doe")
        self.assertEqual(result[0]["description"], "Ref: none")

    def test_group_restriction(self):
        warning = self._warning(name="Managers only", user_group_ids=[(6, 0, self.manager_group.ids)])
        self.assertIn(self.env.ref("base.user_admin"), warning.access_user_ids)
        self.assertNotIn(self.basic_user, warning.access_user_ids)
        self.assertEqual(self._names(self.person, self.env.ref("base.user_admin")), ["Managers only"])
        self.assertEqual(self._names(self.person, self.basic_user), [])
        # adding the user to the group recomputes the audience
        self.manager_group.user_ids = [(4, self.basic_user.id)]
        self.assertIn(self.basic_user, warning.access_user_ids)
        self.assertEqual(self._names(self.person, self.basic_user), ["Managers only"])

    def test_sequence_order(self):
        self._warning(name="Second", sequence=20)
        self._warning(name="First", sequence=10)
        self.assertEqual(self._names(self.person), ["First", "Second"])

    def test_inactive_warning_hidden(self):
        self._warning(name="Archived", active=False)
        self.assertEqual(self._names(self.person), [])

    def test_multi_company(self):
        other_company = self.env["res.company"].create({"name": "Other Co"})
        self._warning(name="Other company", company_id=other_company.id)
        self._warning(name="Shared", company_id=False)
        self.assertEqual(self._names(self.person, self.basic_user), ["Shared"])

    def test_access_rights(self):
        warning = self._warning(name="Readonly for users")
        as_user = warning.with_user(self.basic_user)
        self.assertEqual(as_user.name, "Readonly for users")
        with self.assertRaises(AccessError):
            as_user.write({"name": "changed"})
        with self.assertRaises(AccessError):
            self.Warning.with_user(self.basic_user).create({"name": "x", "description": "y"})
        manager = new_test_user(
            self.env, login="sw_manager", groups="smart_warnings.group_smart_warnings_manager"
        )
        warning.with_user(manager).write({"name": "changed by manager"})
        self.assertEqual(warning.name, "changed by manager")


@tagged("post_install", "-at_install")
class TestSmartWarningUi(HttpCase):

    def test_alert_shown_on_form(self):
        partner = self.env["res.partner"].create({"name": "Alerted Partner"})
        self.env["smart.warning"].create({
            "name": "Check credit", "description": "for {{ object.name }}", "css_class": "warning",
            "ir_model_id": self.env["ir.model"]._get_id("res.partner"),
        })
        code = """
            (async () => {
                const deadline = Date.now() + 30000;
                while (!document.querySelector(".o_form_view .smart_alert.alert-warning")) {
                    if (Date.now() > deadline) { throw new Error("smart alert not rendered"); }
                    await new Promise((r) => setTimeout(r, 200));
                }
                const text = document.querySelector(".smart_alert").textContent;
                if (!text.includes("Check credit") || !text.includes("for Alerted Partner")) {
                    throw new Error("unexpected alert text: " + text);
                }
                console.log("test successful");
            })().catch((e) => console.error(e.message));
        """
        self.browser_js(f"/odoo/res.partner/{partner.id}", code, login="admin")

    def test_smart_warning_form_and_list(self):
        action = self.env.ref("smart_warnings.smart_warning_action")
        code = """
            (async () => {
                const deadline = Date.now() + 30000;
                while (!document.querySelector(".o_list_view, .o_kanban_view")) {
                    if (Date.now() > deadline) { throw new Error("list not rendered"); }
                    await new Promise((r) => setTimeout(r, 200));
                }
                console.log("test successful");
            })().catch((e) => console.error(e.message));
        """
        self.browser_js(f"/odoo/action-{action.id}", code, login="admin")
