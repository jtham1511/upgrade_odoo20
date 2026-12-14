# See LICENSE file for full copyright and licensing details.

from odoo import fields, models
from odoo.exceptions import AccessError


class digitalUsers(models.Model):
    _inherit = "res.users"

    digital_signature = fields.Binary(string="Signature")

    def writeSign(self, vals):
        """Store the digital signature of users.

        Users may set their own signature; changing someone else's requires
        the regular write access on users.
        """
        if "digital_signature" in vals and len(vals) == 1:
            if self != self.env.user and not self.env.su:
                self.check_access("write")
                if not self.env.user.has_group("base.group_erp_manager"):
                    raise AccessError(self.env._("You can only change your own signature."))
            self.sudo().write(vals)
