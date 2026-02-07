from django.views import View
from django.shortcuts import render,redirect
from Database.models import *
from django.contrib import messages
from django.utils import timezone

class SeasonView(View):
    def get(self, request):
        
        season_data = Season_Mt.objects.all()
        selected_data = Season_Mt.objects.filter(code_id = request.GET.get('code_id')).first()
        search_indices = list(range(7))
        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            "season_data": season_data,
            'selected_data': selected_data,
            'search_indices': search_indices,
        }
        return render(request,'season.html',context)

    def post(self,request):
        
        season_name = request.POST.get('season_name')
        code_id = request.POST.get('code_id')
        active = request.POST.get('active')
        
        if not code_id:
            last_code = Season_Mt.objects.values('code_id').last()
            code_id = int(last_code['code_id']) + 1 if last_code else 1
        
        data = {
            'season_name': season_name,
            'active': active
        }
        is_exist = Season_Mt.objects.filter(season_name=season_name)
        is_data = Season_Mt.objects.filter(code_id=code_id)
        
        if is_data.exists():
            is_data.update(**data,modified_by=Employee.objects.get(empcode = request.session.get('userid')),modified_at=timezone.now())
            messages.warning(request,'Data has been updated successfully')
            
        elif is_exist.exists():
            messages.warning(request,f'Entry Exists for the season {season_name}')
            return redirect('SeasonPage')
        
        else:
            Season_Mt.objects.create(**data,code_id=code_id,entry_by=Employee.objects.get(empcode = request.session.get('userid')))
            messages.success(request,'Data has been saved Successfully')
        
        return redirect('SeasonPage')