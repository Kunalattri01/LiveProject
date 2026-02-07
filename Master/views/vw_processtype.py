from django.shortcuts import render , redirect
from django.views import View
from Database.models import *

class ProcessTypeView(View):
    def get(self, request):

        process_data = ProcessType.objects.all()
        selected_data = ProcessType.objects.filter(process_type_code = request.GET.get('process_type_code')).first()

        context = {
            "process_data": process_data,
            "selected_data" : selected_data,
            "base_rights" : request.base_rights,
            "show_input_block": True,
        }
        return render(request, "processtype.html",context)

    def post(self, request):
        
        process_type_code = request.POST.get("process_type_code")
        seq_no = request.POST.get("seq_no") or None
        screen_name = request.POST.get("screen_name")
        process_type_name = request.POST.get("process_type_name")
        active = request.POST.get("active")

        if not process_type_code:
            last_process_code = ProcessType.objects.values('code_id').last()
            code_id = int(last_process_code['code_id']) + 1 if  last_process_code else 1
            process_type_code = f"ProcessTyp-{code_id:04d}"

        is_data = ProcessType.objects.filter(process_type_code =  process_type_code)

        data = {
            "process_type_name" : process_type_name,
            "seq_no" : seq_no,
            "process_type" : screen_name,
            "active" : active,
        }
        if is_data.exists():
            is_data.update(**data)
        else:
            ProcessType.objects.create(code_id=code_id,process_type_code=process_type_code, **data)
        
        return redirect("ProcessTypePage")

