from odoo.tests import TransactionCase, new_test_user, tagged

LOOKUP_MODELS = [
    "nkr.partner.region",
    "nkr.partner.block",
    "nkr.partner.lob",
    "nkr.partner.type",
    "nkr.partner.franchisee.code",
]


@tagged("post_install", "-at_install")
class TestNkrContact(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env["res.partner"].create({"name": "NKR Customer", "ref": "C001"})

    def test_display_name_with_ref(self):
        self.assertEqual(self.customer.display_name, "NKR Customer (C001)")
        self.assertEqual(
            self.customer.with_context(hide_partner_ref=True).display_name, "NKR Customer"
        )
        no_ref = self.env["res.partner"].create({"name": "Walk-in"})
        self.assertEqual(no_ref.display_name, "Walk-in")

    def test_display_name_delivery_code(self):
        other = self.env["res.partner"].create({
            "name": "Shop 1", "type": "other", "nkr_delivery_code": "D9", "parent_id": self.customer.id,
        })
        self.assertTrue(other.display_name.startswith("[D9] "), other.display_name)
        # the delivery code only applies to "other" addresses
        invoice = self.env["res.partner"].create({
            "name": "Billing", "type": "invoice", "nkr_delivery_code": "D10", "parent_id": self.customer.id,
        })
        self.assertNotIn("[D10]", invoice.display_name)
        # the name follows changes of the code
        other.nkr_delivery_code = "D11"
        self.assertTrue(other.display_name.startswith("[D11] "), other.display_name)

    def test_display_name_show_address(self):
        self.customer.write({"street": "1 Jalan Ampang", "city": "Kuala Lumpur"})
        name = self.customer.with_context(show_address=True).display_name
        self.assertTrue(name.startswith("NKR Customer (C001)\n"), name)
        self.assertIn("1 Jalan Ampang", name)

    def test_partner_fields(self):
        employee = self.env["hr.employee"].create({"name": "Sales Rep"})
        region = self.env["nkr.partner.region"].create({"name": "Central"})
        self.customer.write({
            "partner_status": "bad_payer",
            "partner_region": region.id,
            "assigned_sales_persion_id": employee.id,
            "misc_code": "M1",
            "attention": "Finance team",
        })
        self.assertEqual(self.customer.partner_region.name, "Central")
        self.assertEqual(self.customer.assigned_sales_persion_id, employee)
        self.assertEqual(self.customer.partner_status, "bad_payer")

    def test_lookup_models_usable_by_internal_users(self):
        user = new_test_user(self.env, login="nkr_contact_user", groups="base.group_user")
        for model in LOOKUP_MODELS:
            with self.subTest(model=model):
                record = self.env[model].with_user(user).create({"name": "X1", "description": "test"})
                self.assertEqual(record.with_user(user).read(["name"])[0]["name"], "X1")
                record.with_user(user).unlink()

    def test_menus_reach_lookup_lists(self):
        for xmlid, model in [
            ("nkr_contacts.nkr_partner_region_menu", "nkr.partner.region"),
            ("nkr_contacts.nkr_partner_block_menu", "nkr.partner.block"),
            ("nkr_contacts.nkr_partner_lob_menu", "nkr.partner.lob"),
            ("nkr_contacts.nkr_partner_type_menu", "nkr.partner.type"),
            ("nkr_contacts.nkr_partner_franchisee_code_menu", "nkr.partner.franchisee.code"),
        ]:
            with self.subTest(menu=xmlid):
                self.assertEqual(self.env.ref(xmlid).action.res_model, model)
        self.assertEqual(
            self.env.ref("nkr_contacts.nkr_partner_franchisee_code_action").name, "Franchisee Code"
        )

    def test_partner_form_fields(self):
        arch = self.env["res.partner"].get_views([(False, "form")])["views"]["form"]["arch"]
        for field in ("misc_code", "nkr_delivery_code", "partner_region", "assigned_sales_persion_id", "attention"):
            self.assertIn(f'name="{field}"', arch)
