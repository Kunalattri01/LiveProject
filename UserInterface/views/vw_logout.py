from django.shortcuts import render , redirect
from django.views import View
from django.contrib.auth import logout

class LogOutView(View):
    def get(self , request):
        request.session.flush()
        return redirect('LoginPage')
    
    def post(self , request):
        # logout(request)   yeh function q use kia yha   # Completely clears all session data
        return redirect('LoginPage')  # Redirect to the login LoginPage
    
    # logout ka view thik h okay 