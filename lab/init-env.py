#!/usr/bin/env python3
"""Create lab-only credentials; never overwrite existing configuration."""
import base64
import os
import secrets
import uuid
from pathlib import Path


def create(path):
    values = {
        'OPENCTI_VERSION': '7.261124.0',
        'OPENCTI_ADMIN_EMAIL': 'admin@opencti.local',
        'OPENCTI_ADMIN_PASSWORD': secrets.token_urlsafe(32),
        'OPENCTI_ADMIN_TOKEN': str(uuid.uuid4()),
        'OPENCTI_ENCRYPTION_KEY': base64.b64encode(secrets.token_bytes(32)).decode(),
        'OPENCTI_HEALTH_KEY': secrets.token_hex(24),
        'MINIO_ROOT_USER': 'opencti-lab',
        'MINIO_ROOT_PASSWORD': secrets.token_urlsafe(32),
        'RABBITMQ_USER': 'opencti',
        'RABBITMQ_PASSWORD': secrets.token_urlsafe(32),
        'IMPORT_CONNECTOR_ID': str(uuid.uuid4()),
        'EXPORT_CONNECTOR_ID': str(uuid.uuid4()),
    }
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise SystemExit('.env already exists; kept unchanged.')
    with os.fdopen(fd, 'w') as f:
        f.write('\n'.join(f'{k}={v}' for k,v in values.items())+'\n')
    print('Created private .env with unique secrets (mode 0600). Values are not printed.')


if __name__ == '__main__':
    create(Path(__file__).resolve().parent / '.env')
