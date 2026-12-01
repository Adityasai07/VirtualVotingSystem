import uuid
from django.db import models
from django.utils import timezone
from django.core.validators import RegexValidator
def voter_number(): return f'VVS-{timezone.now():%Y}-{uuid.uuid4().hex[:12].upper()}'
def voter_photo(instance, filename): return f'voters/{uuid.uuid4().hex}.jpg'
class Voter(models.Model):
    voter_id=models.CharField(max_length=24,unique=True,default=voter_number,editable=False)
    first_name=models.CharField(max_length=100)
    last_name=models.CharField(max_length=100)
    father_name=models.CharField(max_length=150)
    mother_name=models.CharField(max_length=150)
    gender=models.CharField(max_length=10,choices=[('male','Male'),('female','Female'),('other','Other')])
    date_of_birth=models.DateField()
    nation=models.CharField(max_length=100)
    religion=models.CharField(max_length=100)
    marital_status=models.CharField(max_length=12,choices=[('married','Married'),('unmarried','Unmarried')])
    mobile=models.CharField(max_length=16,validators=[RegexValidator(r'^\+?[0-9]{10,15}$','Enter a valid phone number.')])
    email=models.EmailField(unique=True)
    aadhar=models.CharField(max_length=12,unique=True,validators=[RegexValidator(r'^[0-9]{12}$','Enter 12 digits.')])
    address=models.TextField(max_length=1000)
    zip_code=models.CharField(max_length=12)
    photo=models.ImageField(upload_to=voter_photo,max_length=255)
    registered_at=models.DateTimeField(default=timezone.now,editable=False)
    is_active=models.BooleanField(default=True)
    @property
    def full_name(self): return f'{self.first_name} {self.last_name}'
    @property
    def age(self):
        today=timezone.localdate(); d=self.date_of_birth
        return today.year-d.year-((today.month,today.day)<(d.month,d.day))
    def __str__(self): return self.voter_id
class AuthThrottle(models.Model):
    key=models.CharField(max_length=64,unique=True)
    attempts=models.PositiveIntegerField(default=0)
    window_start=models.DateTimeField(default=timezone.now)
