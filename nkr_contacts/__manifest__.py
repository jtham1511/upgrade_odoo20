# Copyright Alitec (<http://alitec.sg>).
{
    'name': 'NKR - Contact',
    'version': '20.0.0.0.2',
    "category": "Alitec - Custom",
    'summary': '',
    'description': """
    Customisation for  Customer Display Name
    ==================================================
    - Last updated: 19-MAY-2025
    """,
    'author': 'Alitec Pte Ltd',
    'license': 'LGPL-3',
    'depends': ['base', 'contacts', 'hr', 'account', 'l10n_my_ubl_pint'],
    'data': [
        'security/ir.access.csv',
        'views/ac_nkr_sg_partner.xml',
    ],
    'test': [
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}