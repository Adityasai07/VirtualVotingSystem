from django.contrib import admin
from .models import Voter
@admin.register(Voter)
class VoterAdmin(admin.ModelAdmin):
    list_display=['voter_id','first_name','last_name','is_active','registered_at']
    search_fields=['voter_id','first_name','last_name']
    readonly_fields=[f.name for f in Voter._meta.fields if f.name!='is_active']
    def has_add_permission(self,request): return False
    def has_delete_permission(self,request,obj=None): return False
