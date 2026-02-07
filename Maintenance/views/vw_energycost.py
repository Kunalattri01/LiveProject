from django.shortcuts import render, redirect
from django.views import View
from Database.models import *
from django.http import JsonResponse
import calendar

class EnergyCostView(View):
    def get(self, request):

        unit_data = Unit.objects.filter(active = True).values('unit_code','unit_name').order_by('unit_name')
        head_data = HeadMt.objects.filter(active = True).values('head_id','head_name').order_by('head_name')
        # sub_head_data = SubHeadMt.objects.filter(active = True).values('sub_head_id','sub_head_name').order_by('sub_head_name')

        # ============================= [ajax for dropdown]=========================================

        if call := request.GET.get('call'):
            head_id = request.GET.get("head_id")
            unit = request.GET.get('unit')
            if call =='get_data' and head_id and unit:
                dropdown = list(SubHeadMt.objects.filter(head_id = head_id,unit = unit,active=True).values('sub_head_id','sub_head_name'))

                return JsonResponse(dropdown,safe=False)
            else:
                return JsonResponse('',safe=False)
            


        # ============================ [ajax for thead shown] ========================================

        # if calls := request.GET.get('calls'):
        #     head_name = request.GET.get('head_id')
        #     if calls == 'gets_data' and head_name:
        #         thead_data = 
            
        # ============================= [ajax for Table Shown] ========================================

        if Call := request.GET.get('Call'):
            unit = request.GET.get('unit')
            head = request.GET.get('head')
            sub_head = request.GET.get('sub_head')
            month = request.GET.get('month')
            year = request.GET.get('year')

            if Call == 'get_data' and unit and head and sub_head and month and year:
                unit_data = list(Unit.objects.filter(unit_code=unit).values('unit_code','unit_name'))
                head = list(SubHeadMt.objects.filter(head_id = head,sub_head_id = sub_head,active=True).values('head_id','head_id__head_name'))
                sub_head = list(SubHeadMt.objects.filter(sub_head_id = sub_head,active=True).values('sub_head_id','sub_head_name'))

                # Generate days of the month
                year, month = int(year), int(month)  # Convert to integers
                days_in_month = calendar.monthrange(year, month)[1]
                days_list = [{'date': f'{year}-{month:02d}-{day:02d}', 'day': calendar.day_name[calendar.weekday(year, month, day)]} for day in range(1, days_in_month + 1)]


                #  data transformation 
                transformed_data = []
    
                for unit in unit_data:
                    transformed_data.append({
                        'unit_code': unit['unit_code'],
                        'unit_name': unit['unit_name'],
                        'head_code': head[0]['head_id'],
                        'head_name': head[0]['head_id__head_name'],
                        'sub_head_code': sub_head[0]['sub_head_id'],
                        'sub_head_name': sub_head[0]['sub_head_name'],
                        'date_list': days_list  # This will be the list of dates generated
                })
                
                # context = {
                #     'unit':unit,
                #     "head":head,
                #     "sub_head":sub_head,
                #     'days_list':days_list,

                # }
                # return JsonResponse(context,safe=False)

                return JsonResponse(transformed_data,safe=False)

    # ====================================== [Default] ===================================
        months = list(calendar.month_name)[1:]
        
        context = {
            "show_input_block":True,
            "unit_data":unit_data,
            "head_data":head_data,
            "months":months,
            'base_rights': request.base_rights,
        }
        return render(request,"energycost.html",context)
    def post(self , request):

        # use counter 
        
        return redirect("EnergyCostPage")