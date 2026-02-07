from django.shortcuts import render , redirect
from django.views import View
from Database.models import *

class SubDepartmentView(View):
    def get(self,request):

        subdept_data = SubDepartment.objects.all()
        selected_data = SubDepartment.objects.filter(sub_dept_code = request.GET.get('sub_dept_code')).first()
        dept_codes = Department.objects.values('dept_name',"dept_code").order_by("dept_name")


        context ={
            "base_rights" : request.base_rights,
            "subdept_data": subdept_data,
            "dept_codes": dept_codes,
            "selected_data": selected_data,
            "show_input_block": True,
        }
        return render(request,"subdepartment.html",context)

    def post(self,request):
        sub_dept_code = request.POST.get("sub_dept_code") 
        sub_dept_name = request.POST.get("sub_dept_name")
        dept_code = request.POST.get("dept_code")
        active = request.POST.get("active")

        if not sub_dept_code:
            last_subdept_code = SubDepartment.objects.values("code_id").last()
            code_id = int(last_subdept_code["code_id"]) +1 if last_subdept_code else 1
            sub_dept_code = f"subDept/{code_id:04d}"

        is_data = SubDepartment.objects.filter(sub_dept_code = sub_dept_code)

        data = {
            "sub_dept_name":sub_dept_name,
            "active": active,
            "dept_code": Department.objects.get(dept_code = dept_code),
       }
        if is_data.exists():
            is_data.update(**data)
        else:
            SubDepartment.objects.create(sub_dept_code=sub_dept_code,code_id=code_id,**data)

        return redirect("SubDepartmentPage")