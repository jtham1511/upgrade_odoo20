    # -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

{
    "name" : "Difference Sequences For Quotation/Purchase Order in Odoo.",
    "version" : "18.0.0.2",
    "category": "Alitec - Other",
    'summary': 'Auto Assign Sequence on purchase order different sequence for RFQ and Purchase different sequence RFQ and Purchase unique Sequence PO unique Sequence quotation Sale Quotation Different Number Auto Assign Sequence number different RFQ Sequence',
    "description": """
    
   odoo Auto Assign Sequence After Saving Of Order helps user to differenciate between RFQ and Purchase order.
   odoo unique Sequence PO unique Sequence quotation assign sequence number to po assign sequence number to order
   odoo assign sequence number order purchase order unique assign sequence number to po order assign sequence number to po
   odoo order sequence number to po purchase order different sequence number to po different sequence number
   Odoo assign different sequence number Auto Assign Sequence number different RFQ numeber
   odoo Sale Quotation Different Number Sale Quotation sequence Number Sale Quotation unique sequence Number
    
   odoo different sequance for RFQ and Purchase different sequance RFQ and Purchase different sequance
   If you want different numbers for both purchase order and request of quotation-RFQ order then 
   this odoo apps will definitely going to help you. Normally by default Odoo have same sequence use for draft purchase-RFQ  and confirmed purchase order, 
   after installing this odoo module you will see different sequences for Request for Quotation and confirmed purchase order.


    
    """,
    "author": "BROWSEINFO",
    "website" : 'https://www.browseinfo.com/demo-request?app=bi_purchase_order_sequence&version=18&edition=Community',
    "price": 10,
    "currency": 'EUR',
    "depends" : ['base','purchase',],
    "data": [
        'data/ir_sequence_data.xml',
        'views/purchase_seq_view.xml',
    ],
    'qweb': [
    ],
    'license':'OPL-1',
    "auto_install": False,
    "installable": True,
    "live_test_url": 'https://www.browseinfo.com/demo-request?app=bi_purchase_order_sequence&version=18&edition=Community',
    "images":["static/description/Banner.gif"],
}
# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
