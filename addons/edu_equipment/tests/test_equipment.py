from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged('post_install', '-at_install')
class TestEquipment(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.category = cls.env.ref('edu_equipment.category_laptops')
        cls.base_group_user = cls.env.ref('base.group_user')
        cls.group_requester = cls.env.ref('edu_equipment.group_equipment_user')
        cls.group_specialist = cls.env.ref(
            'edu_equipment.group_equipment_specialist'
        )
        cls.group_manager = cls.env.ref('edu_equipment.group_equipment_manager')

        cls.requester1 = cls._new_user(
            'Test Requester One', 'test_req_one_eq', [cls.group_requester]
        )
        cls.requester2 = cls._new_user(
            'Test Requester Two', 'test_req_two_eq', [cls.group_requester]
        )
        cls.specialist1 = cls._new_user(
            'Test Specialist One', 'test_spec_one_eq', [cls.group_specialist]
        )
        cls.specialist2 = cls._new_user(
            'Test Specialist Two', 'test_spec_two_eq', [cls.group_specialist]
        )
        cls.manager = cls._new_user(
            'Test Manager', 'test_manager_eq', [cls.group_manager]
        )

    @classmethod
    def _new_user(cls, name, login, groups):
        group_ids = [cls.base_group_user.id] + [group.id for group in groups]
        return cls.env['res.users'].with_context(
            no_reset_password=True
        ).create(
            {
                'name': name,
                'login': login,
                'email': '%s@example.com' % login,
                'group_ids': [(6, 0, group_ids)],
            }
        )

    def setUp(self):
        super().setUp()
        self._equipment_counter = 0

    def _new_equipment(self, **vals):
        self._equipment_counter += 1
        data = {
            'name': 'Test Laptop %s' % self._equipment_counter,
            'inventory_number': 'INV-%s-%s' % (
                self._testMethodName,
                self._equipment_counter,
            ),
            'category_id': self.category.id,
            'purchase_cost': 1200.0,
            'condition': 'good',
        }
        data.update(vals)
        return self.env['edu.equipment.item'].create(data)

    def _new_request(self, user, equipment=None, **vals):
        equipment = equipment or self._new_equipment()
        data = {
            'name': 'Test equipment request',
            'equipment_id': equipment.id,
            'purpose': 'Testing the equipment workflow',
            'expected_return_date': fields.Date.today() + timedelta(days=5),
        }
        data.update(vals)
        return self.env['edu.equipment.request'].with_user(user).create(data)

    def _assign_and_approve(self, request, specialist=None):
        specialist = specialist or self.specialist1
        request.with_user(self.manager).write(
            {'specialist_id': specialist.id}
        )
        request.with_user(self.manager).action_approve()
        return request

    def _issue(self, request, specialist=None):
        specialist = specialist or self.specialist1
        request.with_user(specialist).action_issue()
        return request

    def _return(self, request, condition='good', specialist=None):
        specialist = specialist or self.specialist1
        if condition:
            request.with_user(specialist).write(
                {'condition_on_return': condition}
            )
        request.with_user(specialist).action_return()
        return request

    # ------------------------------------------------------------------
    # Creation and computed values
    # ------------------------------------------------------------------
    def test_01_create_request_defaults_and_sequence(self):
        equipment = self._new_equipment()
        request = self._new_request(
            self.requester1,
            equipment=equipment,
            expected_return_date=fields.Date.today() + timedelta(days=7),
        )

        self.assertEqual(request.state, 'new')
        self.assertEqual(request.employee_id, self.requester1)
        self.assertEqual(request.equipment_id, equipment)
        self.assertEqual(request.category_id, self.category)
        self.assertTrue(request.number.startswith('EQ-'))
        self.assertFalse(request.specialist_id)
        self.assertFalse(request.approved_by_id)
        self.assertFalse(request.actual_issue_date)
        self.assertFalse(request.actual_return_date)
        self.assertFalse(request.return_status)
        self.assertFalse(request.is_overdue)
        self.assertEqual(request.overdue_days, 0)
        self.assertEqual(request.equipment_id.current_request_id, request)
        self.assertEqual(request.equipment_id.open_request_count, 1)

    def test_02_manager_can_create_for_another_employee(self):
        equipment1 = self._new_equipment()
        equipment2 = self._new_equipment()
        request_for_other = self.env['edu.equipment.request'].with_user(
            self.manager
        ).create(
            {
                'name': 'Request created by manager',
                'employee_id': self.requester1.id,
                'equipment_id': equipment1.id,
                'purpose': 'Manager creates a request on behalf of an employee',
            }
        )
        self.assertEqual(request_for_other.employee_id, self.requester1)

        attempted = self.env['edu.equipment.request'].with_user(
            self.requester2
        ).create(
            {
                'name': 'Attempted impersonation',
                'employee_id': self.requester1.id,
                'equipment_id': equipment2.id,
                'purpose': 'Requester must not choose another employee',
            }
        )
        self.assertEqual(attempted.employee_id, self.requester2)

    # ------------------------------------------------------------------
    # Full lifecycle
    # ------------------------------------------------------------------
    def test_03_full_lifecycle_issue_and_return(self):
        equipment = self._new_equipment()
        request = self._new_request(self.requester1, equipment=equipment)

        self._assign_and_approve(request)
        self.assertEqual(request.state, 'approved')
        self.assertEqual(request.specialist_id, self.specialist1)
        self.assertEqual(request.approved_by_id, self.manager)
        self.assertTrue(request.approved_at)
        self.assertEqual(equipment.status, 'available')

        self._issue(request)
        self.assertEqual(request.state, 'issued')
        self.assertEqual(request.issued_by_id, self.specialist1)
        self.assertEqual(request.actual_issue_date, fields.Date.today())
        self.assertEqual(request.condition_on_issue, 'good')
        self.assertEqual(request.condition_on_return, 'good')
        self.assertEqual(equipment.status, 'issued')
        self.assertEqual(request.return_status, 'on_time')
        self.assertFalse(request.is_overdue)

        self._return(request, condition='good')
        self.assertEqual(request.state, 'returned')
        self.assertEqual(request.returned_by_id, self.specialist1)
        self.assertEqual(request.actual_return_date, fields.Date.today())
        self.assertEqual(request.condition_on_return, 'good')
        self.assertEqual(request.return_status, 'met')
        self.assertEqual(request.overdue_days, 0)
        self.assertFalse(request.is_overdue)
        self.assertEqual(equipment.status, 'available')
        self.assertEqual(equipment.condition, 'good')
        self.assertFalse(equipment.current_request_id)

        # The printable handover report action must be available for a returned request.
        action = request.action_print_handover()
        self.assertTrue(action)

    def test_04_approval_requires_specialist_and_manager(self):
        equipment = self._new_equipment()
        request = self._new_request(self.requester1, equipment=equipment)

        with self.assertRaises(ValidationError):
            request.with_user(self.manager).action_approve()

        with self.assertRaises(ValidationError):
            request.with_user(self.manager).write(
                {'specialist_id': self.manager.id}
            )

        # A specialist cannot approve a request even when assigned to it.
        request.with_user(self.manager).write(
            {'specialist_id': self.specialist1.id}
        )
        with self.assertRaises(AccessError):
            request.with_user(self.specialist1).action_approve()

        request.with_user(self.manager).action_approve()
        self.assertEqual(request.state, 'approved')
        self.assertEqual(request.specialist_id, self.specialist1)

    def test_05_specialist_can_only_process_assigned_request(self):
        equipment1 = self._new_equipment()
        equipment2 = self._new_equipment()
        request1 = self._new_request(self.requester1, equipment=equipment1)
        request2 = self._new_request(self.requester2, equipment=equipment2)
        self._assign_and_approve(request1, specialist=self.specialist1)
        self._assign_and_approve(request2, specialist=self.specialist2)

        with self.assertRaises(AccessError):
            request1.with_user(self.specialist2).action_issue()

        # The second specialist is assigned to request2 and may process it.
        request2.with_user(self.specialist2).action_issue()
        self.assertEqual(request2.state, 'issued')

        # The first request was not affected and can still be cancelled by the manager.
        request1.with_user(self.manager).action_cancel()
        self.assertEqual(request1.state, 'cancelled')

    def test_06_requester_cannot_modify_or_process(self):
        equipment = self._new_equipment()
        request = self._new_request(self.requester1, equipment=equipment)

        with self.assertRaises(AccessError):
            request.with_user(self.requester1).write({'name': 'Changed'})
        with self.assertRaises(AccessError):
            request.with_user(self.requester1).action_approve()
        with self.assertRaises(AccessError):
            request.with_user(self.requester1).action_issue()
        with self.assertRaises(AccessError):
            request.with_user(self.requester1).action_return()
        with self.assertRaises(AccessError):
            request.with_user(self.requester1).unlink()

        self._assign_and_approve(request)
        with self.assertRaises(AccessError):
            request.with_user(self.requester1).action_issue()
        with self.assertRaises(AccessError):
            request.with_user(self.requester1).unlink()

    # ------------------------------------------------------------------
    # State machine
    # ------------------------------------------------------------------
    def test_07_invalid_state_transitions(self):
        equipment1 = self._new_equipment()
        request = self._new_request(self.requester1, equipment=equipment1)

        with self.assertRaises(ValidationError):
            request.with_user(self.manager).write({'state': 'issued'})
        with self.assertRaises(ValidationError):
            request.with_user(self.manager).write({'state': 'returned'})

        self._assign_and_approve(request)
        with self.assertRaises(ValidationError):
            request.with_user(self.manager).write({'state': 'returned'})
        with self.assertRaises(ValidationError):
            request.with_user(self.manager).write({'state': 'new'})

        equipment2 = self._new_equipment()
        request2 = self._new_request(self.requester1, equipment=equipment2)
        self._assign_and_approve(request2)
        self._issue(request2)
        with self.assertRaises(ValidationError):
            request2.with_user(self.manager).write({'state': 'approved'})
        with self.assertRaises(ValidationError):
            request2.with_user(self.manager).write({'state': 'cancelled'})

        self._return(request2)
        with self.assertRaises(ValidationError):
            request2.with_user(self.manager).write({'state': 'issued'})
        with self.assertRaises(ValidationError):
            request2.with_user(self.manager).write({'state': 'new'})

    def test_08_cancellation_releases_equipment(self):
        equipment = self._new_equipment()
        request = self._new_request(self.requester1, equipment=equipment)

        with self.assertRaises(ValidationError):
            self._new_request(self.requester2, equipment=equipment)

        request.with_user(self.manager).action_cancel()
        self.assertEqual(request.state, 'cancelled')
        self.assertEqual(equipment.status, 'available')
        self.assertFalse(equipment.current_request_id)

        second = self._new_request(self.requester2, equipment=equipment)
        self.assertEqual(second.state, 'new')
        self.assertEqual(second.employee_id, self.requester2)

    # ------------------------------------------------------------------
    # Equipment availability and inventory rules
    # ------------------------------------------------------------------
    def test_09_equipment_availability_checks(self):
        equipment = self._new_equipment()
        request = self._new_request(self.requester1, equipment=equipment)
        second_equipment = self._new_equipment()

        # The item is reserved by the new request.
        with self.assertRaises(ValidationError):
            self._new_request(self.requester2, equipment=equipment)

        # Maintenance items cannot be requested.
        second_equipment.with_user(self.specialist1).action_set_maintenance()
        with self.assertRaises(ValidationError):
            self._new_request(self.requester1, equipment=second_equipment)

        # Damaged items cannot be requested either, even when status is available.
        damaged = self._new_equipment(condition='damaged')
        with self.assertRaises(ValidationError):
            self._new_request(self.requester1, equipment=damaged)

        # Retired items are unavailable.
        retired = self._new_equipment()
        retired.with_user(self.manager).action_retire()
        with self.assertRaises(ValidationError):
            self._new_request(self.requester2, equipment=retired)
        self.assertEqual(request.state, 'new')

    def test_10_inventory_constraints(self):
        equipment = self._new_equipment()

        with self.assertRaises(ValidationError):
            self.env['edu.equipment.item'].create(
                {
                    'name': 'Negative cost equipment',
                    'inventory_number': 'INV-NEG-001',
                    'category_id': self.category.id,
                    'purchase_cost': -10.0,
                }
            )
        with self.assertRaises(ValidationError):
            self.env['edu.equipment.item'].create(
                {
                    'name': 'Future purchase equipment',
                    'inventory_number': 'INV-FUTURE-001',
                    'category_id': self.category.id,
                    'purchase_date': fields.Date.today() + timedelta(days=10),
                }
            )

        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            with self.env.cr.savepoint():
                self.env['edu.equipment.item'].create(
                    {
                        'name': 'Duplicate inventory number',
                        'inventory_number': equipment.inventory_number,
                        'category_id': self.category.id,
                    }
                )
                self.env.flush_all()

    def test_11_equipment_inventory_actions(self):
        equipment = self._new_equipment()
        with self.assertRaises(AccessError):
            equipment.with_user(self.requester1).action_set_maintenance()

        equipment.with_user(self.specialist1).action_set_maintenance()
        self.assertEqual(equipment.status, 'maintenance')
        with self.assertRaises(AccessError):
            equipment.with_user(self.specialist1).action_retire()

        equipment.with_user(self.specialist1).action_restore()
        self.assertEqual(equipment.status, 'available')

        equipment.with_user(self.manager).action_retire()
        self.assertEqual(equipment.status, 'retired')
        with self.assertRaises(AccessError):
            equipment.with_user(self.requester1).action_unretire()

        equipment.with_user(self.manager).action_unretire()
        self.assertEqual(equipment.status, 'available')

        with self.assertRaises(AccessError):
            equipment.with_user(self.manager).write({'status': 'maintenance'})

        # Equipment with an open request cannot leave the available state.
        request = self._new_request(self.requester1, equipment=equipment)
        with self.assertRaises(ValidationError):
            equipment.with_user(self.specialist1).action_set_maintenance()
        self.assertEqual(request.state, 'new')

    # ------------------------------------------------------------------
    # Return condition, overdue and timeliness
    # ------------------------------------------------------------------
    def test_12_damaged_return_requires_repair_before_restore(self):
        equipment = self._new_equipment()
        request = self._new_request(self.requester1, equipment=equipment)
        self._assign_and_approve(request)
        self._issue(request)

        request.with_user(self.specialist1).write(
            {
                'condition_on_return': 'damaged',
                'return_note': 'Cracked screen and missing power adapter.',
            }
        )
        request.with_user(self.specialist1).action_return()
        self.assertEqual(request.state, 'returned')
        self.assertEqual(request.condition_on_return, 'damaged')
        self.assertEqual(equipment.status, 'maintenance')
        self.assertEqual(equipment.condition, 'damaged')

        with self.assertRaises(ValidationError):
            equipment.with_user(self.specialist1).action_restore()

        equipment.with_user(self.specialist1).write({'condition': 'good'})
        equipment.with_user(self.specialist1).action_restore()
        self.assertEqual(equipment.status, 'available')
        self.assertEqual(equipment.condition, 'good')

    def test_13_overdue_detection_and_late_return(self):
        late_equipment = self._new_equipment()
        late_request = self._new_request(
            self.requester1,
            equipment=late_equipment,
            expected_return_date=fields.Date.today() - timedelta(days=1),
        )
        self._assign_and_approve(late_request)
        self._issue(late_request)
        self.assertTrue(late_request.is_overdue)
        self.assertEqual(late_request.overdue_days, 1)
        self.assertEqual(late_request.return_status, 'overdue')

        overdue_found = self.env['edu.equipment.request'].search(
            [('is_overdue', '=', True)]
        )
        self.assertIn(late_request, overdue_found)

        self._return(late_request)
        self.assertFalse(late_request.is_overdue)
        self.assertEqual(late_request.return_status, 'failed')
        self.assertEqual(late_request.overdue_days, 1)
        failed_found = self.env['edu.equipment.request'].search(
            [('return_status', '=', 'failed')]
        )
        self.assertIn(late_request, failed_found)

        on_time_equipment = self._new_equipment()
        on_time_request = self._new_request(
            self.requester1, equipment=on_time_equipment
        )
        self._assign_and_approve(on_time_request)
        self._issue(on_time_request)
        self.assertFalse(on_time_request.is_overdue)
        self.assertEqual(on_time_request.return_status, 'on_time')
        self._return(on_time_request)
        self.assertEqual(on_time_request.return_status, 'met')
        self.assertEqual(on_time_request.overdue_days, 0)

    # ------------------------------------------------------------------
    # Server-side field protection and security
    # ------------------------------------------------------------------
    def test_14_system_fields_and_role_field_guards(self):
        equipment = self._new_equipment()
        request = self._new_request(self.requester1, equipment=equipment)
        self._assign_and_approve(request)
        self._issue(request)

        for field_name, value in (
            ('number', 'HACK-001'),
            ('employee_id', self.requester2.id),
            ('actual_issue_date', fields.Date.today()),
            ('issued_by_id', self.requester1.id),
            ('condition_on_issue', 'damaged'),
        ):
            with self.assertRaises(AccessError):
                request.with_user(self.manager).write({field_name: value})

        # A specialist cannot rename the request or change its equipment.
        with self.assertRaises(AccessError):
            request.with_user(self.specialist1).write({'name': 'Renamed'})
        with self.assertRaises(AccessError):
            request.with_user(self.specialist1).write(
                {'equipment_id': self._new_equipment().id}
            )

        # The requester cannot change any field through the ORM.
        with self.assertRaises(AccessError):
            request.with_user(self.requester1).write(
                {'expected_return_date': fields.Date.today() + timedelta(days=30)}
            )

        # Directly changing the managed inventory status is forbidden.
        with self.assertRaises(AccessError):
            request.equipment_id.with_user(self.manager).write(
                {'status': 'maintenance'}
            )

    def test_15_record_rules_for_requests(self):
        equipment1 = self._new_equipment()
        equipment2 = self._new_equipment()
        equipment3 = self._new_equipment()
        request1 = self._new_request(self.requester1, equipment=equipment1)
        request2 = self._new_request(self.requester2, equipment=equipment2)
        request3 = self._new_request(self.requester1, equipment=equipment3)
        self._assign_and_approve(request1, specialist=self.specialist1)
        self._assign_and_approve(request3, specialist=self.specialist2)

        Request = self.env['edu.equipment.request']
        requester1_ids = set(Request.with_user(self.requester1).search([]).ids)
        requester2_ids = set(Request.with_user(self.requester2).search([]).ids)
        specialist1_ids = set(Request.with_user(self.specialist1).search([]).ids)
        specialist2_ids = set(Request.with_user(self.specialist2).search([]).ids)
        manager_ids = set(Request.with_user(self.manager).search([]).ids)

        self.assertEqual(requester1_ids, {request1.id, request3.id})
        self.assertEqual(requester2_ids, {request2.id})
        self.assertEqual(specialist1_ids, {request1.id})
        self.assertEqual(specialist2_ids, {request3.id})
        self.assertTrue({request1.id, request2.id, request3.id}.issubset(manager_ids))

        # Reading another user's request directly must fail.
        with self.assertRaises(AccessError):
            request2.with_user(self.requester1).read(['name'])
        with self.assertRaises(AccessError):
            request2.with_user(self.specialist1).read(['name'])
        with self.assertRaises(AccessError):
            request1.with_user(self.specialist2).read(['name'])
        with self.assertRaises(AccessError):
            request1.with_user(self.requester2).read(['name'])

        # A manager sees every request.
        self.assertEqual(
            request1.with_user(self.manager).read(['name'])[0]['name'],
            'Test equipment request',
        )

    def test_16_states_and_report_for_demo_flow(self):
        equipment = self._new_equipment()
        request = self._new_request(self.requester1, equipment=equipment)
        self._assign_and_approve(request)
        self._issue(request)
        self._return(request, condition='fair')

        self.assertEqual(request.state, 'returned')
        self.assertEqual(request.return_status, 'met')
        self.assertEqual(equipment.condition, 'fair')
        self.assertEqual(equipment.status, 'available')

        # Read access to the report action is enough to verify the binding.
        report = self.env.ref('edu_equipment.action_report_equipment_handover')
        self.assertEqual(report.model, 'edu.equipment.request')
        self.assertEqual(report.report_type, 'qweb-pdf')
