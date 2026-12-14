from odoo.tests import TransactionCase, tagged

MODULE = "sr_purchase_multi_product_selection"


@tagged("post_install", "-at_install")
class TestModuleViews(TransactionCase):
    """Every view, action and menu declared by the module loads in Odoo 20."""

    def _module_records(self, model):
        data = self.env["ir.model.data"].search([("module", "=", MODULE), ("model", "=", model)])
        return self.env[model].browse(data.mapped("res_id")).exists()

    def test_views_load(self):
        views = self._module_records("ir.ui.view")
        for view in views:
            with self.subTest(view=view.xml_id):
                view._check_xml()
                if view.type == "qweb":
                    continue
                root = view
                while root.mode == "extension" and root.inherit_id:
                    root = root.inherit_id
                result = self.env[root.model].get_views([(root.id, root.type)])
                self.assertIn(root.type, result["views"])
                self.assertTrue(result["views"][root.type]["arch"])

    def test_actions_load(self):
        for action in self._module_records("ir.actions.act_window"):
            with self.subTest(action=action.xml_id):
                self.assertIn(action.res_model, self.env)
                data = action._get_action_dict()
                self.assertEqual(data["res_model"], action.res_model)
                views = [(view_id or False, view_type) for view_id, view_type in action.views]
                if action.search_view_id:
                    views.append((action.search_view_id.id, "search"))
                result = self.env[action.res_model].get_views(views)
                for _view_id, view_type in views:
                    self.assertIn(view_type, result["views"])

    def test_menus_load(self):
        menus = self._module_records("ir.ui.menu")
        if not menus:
            return
        visible = self.env["ir.ui.menu"]._visible_menu_ids(debug=True)
        for menu in menus:
            with self.subTest(menu=menu.complete_name):
                self.assertIn(menu.id, visible, "menu should be visible to the administrator")
                if menu.action:
                    self.assertTrue(menu.action.exists())
