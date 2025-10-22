from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class LineUser(models.Model):
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    line_id = models.CharField(max_length=100, unique=True)
    display_name = models.CharField(max_length=200, blank=True, null=True)
    subscribed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.display_name or self.line_id} ({'sub' if self.subscribed else 'unsub'})"
