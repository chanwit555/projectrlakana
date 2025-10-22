from django.core.management.base import BaseCommand
import os
from django.conf import settings


class Command(BaseCommand):
    help = 'Print email-related environment variables and Django settings for debugging'

    def handle(self, *args, **options):
        self.stdout.write('ENV vars:')
        self.stdout.write(f"EMAIL_HOST env: {os.environ.get('EMAIL_HOST')}")
        self.stdout.write(f"EMAIL_PORT env: {os.environ.get('EMAIL_PORT')}")
        self.stdout.write(f"EMAIL_HOST_USER env: {os.environ.get('EMAIL_HOST_USER')}")
        self.stdout.write(f"EMAIL_USE_TLS env: {os.environ.get('EMAIL_USE_TLS')}")
        self.stdout.write('')
        self.stdout.write('Django settings:')
        self.stdout.write(f"settings.EMAIL_BACKEND = {getattr(settings, 'EMAIL_BACKEND', None)}")
        self.stdout.write(f"settings.EMAIL_HOST = {getattr(settings, 'EMAIL_HOST', None)}")
        self.stdout.write(f"settings.EMAIL_PORT = {getattr(settings, 'EMAIL_PORT', None)}")
        self.stdout.write(f"settings.EMAIL_HOST_USER = {getattr(settings, 'EMAIL_HOST_USER', None)}")
        self.stdout.write(f"settings.EMAIL_USE_TLS = {getattr(settings, 'EMAIL_USE_TLS', None)}")
        self.stdout.write(f"settings.DEFAULT_FROM_EMAIL = {getattr(settings, 'DEFAULT_FROM_EMAIL', None)}")
