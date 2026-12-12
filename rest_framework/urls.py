"""
Login and logout views for the browsable API.

Add these to your root URLconf if you're using the browsable API and
your API requires authentication.

The urls must be namespaced as 'rest_framework', and you should make sure
your authentication settings include `SessionAuthentication`.

    urlpatterns = patterns('',
        ...
        url(r'^auth', include('rest_framework.urls', namespace='rest_framework'))
    )
"""
from __future__ import unicode_literals
from rest_framework.compat import url
from django.contrib.auth import views


app_name = 'rest_framework'
template_name = {'template_name': 'rest_framework/login.html'}

urlpatterns = [
    url(r'^login/$', views.LoginView.as_view(**template_name), name='login'),
    url(r'^logout/$', views.LogoutView.as_view(**template_name), name='logout'),
]
