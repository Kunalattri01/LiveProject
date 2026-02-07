from django.shortcuts import render, redirect
from django.views import View
from Database.models import Employee
from django.contrib import messages
from Database.models import *

class LoginView(View):
    def get(self,request):

        return render(request,'login.html')

    def post(self,request):
        userid = request.POST.get('userid')
        password = request.POST.get('password')
        
        restricted_url = "125.22.15.154"

        if userid and password:
            
            user_data = Employee.objects.filter(empcode = userid,password = password,active=True).first()
            
            if user_data:
                
                request_host = request.get_host().split(":")[0]  # Extract IP without port

                if request_host == restricted_url and user_data.ext_link_rights != True:
                    messages.error(request, "Access Denied: You are not authorized to log in externally.")
                    return redirect('LoginPage')
                
                user_info = Employee.objects.values("empname","emp_unit")
                request.session['userid'] = user_data.empcode
                request.session['password'] = user_data.password
                request.session['empname'] = user_data.empname
                request.session['emp_unit'] = user_data.emp_unit.unit_name
                
                return redirect("DashboardPage")
            
            else:
                
                messages.error(request,"Invalid credentials.")
                return redirect('/')
        else:
            
            messages.error(request, "Please enter both UserID and Password.")
            return redirect('LoginPage')