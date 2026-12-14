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
class TestPurchaseTagOdoo20(TransactionCase):

    def test_access_rights(self):
        user = new_test_user(self.env, login="tag_user", groups="base.group_user")
        manager = new_test_user(
            self.env, login="tag_manager", groups="base.group_user,purchase.group_purchase_manager"
        )
        tag = self.env["purchase.tag"].with_user(manager).create({"name": "Urgent"})
        self.assertEqual(tag.with_user(user).read(["name"])[0]["name"], "Urgent")
        with self.assertRaises(AccessError):
            tag.with_user(user).write({"name": "changed"})
        with self.assertRaises(AccessError):
            self.env["purchase.tag"].with_user(user).create({"name": "new"})

    def test_tags_on_purchase_order(self):
        tags = self.env["purchase.tag"].create([{"name": "Urgent"}, {"name": "Capex"}])
        vendor = self.env["res.partner"].create({"name": "Vendor"})
        order = self.env["purchase.order"].create({
            "partner_id": vendor.id, "tag_ids": [(6, 0, tags.ids)],
        })
        self.assertEqual(order.tag_ids, tags)
        self.assertEqual(
            self.env["purchase.order"].search([("tag_ids", "=", "Capex")]), order
        )

    def test_unique_name(self):
        self.env["purchase.tag"].create({"name": "Unique"})
        with self.assertRaises(Exception), self.cr.savepoint():
            self.env["purchase.tag"].create({"name": "Unique"})


@tagged("post_install", "-at_install")
class TestPurchaseTagUi(HttpCase):

    def test_tags_on_purchase_form(self):
        parent = self.env["purchase.tag"].create({"name": "Projects"})
        child = self.env["purchase.tag"].create({"name": "Alpha", "parent_id": parent.id})
        vendor = self.env["res.partner"].create({"name": "Vendor UI"})
        order = self.env["purchase.order"].create({"partner_id": vendor.id, "tag_ids": [(6, 0, child.ids)]})
        checks = """
            await waitFor(() => document.querySelector(".o_field_widget[name='tag_ids'] .o_tag"), "tag badge");
            const text = document.querySelector(".o_field_widget[name='tag_ids'] .o_tag").textContent;
            if (!text.includes("Projects / Alpha")) { throw new Error("unexpected tag " + text); }
        """
        self.browser_js(f"/odoo/action-purchase.purchase_rfq/{order.id}", WAIT % checks, login="admin")

    def test_tag_list(self):
        checks = """
            await waitFor(() => document.querySelector(".o_list_view"), "tag list");
        """
        self.browser_js("/odoo/action-purchase_tag.purchase_tag_action", WAIT % checks, login="admin")


@tagged("post_install", "-at_install")
class TestPurchaseTagSearch(TransactionCase):

    def test_search_display_name_operators(self):
        parent = self.env["purchase.tag"].create({"name": "Dept"})
        child = self.env["purchase.tag"].create({"name": "Finance", "parent_id": parent.id})
        Tag = self.env["purchase.tag"]
        self.assertEqual(Tag.search([("display_name", "=", "Dept / Finance")]), child)
        self.assertEqual(Tag.search([("display_name", "in", ["Dept / Finance", "Dept"])]), parent | child)
        self.assertIn(child, Tag.search([("display_name", "ilike", "Fin")]))
        self.assertNotIn(child, Tag.search([("display_name", "not in", ["Dept / Finance"])]))
        self.assertEqual(Tag.name_search("Dept / Finance")[0][0], child.id)
