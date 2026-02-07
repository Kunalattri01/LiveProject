from django.views import View
from django.shortcuts import render , redirect
from Database.models import *

class DepartmentView(View):
    def get(self,request):

        dept_data = Department.objects.all()
        selected_data = Department.objects.filter(dept_code = request.GET.get('dept_code')).first()

        context = {
            "dept_data": dept_data,
            "selected_data": selected_data,
            "base_rights" : request.base_rights,
            "show_input_block": True,
        }

        return render(request,"department.html",context)
    
    def post(Self,request):

        dept_code = request.POST.get("dept_code")
        dept_name = request.POST.get("dept_name")
        active = request.POST.get("active")

        if not dept_code:
            last_code = Department.objects.values('code_id').last()
            code_id = int(last_code['code_id']) + 1 if last_code else 1
            dept_code = f"dept/{code_id:04d}"
        
        is_data = Department.objects.filter(dept_code = dept_code)
        
        data = {
            "dept_name": dept_name,
            "active": active
        }

        if is_data.exists():
            is_data.update(**data)
        else:
            Department.objects.create(code_id=code_id,dept_code=dept_code,**data)

        return redirect("DepartmentPage")