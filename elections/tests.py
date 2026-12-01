import datetime,tempfile
from unittest.mock import patch,MagicMock
from django.test import TestCase,override_settings
from django.contrib.auth.models import User
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.db import IntegrityError,transaction
from accounts.models import Voter
from .models import Election,Candidate,Vote
from .services import cast_vote,AlreadyVoted
class VotingTests(TestCase):
    def setUp(self):
        self.admin=User.objects.create_user('operator',password='correct-horse-battery',is_staff=True)
        self.voter=Voter.objects.create(first_name='Test',last_name='Only',father_name='Father',mother_name='Mother',gender='other',date_of_birth=datetime.date(1990,1,1),nation='India',religion='Unspecified',marital_status='unmarried',mobile='1234567890',email='test@example.com',aadhar='123456789012',address='Test only',zip_code='123456',photo='voters/test.jpg')
        self.election=Election.objects.create(title='Test',created_by=self.admin,status='open')
        self.candidate=Candidate.objects.create(election=self.election,name='One',party='Party',symbol='A')
    def sign_in(self):
        import time
        session=self.client.session;session['voter_pk']=self.voter.pk;session['face_at']=time.time();session.save()
    def test_duplicate_is_atomic(self):
        cast_vote(self.voter,self.election.pk,self.candidate.pk)
        with self.assertRaises(AlreadyVoted):cast_vote(self.voter,self.election.pk,self.candidate.pk)
        self.assertEqual(Vote.objects.count(),1)
        with self.assertRaises(IntegrityError),transaction.atomic():Vote.objects.create(voter=self.voter,election=self.election,candidate=self.candidate)
    def test_closed_election_and_foreign_candidate(self):
        other=Election.objects.create(title='Other',created_by=self.admin,status='open')
        with self.assertRaises(ValidationError):cast_vote(self.voter,other.pk,self.candidate.pk)
        self.election.status='closed';self.election.save()
        with self.assertRaises(ValidationError):cast_vote(self.voter,self.election.pk,self.candidate.pk)
        self.assertEqual(Vote.objects.count(),0)
    def test_face_session_required_and_expires(self):
        self.assertEqual(self.client.get(reverse('profile')).status_code,302)
        self.sign_in();self.assertEqual(self.client.get(reverse('profile')).status_code,200)
        session=self.client.session;session['face_at']=0;session.save()
        self.assertEqual(self.client.post(reverse('ballot',args=[self.election.pk]),{'candidate':self.candidate.pk}).status_code,302)
        self.assertFalse(Vote.objects.exists())
    def test_private_photo_and_staff_controls(self):
        self.assertEqual(self.client.get(reverse('voter_photo',args=[self.voter.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse('manage')).status_code,302)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('manage')).status_code,200)
        cast_vote(self.voter,self.election.pk,self.candidate.pk)
        self.client.post(reverse('control',args=[self.election.pk]),{'action':'delete'})
        self.assertTrue(Election.objects.filter(pk=self.election.pk).exists())
    def test_vote_session_cannot_spoof_voter(self):
        self.sign_in()
        self.client.post(reverse('ballot',args=[self.election.pk]),{'candidate':self.candidate.pk,'voterId':'fake'})
        self.assertEqual(Vote.objects.get().voter,self.voter)
        self.assertNotIn('face_at',self.client.session)
    def test_pages_render(self):
        for name in ['home','register','voter_login','login']:self.assertEqual(self.client.get(reverse(name)).status_code,200)
        self.sign_in()
        for name in ['profile','voter_id','elections']:self.assertEqual(self.client.get(reverse(name)).status_code,200)
        self.assertEqual(self.client.get(reverse('ballot',args=[self.election.pk])).status_code,200)
        self.client.force_login(self.admin)
        for name in ['create','manage']:self.assertEqual(self.client.get(reverse(name)).status_code,200)
        for name in ['candidates','results','control']:self.assertEqual(self.client.get(reverse(name,args=[self.election.pk])).status_code,200)
    @patch('accounts.views.services.matches',return_value=True)
    @patch('accounts.views.services.read_capture',return_value=b'photo')
    def test_face_login_success(self,read,matches):
        response=self.client.post(reverse('voter_login'),{'voter_id':self.voter.voter_id,'capture':'data'})
        self.assertRedirects(response,reverse('profile'))
        self.assertEqual(self.client.session['voter_pk'],self.voter.pk)
    @patch('accounts.views.services.matches',return_value=False)
    @patch('accounts.views.services.read_capture',return_value=b'photo')
    def test_face_login_mismatch(self,read,matches):
        response=self.client.post(reverse('voter_login'),{'voter_id':self.voter.voter_id,'capture':'data'})
        self.assertContains(response,'Verification failed')
        self.assertNotIn('voter_pk',self.client.session)
    def test_csrf(self):
        from django.test import Client
        self.assertEqual(Client(enforce_csrf_checks=True).post(reverse('voter_login'),{}).status_code,403)

    @patch('accounts.views.services.validate_reference')
    @patch('accounts.views.services.read_capture',return_value=b'photo')
    def test_registration_with_photo(self,read,validate):
        from django.core.files.base import ContentFile
        validate.return_value=ContentFile(b'normalized-photo',name='capture.jpg')
        values={'first_name':'New','last_name':'Voter','father_name':'Father','mother_name':'Mother','gender':'other','date_of_birth':'1995-01-01','nation':'India','religion':'Unspecified','marital_status':'unmarried','mobile':'1234567890','email':'new@example.com','aadhar':'999999999999','address':'Test only','zip_code':'123456','consent':'on','capture':'photo'}
        with tempfile.TemporaryDirectory() as media,override_settings(MEDIA_ROOT=media):
            response=self.client.post(reverse('register'),values)
            self.assertEqual(response.status_code,302)
            voter=Voter.objects.get(email='new@example.com')
            self.assertTrue(voter.voter_id.startswith('VVS-'))
            self.assertTrue(voter.photo.storage.exists(voter.photo.name))
            self.assertEqual(self.client.session['voter_pk'],voter.pk)
    def test_staff_registration_requires_superuser(self):
        self.assertEqual(self.client.get(reverse('staff_register')).status_code,302)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('staff_register')).status_code,302)
        self.admin.is_superuser=True;self.admin.save()
        self.assertEqual(self.client.get(reverse('staff_register')).status_code,200)
