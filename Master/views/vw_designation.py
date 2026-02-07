from django.views import View
from django.shortcuts import render , redirect
from Database.models import *

class DesignationView(View):
    def get(self,request):

        desg_data = Designation.objects.all()
        selected_data = Designation.objects.filter(desg_code = request.GET.get('desg_code')).first()

        context = {
            "desg_data": desg_data,
            "selected_data": selected_data,
            "show_input_block": True,
            "base_rights" : request.base_rights,
        }

        return render(request,"designation.html",context)

    def post(self,request):

        desg_code = request.POST.get("desg_code")
        desg_name = request.POST.get("desg_name")
        active = request.POST.get("active")

        if not desg_code:
            last_code = Designation.objects.values('code_id').last()
            code_id = int(last_code['code_id']) + 1 if last_code else 1
            desg_code = f"desg/{code_id:04d}"

        is_data = Designation.objects.filter(desg_code = desg_code)

        data = {
            "desg_name": desg_name,
            "active": active
        }

        if is_data.exists():
            is_data.update(**data)
        else:
            Designation.objects.create(code_id=code_id,desg_code=desg_code, **data)
            
        return redirect("DesignationPage")