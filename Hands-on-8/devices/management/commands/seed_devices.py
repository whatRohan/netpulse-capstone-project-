from django.core.management.base import BaseCommand

from devices.models import Device


DEVICES = [
    ('RTR-001', 'Chennai Core Router', 'Router', '10.10.1.1', 'Online', 'Chennai'),
    ('RTR-002', 'Bengaluru Edge Router', 'Router', '10.20.1.1', 'Online', 'Bengaluru'),
    ('RTR-003', 'Hyderabad Core Router', 'Router', '10.30.1.1', 'Online', 'Hyderabad'),
    ('RTR-004', 'Coimbatore Edge Router', 'Router', '10.40.1.1', 'Offline', 'Coimbatore'),
    ('RTR-005', 'Mumbai Core Router', 'Router', '10.50.1.1', 'Online', 'Mumbai'),
    ('SWT-001', 'Chennai Distribution Switch', 'Switch', '10.10.2.1', 'Online', 'Chennai'),
    ('SWT-002', 'Bengaluru Access Switch', 'Switch', '10.20.2.1', 'Offline', 'Bengaluru'),
    ('SWT-003', 'Hyderabad Distribution Switch', 'Switch', '10.30.2.1', 'Online', 'Hyderabad'),
    ('SWT-004', 'Coimbatore Access Switch', 'Switch', '10.40.2.1', 'Online', 'Coimbatore'),
    ('SWT-005', 'Mumbai Distribution Switch', 'Switch', '10.50.2.1', 'Online', 'Mumbai'),
    ('SRV-001', 'Chennai Application Server', 'Server', '10.10.3.1', 'Online', 'Chennai'),
    ('SRV-002', 'Bengaluru Database Server', 'Server', '10.20.3.1', 'Online', 'Bengaluru'),
    ('SRV-003', 'Hyderabad Backup Server', 'Server', '10.30.3.1', 'Offline', 'Hyderabad'),
    ('SRV-004', 'Coimbatore Monitoring Server', 'Server', '10.40.3.1', 'Online', 'Coimbatore'),
    ('SRV-005', 'Mumbai Application Server', 'Server', '10.50.3.1', 'Offline', 'Mumbai'),
]


class Command(BaseCommand):
    help = 'Add the 15 NetPulse demo devices without changing existing records.'

    def handle(self, *args, **options):
        created_count = 0
        for device_id, name, device_type, ip_address, status, location in DEVICES:
            _, created = Device.objects.get_or_create(device_id=device_id, defaults={
                'device_name': name, 'device_type': device_type, 'ip_address': ip_address,
                'status': status, 'location': location,
            })
            created_count += int(created)
        self.stdout.write(f'Created: {created_count}; existing: {len(DEVICES) - created_count}; '
                          f'current total: {Device.objects.count()}')