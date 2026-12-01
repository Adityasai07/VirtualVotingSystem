from django import forms
from django.utils import timezone
from .models import Voter
class RegistrationForm(forms.ModelForm):
    consent=forms.BooleanField(label='I consent to storage of my reference photograph for face verification.')
    class Meta:
        model=Voter
        exclude=['voter_id','photo','registered_at','is_active']
        widgets={'date_of_birth':forms.DateInput(attrs={'type':'date'}),'address':forms.Textarea(attrs={'rows':3})}
    def clean_date_of_birth(self):
        value=self.cleaned_data['date_of_birth']
        if value>timezone.localdate(): raise forms.ValidationError('Date of birth cannot be in the future.')
        return value
    def clean_email(self): return self.cleaned_data['email'].lower()
class FaceLoginForm(forms.Form):
    voter_id=forms.CharField(max_length=24,label='Voter ID')
    def clean_voter_id(self): return self.cleaned_data['voter_id'].strip().upper()
