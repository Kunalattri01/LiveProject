from django.shortcuts import render, redirect
from django.views import View
from Database.models import *
from django.contrib import messages

class ActivityView(View):
    def get(self,request):
        
        activity_data = Activity.objects.all()
        selected_data = Activity.objects.filter(activity_id = request.GET.get('activity_id')).first()
        search_indices = list(range(5))
        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            "activity_data":activity_data,
            "selected_data" :selected_data,
            "search_indices":search_indices,
        }
        
        return render(request,'activity.html', context)
    
    def post(self,request):
        
        activity_id = request.POST.get('activity_id')
        activity_name = request.POST.get('act_name')
        Sample_Type = request.POST.get('sam_type')
        type = request.POST.get('type')
        active = request.POST.get('active')
        
        if not activity_id:
            last_code = Activity.objects.values('activity_id').last()
            activity_id = int(last_code['activity_id'])+ 1 if last_code else 1
        
        data = {
            'activity_name': activity_name,
            'Sample_Type':Sample_Type,
            'type':type,
            'active':active,
        }   
        is_data = Activity.objects.filter(activity_id = activity_id)
        
        if is_data.exists():
            is_data.update(**data)
            messages.warning(request,'Data has been updated successfully.')
        else:
            Activity.objects.create(**data,activity_id=activity_id,created_by=Employee.objects.get(empcode = request.session.get('userid')))
            messages.success(request,"Data has been saved successfully.")
        return redirect('ActivityPage')