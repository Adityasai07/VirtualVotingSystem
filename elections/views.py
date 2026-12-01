from django.shortcuts import render,redirect,get_object_or_404
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import Count
from django.forms import modelformset_factory
from django.core.exceptions import ValidationError
from django.http import FileResponse,Http404
from accounts.auth import voter_required
from .models import Election,Candidate,Vote
from .forms import ElectionForm,CandidateForm
from .services import cast_vote,AlreadyVoted
@voter_required
def election_list(request): return render(request,'elections/list.html',{'elections':Election.objects.exclude(status='draft')})
@voter_required
def ballot(request,pk):
    election=get_object_or_404(Election,pk=pk)
    if Vote.objects.filter(voter=request.voter,election=election).exists(): return render(request,'elections/already_voted.html',status=409)
    if request.method=='POST':
        try:
            candidate_id=int(request.POST.get('candidate','0'))
            cast_vote(request.voter,election.pk,candidate_id)
            request.session.pop('face_at',None)
            messages.success(request,'Your vote has been recorded. Sign in again to continue.')
            return redirect('voter_login')
        except AlreadyVoted: return render(request,'elections/already_voted.html',status=409)
        except (ValidationError,ValueError) as exc: messages.error(request,'Select a valid candidate.' if isinstance(exc,ValueError) else exc.messages[0])
    return render(request,'elections/ballot.html',{'election':election})
@staff_member_required
def manage(request): return render(request,'elections/manage.html',{'elections':Election.objects.all()})
@staff_member_required
def create(request):
    form=ElectionForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        election=form.save(commit=False);election.created_by=request.user;election.save()
        request.session[f'candidate_count_{election.pk}']=form.cleaned_data['num_parties']
        return redirect('candidates',pk=election.pk)
    return render(request,'form.html',{'form':form,'title':'Create election'})
@staff_member_required
def candidates(request,pk):
    election=get_object_or_404(Election,pk=pk)
    count=request.session.get(f'candidate_count_{pk}',1)
    FormSet=modelformset_factory(Candidate,form=CandidateForm,extra=(max(count-1,0) if not election.candidates.exists() else 1),min_num=1,validate_min=True,max_num=30,validate_max=True)
    formset=FormSet(request.POST or None,request.FILES or None,queryset=election.candidates.all())
    if request.method=='POST' and formset.is_valid():
        names=[f.cleaned_data.get('name','').strip().casefold() for f in formset.forms if f.cleaned_data and f.cleaned_data.get('name')]
        if len(names)!=len(set(names)):
            messages.error(request,'Candidate names must be unique within this election.')
            return render(request,'elections/candidates.html',{'formset':formset,'election':election})
        with transaction.atomic():
            locked=Election.objects.select_for_update().get(pk=pk)
            if locked.status!='draft':
                messages.error(request,'Candidates can only be edited in draft elections.');return redirect('manage')
            for obj in formset.save(commit=False): obj.election=locked;obj.save()
        return redirect('manage')
    return render(request,'elections/candidates.html',{'formset':formset,'election':election})
@staff_member_required
def control(request,pk):
    election=get_object_or_404(Election,pk=pk)
    if request.method=='POST':
        with transaction.atomic():
            election=Election.objects.select_for_update().get(pk=pk)
            action=request.POST.get('action')
            if action=='open' and election.status=='draft' and election.candidates.exists(): election.status='open';election.save()
            elif action=='close' and election.status=='open': election.status='closed';election.save()
            elif action=='delete' and not election.vote_set.exists(): election.delete()
            else: messages.error(request,'Invalid action. Elections with votes cannot be deleted; close them to retain the audit history.')
        return redirect('manage')
    return render(request,'elections/control.html',{'election':election})
@staff_member_required
def results(request,pk):
    election=get_object_or_404(Election,pk=pk)
    return render(request,'elections/results.html',{'election':election,'candidates':election.candidates.annotate(total=Count('votes')).order_by('-total','name')})
def candidate_photo(request,pk):
    candidate=get_object_or_404(Candidate,pk=pk)
    if not candidate.photo: raise Http404
    try: return FileResponse(candidate.photo.open('rb'),content_type='image/jpeg')
    except OSError: raise Http404
