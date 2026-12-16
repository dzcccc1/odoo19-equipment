from odoo import _, api, fields, models
from odoo.exceptions import AccessError, ValidationError


CONDITION_SELECTION = [
    ('new', 'New'),
    ('good', 'Good'),
    ('fair', 'Fair'),
    ('damaged', 'Damaged'),
]

STATUS_SELECTION = [
    ('available', 'Available'),
    ('issued', 'Issued'),
    ('maintenance', 'Under Maintenance'),
    ('retired', 'Retired'),
]

OPEN_REQUEST_STATES = ('new', 'approved', 'issued')


class EquipmentItem(models.Model):
    _name = 'edu.equipment.item'
    _description = 'Equipment Item'
    _order = 'inventory_number, name'
    _rec_name = 'name'

    name = fields.Char(string='Equipment Name', required=True)
    inventory_number = fields.Char(
        string='Inventory Number', required=True, copy=False, index=True
    )
    serial_number = fields.Char(string='Serial Number', copy=False)
    category_id = fields.Many2one(
        'edu.equipment.category',
        string='Category',
        required=True,
        ondelete='restrict',
        index=True,
    )
    brand = fields.Char(string='Brand')
    model_name = fields.Char(string='Model')
    location = fields.Char(string='Location', default='Main warehouse')
    purchase_date = fields.Date(string='Purchase Date')
    purchase_cost = fields.Float(string='Purchase Cost', digits=(12, 2), default=0.0)
    condition = fields.Selection(
        CONDITION_SELECTION, string='Condition', required=True, default='good'
    )
    status = fields.Selection(
        STATUS_SELECTION,
        string='Status',
        required=True,
        default='available',
        readonly=True,
        copy=False,
    )
    note = fields.Text(string='Notes')
    active = fields.Boolean(default=True)

    request_ids = fields.One2many(
        'edu.equipment.request', 'equipment_id', string='Requests'
    )
    open_request_count = fields.Integer(
        string='Open Requests', compute='_compute_request_stats'
    )
    current_request_id = fields.Many2one(
        'edu.equipment.request',
        string='Current Request',
        compute='_compute_request_stats',
    )
    is_available = fields.Boolean(
        string='Available Now', compute='_compute_request_stats'
    )

    _inventory_number_uniq = models.Constraint(
        'UNIQUE(inventory_number)',
        'Inventory number must be unique.',
    )
    _serial_number_uniq = models.Constraint(
        'UNIQUE(serial_number)',
        'Serial number must be unique.',
    )

    @api.depends('request_ids', 'status')
    def _compute_request_stats(self):
        Request = self.env['edu.equipment.request'].sudo()
        for item in self:
            open_requests = Request.search(
                [
                    ('equipment_id', '=', item.id),
                    ('state', 'in', list(OPEN_REQUEST_STATES)),
                ],
                order='id desc',
            )
            item.open_request_count = len(open_requests)
            item.current_request_id = open_requests[:1]
            item.is_available = item.status == 'available' and not open_requests

    @api.depends('name', 'inventory_number')
    def _compute_display_name(self):
        for item in self:
            if item.inventory_number:
                item.display_name = '[%s] %s' % (
                    item.inventory_number,
                    item.name or '',
                )
            else:
                item.display_name = item.name or ''

    @api.constrains('purchase_cost')
    def _check_purchase_cost(self):
        for item in self:
            if item.purchase_cost < 0:
                raise ValidationError(
                    _('Purchase cost cannot be negative.')
                )

    @api.constrains('purchase_date')
    def _check_purchase_date(self):
        today = fields.Date.context_today(self)
        for item in self:
            if item.purchase_date and item.purchase_date > today:
                raise ValidationError(
                    _('Purchase date cannot be in the future.')
                )

    def write(self, vals):
        if 'status' in vals and not self.env.context.get('equipment_status_action'):
            raise AccessError(
                _('Equipment status is managed by the inventory workflow actions.')
            )
        return super().write(vals)

    # ------------------------------------------------------------------
    # Role helpers
    # ------------------------------------------------------------------
    def _is_manager(self):
        return self.env.user.has_group('edu_equipment.group_equipment_manager')

    def _is_specialist(self):
        return self.env.user.has_group('edu_equipment.group_equipment_specialist')

    def _check_inventory_staff(self):
        if not (self._is_manager() or self._is_specialist()):
            raise AccessError(
                _('Only warehouse specialists and managers can change equipment status.')
            )

    def _check_manager(self):
        if not self._is_manager():
            raise AccessError(_('Only an equipment manager can perform this action.'))

    def _open_requests(self):
        self.ensure_one()
        return self.env['edu.equipment.request'].sudo().search(
            [
                ('equipment_id', '=', self.id),
                ('state', 'in', list(OPEN_REQUEST_STATES)),
            ]
        )

    def _ensure_no_open_request(self):
        self.ensure_one()
        if self._open_requests():
            raise ValidationError(
                _(
                    'Equipment "%s" has an open request. Process or cancel it first.',
                    self.display_name,
                )
            )

    # ------------------------------------------------------------------
    # Inventory lifecycle actions
    # ------------------------------------------------------------------
    def action_set_maintenance(self):
        self.ensure_one()
        self._check_inventory_staff()
        if self.status != 'available':
            raise ValidationError(
                _('Only available equipment can be sent to maintenance.')
            )
        self._ensure_no_open_request()
        self.with_context(equipment_status_action=True).write({'status': 'maintenance'})
        return True

    def action_restore(self):
        self.ensure_one()
        self._check_inventory_staff()
        if self.status != 'maintenance':
            raise ValidationError(
                _('Only equipment under maintenance can be restored.')
            )
        if self.condition == 'damaged':
            raise ValidationError(
                _(
                    'Update the equipment condition after repair before '
                    'restoring it to available.'
                )
            )
        self.with_context(equipment_status_action=True).write({'status': 'available'})
        return True

    def action_retire(self):
        self.ensure_one()
        self._check_manager()
        if self.status not in ('available', 'maintenance'):
            raise ValidationError(
                _('Only available or maintained equipment can be retired.')
            )
        self._ensure_no_open_request()
        self.with_context(equipment_status_action=True).write({'status': 'retired'})
        return True

    def action_unretire(self):
        self.ensure_one()
        self._check_manager()
        if self.status != 'retired':
            raise ValidationError(_('Only retired equipment can be reactivated.'))
        self.with_context(equipment_status_action=True).write({'status': 'available'})
        return True
