from django.http import HttpResponseRedirect
from django.urls import resolve
from django.conf import settings
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect

class RedirectToLoginMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # Check if the requested URL is valid
        if response.status_code == 404:
            try:
                resolve(request.path)
            except:
                return redirect('/')

        return response
