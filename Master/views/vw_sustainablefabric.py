from django.views import View
from django.shortcuts import render , redirect
from Database.models import *

class SustainableFabricView(View):
    def get(self, request):

        su_fabric_data = SustainableFabric.objects.all()
        selected_data = SustainableFabric.objects.filter(su_fabric_code = request.GET.get('su_fabric_code')).first()

        context ={
            "su_fabric_data":su_fabric_data,
            "selected_data":selected_data,
            "show_input_block":True,
            "base_rights" : request.base_rights,
        }
        return render(request, "sustainablefabric.html",context)

    def post(self, request):

        su_fabric_name = request.POST.get("su_fabric_name")
        su_fabric_code = request.POST.get("su_fabric_code")
        active = request.POST.get("active")

        if not su_fabric_code:
            last_fabric_code = SustainableFabric.objects.values('code_id').last()
            code_id = int(last_fabric_code['code_id']) + 1 if last_fabric_code else 1
            su_fabric_code = f"SUSTFAB-{code_id:04d}"

        is_data = SustainableFabric.objects.filter(su_fabric_code = su_fabric_code)
        data ={
            "su_fabric_name":su_fabric_name,
            "active":active,
        }
        if is_data.exists():
            is_data.update(**data)
        else:
            SustainableFabric.objects.create(su_fabric_code=su_fabric_code,code_id=code_id, **data)
            

        return redirect("SustainableFabricPage")