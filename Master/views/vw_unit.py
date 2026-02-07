from django.shortcuts import render, redirect
from django.views import View
from Database.models import *

class UnitView(View):
    def get(self,request):

        unit_data = Unit.objects.all()
        selected_data = Unit.objects.filter(unit_code=request.GET.get('unit_code')).first()
        country_data = Country.objects.values('auto_country_code','country_name')
        state_data = State.objects.values('auto_state_code','state_name')
        city_data = City.objects.values('city_code','city_name')
    
        context={
            "unit_data":unit_data,
            "country_data": country_data,
            "selected_data": selected_data,
            "state_data": state_data,
            "city_data": city_data,
            "base_rights" : request.base_rights,
            "show_input_block": True,
        }

        return render(request,"unit.html",context)

    def post(self,request):

        unit_name = request.POST.get("unit_name")
        unit_address1 = request.POST.get("unit_address1")
        unit_address2 = request.POST.get("unit_address2")
        unit_country = request.POST.get("unit_country")
        unit_state = request.POST.get("unit_state")
        unit_city = request.POST.get("unit_city")
        unit_code = request.POST.get("unit_code")
        # created_by = Employee.objects.get(empcode = request.session['userid']),
        # current_at = datetime.now()
        # updated_by = Employee.objects.get(empcode = request.session['userid']),
        # updated_at = datetime.now()
        active = request.POST.get("active")


        if not unit_code:
            last_code = Unit.objects.values("code_id").last()
            code_id = int(last_code['code_id']) +1 if last_code else 1
            unit_code = f"unit/{code_id}"

        is_data = Unit.objects.filter(unit_code = unit_code)

        data = {
            "unit_name":unit_name,
            "unit_address1": unit_address1,
            "unit_address2": unit_address2,
            "unit_country": Country.objects.get(auto_country_code = unit_country),
            "unit_state":State.objects.get(auto_state_code = unit_state),
            "unit_city":City.objects.get(city_code=unit_city),
            "active":active,
        }
        if is_data.exists():
            is_data.update(**data)
        else:
            Unit.objects.create(
                code_id=code_id,
                unit_code=unit_code, **data
            )
        return redirect("UnitPage")