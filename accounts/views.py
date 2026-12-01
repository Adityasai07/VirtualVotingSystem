import logging, time
from django.shortcuts import render,redirect,get_object_or_404
from django.contrib import messages
from django.contrib.auth import logout
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError
from django.http import FileResponse,Http404
from django.db import IntegrityError,transaction
from face_auth import services
from .forms import RegistrationForm,FaceLoginForm
from .models import Voter
from .auth import voter_required
from .security import throttled
logger=logging.getLogger(__name__)
def register(request):
    form=RegistrationForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        if throttled(request):
            form.add_error(None,'Too many attempts. Try again in 15 minutes.')
        else:
            voter=None
            try:
                raw=services.read_capture(request.POST.get('capture',''),request.FILES.get('photo'))
                photo=services.validate_reference(raw)
                voter=form.save(commit=False); voter.photo=photo
                with transaction.atomic(): voter.save()
                request.session.cycle_key();request.session['voter_pk']=voter.pk;request.session['face_at']=time.time()
                messages.success(request,'Voter created successfully. Keep your Voter ID safe.')
                return redirect('voter_id')
            except (ValidationError,IntegrityError) as exc:
                if voter and voter.photo and voter.photo._committed: voter.photo.delete(save=False)
                form.add_error(None,'Registration conflicts with an existing record.' if isinstance(exc,IntegrityError) else exc)
            except (RuntimeError,ImportError):
                logger.exception('Face engine unavailable during registration')
                form.add_error(None,'Face verification service is unavailable. Please try again later.')
    return render(request,'accounts/camera_form.html',{'form':form,'title':'Register to vote','registration':True})
def voter_login(request):
    form=FaceLoginForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        if throttled(request): form.add_error(None,'Too many attempts. Try again in 15 minutes.')
        else:
            try:
                raw=services.read_capture(request.POST.get('capture',''),request.FILES.get('photo'))
                voter=Voter.objects.filter(voter_id=form.cleaned_data['voter_id'],is_active=True).first()
                if voter and services.matches(voter.photo,raw):
                    request.session.cycle_key();request.session['voter_pk']=voter.pk;request.session['face_at']=time.time()
                    messages.success(request,'Face matched. You are verified for five minutes.')
                    return redirect('profile')
                form.add_error(None,'Verification failed. Check your Voter ID and retake your photo.')
            except ValidationError as exc: form.add_error(None,exc)
            except (RuntimeError,ImportError,OSError):
                logger.exception('Face verification unavailable')
                form.add_error(None,'Face verification service is unavailable. Please try again later.')
    return render(request,'accounts/camera_form.html',{'form':form,'title':'Voter sign in'})
@voter_required
def profile(request): return render(request,'accounts/profile.html',{'voter':request.voter})
@voter_required
def voter_id(request): return render(request,'accounts/voter_id.html',{'voter':request.voter})
def voter_photo(request,pk):
    if not (request.user.is_authenticated and request.user.is_staff):
        if request.session.get('voter_pk')!=pk or time.time()-request.session.get('face_at',0)>300: raise Http404
    voter=get_object_or_404(Voter,pk=pk)
    try: return FileResponse(voter.photo.open('rb'),content_type='image/jpeg')
    except OSError: raise Http404
@require_POST
def signout(request):
    logout(request)
    return redirect('home')

from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
class StaffCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model=User
        fields=['username','first_name','last_name','email']
@user_passes_test(lambda user:user.is_authenticated and user.is_superuser)
def staff_register(request):
    form=StaffCreationForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        user=form.save(commit=False);user.is_staff=True;user.save()
        messages.success(request,'Administrator account created.')
        return redirect('manage')
    return render(request,'form.html',{'form':form,'title':'Register administrator'})
