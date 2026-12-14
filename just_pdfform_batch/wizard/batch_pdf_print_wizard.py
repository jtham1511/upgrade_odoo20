# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError
import xml.etree.ElementTree as ET


class BatchPDFPrintWizard(models.TransientModel):
    _name = 'batch.pdf.print.wizard'
    _description = 'Batch PDF Print Wizard for just_pdfform'
    
    # 通用字段 - 适用于任何模型
    record_model = fields.Char(
        string='Record Model',
        required=True,
        readonly=True,
        help='Model of the selected records'
    )
    
    record_ids_json = fields.Text(
        string='Record IDs',
        required=True,
        readonly=True,
        help='JSON array of record IDs'
    )
    
    record_count = fields.Integer(
        string='Number of Records',
        compute='_compute_record_count',
        help='Total records to print'
    )
    
    view_id = fields.Many2one(
        'ir.ui.view',
        string='PDF Form View',
        required=True,
        domain="[('type', '=', 'pdfForm'), ('model', '=', record_model)]",
        help='The pdfForm view to use for rendering'
    )
    
    pdf_template_id = fields.Integer(
        string='PDF Template ID',
        compute='_compute_pdf_template',
        store=True,
        help='PDF background template ID extracted from view'
    )
    
    pdf_template_name = fields.Char(
        string='PDF Template Name',
        compute='_compute_pdf_template',
        store=True,
        help='PDF template filename'
    )
    
    @api.depends('record_ids_json')
    def _compute_record_count(self):
        """计算记录数量"""
        import json
        for wizard in self:
            try:
                record_ids = json.loads(wizard.record_ids_json or '[]')
                wizard.record_count = len(record_ids)
            except:
                wizard.record_count = 0
    
    @api.depends('view_id')
    def _compute_pdf_template(self):
        """从视图定义中提取 PDF 模板 ID"""
        for wizard in self:
            if wizard.view_id:
                try:
                    # 解析视图 arch
                    arch = wizard.view_id.arch
                    root = ET.fromstring(arch)
                    
                    # 查找 pdfTemplate 标签
                    pdf_template = root.find('.//pdfTemplate')
                    
                    if pdf_template is not None:
                        # 提取 pdfid 属性
                        pdfid = pdf_template.get('pdfid')
                        wizard.pdf_template_id = int(pdfid) if pdfid else 0
                        
                        # 提取模板名称（标签文本内容）
                        wizard.pdf_template_name = pdf_template.text or 'PDF Template'
                    else:
                        wizard.pdf_template_id = 0
                        wizard.pdf_template_name = ''
                except Exception as e:
                    wizard.pdf_template_id = 0
                    wizard.pdf_template_name = ''
            else:
                wizard.pdf_template_id = 0
                wizard.pdf_template_name = ''
    
    @api.model
    def default_get(self, fields_list):
        """从 context 获取选中的记录"""
        res = super().default_get(fields_list)
        
        active_ids = self.env.context.get('active_ids', [])
        active_model = self.env.context.get('active_model')
        
        if not active_ids:
            raise UserError(self.env._('请从列表视图中选择至少一条记录。'))
        
        if not active_model:
            raise UserError(self.env._('无法确定记录的模型。'))
        
        # 存储模型和记录 IDs
        import json
        res['record_model'] = active_model
        res['record_ids_json'] = json.dumps(active_ids)
        
        # 自动查找该模型的 pdfForm 视图
        view = self.env['ir.ui.view'].search([
            ('model', '=', active_model),
            ('type', '=', 'pdfForm')
        ], limit=1, order='id desc')
        
        if view:
            res['view_id'] = view.id
        else:
            raise UserError(self.env._(
                '未找到模型 %s 的 pdfForm 视图。\n'
                '请确保该模型已配置 PDF Form 视图。',
                active_model,
            ))
        
        return res
    
    def action_print(self):
        """触发批量打印 - 返回客户端动作"""
        self.ensure_one()
        
        if not self.pdf_template_id:
            raise UserError(self.env._(
                '无法从视图中提取 PDF 模板 ID。\n'
                '请检查 pdfForm 视图的定义是否包含 <pdfTemplate pdfid="..."> 标签。'
            ))
        
        import json
        record_ids = json.loads(self.record_ids_json)
        
        return {
            'type': 'ir.actions.client',
            'tag': 'batch_pdf_print_action',
            'target': 'fullscreen',  # 全屏显示进度
            'params': {
                'record_ids': record_ids,
                'model': self.record_model,
                'view_id': self.view_id.id,
                'pdf_template_id': self.pdf_template_id,
                'pdf_template_name': self.pdf_template_name,
            }
        }

