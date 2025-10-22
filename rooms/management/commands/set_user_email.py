from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Set email for a user. Use --username or --owner to target the first owner without email.'

    def add_arguments(self, parser):
        parser.add_argument('--username', help='Username of the user to update')
        parser.add_argument('--email', help='Email address to set', required=True)
        parser.add_argument('--owner', action='store_true', help='Select the first owner user without an email')

    def handle(self, *args, **options):
        username = options.get('username')
        email = options.get('email')
        owner_flag = options.get('owner')

        from django.contrib.auth import get_user_model
        from django.db.models import Q
        User = get_user_model()

        user = None
        if username:
            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist:
                raise CommandError(f'User with username "{username}" not found')
        elif owner_flag:
            user = User.objects.filter(is_owner=True).filter(Q(email__isnull=True) | Q(email='')).first()
            if not user:
                raise CommandError('No owner user without an email found')
        else:
            raise CommandError('Specify --username or --owner')

        user.email = email
        user.save()
        self.stdout.write(self.style.SUCCESS(f'Set email for user {user.username} -> {user.email}'))
