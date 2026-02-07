from django.views import View
from django.shortcuts import render, redirect
from Database.models import *
from django.http import JsonResponse
from django.contrib import messages 
from django.db.models import F

class TnaTemplateView(View):
    def get(self,request):
        
        # buyer_data = Buyer_Mt.objects.filter(active = True).values('buyer_code','buyer_name').order_by('buyer_name')
        buyer_data = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code",buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
        ordergrp_data = OrderGroup.objects.filter(active=True).values().order_by('order_group_code','order_group_name').order_by('order_group_name')
        dgm = Employee.objects.filter(emp_desg='desg/0005', active = True).values('empcode','empname').order_by('empname')
        activity_data = Activity.objects.filter(active=True).values('activity_id','activity_name').order_by('activity_name')
        saved_template = Tna_Template_Mt.objects.values('description')
        
        if call:= request.GET.get('call'):
            if call == 'get_dropdown':
                activity = request.GET.get('activity')
                              
                if activity:
                    subactivity_data = list(SubActivity.objects.filter(activity_id = activity,active=True).values('sub_activity_id','sub_activity_name').order_by('sub_activity_name'))
                    return JsonResponse(subactivity_data,safe=False)
                else:
                    return JsonResponse(data=[],safe=False)
            elif call == 'get_base_activity':
                base_activity = request.GET.get('base_activity')
                if base_activity:
                    subbase_Activity = list(SubActivity.objects.filter(activity_id = base_activity,active=True).values('sub_activity_id','sub_activity_name').order_by('sub_activity_name'))
                    return JsonResponse(subbase_Activity,safe=False)
                else:
                    return JsonResponse(data=[],safe=False)
            elif call == 'saved_template':
                SavedTemplate = request.GET.get('savedRecord')
                if SavedTemplate:
                    Saved_Record = list(Tna_Template_Mt.objects.filter(description=SavedTemplate).values())
                    
                    return JsonResponse(Saved_Record,safe=False)
                else:
                    return JsonResponse(data=[],safe=False)
            elif call == 'get_data':
                Mt_Id = request.GET.get('Mt_Id')
                if Mt_Id:
                    templates = list(Tna_Template_Dt.objects.filter(tna_template_mt_id = Mt_Id).values().order_by('seq_no'))
                    subactivity_data = list(SubActivity.objects.filter(active=True).values('sub_activity_id','sub_activity_name', 'activity_id').order_by('sub_activity_name'))
                    context = {
                        'Saved_Record' : templates,
                        'subactivity_data' : subactivity_data
                    }
                    return JsonResponse(context,safe=False)
                else:
                    return JsonResponse(data=[],safe=False)
                    

        context = {
            'show_input_block': True,
            'base_rights': request.base_rights,
            'buyer_data': buyer_data,
            'ordergrp_data': ordergrp_data,
            'dgm': dgm,
            'activity_data': activity_data,
            'saved_template': saved_template,
            # 'subactivity_data': subactivity_data,
        }
        
        return render(request,'TNA/tna_template.html',context)
     
    def post(self,request):
        
            counter = request.POST.get('counter')
            tna_template_mt_id = request.POST.get('tna_mt_id')
            description = request.POST.get('description')
            days_from = request.POST.get('start_day')
            days_to = request.POST.get('final_day')
            buyer_code = request.POST.get('buyer')
            order_grp = request.POST.get('order_grp')
            dgm = request.POST.get('dgm')
            print(counter)
            
            if not tna_template_mt_id:
                last_code = Tna_Template_Mt.objects.values('tna_template_mt_id').last()
                tna_template_mt_id = int(last_code['tna_template_mt_id'])+ 1 if last_code else 1
            
            is_data = Tna_Template_Mt.objects.filter(tna_template_mt_id=tna_template_mt_id, description=description)
            
            if not is_data:
                last_code = Tna_Template_Mt.objects.values('tna_template_mt_id').last()
                tna_template_mt_id = int(last_code['tna_template_mt_id'])+ 1 if last_code else 1
            
            data = {
                'description': description,
                'days_from': days_from,
                'days_to': days_to,
                'buyer_code': Buyer_Mt.objects.get(buyer_code =buyer_code),
                'order_grp': OrderGroup.objects.get(order_group_code=order_grp),
                'dgm': Employee.objects.get(empcode = dgm)
            }
            is_data =Tna_Template_Mt.objects.filter(tna_template_mt_id=tna_template_mt_id) 
            
            if is_data.exists():
                is_data.update(**data)
                messages.warning(request,f'Template "{description}" has been Updated')
            else:
                Tna_Template_Mt.objects.create(**data,tna_template_mt_id=tna_template_mt_id,created_by = Employee.objects.get(empcode = request.session.get('userid')))
                messages.success(request,f'New Template "{description}" has been Created') 
            
            for i in range(int(counter)+1):
                
                seq_no = request.POST.get(f'seq_no[{i}]')
                activity = request.POST.get(f'activity[{i}]')
                sub_activity = request.POST.get(f'sub_activity[{i}]')
                days_from = request.POST.get(f'days_from[{i}]')
                days_req = request.POST.get(f'days_req[{i}]')
                base_activity = request.POST.get(f'base_activity[{i}]')
                base_sub_activity = request.POST.get(f'sub_base_activity[{i}]')
                display_status = request.POST.get(f'active[{i}]') or 0
                print('seq_no',seq_no)
                print('activity',activity)
                print('sub_activity',sub_activity)
                print('days_from',days_from)
                print('days_req',days_req)
                print('base_activity',base_activity)
                print('base_sub_activity',base_sub_activity)
                print('display_status',display_status)
                
                data =  {
                    'tna_template_mt_id': Tna_Template_Mt.objects.get(tna_template_mt_id=tna_template_mt_id),
                    'seq_no':seq_no,
                    'activity': Activity.objects.get(activity_id=activity),
                    'sub_activity': SubActivity.objects.get(sub_activity_id=sub_activity),
                    'days_from': days_from,
                    'days_req': days_req,
                    'base_activity': Activity.objects.get(activity_id=base_activity),
                    'base_sub_activity': SubActivity.objects.get(sub_activity_id=base_sub_activity),
                    'display_status': display_status,
                }
                is_data = Tna_Template_Dt.objects.filter(tna_template_mt_id=tna_template_mt_id,seq_no=seq_no)
                
                if is_data.exists():
                    is_data.update(**data)
                      
                else:
                    Tna_Template_Dt.objects.create(**data,created_by=Employee.objects.get(empcode = request.session.get('userid'))) 
                               

            return redirect('TnaTemplatePage')