import os

def debug():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dilglgrc4a.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH?"
        ) from exc
    execute_from_command_line(['manage.py', 'runserver'])

if __name__ == '__main__':
    debug()