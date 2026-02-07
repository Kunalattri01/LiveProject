from django.views import View
from django.shortcuts import render , redirect
from Database.models import *

class FabricTypeView(View):
    def get(self, request):

        fabric_type_data = FabricType.objects.all()
        selected_data = FabricType.objects.filter(fabric_type_code = request.GET.get('fabric_type_code')).first()

        context = {
            "fabric_type_data": fabric_type_data,
            "selected_data" : selected_data,
            "base_rights" : request.base_rights,
            "show_input_block": True,
        }
        return render(request, "fabrictype.html",context)

    def post(self, request):

        fabric_type_name = request.POST.get("fabric_type_name")
        fabric_type_code = request.POST.get("fabric_type_code")
        active = request.POST.get("active")

        if not fabric_type_code:
            last_code = FabricType.objects.values('code_id').last()
            code_id = int(last_code['code_id']) + 1 if last_code else 1
            fabric_type_code = f"FabTyp-{code_id:04d}"

        is_data = FabricType.objects.filter(fabric_type_code = fabric_type_code)

        data = {
            "fabric_type_name": fabric_type_name,
            "active":active,
        }

        if is_data.exists:
            is_data.update(**data)
        else:
            FabricType.objects.create(fabric_type_code=fabric_type_code,code_id=code_id,**data)

        # form = EmployeeView(request.POST)
        return redirect("FabricTypePage")