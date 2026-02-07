from django.views import View
from django.shortcuts import render , redirect
from Database.models import *
class HeadMasterView(View):
    def get(self,request):

        headmt_data = HeadMt.objects.all()
        unit_data = Unit.objects.values('unit_code',"unit_name")
        selected_data = HeadMt.objects.filter(head_id = request.GET.get('head_id')).first()

        context = {
            "base_rights" : request.base_rights,
            "headmt_data":headmt_data,
            "selected_data":selected_data,
            "unit_data":unit_data,
            "show_input_block":True,
        }
        return render(request,'maintenance/headmaster.html',context)
    
    def post(self,request):  # sourcery skip: avoid-builtin-shadow
        head_name = request.POST.get("head_name")
        head_id = request.POST.get("head_id")
        frequency = request.POST.get("frequency")
        type = request.POST.get("type")
        active = request.POST.get("active")

        if not head_id:
            last_head_id = HeadMt.objects.values('code_id').last()
            code_id = int(last_head_id['code_id']) + 1 if last_head_id else 1
            head_id = f"H{code_id}"

        data = {
            "head_name":head_name,
            "frequency":frequency,
            "type":type,
            "active":active,
        }
        is_data = HeadMt.objects.filter(head_id = head_id)

        if is_data.exists():
            is_data.update(**data)
        else:
            HeadMt.objects.create(code_id=code_id,head_id=head_id,**data)

        return redirect("HeadMasterPage")