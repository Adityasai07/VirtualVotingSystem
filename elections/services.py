from django.db import transaction,IntegrityError
from django.core.exceptions import ValidationError
from .models import Election,Candidate,Vote
class AlreadyVoted(Exception): pass
def cast_vote(voter,election_id,candidate_id):
    try:
        with transaction.atomic():
            # All election mutations use this same lock, including close/delete.
            election=Election.objects.select_for_update().get(pk=election_id)
            if election.status!='open': raise ValidationError('This election is not open.')
            candidate=Candidate.objects.filter(pk=candidate_id,election=election).first()
            if not candidate: raise ValidationError('Select a candidate from this election.')
            if Vote.objects.filter(voter=voter,election=election).exists(): raise AlreadyVoted
            Vote.objects.create(voter=voter,election=election,candidate=candidate)
    except IntegrityError:
        if Vote.objects.filter(voter=voter,election_id=election_id).exists(): raise AlreadyVoted
        raise
