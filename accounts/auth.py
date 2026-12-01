import time
from functools import wraps
from django.conf import settings
from django.shortcuts import redirect
from .models import Voter
def voter_required(view):
    @wraps(view)
    def wrapped(request,*args,**kwargs):
        voter=Voter.objects.filter(pk=request.session.get('voter_pk'),is_active=True).first()
        if not voter or time.time()-request.session.get('face_at',0)>settings.FACE_SESSION_SECONDS:
            request.session.pop('voter_pk',None)
            return redirect('voter_login')
        request.voter=voter
        return view(request,*args,**kwargs)
    return wrapped
