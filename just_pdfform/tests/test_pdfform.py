import base64

from lxml import etree

from odoo.tests import TransactionCase, new_test_user, tagged

PDF_1 = base64.b64encode(b"%PDF-1.4\n%first\n%%EOF").decode()
PDF_2 = base64.b64encode(b"%PDF-1.4\n%second\n%%EOF").decode()


@tagged("post_install", "-at_install")
class TestPdfFormConfig(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner_model = cls.env["ir.model"]._get("res.partner")
        cls.Config = cls.env["pdf.form.config"]

    def test_create_builds_attachment_and_view(self):
        configs = self.Config.create([
            {"model_id": self.partner_model.id, "pdf_file": PDF_1, "pdf_filename": "my_contract-form.pdf"},
            {"model_id": self.partner_model.id, "pdf_file": PDF_2, "pdf_filename": "other.pdf"},
        ])
        for config in configs:
            attachment = self.env["ir.attachment"].browse(config.pdf_template_id)
            self.assertTrue(attachment.exists())
            self.assertEqual(attachment.mimetype, "application/pdf")
            self.assertEqual(config.view_id.type, "pdfForm")
            self.assertEqual(config.view_id.model, "res.partner")
            arch = etree.fromstring(config.view_id.arch)
            self.assertEqual(arch.tag, "pdfForm")
            self.assertEqual(arch.find("pdfTemplate").get("pdfid"), str(config.pdf_template_id))
        self.assertEqual(configs[0].name, "My Contract Form")
        self.assertEqual(configs[1].name, "Other")

    def test_write_new_pdf_updates_view(self):
        config = self.Config.create({
            "model_id": self.partner_model.id, "pdf_file": PDF_1, "pdf_filename": "a.pdf",
        })
        view, old_attachment_id = config.view_id, config.pdf_template_id
        config.write({"pdf_file": PDF_2, "pdf_filename": "b.pdf"})
        self.assertNotEqual(config.pdf_template_id, old_attachment_id)
        self.assertEqual(config.view_id, view, "the existing view is updated, not replaced")
        pdf_template = etree.fromstring(view.arch).find("pdfTemplate")
        self.assertEqual(pdf_template.get("pdfid"), str(config.pdf_template_id))
        self.assertEqual(pdf_template.text, "b.pdf")

    def test_action_open_pdf_editor(self):
        config = self.Config.create({
            "model_id": self.partner_model.id, "pdf_file": PDF_1, "pdf_filename": "a.pdf",
        })
        config.view_id.unlink()
        self.assertFalse(config.view_id)
        action = config.action_open_pdf_editor()
        self.assertTrue(config.view_id, "a missing view is recreated")
        self.assertEqual(action["view_mode"], "pdfForm")
        self.assertEqual(action["view_id"], config.view_id.id)
        self.assertEqual(action["res_model"], "res.partner")

    def test_get_views_pdfform(self):
        config = self.Config.create({
            "model_id": self.partner_model.id, "pdf_file": PDF_1, "pdf_filename": "a.pdf",
        })
        config.view_id.arch = f"""<pdfForm>
            <pdfTemplate pdfid="{config.pdf_template_id}">a.pdf</pdfTemplate>
            <field name="name" position="{{'page':1}}"/>
            <field name="email" position="{{'page':1}}"/>
        </pdfForm>"""
        result = self.env["res.partner"].get_views([(config.view_id.id, "pdfForm")])
        arch = etree.fromstring(result["views"]["pdfForm"]["arch"])
        self.assertEqual([f.get("name") for f in arch.iter("field")], ["name", "email"])
        self.assertIn("email", result["models"]["res.partner"]["fields"])


@tagged("post_install", "-at_install")
class TestPdfFormView(TransactionCase):

    def test_view_type_registered(self):
        self.assertIn("pdfForm", dict(self.env["ir.ui.view"]._fields["type"].selection))
        self.assertIn(
            "pdfForm", dict(self.env["ir.actions.act_window.view"]._fields["view_mode"].selection)
        )
        self.assertEqual(self.env["ir.ui.view"]._get_view_info()["pdfForm"]["icon"], "fork_right")

    def test_pdfform_edit_action(self):
        view = self.env.ref("just_pdfform.view_pdf_form")
        action = view.pdfform_edit()
        self.assertEqual(action["view_mode"], "pdfForm")
        self.assertEqual(action["view_id"], view.id)
        self.assertEqual(action["res_model"], view.model)
        self.assertFalse(action["res_id"])
        self.assertTrue(action["name"].startswith(view.name))

    def test_groups_edit_makes_field_readonly(self):
        view = self.env["ir.ui.view"].create({
            "name": "partner groups_edit test",
            "model": "res.partner",
            "type": "form",
            "arch": """<form>
                <field name="name" groups_edit="base.group_system"/>
                <field name="email"/>
            </form>""",
        })
        user = new_test_user(self.env, login="pdfform_basic_user", groups="base.group_user")

        def field_node(env, name):
            arch = env["res.partner"].get_views([(view.id, "form")])["views"]["form"]["arch"]
            return etree.fromstring(arch).find(f".//field[@name='{name}']")

        admin_node = field_node(self.env, "name")
        self.assertIsNone(admin_node.get("groups_edit"))
        self.assertNotEqual(admin_node.get("readonly"), "True")

        user_node = field_node(self.env(user=user), "name")
        self.assertIsNone(user_node.get("groups_edit"))
        self.assertEqual(user_node.get("readonly"), "True")
        self.assertNotEqual(field_node(self.env(user=user), "email").get("readonly"), "True")

    def test_demo_views_load(self):
        for xmlid, model in [
            ("just_pdfform.hr_view_pdf_form", "hr.employee"),
            ("just_pdfform.view_pdf_form", "sale.order"),
            ("just_pdfform.sale_order_report", "sale.order"),
            ("just_pdfform.print_without_template", "sale.order"),
        ]:
            with self.subTest(view=xmlid):
                view = self.env.ref(xmlid)
                self.assertEqual(view.type, "pdfForm")
                result = self.env[model].get_views([(view.id, "pdfForm")])
                self.assertEqual(etree.fromstring(result["views"]["pdfForm"]["arch"]).tag, "pdfForm")


@tagged("post_install", "-at_install")
class TestPdfFormModels(TransactionCase):

    def test_check_unlink_removes_view_attachments(self):
        view = self.env.ref("just_pdfform.view_pdf_form")
        Attachment = self.env["ir.attachment"]
        on_view = Attachment.create({
            "name": "t.pdf", "raw": b"%PDF-1.4", "res_model": "ir.ui.view", "res_id": view.id,
        })
        elsewhere = Attachment.create({
            "name": "keep.pdf", "raw": b"%PDF-1.4", "res_model": "res.partner", "res_id": view.id,
        })
        Attachment.checkUnlink(view.id)
        self.assertFalse(on_view.exists())
        self.assertTrue(elsewhere.exists())

    def test_sale_order_my_company(self):
        partner = self.env["res.partner"].create({"name": "Customer"})
        order = self.env["sale.order"].create({"partner_id": partner.id, "saleSigner": "Jane"})
        self.assertEqual(order.myCompany, order.company_id.partner_id)
        self.assertEqual(order.saleSigner, "Jane")
