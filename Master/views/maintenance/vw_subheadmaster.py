from django.views import View
from django.shortcuts import render , redirect
from Database.models import *

class SubHeadMasterView(View):
    def get(self,request):

        Sub_headmt_data = SubHeadMt.objects.all()
        head_data = HeadMt.objects.filter(active=True).values('head_id','head_name').order_by('head_name')
        unit_data = Unit.objects.values('unit_code',"unit_name")
        selected_data = SubHeadMt.objects.filter(sub_head_id = request.GET.get("sub_head_id")).first()

        context = {
            "base_rights" : request.base_rights,
            "head_data": head_data,
            "selected_data":selected_data,
            "Sub_headmt_data":Sub_headmt_data,
            "unit_data":unit_data,
            "show_input_block":True,
        }
        return render(request,'maintenance/subheadmaster.html',context)
    
    def post(self,request):

        head_id = request.POST.get('head_id')
        sub_head_id = request.POST.get('sub_head_id')
        sub_head_name = request.POST.get('sub_head_name')
        unit = request.POST.get('unit')
        active = request.POST.get('active')

        if not sub_head_id:
            last_sub_head_id = SubHeadMt.objects.values('code_id').last()
            code_id = int(last_sub_head_id['code_id'])+ 1 if last_sub_head_id else 1
            sub_head_id = f"SH{code_id}"
        
        data ={
            'head_id': HeadMt.objects.get(head_id = head_id),
            'sub_head_name': sub_head_name,
            'unit': Unit.objects.get(unit_code = unit),
            'active': active,
        }

        is_data = SubHeadMt.objects.filter(sub_head_id = sub_head_id)

        if is_data.exists():
            is_data.update(**data)
        else:
            SubHeadMt.objects.create(code_id=code_id,sub_head_id=sub_head_id,**data)

        return redirect('SubHeadMasterPage')