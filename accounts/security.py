import hashlib
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from .models import AuthThrottle
def throttled(request):
    # DB-backed across Gunicorn workers. Do not trust arbitrary forwarded IPs.
    key=hashlib.sha256(request.META.get('REMOTE_ADDR','unknown').encode()).hexdigest()
    with transaction.atomic():
        AuthThrottle.objects.get_or_create(key=key)
        row=AuthThrottle.objects.select_for_update().get(key=key)
        now=timezone.now()
        if now-row.window_start>timedelta(minutes=15): row.attempts=0; row.window_start=now
        if row.attempts>=10: return True
        row.attempts+=1; row.save()
    return False
