from django.views import View
from django.shortcuts import render , redirect
from Database.models import *
from django.contrib import messages

class FabricQualityView(View):
    def get(self, request):

        fabric_quality_data = FabricQuality.objects.all().order_by('quality_name')
        selected_data = FabricQuality.objects.filter(quality_code = request.GET.get('quality_code')).first()
        
        search_indices = list(range(4))
        
        context = {
            "fabric_quality_data": fabric_quality_data,
            "selected_data" : selected_data,
            "base_rights" : request.base_rights,
            'search_indices': search_indices,
            "show_input_block": True,
            
        }
        return render(request, "fabricquality.html" ,context)

    def post(self, request):

        quality_code = request.POST.get("quality_code")
        quality_name = request.POST.get("quality_name")
        active = request.POST.get("active")
        is_lining = request.POST.get('is_lining')

        if not quality_code:
            last_quality_code = FabricQuality.objects.values('code_id').last()
            code_id = int(last_quality_code['code_id']) + 1 if last_quality_code else 1
            quality_code = f"FabQlty-{code_id:04d}"

        is_data = FabricQuality.objects.filter(quality_code = quality_code)
        existing_record = FabricQuality.objects.filter(quality_name = quality_name , is_lining = is_lining)

        data ={
            "quality_name": quality_name,
            "is_lining":is_lining,
            "active": active,
        }
            
        if is_data.exists():
            is_data.update(**data)
            messages.warning(request,f'Quality [ {quality_name} ] updated Succesfully.')
            
        elif existing_record.exists():
            messages.warning(request,f'Record for the quality [ {quality_name} ] already exists')
            return redirect('FabricQualityPage')
        
        else:
            FabricQuality.objects.create(code_id=code_id,quality_code=quality_code,**data)
            messages.success(request,f'Quality [ {quality_name} ] created Succesfully.')

        return redirect("FabricQualityPage")