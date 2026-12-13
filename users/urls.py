from django.urls import path 
from users.views import sign_in,sign_up,logout_,user_dashboard
urlpatterns = [
    path('sign_up/',sign_up,name='sign_up'),
    path('sign_in/',sign_in,name='sign_in'),
    path('logout/',logout_,name='logout'),
    path('my-dashboard/',user_dashboard,name='my-dashboard'),
]
