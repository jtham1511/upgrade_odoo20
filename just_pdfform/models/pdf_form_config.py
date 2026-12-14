# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError

class PdfFormConfig(models.Model):
    _name = 'pdf.form.config'
    _description = 'PDF Form Configuration'
    _rec_name = 'name'

    name = fields.Char(string='Form Name', compute='_compute_name', store=True, readonly=False)
    model_id = fields.Many2one('ir.model', string='Model', required=True, ondelete='cascade')
    pdf_template_id = fields.Integer(string='PDF Template ID', readonly=True, copy=False)
    pdf_file = fields.Binary(string='PDF Template', required=True, attachment=True)
    pdf_filename = fields.Char(string='PDF Filename')
    view_id = fields.Many2one('ir.ui.view', string='PDF Form View', readonly=True)
    
    @api.depends('pdf_filename')
    def _compute_name(self):
        """Auto-generate name from PDF filename"""
        for record in self:
            if record.pdf_filename and not record.name:
                # Remove .pdf extension and clean up
                name = record.pdf_filename.replace('.pdf', '').replace('.PDF', '')
                name = name.replace('_', ' ').replace('-', ' ').title()
                record.name = name
            elif not record.name:
                record.name = 'PDF Form'
    
    @api.model_create_multi
    def create(self, vals_list):
        """Auto-assign PDF Template ID on create"""
        for vals in vals_list:
            if vals.get('pdf_file') and not vals.get('pdf_template_id'):
                # Create attachment and auto-assign ID
                attachment = self.env['ir.attachment'].create({
                    'name': vals.get('pdf_filename', 'PDF Template'),
                    'type': 'binary',
                    'datas': vals['pdf_file'],
                    'res_model': self._name,
                    'mimetype': 'application/pdf',
                })
                vals['pdf_template_id'] = attachment.id

        records = super().create(vals_list)

        # Auto-create PDF form view if PDF is uploaded
        for record in records:
            if record.pdf_file and record.pdf_template_id and record.model_id:
                record._create_pdf_view()

        return records
    
    def write(self, vals):
        """Update PDF Template ID if PDF changes"""
        if vals.get('pdf_file'):
            for record in self:
                # Create new attachment
                attachment = self.env['ir.attachment'].create({
                    'name': vals.get('pdf_filename', record.pdf_filename or 'PDF Template'),
                    'type': 'binary',
                    'datas': vals['pdf_file'],
                    'res_model': self._name,
                    'res_id': record.id,
                    'mimetype': 'application/pdf',
                })
                vals['pdf_template_id'] = attachment.id
                
        result = super().write(vals)
        
        # Update or create PDF form view if needed
        if vals.get('pdf_file') or vals.get('model_id'):
            for record in self:
                if record.pdf_file and record.pdf_template_id and record.model_id:
                    if record.view_id:
                        record._update_pdf_view()
                    else:
                        record._create_pdf_view()
        
        return result
    
    def _create_pdf_view(self):
        """Create PDF form view"""
        self.ensure_one()
        
        view_arch = f'''<?xml version="1.0" encoding="utf-8"?>
<pdfForm>
    <pdfTemplate pdfid="{self.pdf_template_id}">{self.pdf_filename}</pdfTemplate>
    <!-- Add your fields here by clicking 'Edit PDF Form' button -->
</pdfForm>'''
        
        view = self.env['ir.ui.view'].create({
            'name': self.name or self.pdf_filename,
            'model': self.model_id.model,
            'type': 'pdfForm',
            'arch': view_arch,
        })
        
        self.view_id = view.id
    
    def _update_pdf_view(self):
        """Update existing PDF form view with new template ID"""
        self.ensure_one()
        if self.view_id:
            view_arch = f'''<?xml version="1.0" encoding="utf-8"?>
<pdfForm>
    <pdfTemplate pdfid="{self.pdf_template_id}">{self.pdf_filename}</pdfTemplate>
    <!-- Add your fields here by clicking 'Edit PDF Form' button -->
</pdfForm>'''
            
            self.view_id.write({
                'arch': view_arch,
                'model': self.model_id.model,
            })
    
    def action_open_pdf_editor(self):
        """Open PDF form editor"""
        self.ensure_one()
        
        if not self.view_id:
            self._create_pdf_view()
        
        return {
            'name': self.env._('Edit PDF Form'),
            'type': 'ir.actions.act_window',
            'view_mode': 'pdfForm',
            'view_id': self.view_id.id,
            'target': 'current',
            'res_model': self.model_id.model,
            'res_id': False,
        }
