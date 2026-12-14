# Copyright Alitec (<http://alitec.sg>).
{
    'name': 'NKR - Contact',
    'version': '20.0.0.0.1',
    "category": "Alitec - Custom",
    'summary': '',
    'description': """
    Customisation for  Customer Display Name
    ==================================================
    - Last updated: 19-MAY-2025
    """,
    'author': 'Alitec Pte Ltd',
    'license': 'LGPL-3',
    'depends': ['base', 'contacts'],
    'data': [
        'security/ir.access.csv',
        'security/ac_nkr_sg_partner.xml',
    ],
    'test': [
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}