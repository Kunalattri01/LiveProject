from django.shortcuts import render, redirect
from django.views import View
from Database.models import *

class EmployeeView(View):
    def get(self, request):

        desg_data = Designation.objects.values("desg_name","desg_code")
        dept_data = Department.objects.values("dept_name","dept_code")
        unit_data = Unit.objects.values("unit_name" , "unit_code")
        sub_dept_data = SubDepartment.objects.values("sub_dept_code", "sub_dept_name")
        # country = Country.objects.values("country_code","country_name")

        emp_data = Employee.objects.all()
        selected_data = Employee.objects.filter(empcode = request.GET.get('empcode')).values().first()
        
        search_indices = list(range(12))
        context = {
            'emp_data' : emp_data,
            'selected_data' : selected_data,
            "desg_data": desg_data,
            "dept_data": dept_data,
            "unit_data": unit_data,
            "sub_dept_data":sub_dept_data,
            "show_input_block": True,
            "base_rights" : request.base_rights,
            'search_indices' : search_indices,
            # "country": country,
        }
        return render(request, "employee.html", context)

    def post(self, request):
        
        empcode = request.POST.get('empcode')
        empname = request.POST.get('empname')
        password = request.POST.get('password')
        apps_user_id = request.POST.get('apps_user_id')
        active = request.POST.get('active')
        emp_email = request.POST.get("email")
        emp_address = request.POST.get("address")
        emp_address1 = request.POST.get("address1")
        emp_unit = request.POST.get("emp_unit")
        emp_dept = request.POST.get("emp_dept")
        emp_sub_dept = request.POST.get("emp_sub_dept")
        emp_desg = request.POST.get("emp_desg")
        is_dgm = request.POST.get('is_dgm') or 0
        ext_right = request.POST.get('ext_right') or 0

        if not empcode:
            emp_data = Employee.objects.values('codeid').last()
            codeid = int(emp_data['codeid']) + 1 if emp_data else 1
            empcode = f"EMP/{codeid}"

        if empname and password:
            data = {
                'empname' : empname,
                'password' : password,
                'emp_email': emp_email,
                'emp_address': emp_address,
                'emp_address1': emp_address1,
                'emp_unit': Unit.objects.get(unit_code = emp_unit),
                'emp_dept': Department.objects.get(dept_code = emp_dept),
                'emp_sub_dept': SubDepartment.objects.get(sub_dept_code = emp_sub_dept),
                'emp_desg': Designation.objects.get(desg_code = emp_desg),
                'dgm': is_dgm,
                'ext_link_rights': ext_right,
                'active' : True if active == '1' else False



                # empcode = request.POST.get('empcode')
                # empname = request.POST.get('empname')
                # password = request.POST.get('password')
                # apps_user_id = request.POST.get('apps_user_id')
                # active = request.POST.get('active')
                # emp_email = request.POST.get("email")
                # emp_address = request.POST.get("address")
                # emp_address1 = request.POST.get("address1")
                # emp_unit = request.POST.get("emp_unit")
                # emp_dept = request.POST.get("emp_dept")
                # emp_sub_dept = request.POST.get("emp_sub_dept")
                # emp_desg = request.POST.get("emp_desg")
            }
            is_data = Employee.objects.filter(empcode = empcode)
            if is_data.exists():
                is_data.update(**data)
            else:
                Employee.objects.create(**data, empcode = empcode, codeid = codeid)

        return redirect("EmployeePage")
