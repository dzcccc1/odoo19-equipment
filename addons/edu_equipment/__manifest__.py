{
    'name': 'Educational Equipment Management',
    'version': '19.0.1.0.0',
    'summary': 'Equipment inventory, issue and return management',
    'description': """
Educational Equipment Management
================================
A compact Odoo 19 application for the "Equipment" individual variant:

* equipment inventory register (inventory number, serial number, location,
  purchase data, condition and availability status);
* employee requests for equipment;
* manager approval and specialist assignment;
* issue, return and overdue tracking;
* role-based access control, record rules and automated tests.

The module is used for the "Software Engineering" laboratory project.
""",
    'author': 'Dai Zhicheng (Дай Чжичэн)',
    'license': 'LGPL-3',
    'category': 'Services',
    'depends': ['base', 'web'],
    'data': [
        'security/equipment_security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'data/equipment_data.xml',
        'views/category_views.xml',
        'views/equipment_views.xml',
        'views/request_views.xml',
        'views/equipment_menus.xml',
        'report/equipment_report.xml',
        'report/equipment_report_templates.xml',
    ],
    'application': True,
    'installable': True,
    'auto_install': False,
}
