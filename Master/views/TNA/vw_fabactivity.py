from django.views import View
from django.shortcuts import render, redirect
from django.contrib import messages
from Database.models import *

class FabActivityView(View):
    def get(self,request):
        
        activity_data = FabricActivity.objects.all()
        selected_data = FabricActivity.objects.filter(activity_code = request.GET.get('activity_code')).first()
        
        context = {
            "show_input_block": True,
            "base_rights" : request.base_rights,
            "selected_data":selected_data,
            "activity_data":activity_data,
        }
        return render(request,"TNA/fabactivity.html",context)
    
    def post(self ,request):
        
        activity_code = request.POST.get('activity_code')
        activity_name = request.POST.get('activity_name')
        seq_no = request.POST.get('seq_no')
        active = request.POST.get("active")
        
        if not activity_code:
            activity_data = FabricActivity.objects.values('code_id').last()
            code_id = int(activity_data['code_id']) + 1 if activity_data else 1
            activity_code = f"fabactivity{code_id}"  # Ensure 4 digit formatting
        
        is_data = FabricActivity.objects.filter(activity_code = activity_code)
             
        data = {
            "activity_name": activity_name,
            "seq_no": seq_no,
            "active": active,
        }
        if is_data.exists():
            is_data.update(**data)
            messages.warning(request,"Data has been Updated Successfully")
        else:
            FabricActivity.objects.create(
                code_id=code_id,
                activity_code=activity_code, **data
            )
            messages.success(request,"Data has been Saved Successfully")
        
        return redirect("FabActivityPage")