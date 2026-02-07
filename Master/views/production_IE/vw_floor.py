from django.shortcuts import render, redirect
from django.views import View
from Database.models import *
from django.contrib import messages

class FloorMasterView(View):
    def get(self,request):

        selected_data = Floor.objects.filter(floor_code = request.GET.get('floor_code')).first()     
        
        print(selected_data)
        floor_data = Floor.objects.all()
        unit_data = Unit.objects.filter(active=True).values('unit_code','unit_name').order_by('unit_name')
        
        context = {
            "show_input_block": True,
            "floor_data":floor_data,
            "selected_data":selected_data,
            "unit_data": unit_data,
            "base_rights" : request.base_rights,
        }
        
        return render(request, "production_IE/floor.html" , context)
    
    def post(self,request):
        
        floor_code = request.POST.get("floor_code")
        floor_name = request.POST.get("floor_name")
        unit = request.POST.get("unit")
        active = request.POST.get('active')
        print(unit)
        print(floor_name)        
        if not floor_code:
            last_floor_code = Floor.objects.values('code_id').last()
            code_id = int(last_floor_code['code_id'])+1 if last_floor_code else 1
            floor_code = f"FLR_ID-{code_id}"
            
        is_data = Floor.objects.filter(floor_code = floor_code)
        
        data = {
            "floor_name":floor_name,
            "unit":Unit.objects.get(unit_code = unit),
            "active":active,
        }
        
        if is_data.exists():
            is_data.update(**data)
            
        else:  
            existing_floor = Floor.objects.filter(unit = unit,floor_name = floor_name).values_list('floor_name' ,flat=True)
            # existing_unit = Floor.objects.filter(unit = unit).values_list('unit' ,flat =True)
            # print(existing_floor)

            if floor_name in existing_floor :
                messages.warning(request,"The Data already Exists!")
                return redirect("FloorMasterPage")
                
            Floor.objects.create(
                code_id=code_id,
                floor_code=floor_code, **data
            )
            messages.success(request,"The Saved Successfully")

        return redirect("FloorMasterPage")