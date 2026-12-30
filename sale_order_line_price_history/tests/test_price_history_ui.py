# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import HttpCase, tagged

HELPERS = """
    const deadline = Date.now() + 40000;
    const waitFor = async (check, label) => {
        while (!check()) {
            if (Date.now() > deadline) { throw new Error("timeout: " + label); }
            await new Promise((r) => setTimeout(r, 100));
        }
        return check();
    };
    const find = (selector) => waitFor(() => document.querySelector(selector), selector);
    const clock = ".o_field_widget[name='order_line'] "
        + ".o_widget_sale_line_price_history_widget a";
    const rows = ".modal .o_field_widget[name='line_ids'] .o_data_row";
    const setPrice = ".modal .o_field_set_price_to_line_widget a";
"""


@tagged("post_install", "-at_install")
class TestPriceHistoryUi(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.ref("base.user_admin").group_ids += cls.env.ref(
            "sale.group_discount_per_so_line"
        )
        cls.partner = cls.env["res.partner"].create({"name": "History Customer"})
        cls.product = cls.env["product.product"].create(
            {"name": "History Product", "type": "service", "list_price": 100.0}
        )
        cls.old_order = cls._create_order(price_unit=10, discount=5)
        cls.old_order.action_confirm()
        cls.order = cls._create_order(price_unit=30)

    @classmethod
    def _create_order(cls, **vals):
        line_vals = {"product_id": cls.product.id, "product_uom_qty": 2, **vals}
        return cls.env["sale.order"].create(
            {
                "partner_id": cls.partner.id,
                "order_line": [Command.create(line_vals)],
            }
        )

    def _run(self, order, code):
        self.browser_js(
            f"/odoo/sale.order/{order.id}",
            "(async () => {%s %s console.log('test successful');})()"
            ".catch((e) => console.error(e.message));" % (HELPERS, code),
            login="admin",
        )

    def _set_price_and_save(self):
        self._run(
            self.order,
            """
            (await find(clock)).click();
            await find(rows);
            (await find(setPrice)).click();
            await waitFor(() => !document.querySelector(".modal"), "dialog closed");
            (await find(".o_form_button_save:not(.invisible *)")).click();
            await waitFor(
                () => !document.querySelector(".o_form_button_save:not(.invisible *)"),
                "order saved"
            );
            """,
        )
        self.assertEqual(self.order.order_line.price_unit, 10)
        self.assertEqual(self.order.order_line.discount, 5)

    def test_set_price(self):
        self._set_price_and_save()

    def test_current_line_is_not_in_its_history(self):
        self._run(
            self.old_order,
            """
            (await find(clock)).click();
            await find(".modal .o_field_widget[name='line_ids'] .o_list_renderer");
            if (document.querySelector(rows)) {
                throw new Error("the line is shown in its own history");
            }
            """,
        )

    def test_invoiced_line_is_view_only(self):
        order = self._create_order(price_unit=40)
        order.action_confirm()
        order.order_line.qty_delivered = 2
        order._create_invoices().action_post()
        self.assertEqual(order.order_line.qty_invoiced, 2)
        self._run(
            order,
            """
            (await find(clock)).click();
            await find(rows);
            if (document.querySelector(setPrice)) {
                throw new Error("a price can be set on an invoiced line");
            }
            """,
        )


@tagged("post_install", "-at_install")
class TestPriceHistoryUiMobile(TestPriceHistoryUi):
    allow_inherited_tests_method = True
    browser_size = "375x667"
    touch_enabled = True

    def _run(self, order, code):
        # The order lines are displayed in a kanban view
        return super()._run(
            order,
            "await find(\".o_field_widget[name='order_line'] .o_kanban_renderer\");"
            + code,
        )
