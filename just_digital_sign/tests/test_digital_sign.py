import base64

from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

# 1x1 transparent PNG
PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
)


@tagged("post_install", "-at_install")
class TestDigitalSign(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(cls.env, login="signer", groups="base.group_user")

    def test_user_can_store_own_signature(self):
        self.user.with_user(self.user).writeSign({"digital_signature": PNG})
        self.assertEqual(self.user.digital_signature.content, base64.b64decode(PNG))

    def test_write_sign_only_accepts_signature(self):
        login = self.user.login
        self.user.with_user(self.user).writeSign({"digital_signature": PNG, "login": "hacked"})
        self.assertFalse(self.user.digital_signature)
        self.assertEqual(self.user.login, login)
        self.user.with_user(self.user).writeSign({"login": "hacked"})
        self.assertEqual(self.user.login, login)

    def test_signature_can_be_cleared(self):
        self.user.writeSign({"digital_signature": PNG})
        self.user.writeSign({"digital_signature": False})
        self.assertFalse(self.user.digital_signature)


@tagged("post_install", "-at_install")
class TestDigitalSignUi(HttpCase):

    def test_signature_widget_on_user_form(self):
        admin = self.env.ref("base.user_admin")
        admin.digital_signature = PNG
        code = """
            (async () => {
                const deadline = Date.now() + 30000;
                const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
                let tab;
                while (!(tab = [...document.querySelectorAll(".o_notebook .nav-link")]
                        .find((el) => el.textContent.trim() === "Preferences"))) {
                    if (Date.now() > deadline) { throw new Error("preferences tab not found"); }
                    await sleep(200);
                }
                tab.click();
                while (!document.querySelector(".o_field_widget[name='digital_signature'] img")) {
                    if (Date.now() > deadline) { throw new Error("signature widget not rendered"); }
                    await sleep(200);
                }
                console.log("test successful");
            })().catch((e) => console.error(e.message));
        """
        self.browser_js(f"/odoo/action-base.action_res_users/{admin.id}", code, login="admin")


@tagged("post_install", "-at_install")
class TestDigitalSignAccess(TransactionCase):

    def test_cannot_sign_for_another_user(self):
        from odoo.exceptions import AccessError
        alice = new_test_user(self.env, login="alice_sign", groups="base.group_user")
        bob = new_test_user(self.env, login="bob_sign", groups="base.group_user")
        with self.assertRaises(AccessError):
            bob.with_user(alice).writeSign({"digital_signature": PNG})
        self.assertFalse(bob.digital_signature)

    def test_admin_can_sign_for_another_user(self):
        bob = new_test_user(self.env, login="bob_sign2", groups="base.group_user")
        admin = self.env.ref("base.user_admin")
        bob.with_user(admin).writeSign({"digital_signature": PNG})
        self.assertTrue(bob.digital_signature)
