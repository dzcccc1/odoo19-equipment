from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


STATE_SELECTION = [
    ('new', 'New'),
    ('approved', 'Approved'),
    ('issued', 'Issued'),
    ('returned', 'Returned'),
    ('cancelled', 'Cancelled'),
]

RETURN_STATUS_SELECTION = [
    ('on_time', 'On Time'),
    ('overdue', 'Overdue'),
    ('met', 'Returned On Time'),
    ('failed', 'Returned Late'),
]

ALLOWED_TRANSITIONS = {
    'new': ('approved', 'cancelled'),
    'approved': ('issued', 'cancelled'),
    'issued': ('returned',),
    'returned': (),
    'cancelled': (),
}

SYSTEM_FIELDS = (
    'number',
    'employee_id',
    'approved_by_id',
    'approved_at',
    'issued_by_id',
    'issued_at',
    'actual_issue_date',
    'condition_on_issue',
    'actual_return_date',
    'returned_by_id',
    'returned_at',
)


class EquipmentRequest(models.Model):
    _name = 'edu.equipment.request'
    _description = 'Equipment Request'
    _order = 'create_date desc, id desc'

    number = fields.Char(
        string='Request Number', required=True, readonly=True, copy=False, index=True
    )
    name = fields.Char(string='Subject', required=True)
    employee_id = fields.Many2one(
        'res.users',
        string='Employee',
        required=True,
        index=True,
        default=lambda self: self.env.user,
    )
    equipment_id = fields.Many2one(
        'edu.equipment.item',
        string='Equipment',
        required=True,
        ondelete='restrict',
        index=True,
    )
    category_id = fields.Many2one(
        'edu.equipment.category',
        string='Category',
        related='equipment_id.category_id',
        store=True,
        readonly=True,
    )
    purpose = fields.Text(string='Purpose', required=True)
    expected_return_date = fields.Date(
        string='Expected Return Date',
        required=True,
        default=lambda self: fields.Date.context_today(self) + timedelta(days=7),
    )
    specialist_id = fields.Many2one(
        'res.users',
        string='Assigned Specialist',
        index=True,
        domain="[('share', '=', False)]",
    )
    state = fields.Selection(
        STATE_SELECTION,
        string='State',
        default='new',
        required=True,
        readonly=True,
        index=True,
        copy=False,
    )

    approved_by_id = fields.Many2one(
        'res.users', string='Approved By', readonly=True, copy=False
    )
    approved_at = fields.Datetime(string='Approved At', readonly=True, copy=False)
    issued_by_id = fields.Many2one(
        'res.users', string='Issued By', readonly=True, copy=False
    )
    issued_at = fields.Datetime(string='Issued At', readonly=True, copy=False)
    actual_issue_date = fields.Date(
        string='Issue Date', readonly=True, copy=False
    )
    condition_on_issue = fields.Selection(
        [
            ('new', 'New'),
            ('good', 'Good'),
            ('fair', 'Fair'),
            ('damaged', 'Damaged'),
        ],
        string='Condition on Issue',
        readonly=True,
        copy=False,
    )
    condition_on_return = fields.Selection(
        [
            ('new', 'New'),
            ('good', 'Good'),
            ('fair', 'Fair'),
            ('damaged', 'Damaged'),
        ],
        string='Condition on Return',
        copy=False,
    )
    return_note = fields.Text(string='Return Note', copy=False)
    actual_return_date = fields.Date(
        string='Return Date', readonly=True, copy=False
    )
    returned_by_id = fields.Many2one(
        'res.users', string='Return Accepted By', readonly=True, copy=False
    )
    returned_at = fields.Datetime(string='Returned At', readonly=True, copy=False)

    is_overdue = fields.Boolean(
        string='Overdue', compute='_compute_timeliness', search='_search_is_overdue'
    )
    overdue_days = fields.Integer(
        string='Overdue Days', compute='_compute_timeliness'
    )
    return_status = fields.Selection(
        RETURN_STATUS_SELECTION,
        string='Timeliness',
        compute='_compute_timeliness',
        search='_search_return_status',
    )

    is_manager = fields.Boolean(string='Is Manager', compute='_compute_user_roles')
    is_specialist = fields.Boolean(
        string='Is Specialist', compute='_compute_user_roles'
    )

    _number_uniq = models.Constraint(
        'UNIQUE(number)', 'Request number must be unique.'
    )

    # ------------------------------------------------------------------
    # Compute helpers
    # ------------------------------------------------------------------
    @api.depends_context('uid')
    def _compute_user_roles(self):
        is_manager = self.env.user.has_group(
            'edu_equipment.group_equipment_manager'
        )
        is_specialist = self.env.user.has_group(
            'edu_equipment.group_equipment_specialist'
        )
        for request in self:
            request.is_manager = is_manager
            request.is_specialist = is_specialist

    @api.depends('state', 'expected_return_date', 'actual_return_date')
    def _compute_timeliness(self):
        today = fields.Date.context_today(self)
        for request in self:
            overdue = False
            overdue_days = 0
            status = False
            if (
                request.expected_return_date
                and request.state in ('issued', 'returned')
            ):
                if request.state == 'issued':
                    end_date = today
                    is_late = today > request.expected_return_date
                    overdue = is_late
                    status = 'overdue' if is_late else 'on_time'
                else:
                    end_date = request.actual_return_date or today
                    is_late = end_date > request.expected_return_date
                    status = 'failed' if is_late else 'met'
                if is_late:
                    overdue_days = max(
                        0, (end_date - request.expected_return_date).days
                    )
            request.is_overdue = overdue
            request.overdue_days = overdue_days
            request.return_status = status

    def _search_is_overdue(self, operator, value):
        if operator not in ('=', '!=') or not isinstance(value, bool):
            raise UserError(_('Unsupported search operation on Overdue.'))
        today = fields.Date.context_today(self)
        domain = [
            ('state', '=', 'issued'),
            ('expected_return_date', '<', today),
        ]
        if (operator == '=' and not value) or (operator == '!=' and value):
            return ['|', ('state', '!=', 'issued'), '|', ('expected_return_date', '=', False), ('expected_return_date', '>=', today)]
        return domain

    def _search_return_status(self, operator, value):
        if operator not in ('=', 'in'):
            raise UserError(_('Unsupported search operation on Timeliness.'))
        # Odoo 19 normalizes Selection lookups to ``('in', OrderedSet([...]))``.
        if isinstance(value, str):
            values = [value]
        else:
            values = list(value or [])
        if operator == '=' and value is False:
            # Records without a timeliness value: new, approved, cancelled.
            all_records = self.sudo().search([])
            ids = [rec.id for rec in all_records if not rec.return_status]
            return [('id', 'in', ids)]
        candidates = self.sudo().search(
            [('state', 'in', ['issued', 'returned'])]
        )
        ids = [rec.id for rec in candidates if rec.return_status in values]
        return [('id', 'in', ids)]

    # ------------------------------------------------------------------
    # Role helpers
    # ------------------------------------------------------------------
    def _is_manager(self):
        return self.env.user.has_group('edu_equipment.group_equipment_manager')

    def _is_specialist(self):
        return self.env.user.has_group('edu_equipment.group_equipment_specialist')

    def _check_specialist_user(self, user):
        if not user or not user.has_group(
            'edu_equipment.group_equipment_specialist'
        ):
            raise ValidationError(
                _(
                    'The assigned specialist must belong to the '
                    '"Equipment Specialist" group.'
                )
            )

    @api.model
    def _validate_equipment_available(self, equipment, exclude_ids=None):
        if not equipment:
            raise ValidationError(_('Please select an equipment item.'))
        if not equipment.active:
            raise ValidationError(
                _('Equipment "%s" is archived and cannot be requested.', equipment.display_name)
            )
        if equipment.status != 'available':
            raise ValidationError(
                _(
                    'Equipment "%(name)s" is not available (status: %(status)s).',
                    name=equipment.display_name,
                    status=equipment.status,
                )
            )
        if equipment.condition == 'damaged':
            raise ValidationError(
                _(
                    'Equipment "%s" is marked as damaged. Repair it and update '
                    'its condition before issuing.',
                    equipment.display_name,
                )
            )
        domain = [
            ('equipment_id', '=', equipment.id),
            ('state', 'in', ['new', 'approved', 'issued']),
        ]
        if exclude_ids:
            domain.append(('id', 'not in', list(exclude_ids)))
        if self.sudo().search_count(domain):
            raise ValidationError(
                _(
                    'Equipment "%s" already has an open request. '
                    'Process or cancel it first.',
                    equipment.display_name,
                )
            )

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        manager = self._is_manager()
        for vals in vals_list:
            if not manager:
                vals['employee_id'] = self.env.uid
            else:
                vals.setdefault('employee_id', self.env.uid)

            equipment = self.env['edu.equipment.item'].browse(
                vals.get('equipment_id')
            ) if vals.get('equipment_id') else self.env['edu.equipment.item']
            self._validate_equipment_available(equipment)

            vals.update(
                {
                    'number': self.env['ir.sequence'].next_by_code(
                        'edu.equipment.request'
                    )
                    or 'NEW',
                    'state': 'new',
                    'specialist_id': False,
                    'approved_by_id': False,
                    'approved_at': False,
                    'issued_by_id': False,
                    'issued_at': False,
                    'actual_issue_date': False,
                    'condition_on_issue': False,
                    'condition_on_return': False,
                    'return_note': False,
                    'actual_return_date': False,
                    'returned_by_id': False,
                    'returned_at': False,
                }
            )
        return super().create(vals_list)

    def write(self, vals):
        manager = self._is_manager()
        specialist = self._is_specialist()
        if not manager and not specialist:
            raise AccessError(_('Requesters cannot modify equipment requests.'))

        for field_name in SYSTEM_FIELDS:
            if field_name in vals:
                raise AccessError(
                    _(
                        'Field "%s" is managed by the system and cannot be '
                        'changed directly.',
                        field_name,
                    )
                )

        if not manager:
            allowed_for_specialist = {
                'state',
                'condition_on_return',
                'return_note',
            }
            forbidden = set(vals) - allowed_for_specialist
            if forbidden:
                raise AccessError(
                    _('Specialists can only process their assigned requests.')
                )

        today = fields.Date.context_today(self)
        now = fields.Datetime.now()

        for request in self:
            if not manager and request.specialist_id != self.env.user:
                raise AccessError(
                    _('This request is not assigned to you.')
                )

            new_state = vals.get('state', request.state)
            if new_state == request.state and 'state' in vals:
                # Explicit no-op state writes are allowed only for managers or
                # assigned specialists; they do not trigger a transition.
                pass

            # Field-level guards for managers.
            if manager:
                if request.state in ('returned', 'cancelled'):
                    forbidden_final = set(vals) & {
                        'name',
                        'equipment_id',
                        'purpose',
                        'expected_return_date',
                        'specialist_id',
                    }
                    if forbidden_final:
                        raise AccessError(
                            _('Completed or cancelled requests cannot be edited.')
                        )
                if 'equipment_id' in vals:
                    if request.state != 'new':
                        raise AccessError(
                            _('Equipment can only be changed while the request is new.')
                        )
                    equipment = self.env['edu.equipment.item'].browse(
                        vals['equipment_id']
                    )
                    self._validate_equipment_available(
                        equipment, exclude_ids=self.ids
                    )
                if 'specialist_id' in vals:
                    if request.state not in ('new', 'approved'):
                        raise AccessError(
                            _('The assigned specialist cannot be changed after issue.')
                        )
                    if vals['specialist_id']:
                        self._check_specialist_user(
                            self.env['res.users'].browse(vals['specialist_id'])
                        )
                    elif request.state == 'approved':
                        raise ValidationError(
                            _('An approved request must have an assigned specialist.')
                        )
                if 'condition_on_return' in vals or 'return_note' in vals:
                    if request.state not in ('issued', 'returned'):
                        raise AccessError(
                            _(
                                'Return details can only be recorded for issued '
                                'or returned requests.'
                            )
                        )

            # A specialist may only edit return details while the request is issued.
            if not manager and request.state != 'issued':
                if set(vals) & {'condition_on_return', 'return_note'}:
                    raise AccessError(
                        _('Return details can only be recorded while a request is issued.')
                    )

            if new_state != request.state:
                if new_state not in ALLOWED_TRANSITIONS.get(request.state, ()):
                    raise ValidationError(
                        _(
                            'Invalid state transition: "%(old)s" -> "%(new)s".',
                            old=request.state,
                            new=new_state,
                        )
                    )

            values = dict(vals)
            equipment_status = False
            return_condition = False

            if new_state == 'approved' and request.state != 'approved':
                if not manager:
                    raise AccessError(
                        _('Only an equipment manager can approve requests.')
                    )
                specialist_id = vals.get(
                    'specialist_id', request.specialist_id.id
                )
                if not specialist_id:
                    raise ValidationError(
                        _('Assign a specialist before approving the request.')
                    )
                self._check_specialist_user(
                    self.env['res.users'].browse(specialist_id)
                )
                self._validate_equipment_available(
                    request.equipment_id, exclude_ids=self.ids
                )
                values.update(
                    {
                        'approved_by_id': self.env.uid,
                        'approved_at': now,
                        'specialist_id': specialist_id,
                    }
                )

            elif new_state == 'issued' and request.state != 'issued':
                if not manager and request.specialist_id != self.env.user:
                    raise AccessError(
                        _('Only the assigned specialist can issue this request.')
                    )
                self._validate_equipment_available(
                    request.equipment_id, exclude_ids=self.ids
                )
                values.update(
                    {
                        'actual_issue_date': today,
                        'issued_by_id': self.env.uid,
                        'issued_at': now,
                        'condition_on_issue': request.equipment_id.condition,
                        'condition_on_return': request.equipment_id.condition,
                    }
                )
                equipment_status = 'issued'

            elif new_state == 'returned' and request.state != 'returned':
                if not manager and request.specialist_id != self.env.user:
                    raise AccessError(
                        _('Only the assigned specialist can accept this return.')
                    )
                if request.equipment_id.status != 'issued':
                    raise ValidationError(
                        _('Only issued equipment can be returned.')
                    )
                return_condition = vals.get(
                    'condition_on_return', request.condition_on_return
                )
                if not return_condition:
                    raise ValidationError(
                        _('Specify the condition of the equipment on return.')
                    )
                values.update(
                    {
                        'actual_return_date': today,
                        'returned_by_id': self.env.uid,
                        'returned_at': now,
                        'condition_on_return': return_condition,
                    }
                )
                equipment_status = (
                    'maintenance' if return_condition == 'damaged' else 'available'
                )

            elif new_state == 'cancelled' and request.state != 'cancelled':
                if not manager:
                    raise AccessError(
                        _('Only an equipment manager can cancel requests.')
                    )

            super(EquipmentRequest, request).write(values)

            if equipment_status:
                equipment_values = {'status': equipment_status}
                if new_state == 'returned':
                    equipment_values['condition'] = return_condition
                request.equipment_id.with_context(
                    equipment_status_action=True
                ).write(equipment_values)

        return True

    # ------------------------------------------------------------------
    # Workflow actions
    # ------------------------------------------------------------------
    def action_approve(self):
        self.ensure_one()
        self.write({'state': 'approved'})
        return True

    def action_cancel(self):
        self.ensure_one()
        self.write({'state': 'cancelled'})
        return True

    def action_issue(self):
        self.ensure_one()
        self.write({'state': 'issued'})
        return True

    def action_return(self):
        self.ensure_one()
        self.write({'state': 'returned'})
        return True

    def action_print_handover(self):
        self.ensure_one()
        if self.state not in ('issued', 'returned'):
            raise UserError(
                _('The handover act is available only for issued or returned requests.')
            )
        report = self.env.ref(
            'edu_equipment.action_report_equipment_handover'
        ).sudo()
        return report.report_action(self)
