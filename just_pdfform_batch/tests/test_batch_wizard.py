import json

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestBatchPdfPrintWizard(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Wizard = cls.env["batch.pdf.print.wizard"]
        cls.partners = cls.env["res.partner"].create([{"name": "P1"}, {"name": "P2"}, {"name": "P3"}])
        cls.view = cls.env["ir.ui.view"].create({
            "name": "partner pdf form",
            "model": "res.partner",
            "type": "pdfForm",
            "arch": """<pdfForm>
                <pdfTemplate pdfid="42">partners.pdf</pdfTemplate>
                <field name="name" position="{'page':1}"/>
            </pdfForm>""",
        })

    def _wizard_env(self, model="res.partner", ids=None):
        return self.Wizard.with_context(
            active_model=model, active_ids=self.partners.ids if ids is None else ids
        )

    def test_default_get_and_computes(self):
        wizard = self._wizard_env().create({})
        self.assertEqual(wizard.record_model, "res.partner")
        self.assertEqual(json.loads(wizard.record_ids_json), self.partners.ids)
        self.assertEqual(wizard.record_count, 3)
        self.assertEqual(wizard.view_id, self.view)
        self.assertEqual(wizard.pdf_template_id, 42)
        self.assertEqual(wizard.pdf_template_name, "partners.pdf")

    def test_latest_pdfform_view_is_preferred(self):
        newer = self.view.copy({"name": "newer partner pdf form"})
        wizard = self._wizard_env().create({})
        self.assertEqual(wizard.view_id, newer)

    def test_action_print(self):
        wizard = self._wizard_env().create({})
        action = wizard.action_print()
        self.assertEqual(action["type"], "ir.actions.client")
        self.assertEqual(action["tag"], "batch_pdf_print_action")
        self.assertEqual(action["params"], {
            "record_ids": self.partners.ids,
            "model": "res.partner",
            "view_id": self.view.id,
            "pdf_template_id": 42,
            "pdf_template_name": "partners.pdf",
        })

    def test_view_without_template(self):
        self.view.arch = "<pdfForm><field name='name'/></pdfForm>"
        wizard = self._wizard_env().create({})
        self.assertEqual(wizard.pdf_template_id, 0)
        with self.assertRaises(UserError):
            wizard.action_print()

    def test_errors(self):
        with self.assertRaises(UserError):
            self._wizard_env(ids=[]).create({})
        with self.assertRaises(UserError):
            self.Wizard.with_context(active_ids=self.partners.ids).create({})
        with self.assertRaises(UserError):
            self._wizard_env(model="res.country", ids=[1]).create({})

    def test_generic_action(self):
        action = self.env.ref("just_pdfform_batch.action_batch_pdf_print_wizard_generic")
        self.assertEqual(action.res_model, "batch.pdf.print.wizard")
        self.assertEqual(action.target, "new")
