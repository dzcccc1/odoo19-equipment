from odoo import api, fields, models


class EquipmentCategory(models.Model):
    _name = 'edu.equipment.category'
    _description = 'Equipment Category'
    _order = 'name'

    name = fields.Char(string='Category', required=True, translate=True)
    code = fields.Char(string='Code', copy=False)
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
    equipment_ids = fields.One2many(
        'edu.equipment.item', 'category_id', string='Equipment'
    )
    equipment_count = fields.Integer(
        string='Equipment Count', compute='_compute_equipment_count'
    )

    _code_uniq = models.Constraint(
        'UNIQUE(code)', 'Category code must be unique.'
    )

    @api.depends('equipment_ids')
    def _compute_equipment_count(self):
        for category in self:
            category.equipment_count = len(category.equipment_ids)
