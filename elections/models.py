import uuid
from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError
def candidate_photo(instance,filename): return f'candidates/{uuid.uuid4().hex}.jpg'
class Election(models.Model):
    title=models.CharField(max_length=200)
    description=models.TextField(blank=True)
    status=models.CharField(max_length=10,choices=[('draft','Draft'),('open','Open'),('closed','Closed')],default='draft',db_index=True)
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created_at=models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.title
class Candidate(models.Model):
    election=models.ForeignKey(Election,on_delete=models.CASCADE,related_name='candidates')
    name=models.CharField(max_length=150)
    party=models.CharField(max_length=150)
    symbol=models.CharField(max_length=100)
    photo=models.ImageField(upload_to=candidate_photo,max_length=255,blank=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['election','name'],name='unique_election_candidate')]
    def __str__(self): return self.name
class Vote(models.Model):
    voter=models.ForeignKey('accounts.Voter',on_delete=models.PROTECT)
    election=models.ForeignKey(Election,on_delete=models.PROTECT)
    candidate=models.ForeignKey(Candidate,on_delete=models.PROTECT,related_name='votes')
    cast_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['voter','election'],name='one_vote_per_voter_election')]
        indexes=[models.Index(fields=['election','candidate'],name='vote_election_candidate_idx')]
    def clean(self):
        if self.candidate_id and self.election_id and self.candidate.election_id!=self.election_id: raise ValidationError('Candidate does not belong to this election.')
