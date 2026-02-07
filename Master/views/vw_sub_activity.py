from django.views import View
from django.shortcuts import redirect, render
from Database.models import *
from django.contrib import messages

class SubActivityView(View):
    def get(self,request):
        
        activity_data = Activity.objects.filter(active = True).values('activity_id','activity_name').order_by('activity_name')
        subactivity_data = SubActivity.objects.all()
        selected_data = SubActivity.objects.filter(sub_activity_id = request.GET.get('sub_activity_id')).first()
        # print(selected_data.activity_id)
        search_indices = list(range(5))
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            "activity_data": activity_data,
            'search_indices': search_indices,
            'subactivity_data': subactivity_data,
            'selected_data': selected_data,
        }
        
        return render(request,'sub_activity.html',context)
    
    def post(self,request):
        
        sub_activity_id = request.POST.get('sub_activity_id')
        sub_activity_name = request.POST.get('sub_act_name')
        activity_id = request.POST.get('act_name')
        status = request.POST.get('status')
        active = request.POST.get('active')
        
        if not sub_activity_id:
            last_code = SubActivity.objects.values('sub_activity_id').last()
            sub_activity_id = int(last_code['sub_activity_id'])+1 if last_code else 1
        
        is_record = SubActivity.objects.filter(activity_id = activity_id,sub_activity_name = sub_activity_name)

        
        data = {
            'sub_activity_name': sub_activity_name,
            'activity_id': Activity.objects.get(activity_id = activity_id),
            'status': status,
            'active': active,
        }
        is_data = SubActivity.objects.filter(sub_activity_id = sub_activity_id)
        if is_data.exists():
            is_data.update(**data)
            messages.warning(request,'Data has been updated successfully.')
        elif is_record.exists():
            messages.warning(request,"Entry for the Same record already exists.")
            return redirect('SubActivityPage')
        else:
            SubActivity.objects.create(**data,sub_activity_id = sub_activity_id,created_by = Employee.objects.get(empcode = request.session.get('userid')))
            messages.success(request,"Data has been saved successfully.")
        return redirect('SubActivityPage')