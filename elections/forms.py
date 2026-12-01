from django import forms
from .models import Election,Candidate
class ElectionForm(forms.ModelForm):
    num_parties=forms.IntegerField(min_value=1,max_value=30,label='Number of candidates / parties')
    class Meta:
        model=Election
        fields=['title','description']
class CandidateForm(forms.ModelForm):
    class Meta:
        model=Candidate
        fields=['name','party','symbol','photo']
    def clean_photo(self):
        photo=self.cleaned_data.get('photo')
        if photo:
            from face_auth.services import read_capture
            from django.core.files.base import ContentFile
            return ContentFile(read_capture(upload=photo),name='candidate.jpg')
        return photo
