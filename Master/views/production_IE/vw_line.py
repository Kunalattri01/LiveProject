from django.views import View
from django.shortcuts import render , redirect
from Database.models import *
from django.http import JsonResponse
from django.contrib import messages

class LineMasterView(View):
    def get(self,request):
        
        # ===============================[ ajax for floor DropDown ] =====================
        
        if call := request.GET.get("call"):
            unit = request.GET.get("unit")
            if call == "get_data" and unit: 
                floor_dtl = list(Floor.objects.filter(unit = unit,active=True).values('floor_code','floor_name').order_by("floor_name"))
                
                return JsonResponse(floor_dtl,safe=False)
            
            else:
                return JsonResponse([],safe=False)
        
        
        
        # ================================[ Default Data ] =======================
        
        floor_data = Floor.objects.filter(active = True).values('floor_code','floor_name').order_by("floor_name")
        unit_data = Unit.objects.filter(active=True).values('unit_code','unit_name').order_by('unit_name')
        line_data = Line.objects.all()
        selected_data = Line.objects.filter(line_code = request.GET.get("line_code")).first()

        
        context = {
            "show_input_block": True,
            "floor_data":floor_data,
            "unit_data":unit_data,
            "line_data":line_data,
            "selected_data":selected_data,
            "base_rights" : request.base_rights,
        }
        
        return render(request,"./production_IE/line.html", context)
    
    
    def post(self,request):
        
        line_code = request.POST.get("line_code")
        line_name = request.POST.get("line_name")
        floor_code = request.POST.get("floor")
        line_type = request.POST.get("line_type")
        unit = request.POST.get("unit")
        active = request.POST.get("active")
        
        if not line_code:
            last_line_code = Line.objects.values('code_id').last()
            code_id = int(last_line_code['code_id']) + 1 if last_line_code else 1
            line_code = f"Line{code_id}"

        data = {
            "line_name":line_name,
            "floor_code":Floor.objects.get(floor_code=floor_code),
            "line_type":line_type,
            "unit":Unit.objects.get(unit_code=unit),
            "active":active,
        }
        
        is_data = Line.objects.filter(line_code=line_code)
        
        if is_data.exists():
            is_data.update(**data)
            messages.warning(request,"Data has Been Updated Successfully")
            
        else:
            Line.objects.create(code_id = code_id , line_code=line_code,**data)
            messages.success(request,"Data has Been Saved Successfully")
            
        # id = models.AutoField(primary_key=True,db_column="Id")
        # code_id = models.IntegerField(db_column="Code_Id")
        
        # line_code = models.CharField(max_length=50,db_column="Line_Code",unique=True)
        # line_name = models.CharField(max_length=150,db_column="Line_Name")
        # floor_code = models.ForeignKey(Floor,on_delete=models.CASCADE,db_column="Floor_Id",to_field="floor_code")
        
        # line_type = models.CharField(max_length=150,db_column="Line_Type")
        # unit = models.ForeignKey(Unit , on_delete=models.CASCADE,db_column="Unit",to_field="unit_code")
        # active = models.BooleanField(default=True,db_column="Active")
            
        return redirect("LineMasterPage")