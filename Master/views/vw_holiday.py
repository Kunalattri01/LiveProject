from django.shortcuts import render, redirect
from django.views import View
from Database.models import *
from django.contrib import messages

class HolidayView(View):
    def get(self,request):
        
        unit_dropdown = Unit.objects.filter(active = True).values('unit_code','unit_name').order_by('unit_name')
        holiday_data = Holiday.objects.all()
        selected_data = Holiday.objects.filter(holiday_code = request.GET.get('holiday_code')).first()
        
        context = {
            "show_input_block": True,
            "base_rights": request.base_rights,
            'unit_dropdown': unit_dropdown,
            'holiday_data': holiday_data,
            'selected_data':selected_data,
        }
        return render(request,'holiday.html',context)
    
    def post(self,request):

        holiday_code = request.POST.get('holiday_code')
        hoilday_title = request.POST.get('holiday_title')
        hoilday_date = request.POST.get('holiday_date')
        holiday_unit = request.POST.getlist('unit')
        hoilday_type = request.POST.get('holiday_type')
        active = request.POST.get('active')
        
        if not holiday_code:
            last_code = Holiday.objects.values('code_id').last()
            code_id = int(last_code['code_id']) + 1 if last_code else 1
            holiday_code = f"Holiday{code_id}"

        data = {
            'hoilday_title': hoilday_title,
            'hoilday_date': hoilday_date,
            'holiday_unit': ','.join(holiday_unit),
            'hoilday_type': hoilday_type,
            'active': active,
        }
        is_data = Holiday.objects.filter(holiday_code = holiday_code)
        
        if is_data.exists():
            is_data.update(**data)
            messages.warning(request,'Data has been updated successfully.')
        else:
            Holiday.objects.create(**data,code_id = code_id, holiday_code = holiday_code, entry_by = Employee.objects.get(empcode = request.session.get('userid')))
            messages.success(request,'Data Has been Saved Successfully.')
    
        return redirect('HolidayPage')