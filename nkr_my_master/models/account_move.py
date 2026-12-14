import io
import base64
from io import BytesIO
from PIL import Image
import xlsxwriter
from odoo import api, models, fields
from odoo import tools
import struct


class AccountMove(models.Model):
    _inherit = 'account.move'

    payment_reference = fields.Char(string='Voucher No.')
    invoice_origin = fields.Char(string='PO. No.')
    ref = fields.Char(string='Vendor Invoice No.')
    maintenance_note = fields.Text()
    purchase_order_type_id = fields.Many2one(
        'purchase.order.type',
        string='Order Type',
    )
    sale_coordination_ids = fields.Many2many('res.users', string='Sales Coordination')
    assigned_sales_persion_id = fields.Many2one('hr.employee', string='Assigned Sales Person')
    print_no_signature = fields.Boolean(string='Print No Signature')
    print_no_signature_text = fields.Char(string='Print No Signature Text')
    attention = fields.Text(string='Attn',compute='_compute_attention',store=True)
    partner_ref = fields.Char(
        string="Reference",
        compute="_compute_partner_ref",
        store=True,
    )

    @api.depends("partner_id", "partner_id.ref")
    def _compute_partner_ref(self):
        for rec in self:
            rec.partner_ref = rec.partner_id.ref or ""

    @api.depends('partner_id', 'invoice_source_email', 'partner_id.name')
    def _compute_invoice_partner_display_info(self):
        for move in self:
            vendor_display_name = move.partner_id.name
            if not vendor_display_name:
                if move.invoice_source_email:
                    vendor_display_name = self.env._('@From: %(email)s', email=move.invoice_source_email)
                else:
                    vendor_display_name = self.env._('#Created by: %s', move.sudo().create_uid.name or self.env.user.name)
            move.invoice_partner_display_name = vendor_display_name

    @api.depends('partner_id','partner_id.attention')
    def _compute_attention(self):
        for move in self:
            if move.partner_id and move.partner_id.attention:
                move.attention = move.partner_id.attention

    @api.onchange('print_no_signature')
    def _onchange_print_no_signature(self):
        for rec in self:
            if rec.print_no_signature and not rec.print_no_signature_text:
                rec.print_no_signature_text = "Computer Generated Copy. No Signature Required"

    @api.constrains('fiscal_position_id')
    def _force_fiscal_position_misc(self):
        for rec in self:
            # Force apply fiscal position when state change / fiscal_position_id get changed
            for line in rec.line_ids:
                line.account_id = rec.fiscal_position_id.map_account(line.account_id).id

    def action_export_to_excel(self):
        for invoice in self:
            output = io.BytesIO()
            workbook = xlsxwriter.Workbook(output, {'in_memory': True})
            worksheet = workbook.add_worksheet('Invoice')

            worksheet.set_column('A:A', 18)
            worksheet.set_column('B:B', 17)
            worksheet.set_column('C:C', 30)  # Description
            worksheet.set_column('D:D', 20)  # Description (merged with C)
            worksheet.set_column('E:E', 12)
            worksheet.set_column('F:F', 12)
            worksheet.set_column('G:G', 14)
            worksheet.set_column('H:J', 12)

            bold = workbook.add_format({
                'bold': True,
                'align': 'center',
                'valign': 'vcenter',
            })
            currency_format = workbook.add_format({
                'num_format': 'RM#,##0.00',
                'align': 'right',
                'valign': 'top',
            })

            header_height = 125
            lines = invoice.invoice_line_ids.sorted(
                key=lambda l: (-l.sequence, l.date, l.move_name, -l.id),
                reverse=True,
            )
            display_discount = any(l.discount for l in lines)

            # Current column widths (must match set_column above)
            #              A   B   C   D   E   F   G   H   I
            col_widths = [18, 14, 30, 20, 12, 12, 14, 12, 12]
            if display_discount:
                col_widths.append(12)  # J

            last_col = len(col_widths) - 1  # I=8, J=9
            new_total_width = sum(col_widths)

            # Old layout totals (before C/D were widened)
            # old: A:C=15*3, D=12, E=12, F=10, G=15, H:I=12*2  (+ J if discount)
            old_total_width = 130 if display_discount else 118

            # Scales that previously looked correct
            base_x_scale = 1.2 if display_discount else 1.1
            base_y_scale = 0.9

            # Widen header in proportion to the new sheet width
            x_scale = base_x_scale * (new_total_width / float(old_total_width))
            y_scale = base_y_scale

            worksheet.set_row(0, header_height)
            worksheet.merge_range(
                0, 0, 0, last_col, "",
                workbook.add_format({
                    "border": 0,
                    "align": "center",
                    "valign": "vcenter",
                }),
            )

            if invoice.company_id.full_header_img:
                # Odoo 20 reads binary fields as BinaryValue objects (raw bytes in .content)
                image_bytes = invoice.company_id.full_header_img.content
                worksheet.insert_image(
                    0, 0,
                    "header.png",
                    {
                        "image_data": BytesIO(image_bytes),
                        "x_scale": x_scale,
                        "y_scale": y_scale,
                        "x_offset": 0,
                        "y_offset": 0,
                        "object_position": 2,  # move with cells, do not auto-shrink
                    },
                )


            move = invoice
            print_with_payments = invoice.env.context.get("print_with_payments", False)
            title = ""
            if move.move_type == 'out_invoice':
                if move.state == 'posted':
                    if print_with_payments:
                        title = "Proforma Invoice"
                    elif move.journal_id.name == "Debit Note":
                        title = "Debit Note"
                    else:
                        title = "Invoice"

                elif move.state == 'draft':
                    if print_with_payments:
                        title = "Draft Proforma Invoice"
                    elif move.journal_id.name == "Debit Note":
                        title = "Draft Debit Note"
                    else:
                        title = "Draft Invoice"

                elif move.state == 'cancel':
                    if move.journal_id.name == "Debit Note":
                        title = "Cancelled Debit Note"
                    else:
                        title = "Cancelled Invoice"

            elif move.move_type == 'out_refund':
                if move.state == 'posted':
                    if move.payment_state == 'paid':
                        title = "Refund Note"
                    else:
                        title = "Credit Note"
                elif move.state == 'draft':
                    title = "Draft Credit Note"
                elif move.state == 'cancel':
                    title = "Cancelled Credit Note"

            elif move.move_type == 'in_refund':
                title = "Vendor Credit Note"

            elif move.move_type == 'in_invoice':
                if (
                        move.partner_id.country_id == move.company_id.country_id
                        and not move.l10n_my_edi_external_uuid
                ):
                    title = "Vendor Bill"
                elif (
                        move.partner_id.country_id != move.company_id.country_id
                        and move.l10n_my_edi_external_uuid
                ):
                    title = "Self-Billed Invoice"
                else:
                    title = "Vendor Bill"

            invoice_heading = title
            if move.name and move.name != "/":
                invoice_heading += " " + move.name

            invoice_title_format = workbook.add_format({
                "font_name": "Arial",
                "font_size": 16,
                "bold": False,
                "align": "center",
                "valign": "vcenter",
            })

            worksheet.set_row(2, 28)

            if display_discount:
                worksheet.merge_range(
                    2, 6,
                    2, 9,
                    invoice_heading,
                    invoice_title_format,
                )
            else:
                worksheet.merge_range(
                    2, 5,
                    2, 8,
                    invoice_heading,
                    invoice_title_format,
                )

            bill_title_fmt = workbook.add_format({
                'bold': True,
                'font_size': 11,
                'align': 'left',
                'valign': 'top',
            })

            bill_fmt = workbook.add_format({
                'font_size': 10,
                'align': 'left',
                'valign': 'top',
                'bold': True,
            })

            label_fmt = workbook.add_format({
                'bold': True,
                'font_size': 10,
                'align': 'left',
            })

            row = 4

            partner = invoice.partner_id

            worksheet.merge_range(row, 0, row, 3, "Bill To :", bill_title_fmt)
            row += 1

            if partner.ref:
                worksheet.merge_range(row, 0, row, 3, partner.ref, bill_fmt)
                row += 1

            worksheet.merge_range(row, 0, row, 3, partner.name or "", bill_fmt)
            row += 1

            if partner.street:
                worksheet.merge_range(row, 0, row, 3, partner.street, bill_fmt)
                row += 1

            address = ", ".join(filter(None, [
                partner.street2,
                partner.city,
                partner.state_id.name if partner.state_id else "",
                partner.zip,
            ]))

            if address:
                worksheet.merge_range(row, 0, row, 3, address, bill_fmt)
                row += 1

            if partner.country_id:
                worksheet.merge_range(row, 0, row, 3, partner.country_id.name, bill_fmt)
                row += 1

            if partner.phone:
                worksheet.write(row, 0, "Tel. :", label_fmt)
                worksheet.merge_range(row, 1, row, 3, partner.phone, bill_fmt)
                row += 1

            if partner.email:
                worksheet.write(row, 0, "Email :", label_fmt)
                worksheet.merge_range(row, 1, row, 3, partner.email, bill_fmt)
                row += 1

            if invoice.attention:
                worksheet.write(row, 0, "Attn. :", label_fmt)
                worksheet.merge_range(row, 1, row, 3, invoice.attention, bill_fmt)
                row += 1

            info_label_fmt = workbook.add_format({
                'bold': True,
                'font_size': 10,
                'align': 'left',
                'valign': 'top',
            })

            info_fmt = workbook.add_format({
                'font_size': 10,
                'align': 'left',
                'valign': 'top',
            })

            date_fmt = workbook.add_format({
                'font_size': 10,
                'num_format': 'dd/mm/yyyy',
                'align': 'left',
            })

            info_row = 4

            if invoice.invoice_date:
                worksheet.merge_range(info_row, 5,info_row, 6, "Invoice Date :", info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9, invoice.invoice_date, date_fmt)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8, invoice.invoice_date, date_fmt)
                info_row += 1

            if invoice.invoice_date_due:
                worksheet.merge_range(info_row, 5,info_row, 6, "Due Date :", info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9, invoice.invoice_date_due, date_fmt)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8, invoice.invoice_date_due, date_fmt)
                info_row += 1

            if invoice.stock_move_id and invoice.stock_move_id.date:
                worksheet.merge_range(info_row, 5,info_row, 6, "Delivery Date :", info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9, invoice.stock_move_id.date.date(), date_fmt)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8, invoice.stock_move_id.date.date(), date_fmt)
                info_row += 1

            if invoice.invoice_origin:
                label = (
                    "Sales Order :"
                    if invoice.journal_id.name in ("Debit Note :", "Customer Invoices :")
                    else "Source :"
                )
                worksheet.merge_range(info_row, 5,info_row, 6, label, info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9, invoice.invoice_origin, info_fmt)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8, invoice.invoice_origin, info_fmt)
                info_row += 1

            if invoice.sale_type_id or invoice.purchase_order_type_id:
                order_type = (
                    invoice.sale_type_id.name
                    if invoice.sale_type_id
                    else invoice.purchase_order_type_id.name
                )
                worksheet.merge_range(info_row, 5, info_row, 6, "Order Type :", info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9,invoice.sale_type_id.name if invoice.sale_type_id else invoice.purchase_order_type_id.name,info_fmt,)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8,invoice.sale_type_id.name if invoice.sale_type_id else invoice.purchase_order_type_id.name,info_fmt,)
                info_row += 1

            if invoice.ref:
                worksheet.merge_range(info_row, 5,info_row, 6,"Customer Ref :", info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9, invoice.ref, info_fmt)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8, invoice.ref, info_fmt)
                info_row += 1

            if invoice.assigned_sales_persion_id:
                worksheet.merge_range(info_row, 5,info_row, 6,"Assigned Sales Person :", info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9, invoice.assigned_sales_persion_id.name, info_fmt)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8, invoice.assigned_sales_persion_id.name, info_fmt)
                info_row += 1

            if invoice.sale_coordination_ids:
                coordinators = ", ".join(invoice.sale_coordination_ids.mapped("name"))

                worksheet.merge_range(info_row, 5,info_row, 6, "Coordinators :", info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9, coordinators, info_fmt)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8, coordinators, info_fmt)
                info_row += 1

            if invoice.invoice_payment_term_id:
                worksheet.merge_range(info_row, 5,info_row, 6, "Payment Term :", info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9, invoice.invoice_payment_term_id.name, info_fmt)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8, invoice.invoice_payment_term_id.name, info_fmt)
                info_row += 1

            if invoice.invoice_line_ids and invoice.invoice_line_ids[0].sale_line_ids:
                so = self.env["sale.order"].search(
                    [("name", "=", invoice.invoice_origin)],
                    limit=1,
                )

                picking = so.picking_ids.filtered(
                    lambda p: p.state == "done"
                              and p.date_done
                              and p.date_done <= invoice.create_date
                ).sorted(key=lambda p: p.date_done, reverse=True)[:1]

                if picking:
                    worksheet.merge_range(info_row, 5,info_row, 6, "DO Number:", info_label_fmt)
                    if display_discount:
                        worksheet.merge_range(info_row, 7,info_row, 9, picking.name, info_fmt)
                    else:
                        worksheet.merge_range(info_row, 7,info_row, 8, picking.name, info_fmt)
                    info_row += 1

            project = invoice.invoice_line_ids.mapped("sale_line_ids").mapped("order_id").mapped("project_id")

            if project:
                worksheet.merge_range(info_row, 5,info_row, 6, "Project.Ref.No :", info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9, project[0].name, info_fmt)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8, project[0].name, info_fmt)
                info_row += 1

            if invoice.maintenance_note:
                worksheet.merge_range(info_row, 5,info_row, 6, "Maintenance No :", info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9, invoice.maintenance_note, info_fmt)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8, invoice.maintenance_note, info_fmt)
                info_row += 1

            if invoice.company_id.sales_tax_reg_no:
                worksheet.merge_range(info_row, 5,info_row, 6, "Sales Tax Reg. No. :", info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9, invoice.company_id.sales_tax_reg_no or "NA", info_fmt)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8, invoice.company_id.sales_tax_reg_no or "NA", info_fmt)
                info_row += 1

            if invoice.company_id.sst_registration_number:
                worksheet.merge_range(info_row, 5,info_row, 6, "Service Tax Reg. No. :", info_label_fmt)
                if display_discount:
                    worksheet.merge_range(info_row, 7,info_row, 9, invoice.company_id.sst_registration_number, info_fmt)
                else:
                    worksheet.merge_range(info_row, 7,info_row, 8, invoice.company_id.sst_registration_number, info_fmt)
                info_row += 1

            child = invoice.partner_shipping_id.child_ids.filtered(lambda p: p.type == 'delivery')
            delivery_partner = child[0] if child else invoice.partner_shipping_id

            row += 1

            worksheet.merge_range(row, 0, row, 3, "Delivered To :", bill_title_fmt)
            row += 1

            if delivery_partner:
                worksheet.merge_range(row, 0, row, 3, delivery_partner.name or "", bill_fmt)
                row += 1

                if delivery_partner.street:
                    worksheet.merge_range(row, 0, row, 3, delivery_partner.street, bill_fmt)
                    row += 1

                address = ", ".join(filter(None, [
                    delivery_partner.street2,
                    delivery_partner.city,
                    delivery_partner.state_id.name if delivery_partner.state_id else "",
                    delivery_partner.zip,
                ]))

                if address:
                    worksheet.merge_range(row, 0, row, 3, address, bill_fmt)
                    row += 1

                if delivery_partner.country_id:
                    worksheet.merge_range(
                        row,
                        0,
                        row,
                        3,
                        delivery_partner.country_id.name,
                        bill_fmt,
                    )
                    row += 1

                if delivery_partner.phone:
                    worksheet.write(row, 0, "Tel. :", label_fmt)
                    worksheet.merge_range(row, 1, row, 3, delivery_partner.phone, bill_fmt)
                    row += 1

                if delivery_partner.email:
                    worksheet.write(row, 0, "Email :", label_fmt)
                    worksheet.merge_range(row, 1, row, 3, delivery_partner.email, bill_fmt)
                    row += 1

            # ------------------------------------------------------------------
            # Invoice lines — long Description fully visible
            # ------------------------------------------------------------------
            def _row_height_for_text(text, col_width_chars=45, font_pt=11, min_pt=18, max_pt=409):
                """
                Compute Excel row height so wrapped/merged description is fully visible.
                Excel does NOT autofit merged cells — height must be set explicitly.
                col_width_chars ≈ sum of merged column widths (C+D).
                """
                text = tools.html2plaintext(text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
                if not text:
                    return min_pt

                # Slightly under-estimate chars/line so height errs on the safe side
                chars_per_line = max(10, int(col_width_chars * 0.85))
                line_pt = font_pt + 4  # line spacing

                total_lines = 0
                for part in text.split("\n"):
                    length = len(part) if part else 1
                    total_lines += max(1, (length + chars_per_line - 1) // chars_per_line)

                height = total_lines * line_pt + 6  # padding
                return min(max_pt, max(min_pt, height))

            row += 1
            description_format = workbook.add_format({
                'text_wrap': True,
                'valign': 'vcenter',
            })
            line_desc_format = workbook.add_format({
                'text_wrap': True,
                'valign': 'top',
                'align': 'left',
            })
            right_align = workbook.add_format({
                'align': 'right',
                'valign': 'top',
            })
            center_align = workbook.add_format({
                'align': 'center',
                'valign': 'top',
            })

            section_end_col = 8 if display_discount else 7

            worksheet.write(row, 0, "No.")
            worksheet.write(row, 1, "Item No")
            worksheet.merge_range(row, 2, row, 3, "Description", description_format)
            worksheet.write(row, 4, "Quantity", right_align)
            worksheet.write(row, 5, "Unit Price", right_align)
            if display_discount:
                worksheet.write(row, 6, "DISC.%", right_align)
                worksheet.write(row, 7, "Tax Amount", right_align)
                worksheet.write(row, 8, "Tax %", right_align)
                worksheet.write(row, 9, "Amount", right_align)
            else:
                worksheet.write(row, 6, "Tax Amount", right_align)
                worksheet.write(row, 7, "Tax %", right_align)
                worksheet.write(row, 8, "Amount", right_align)

            section_format = workbook.add_format({
                'bold': True,
                'bg_color': '#D9D9D9',
                'align': 'left',
                'valign': 'top',
                'border': 1,
                'text_wrap': True,
            })
            note_format = workbook.add_format({
                'italic': True,
                'align': 'left',
                'valign': 'top',
                'border': 1,
                'text_wrap': True,
            })

            # Merged C(30)+D(20) ≈ 50 Excel width units
            DESC_COL_WIDTH = 50

            row += 1
            product_counter = 0

            for line in lines:
                if line.display_type == 'line_section':
                    text = line.name or ""
                    worksheet.merge_range(row, 0, row, section_end_col, text, section_format)
                    worksheet.set_row(row, _row_height_for_text(text, col_width_chars=100))
                    row += 1
                    continue

                if line.display_type == 'line_note':
                    text = line.name or ""
                    worksheet.merge_range(row, 0, row, section_end_col, text, note_format)
                    worksheet.set_row(row, _row_height_for_text(text, col_width_chars=100))
                    row += 1
                    continue

                product_counter += 1
                line_col = 0

                worksheet.write(row, line_col, product_counter, center_align)
                line_col += 1

                worksheet.write(
                    row, line_col, line.product_id.default_code or "", center_align
                )
                line_col += 1

                raw_name = line.name or ""
                if "] " in raw_name:
                    raw_name = raw_name.partition("] ")[2]
                raw_name = tools.html2plaintext(raw_name).replace("\r\n", "\n").replace("\r", "\n")

                worksheet.merge_range(
                    row, line_col, row, line_col + 1,
                    raw_name,
                    line_desc_format,
                )
                line_col += 2

                worksheet.write(row, line_col, line.quantity, right_align)
                line_col += 1

                worksheet.write(row, line_col, line.price_unit, currency_format)
                line_col += 1

                if display_discount:
                    worksheet.write(row, line_col, line.discount, right_align)
                    line_col += 1

                worksheet.write(
                    row, line_col,
                    line.l10n_gcc_invoice_tax_amount or 0.0,
                    currency_format,
                )
                line_col += 1

                worksheet.write(
                    row, line_col,
                    ", ".join(line.tax_ids.mapped("name")) or "",
                    right_align,
                )
                line_col += 1

                worksheet.write(
                    row, line_col,
                    f"{invoice.currency_id.name} {line.price_subtotal:,.2f}",
                    currency_format,
                )

                # Auto row height from this line's description length
                worksheet.set_row(
                    row,
                    _row_height_for_text(raw_name, col_width_chars=DESC_COL_WIDTH),
                )
                row += 1

            label_fmt = workbook.add_format({'align': 'left'})
            amount_fmt = workbook.add_format({
                'align': 'right',
                'num_format': '#,##0.00',
            })

            subtotal_label_fmt = workbook.add_format({
                'align': 'left',
                'top': 1,
            })

            subtotal_amount_fmt = workbook.add_format({
                'align': 'right',
                'top': 1,
                'num_format': '#,##0.00',
            })

            total_label_fmt = workbook.add_format({
                'bold': True,
                'top': 1,
            })

            total_amount_fmt = workbook.add_format({
                'bold': True,
                'align': 'right',
                'top': 1,
                'num_format': '#,##0.00',
            })
            italic_fmt = workbook.add_format({'italic': True})
            payment_amount_fmt = workbook.add_format({
                'align': 'right',
                'num_format': '#,##0.00',
            })
            bold_fmt = workbook.add_format({'bold': True})
            bold_amount_fmt = workbook.add_format({
                'bold': True,
                'align': 'right',
                'num_format': '#,##0.00',
            })
            row += 1
            left_row = row
            right_row = row
            tax_totals = invoice.tax_totals or {}
            if tax_totals:
                same_tax_base = tax_totals.get("same_tax_base", False)

                for subtotal in tax_totals.get("subtotals", []):

                    worksheet.merge_range(right_row, 6,right_row, 7,subtotal.get("name", ""),subtotal_label_fmt,)
                    if display_discount:
                        worksheet.merge_range(right_row, 8, right_row, 9, f"{invoice.currency_id.name} {subtotal.get('base_amount_currency', 0.0):,.2f}", subtotal_amount_fmt)
                    else:
                        worksheet.write(right_row, 8, f"{invoice.currency_id.name} {subtotal.get('base_amount_currency', 0.0):,.2f}", subtotal_amount_fmt)
                    right_row += 1

                    for tax_group in subtotal.get("tax_groups", []):

                        display_base = tax_group.get("display_base_amount_currency")

                        if same_tax_base or display_base is False:
                            worksheet.merge_range(right_row, 6, right_row, 7, f"{tax_group.get('group_name', '')} ({invoice.currency_id.name})", label_fmt)
                        else:
                            text = "%s on %s %s" % (
                                tax_group.get("group_name", ""),
                                invoice.currency_id.name,
                                "{:,.2f}".format(display_base or 0.0),
                            )
                            worksheet.merge_range(right_row,6,right_row,7,text,label_fmt,)
                        if display_discount:
                            worksheet.merge_range(right_row, 8, right_row, 9, f"{invoice.currency_id.name} {tax_group.get('tax_amount_currency', 0.0):,.2f}", amount_fmt)
                        else:
                            worksheet.write(right_row, 8, f"{invoice.currency_id.name} {tax_group.get('tax_amount_currency', 0.0):,.2f}", amount_fmt)
                        right_row += 1

                if "cash_rounding_base_amount_currency" in tax_totals:
                    worksheet.merge_range(right_row,6,right_row,7,"Rounding",label_fmt,)
                    if display_discount:
                        worksheet.merge_range(right_row, 8, right_row, 9, f"{invoice.currency_id.name} {tax_totals.get('cash_rounding_base_amount_currency', 0.0):,.2f}", amount_fmt)
                    else:
                        worksheet.write(right_row, 8, f"{invoice.currency_id.name} {tax_totals.get('cash_rounding_base_amount_currency', 0.0):,.2f}", amount_fmt)
                    right_row += 1

                worksheet.merge_range(right_row,6,right_row,7,"Total",total_label_fmt,)
                if display_discount:
                    worksheet.merge_range(right_row, 8, right_row, 9, f"{invoice.currency_id.name} {tax_totals.get('total_amount_currency', 0.0):,.2f}", total_amount_fmt)
                else:
                    worksheet.write(right_row, 8, f"{invoice.currency_id.name} {tax_totals.get('total_amount_currency', 0.0):,.2f}", total_amount_fmt)

                right_row += 1

            if print_with_payments:
                if invoice.payment_state != "invoicing_legacy":
                    widget = invoice.sudo().invoice_payments_widget or {}
                    payments_vals = widget.get("content", [])

                    for payment in payments_vals:
                        if payment.get("is_exchange") == 0:
                            worksheet.merge_range(right_row,6,right_row,7,"Paid on %s" % payment.get("date", ""),italic_fmt,)
                            if display_discount:
                                worksheet.merge_range(right_row, 8, right_row, 9, f"{invoice.currency_id.name} {payment.get('amount', 0.0):,.2f}", payment_amount_fmt)
                            else:
                                worksheet.write(right_row, 8, f"{invoice.currency_id.name} {payment.get('amount', 0.0):,.2f}", payment_amount_fmt)
                            right_row += 1

                    if payments_vals:
                        worksheet.merge_range(right_row,6,right_row,7,"Amount Due",bold_fmt,)
                        if display_discount:
                            worksheet.merge_range(right_row, 8, right_row, 9, f"{invoice.currency_id.name} {invoice.amount_residual:,.2f}", bold_amount_fmt)
                        else:
                            worksheet.write(right_row, 8, f"{invoice.currency_id.name} {invoice.amount_residual:,.2f}", bold_amount_fmt)
                        right_row += 1
            if invoice.tax_totals and invoice.tax_totals.get("display_in_company_currency"):

                tax_totals = invoice.tax_totals
                same_tax_base = tax_totals.get("same_tax_base", False)

                right_row += 1

                company_title_fmt = workbook.add_format({
                    "bold": True,
                    "right": 1,
                    "top": 1,
                    "left": 1,
                    "align": "left",
                })

                company_label_fmt = workbook.add_format({
                    "left": 1,
                    "align": "left",
                })

                company_amount_fmt = workbook.add_format({
                    "right": 1,
                    "align": "right",
                    "num_format": "#,##0.00",
                })

                company_total_label_fmt = workbook.add_format({
                    "bold": True,
                    "bottom": 1,
                    "left": 1,
                    "align": "left",
                })

                company_total_amount_fmt = workbook.add_format({
                    "right": 1,
                    "bottom": 1,
                    "align": "right",
                    "num_format": "#,##0.00",
                })
                if display_discount:
                    worksheet.merge_range(right_row, 6, right_row, 9, f"Taxes {invoice.company_currency_id.name}", company_title_fmt)
                else:
                    worksheet.merge_range(right_row, 6, right_row, 8, f"Taxes ({invoice.company_currency_id.name})", company_title_fmt)

                right_row += 1

                for subtotal in tax_totals.get("subtotals", []):

                    worksheet.merge_range(right_row,6,right_row,7,subtotal.get("name", ""),company_label_fmt,)
                    if display_discount:
                        worksheet.merge_range(right_row, 8, right_row, 9, f"{invoice.company_currency_id.name} {subtotal.get('base_amount', 0.0):,.2f}", company_amount_fmt)
                    else:
                        worksheet.write(right_row, 8, f"{invoice.company_currency_id.name} {subtotal.get('base_amount', 0.0):,.2f}", company_amount_fmt)

                    right_row += 1

                    for tax_group in subtotal.get("tax_groups", []):

                        display_base = tax_group.get("display_base_amount")

                        if same_tax_base or display_base is None:
                            worksheet.merge_range(right_row, 6, right_row, 7, f"{tax_group.get('group_name', '')} ({invoice.company_currency_id.name})", company_label_fmt)
                        else:
                            text = "%s on %s %s" % (
                                tax_group.get("group_name", ""),
                                invoice.company_currency_id.name,
                                "{:,.2f}".format(display_base),
                            )

                            worksheet.merge_range(right_row,6,right_row,7,text,company_label_fmt,)
                        if display_discount:
                            worksheet.merge_range(right_row, 8, right_row, 9, f"{invoice.company_currency_id.name} {tax_group.get('tax_amount', 0.0):,.2f}", company_amount_fmt)
                        else:
                            worksheet.write(right_row, 8, f"{invoice.company_currency_id.name} {tax_group.get('tax_amount', 0.0):,.2f}", company_amount_fmt)

                        right_row += 1

                worksheet.merge_range(right_row,6,right_row,7,"Total",company_total_label_fmt,)
                if display_discount:
                    worksheet.merge_range(right_row, 8, right_row, 9, f"{invoice.company_currency_id.name} {tax_totals.get('total_amount', 0.0):,.2f}", company_total_amount_fmt)
                else:
                    worksheet.write(right_row, 8,f"{invoice.company_currency_id.name} {tax_totals.get('total_amount', 0.0):,.2f}",company_total_amount_fmt)
                right_row += 1

            row = max(left_row, right_row)

            payment_text_fmt = workbook.add_format({
                'align': 'left',
                'valign': 'top',
            })

            payment_italic_fmt = workbook.add_format({
                'italic': True,
                'font_color': '#666666',
                'align': 'left',
                'valign': 'top',
                'text_wrap': True,
            })

            payment_term_details = invoice.payment_term_details or []

            if (
                    invoice.invoice_payment_term_id
                    and invoice.invoice_payment_term_id.display_on_invoice
                    and payment_term_details
            ):

                if invoice._is_eligible_for_early_payment_discount(
                        invoice.currency_id,
                        invoice.invoice_date,
                ):
                    amount = invoice.invoice_payment_term_id._get_amount_due_after_discount(
                        invoice.amount_total,
                        invoice.amount_tax,
                    )

                    last_date = invoice.invoice_payment_term_id._get_last_discount_date_formatted(
                        invoice.invoice_date
                    )

                    worksheet.merge_range(left_row,0,left_row,3,"%.2f due if paid before %s" % (amount, last_date),payment_text_fmt,)

                    left_row += 1

                if len(payment_term_details) > 1:
                    for index, term in enumerate(payment_term_details, start=1):
                        text = "%s - Installment of %s due on %s" % (
                            index,
                            "{:,.2f}".format(term.get("amount", 0.0)),
                            term.get("date", ""),
                        )

                        worksheet.merge_range(left_row,0,left_row,3,text,payment_text_fmt,)

                        left_row += 2

            # ------------------------------------------------------------------
            # QR codes — caption on row N, image from N+1 (no overlap)
            # ------------------------------------------------------------------
            def _insert_scaled_qr(qr_b64, image_name, caption_text):
                """QR and caption share the same starting row; QR stays in column A."""
                nonlocal left_row
                qr_bytes = base64.b64decode(qr_b64)

                qr_start = left_row + 1  # same row as "Scan this QR Code..."
                qr_end = qr_start + 4  # A: qr_start .. qr_start+4

                # Caption aligned to top of QR block
                worksheet.merge_range(
                    qr_start, 1, qr_start + 3, 2,
                    caption_text,
                    payment_italic_fmt,
                )

                worksheet.merge_range(
                    qr_start, 0, qr_end, 0, "",
                    workbook.add_format({'valign': 'top'}),
                )

                # Fit inside column A so it does not cover caption text
                target_height_px = 90
                img = Image.open(io.BytesIO(qr_bytes))
                scale = min(target_height_px / float(img.height), 1.0)
                col_a_width_px = 120
                if img.width * scale > col_a_width_px:
                    scale = col_a_width_px / float(img.width)

                worksheet.insert_image(
                    qr_start, 0, image_name,  # SAME row as caption
                    {
                        "image_data": io.BytesIO(qr_bytes),
                        "x_scale": scale,
                        "y_scale": scale,
                        "x_offset": 2,
                        "y_offset": 1,
                        "object_position": 2,
                    },
                )
                left_row = qr_end + 1

            show_qr = invoice.display_qr_code and invoice.amount_residual > 0
            if show_qr:
                qr_code_url = invoice._generate_qr_code(silent_errors=True)
                if qr_code_url:
                    _insert_scaled_qr(
                        qr_code_url.split(",")[1],
                        "payment_qr.png",
                        "Scan this QR Code with\nyour banking application",
                    )

            if invoice.l10n_my_edi_external_uuid:
                qr_code_url = invoice._generate_myinvois_qr_code()
                if qr_code_url:
                    _insert_scaled_qr(
                        qr_code_url.split(",")[1],
                        "myinvois_qr.png",
                        "Scan this QR Code to\naccess your invoice",
                    )

            row = max(row, left_row) + 1

            if invoice.narration:
                narration_fmt = workbook.add_format({
                    'font_color': '#6C757D',
                    'text_wrap': True,
                    'valign': 'top',
                    'align': 'left',
                })
                narration_text = tools.html2plaintext(invoice.narration).strip()
                end_col = 9 if display_discount else 8
                worksheet.merge_range(row, 0, row, end_col, narration_text, narration_fmt)
                worksheet.set_row(row, worksheet.set_row(row, _row_height_for_text(narration_text, col_width_chars=90)))

                row += 1

            words_title_fmt = workbook.add_format({
                'bold': True,
                'align': 'left',
                'valign': 'top',
            })

            words_fmt = workbook.add_format({
                'font_color': '#666666',
                'text_wrap': True,
                'align': 'left',
                'valign': 'top',
            })

            sign_company_fmt = workbook.add_format({
                'align': 'center',
                'bold': True,
            })

            sign_line_fmt = workbook.add_format({
                'align': 'center',
                'top': 2,  # Top border like signature line
                'bold': True,
            })

            signature_text_fmt = workbook.add_format({
                'align': 'left',
            })

            start_row = row

            left_row = start_row

            if invoice.company_id.display_invoice_amount_total_words:
                amount_words = (
                        invoice.currency_id.amount_to_text(invoice.amount_total)
                        .split(invoice.currency_id.currency_unit_label)[0]
                        .strip()
                        + " only."
                )
                worksheet.merge_range(
                    left_row, 0, left_row, 4,
                    "Total amount in words:",
                    words_title_fmt,
                )
                left_row += 1
                words_text = "%s : %s" % (invoice.currency_id.full_name, amount_words)
                worksheet.merge_range(left_row, 0, left_row, 4, words_text, words_fmt)
                worksheet.set_row(
                    left_row,
                    _row_height_for_text(words_text, col_width_chars=50),
                )
                left_row += 2

            right_row = start_row
            if invoice.print_no_signature:
                worksheet.merge_range(right_row,6,right_row,8,invoice.print_no_signature_text or "",signature_text_fmt,)
                right_row += 4
            else:
                if display_discount:
                    worksheet.merge_range(right_row,6,right_row,9,invoice.company_id.name or "",sign_company_fmt,)
                else:
                    worksheet.merge_range(right_row,6,right_row,8,invoice.company_id.name or "",sign_company_fmt,)

                right_row += 4

                if display_discount:
                    worksheet.merge_range(right_row,6,right_row,9,"AUTHORISED SIGNATORY",sign_line_fmt,)
                else:
                    worksheet.merge_range(right_row,6,right_row,8,"AUTHORISED SIGNATORY",sign_line_fmt,)

                right_row += 4

            row = max(left_row, right_row)

            footer_fmt = workbook.add_format({
                'font_size': 9,
                'align': 'left',
                'valign': 'top',
                'text_wrap': True,
            })

            bank_fmt = workbook.add_format({
                'bold': True,
                'font_size': 10,
                'align': 'left',
            })
            border_fmt = workbook.add_format({'top': 2})

            if display_discount:
                worksheet.merge_range(row, 0, row, 9, "", border_fmt)
            else:
                worksheet.merge_range(row, 0, row, 8, "", border_fmt)
            row += 1

            if invoice.company_id.report_footer:
                footer_text = tools.html2plaintext(
                    invoice.company_id.report_footer
                ).strip()

                worksheet.merge_range(row,0,row + 2,5,footer_text,footer_fmt,)

                row += 3

            if not print_with_payments:

                bank_text = ""

                if invoice.company_id.name == "NKR Continental (M) Sdn. Bhd.":
                    bank_text = "MayBank: 5-12156-00261-2"

                elif invoice.company_id.name == "NKR Continental Manufacturing Sdn Bhd":
                    bank_text = "MayBank: 0121-5630-9135"

                if bank_text:
                    if display_discount:
                        worksheet.merge_range(row,0,row,9,bank_text,bank_fmt,)
                    else:
                        worksheet.merge_range(row,0,row,8,bank_text,bank_fmt,)
                    row += 1

            worksheet.set_footer("&L%s&RPage &P / &N" % (invoice.name or ""))

            workbook.close()
            output.seek(0)

            # Attach the file
            attachment = self.env['ir.attachment'].create({
                'name': f"{invoice.name}.xlsx",
                'type': 'binary',
                'raw': output.getvalue(),
                'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                'res_model': 'account.move',
                'res_id': invoice.id,
            })

            return {
                'type': 'ir.actions.act_url',
                'url': f'/web/content/{attachment.id}?download=true',
                'target': 'self',
            }

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    hs_code = fields.Char(string="HS Code")
    margin = fields.Float("Margin")
    margin_percent = fields.Float("Margin (%)")
    purchase_price = fields.Float(string="Cost")
    discount_amount = fields.Monetary(
        string="Discount Amount",
        currency_field='currency_id',
        compute='_compute_discount_amount',
        store=True,
        readonly=True,
    )
    partner_ref = fields.Char(
        string="Reference",
        compute="_compute_partner_ref",
        store=True,
    )
    partner_name = fields.Char(
        string="Partner name",
        compute="_compute_partner_name",
        store=True,
    )

    @api.depends("partner_id", "partner_id.ref")
    def _compute_partner_ref(self):
        for rec in self:
            rec.partner_ref = rec.partner_id.ref or ""

    @api.depends("partner_id", "partner_id.name")
    def _compute_partner_name(self):
        for rec in self:
            rec.partner_name = rec.partner_id.name or ""

    @api.depends('price_unit', 'discount', 'quantity')
    def _compute_discount_amount(self):
        """Calculate discount amount automatically on every invoice line"""
        for line in self:
            qty = line.quantity or 0.0
            line.discount_amount = (line.price_unit * qty * (line.discount or 0.0)) / 100.0


class AccountPayment(models.Model):
    _inherit = "account.payment"

    @api.depends('move_id.name', 'state')
    def _compute_name(self):
        for payment in self:
            name = payment.name or '/'
            if payment.journal_id.type != 'bank':
                payment.name = (
                    payment.move_id.name
                    or self.env['ir.sequence'].with_company(payment.company_id).next_by_code(
                        'account.payment',
                        sequence_date=payment.date,
                    )
                )
            if name != '/':
                name = payment.name
            elif payment.payment_type == 'outbound':
                name = (
                        self.env['ir.sequence']
                        .with_company(payment.company_id)
                        .next_by_code('nkr.vendor.payment')
                        or self.env._('Draft')
                )
            else:
                name = (
                        self.env['ir.sequence']
                        .with_company(payment.company_id)
                        .next_by_code('nkr.customer.payment')
                        or self.env._('Draft'))
            payment.name = name
