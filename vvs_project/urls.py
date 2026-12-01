from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from django.views.generic import TemplateView,RedirectView
from django.http import JsonResponse
from django.db import connection
from accounts import views as a
from elections import views as e
def health(request):
    with connection.cursor() as cursor: cursor.execute('SELECT 1')
    return JsonResponse({'status':'ok'})
urlpatterns=[path('accounts/staff-register/',a.staff_register,name='staff_register'),path('',TemplateView.as_view(template_name='home.html'),name='home'),path('health/',health),path('admin/',admin.site.urls),path('accounts/login/',auth_views.LoginView.as_view(template_name='registration/login.html'),name='login'),path('accounts/logout/',a.signout,name='logout'),path('accounts/register/',a.register,name='register'),path('accounts/voter-login/',a.voter_login,name='voter_login'),path('accounts/profile/',a.profile,name='profile'),path('accounts/voter-id/',a.voter_id,name='voter_id'),path('media/voters/<int:pk>/',a.voter_photo,name='voter_photo'),path('media/candidates/<int:pk>/',e.candidate_photo,name='candidate_photo'),path('elections/',e.election_list,name='elections'),path('elections/<int:pk>/vote/',e.ballot,name='ballot'),path('elections/manage/',e.manage,name='manage'),path('elections/create/',e.create,name='create'),path('elections/<int:pk>/candidates/',e.candidates,name='candidates'),path('elections/<int:pk>/control/',e.control,name='control'),path('elections/<int:pk>/results/',e.results,name='results')]
for old,target in [('Signup.html','login'),('voter_login.html','voter_login'),('test1.html','register'),('face_check','profile'),('vote','elections'),('index.html','register')]: urlpatterns.append(path(old,RedirectView.as_view(pattern_name=target,permanent=False)))
