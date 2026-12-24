from freezegun import freeze_time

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

    def test_group_restriction_includes_implied_users(self):
        """Users who get the group through other groups see the alert too."""
        parent = self.env["res.groups"].create({
            "name": "Parent", "implied_ids": [(4, self.manager_group.id)],
        })
        grandparent = self.env["res.groups"].create({
            "name": "Grandparent", "implied_ids": [(4, parent.id)],
        })
        warning = self._warning(name="Managers only", user_group_ids=[(6, 0, self.manager_group.ids)])
        self.assertNotIn(self.basic_user, warning.access_user_ids)
        grandparent.user_ids = [(4, self.basic_user.id)]
        self.assertIn(self.basic_user, warning.access_user_ids)
        self.assertEqual(self._names(self.person, self.basic_user), ["Managers only"])
        grandparent.user_ids = [(3, self.basic_user.id)]
        self.assertNotIn(self.basic_user, warning.access_user_ids)

    def test_dynamic_date_domains(self):
        for domain, shown in [
            ("[('create_date', '>=', 'today -7d')]", True),
            ("[('create_date', '<', 'today -7d')]", False),
            ("[('create_date', '>=', (context_today() - relativedelta(days=2)).strftime('%Y-%m-%d'))]", True),
            ("[('create_date', '<', (context_today() - relativedelta(days=2)).strftime('%Y-%m-%d'))]", False),
            ("[('create_date', '>=', datetime.datetime.combine(context_today(), datetime.time(0, 0, 0))"
             " - datetime.timedelta(days=2))]", True),
            ("[('create_date', '>=', time.strftime('2000-01-01'))]", True),
        ]:
            with self.subTest(domain=domain):
                warning = self._warning(name="Dated")
                warning.domain = domain
                self.assertEqual(self._names(self.person), ["Dated"] if shown else [])
                warning.unlink()

    def test_context_today_uses_user_timezone(self):
        self.basic_user.tz = "Asia/Singapore"
        self.person.ref = "2026-01-02"
        warning = self._warning(name="Today")
        warning.domain = "[('ref', '=', context_today().strftime('%Y-%m-%d'))]"
        # 18:00 UTC is already the next day in Singapore
        with freeze_time("2026-01-01 18:00:00"):
            self.assertEqual(self._names(self.person, self.basic_user), ["Today"])

    def test_manager_selects_document_type(self):
        """The document type domain goes through the access records."""
        manager = new_test_user(
            self.env, login="sw_manager", groups="smart_warnings.group_smart_warnings_manager"
        )
        domain = [
            ("transient", "=", False), "|",
            ("access_ids.group_id.user_ids", "=", manager.id), ("access_ids.group_id", "=", False),
        ]
        found = self.env["ir.model"].with_user(manager).name_search("Smart Warning", domain)
        self.assertIn(self.env["ir.model"]._get_id("smart.warning"), [res[0] for res in found])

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

    def test_alert_refreshed_after_save(self):
        partner = self.env["res.partner"].create({"name": "Saved Partner"})
        warning = self.env["smart.warning"].create({
            "name": "VIP alert", "description": "vip",
            "ir_model_id": self.env["ir.model"]._get_id("res.partner"),
        })
        warning.domain = "[('name', '=', 'VIP')]"
        code = """
            (async () => {
                const deadline = Date.now() + 30000;
                const waitFor = async (check, label) => {
                    while (!check()) {
                        if (Date.now() > deadline) { throw new Error("timeout: " + label); }
                        await new Promise((r) => setTimeout(r, 200));
                    }
                    return check();
                };
                const selector = ".o_field_widget[name='name'] input, .o_field_widget[name='name'] textarea";
                const input = await waitFor(() => document.querySelector(selector), "name input");
                if (document.querySelector(".smart_alert")) { throw new Error("alert shown too early"); }
                input.focus();
                input.value = "VIP";
                input.dispatchEvent(new Event("input", { bubbles: true }));
                input.dispatchEvent(new Event("change", { bubbles: true }));
                (await waitFor(() => document.querySelector(".o_form_button_save:not(.invisible *)"), "save")).click();
                await waitFor(() => document.querySelector(".smart_alert"), "alert after save");
                // no endless refresh loop
                const count = () => performance.getEntriesByType("resource").filter(
                    (r) => r.name.includes("action_return_warnings")).length;
                const before = count();
                await new Promise((r) => setTimeout(r, 1000));
                if (count() !== before || before > 4) { throw new Error("too many requests: " + count()); }
                console.log("test successful");
            })().catch((e) => console.error(e.message));
        """
        self.browser_js(f"/odoo/res.partner/{partner.id}", code, login="admin")

    def test_alert_follows_pager(self):
        partners = self.env["res.partner"].create([
            {"name": "Pager A", "ref": "SWPAGER"}, {"name": "Pager B", "ref": "SWPAGER"},
        ])
        self.env["smart.warning"].create({
            "name": "Alert for {{ object.name }}", "description": "x",
            "ir_model_id": self.env["ir.model"]._get_id("res.partner"),
        }).domain = "[('name', '=', 'Pager B')]"
        action = self.env["ir.actions.act_window"].create({
            "name": "Pager partners", "res_model": "res.partner", "view_mode": "list,form",
            "domain": [("id", "in", partners.ids)],
        })
        code = """
            (async () => {
                const deadline = Date.now() + 30000;
                const waitFor = async (check, label) => {
                    while (!check()) {
                        if (Date.now() > deadline) { throw new Error("timeout: " + label); }
                        await new Promise((r) => setTimeout(r, 200));
                    }
                    return check();
                };
                const alert = () => document.querySelector(".o_form_view .smart_alert");
                const next = () => document.querySelector(".o_form_view .o_pager_next");
                const cell = await waitFor(() => [...document.querySelectorAll(".o_data_row .o_data_cell")]
                    .find((el) => el.textContent.includes("Pager A")), "list");
                cell.click();
                await waitFor(next, "pager");
                if (alert()) { throw new Error("alert on the wrong record"); }
                next().click();
                await waitFor(() => alert()?.textContent.includes("Alert for Pager B"), "alert on B");
                next().click();
                await waitFor(() => !alert(), "alert removed on A");
                console.log("test successful");
            })().catch((e) => console.error(e.message));
        """
        self.browser_js(f"/odoo/action-{action.id}", code, login="admin")

    def test_smart_warning_form(self):
        warning = self.env["smart.warning"].create({
            "name": "Archived alert", "description": "Text", "active": False,
            "ir_model_id": self.env["ir.model"]._get_id("res.partner"),
        })
        warning.domain = "[('create_date', '>=', 'today -7d')]"
        action = self.env.ref("smart_warnings.smart_warning_action")
        code = """
            (async () => {
                const deadline = Date.now() + 30000;
                while (!document.querySelector(".o_form_view .ribbon")
                        || !document.querySelector(".o_field_domain .o_tree_editor_condition, .o_field_domain .o_facet_value, .o_field_domain .o_domain_selector")) {
                    if (Date.now() > deadline) { throw new Error("form not rendered"); }
                    await new Promise((r) => setTimeout(r, 200));
                }
                console.log("test successful");
            })().catch((e) => console.error(e.message));
        """
        self.browser_js(f"/odoo/action-{action.id}/{warning.id}", code, login="admin")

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
