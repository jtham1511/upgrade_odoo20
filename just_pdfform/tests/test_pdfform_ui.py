import base64

from odoo.tests import HttpCase, tagged
from odoo.tools.misc import file_open

# Polls the DOM until every check holds, then logs the success signal.
# Any console error (template compile error, OWL props error...) fails the test.
WAIT_JS = """
(async () => {
    const deadline = Date.now() + 45000;
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    async function waitFor(check, label) {
        while (true) {
            let res;
            try { res = check(); } catch { res = false; }
            if (res) { return res; }
            if (Date.now() > deadline) { throw new Error("Timeout waiting for " + label); }
            await sleep(200);
        }
    }
    const iframe = await waitFor(() => document.querySelector("iframe.o_sign_pdf_iframe"), "pdf iframe");
    const doc = () => iframe.contentDocument;
    %s
    console.log("test successful");
})().catch((e) => console.error("pdfForm UI check failed: " + e.message));
"""


@tagged("post_install", "-at_install")
class TestPdfFormUi(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with file_open("just_pdfform/data/sales order.pdf", "rb") as f:
            pdf = base64.b64encode(f.read()).decode()
        cls.config = cls.env["pdf.form.config"].create({
            "model_id": cls.env["ir.model"]._get_id("res.partner"),
            "pdf_file": pdf,
            "pdf_filename": "sales order.pdf",
        })
        cls.view = cls.config.view_id
        cls.view.arch = f"""
            <pdfForm>
                <pdfTemplate pdfid="{cls.config.pdf_template_id}">sales order.pdf</pdfTemplate>
                <field name="name" position="{{'page':1,'posX':0.1,'posY':0.1,'width':0.3,'height':0.02,'alignment':'left'}}"/>
                <field name="email" position="{{'page':1,'posX':0.1,'posY':0.2,'width':0.3,'height':0.02,'alignment':'left'}}"/>
                <field name="category_id" widget="many2many_checkboxes_horizontal"
                       position="{{'page':1,'posX':0.1,'posY':0.3,'width':0.6,'height':0.03,'alignment':'left'}}"/>
            </pdfForm>"""
        cls.env["res.partner.category"].create([{"name": "PdfTagA"}, {"name": "PdfTagB"}])
        cls.partner = cls.env["res.partner"].create({"name": "PDF Form Partner", "email": "pdf@example.com"})

    def _action(self, context):
        return self.env["ir.actions.act_window"].create({
            "name": "PDF form test",
            "res_model": "res.partner",
            "view_mode": "pdfForm",
            "view_id": self.view.id,
            "context": repr(context),
        })

    def test_pdfform_fill_mode(self):
        action = self._action({"active_id": self.partner.id, "active_model": "res.partner"})
        checks = """
            await waitFor(() => doc().querySelector(".page .o_field_widget[name='name']"), "name field");
            await waitFor(() => doc().querySelector(".page .o_field_widget[name='email']"), "email field");
            await waitFor(() => doc().querySelector(".page .o_many2many_checkboxes_horizontal input[type='checkbox']"), "tag checkboxes");
            const nameInput = doc().querySelector(".page .o_field_widget[name='name'] input");
            if (nameInput && nameInput.value !== "PDF Form Partner") {
                throw new Error("unexpected name value " + nameInput.value);
            }
        """
        self.browser_js(f"/odoo/action-{action.id}", WAIT_JS % checks, login="admin")

    def test_pdfform_editor_mode(self):
        action = self._action({"active_model": "ir.ui.view", "editor_view": self.view.id})
        checks = """
            await waitFor(() => document.querySelector(".o_sign_template_header_wrapper"), "template top bar");
            await waitFor(() => doc().querySelectorAll(".page .o_sign_sign_item").length === 3, "3 editable fields");
        """
        self.browser_js(f"/odoo/action-{action.id}", WAIT_JS % checks, login="admin")
