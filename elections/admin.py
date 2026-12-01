# Election mutations use the dedicated staff UI and its transaction locks.
from django.contrib import admin
from .models import Election,Candidate,Vote
class AuditAdmin(admin.ModelAdmin):
    def has_add_permission(self,request): return False
    def has_change_permission(self,request,obj=None): return False
    def has_delete_permission(self,request,obj=None): return False
admin.site.register([Election,Candidate,Vote],AuditAdmin)
