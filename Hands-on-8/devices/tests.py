from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from io import StringIO

from .models import Device


class DeviceModelTests(TestCase):
	def test_default_and_string_representation(self):
		device = Device.objects.create(device_id='RTR-01', device_name='Core Router',
									   device_type='Router', ip_address='10.0.0.1', location='Chennai')
		self.assertEqual(device.status, 'Online')
		self.assertEqual(str(device), 'RTR-01 - Core Router')

	def test_device_id_is_unique(self):
		Device.objects.create(device_id='RTR-01', device_name='Core Router',
							  device_type='Router', ip_address='10.0.0.1', location='Chennai')
		with self.assertRaises(IntegrityError), transaction.atomic():
			Device.objects.create(device_id='RTR-01', device_name='Other',
								  device_type='Switch', ip_address='10.0.0.2', location='Mumbai')

	def test_device_registered_in_admin(self):
		self.assertIn(Device, admin.site._registry)


class DeviceViewTests(TestCase):
	def setUp(self):
		Device.objects.create(device_id='RTR-01', device_name='Core Router', device_type='Router',
							  ip_address='10.0.0.1', location='Chennai')
		Device.objects.create(device_id='SW-01', device_name='Edge Switch', device_type='Switch',
							  ip_address='10.0.0.2', status='Offline', location='Mumbai')

	def test_dashboard_counts(self):
		response = self.client.get('/')
		self.assertEqual([response.context[key] for key in ('total', 'online', 'offline', 'locations')],
						 [2, 1, 1, 2])
		self.assertContains(response, '/admin/devices/device/add/')

	def test_inventory_and_combined_filters(self):
		response = self.client.get('/devices/', {'q': 'mumbai', 'device_type': 'Switch', 'status': 'Offline'})
		self.assertContains(response, 'Edge Switch')
		self.assertNotContains(response, 'Core Router')
		self.assertEqual(response.context['device_type'], 'Switch')
		self.assertEqual(response.context['status'], 'Offline')

	def test_search_fields(self):
		for search in ('RTR-01', 'core', '10.0.0.1', 'chennai'):
			with self.subTest(search=search):
				self.assertContains(self.client.get('/devices/', {'q': search}), 'Core Router')

	def test_empty_state(self):
		self.assertContains(self.client.get('/devices/', {'q': 'missing'}), 'No devices found.')


class SeedDeviceTests(TestCase):
	def test_seed_counts_and_idempotency(self):
		first, second = StringIO(), StringIO()
		call_command('seed_devices', stdout=first)
		call_command('seed_devices', stdout=second)
		self.assertIn('Created: 15; existing: 0; current total: 15', first.getvalue())
		self.assertIn('Created: 0; existing: 15; current total: 15', second.getvalue())
		self.assertEqual(Device.objects.filter(status='Online').count(), 11)
		self.assertEqual(Device.objects.filter(status='Offline').count(), 4)
		self.assertEqual(Device.objects.values('location').distinct().count(), 5)
		for device_type in Device.DeviceType.values:
			self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)
		self.assertEqual(Device.objects.filter(location='Chennai').count(), 3)
		self.assertEqual(Device.objects.filter(device_name__icontains='router').count(), 5)

	def test_existing_device_is_preserved(self):
		Device.objects.create(device_id='RTR-001', device_name='Learner Device', device_type='Server',
							  ip_address='192.168.1.2', status='Offline', location='Learner Site')
		output = StringIO()
		call_command('seed_devices', stdout=output)
		device = Device.objects.get(device_id='RTR-001')
		self.assertEqual((device.device_name, device.device_type, device.ip_address, device.status, device.location),
						 ('Learner Device', 'Server', '192.168.1.2', 'Offline', 'Learner Site'))
		self.assertIn('Created: 14; existing: 1; current total: 15', output.getvalue())


class DeviceAdminTests(TestCase):
	def test_admin_inventory_search_filter_and_add_form(self):
		user = get_user_model().objects.create_superuser(username='test-admin', password=None)
		self.client.force_login(user)
		Device.objects.create(device_id='RTR-01', device_name='Core Router', device_type='Router',
							  ip_address='10.0.0.1', location='Chennai')
		Device.objects.create(device_id='SW-01', device_name='Edge Switch', device_type='Switch',
							  ip_address='10.0.0.2', status='Offline', location='Mumbai')
		response = self.client.get('/admin/devices/device/', {'q': 'Edge', 'status__exact': 'Offline',
															  'device_type__exact': 'Switch'})
		self.assertContains(response, 'Edge Switch')
		self.assertNotContains(response, 'Core Router')
		self.assertContains(response, 'Add device')
		self.assertContains(self.client.get('/admin/devices/device/add/'), 'Device name')
