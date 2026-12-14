# -*- coding: utf-8 -*-
{
    'name': 'Just PDF Form - Batch Printing',
    'version': '18.0.1.0.0',
    'category': 'Tools',
    'summary': 'Add batch/multi-record printing capability to just_pdfform',
    'description': """
        Batch PDF Printing Extension for just_pdfform
        ==============================================
        
        Features:
        - Select multiple records from list view
        - Print all records in one PDF (multiple pages)
        - Uses the same PDF template and field layout
        - Leverages PDFPrintService's native multi-page rendering
        
        Compatible with any model using pdfForm view type.
        
        Usage:
        1. Open list view of any model with pdfForm view
        2. Select multiple records
        3. Click Action → "批量打印 PDF"
        4. Click "开始打印"
        
        Performance:
        - Recommended: < 50 records per batch
        - Maximum: ~100 records (browser dependent)
    """,
    'author': 'TCSL',
    'depends': ['just_pdfform', 'web'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/batch_pdf_print_wizard_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'just_pdfform_batch/static/src/js/batch_pdf_print_action.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}

