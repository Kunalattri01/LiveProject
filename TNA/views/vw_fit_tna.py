from django.shortcuts import render,redirect
from django.views import View
from Database.models import *
from django.utils import timezone
from django.db.models import F
from django.http import JsonResponse
from django.contrib import messages
from django.db import connection

class FitTnaView(View):  
    def get(self, request):
        
        buyer_name = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code",buyer_name =F("buyer_code__buyer_name")).order_by('buyer_name')
        cbr_code = CBRMt.objects.filter(is_cancel = False).values('cbr_code')
        order_rcv_date = CBRMt.objects.filter(is_cancel = False).values('order_rcv_date')
        special = list(GlobalPermissions.objects.filter(deleted=False,user_id=request.session.get('userid'),perm_type = "Other",menu_code='MU0065').values_list('perm_code',flat=True))
        
        # =================================== [ Ajax for Dropdown Options ] =============================
        with connection.cursor() as cursor:
        
            if call:= request.GET.get('call'):
                if call == 'get_dropdown':
                    
                    buyer = request.GET.get('buyer')
                    
                    if buyer:
                        sql = """ select style_no from Sample_Inquiry_Mt m
                                    join Sample_Inquiry_Dt d on m.INQ_Code = d.INQ_Code and d.Closed_Status = 1 and d.Closed_Date is not null
                                    join Buyer_Mt b on m.Buyer_Code = b.App_Buyer_Code 
                                    where m.Is_Drop = 0 and b.Buyer_Code = %s
                                    and m.Drop_on is null and m.Drop_by is null """
                                                
                        cursor.execute(sql,(buyer,))
                        style_no = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        # style_no = list(CBRMt.objects.filter(buyer_code = buyer,is_cancel = False).values('style_no'))
                        return JsonResponse(style_no,safe=False)
                    else:
                        return JsonResponse([],safe=False)
                    
                    
                elif call == 'get_grid':
                    
                    templates = request.GET.get('templates')
                    Tna_code = request.GET.get('tna_code')
                    
                    print('templates : ', templates)
                    print('Tna_code :', Tna_code)
                    
                    if templates and Tna_code:
                        print('if --- ')
                        saved_data = list(Tna_Dt.objects.filter(tna_code = Tna_code,template_mt_id=templates).values('days_from','is_approved','days_req','actual_date','tna_status','comment_pdf',tna_dt_id = F('id'),activity_=F('activity__activity_id'),sub_activity_= F('sub_activity__sub_activity_id'),base_activity_=F('base_activity__activity_id'),base_sub_activity_=F('base_sub_activity__sub_activity_id'),activity_name =F('activity__activity_name'),sub_activity_name=F('sub_activity__sub_activity_name')))
                        print('saved_data : ', saved_data)
                        return JsonResponse(saved_data,safe=False)
                    
                    elif templates:
                        print('elif --- ')
                        report_data = list(Tna_Template_Dt.objects.filter(tna_template_mt_id = templates,display_status=True).values('days_from','days_req',tna_dt_id = F('id'),activity_=F('activity__activity_id'),sub_activity_= F('sub_activity__sub_activity_id'),base_activity_=F('base_activity__activity_id'),base_sub_activity_=F('base_sub_activity__sub_activity_id'),activity_name =F('activity__activity_name'),sub_activity_name=F('sub_activity__sub_activity_name')).order_by('seq_no'))
                        return JsonResponse(report_data,safe=False)
                    
                    else:
                        print('else --- ')
                        return JsonResponse([],safe=False)
                    
                    
                elif call == 'get_inputs':
                    
                    style_no = request.GET.get('style_no')
                    buyer = request.GET.get('buyer')
                    
                    if style_no:
                        
                        sql_2 = """ select s.INQ_Code, s.Order_Rcv_Date, s.Ex_Factory_Date, t.Ex_Factory_Date as Saved_EX_Factory, t.Tna_code, S.ORDER_NO from Sample_Inquiry_Mt s
                            join Buyer_Mt b on s.Buyer_Code = b.App_Buyer_Code
                            left join Tna_Mt t on s.Buyer_Code = b.App_Buyer_Code and s.Style_No = t.Style_No
                            where b.Buyer_Code = %s and s.Style_No = %s """
                                        
                        cursor.execute(sql_2,(buyer, style_no))
                        input_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        inq_code = [row['INQ_Code'] for row in input_data][0]
                        order_date = [row['Order_Rcv_Date'] for row in input_data][0]
                        # ex_factory = [row['Ex_Factory_Date'] for row in input_data][0]
                        ex_factory = [row['Saved_EX_Factory'] for row in input_data][0]
                        
                        if not ex_factory:
                            ex_factory = [row['Ex_Factory_Date'] for row in input_data][0]
                            
                        tna_code = [row['Tna_code'] for row in input_data][0]
                        
                        # cbr_code = list(CBRMt.objects.filter(style_no=style_no).values('cbr_code','order_rcv_date','pcd_date','order_no'))
                        # order_date = list(CBRMt.objects.filter(is_cancel = False,style_no=style_no).values('order_rcv_date'))                    
                        # cbr_codes = [item['cbr_code'] for item in cbr_code]
                        # ex_factory = list(CBRDt.objects.filter(cbr_code__in=cbr_codes).values('ex_factory_date'))
                        # pcd_date = list(CBRMt.objects.filter(is_cancel=False,style_no=style_no).values('pcd_date'))
                        # tna_code = list(Tna_Mt.objects.filter(style_no = style_no,buyer_code=buyer).values('tna_code'))

                        # order_date_obj = order_date[0]['order_rcv_date'] 
                        
                        # if pcd_date and order_date:
                        #     pcd_date_obj = pcd_date[0]['pcd_date']
                        #     pcd_days = ((pcd_date_obj - order_date_obj).days) - 2
                        
                        if order_date and ex_factory:
                            # ex_factory_obj = ex_factory[0]['ex_factory_date']
                            # day_difference = (ex_factory_obj - order_date_obj).days
                            day_difference = (ex_factory - order_date).days
                            template = list(Tna_Template_Mt.objects.filter(
                                days_from__lte = day_difference,
                                days_to__gte = day_difference,
                                buyer_code=buyer).values('description','tna_template_mt_id'))
                            
                        else:
                            day_difference = None
                            # template = []
                            pcd_days = []
                            # tna_code = []
                        
                        context = {
                            # 'mt_dtls': cbr_code,
                            'mt_dtls': input_data,
                            'ex_factory': ex_factory,
                            'day_difference':day_difference,
                            'template': template,
                            # 'pcd_days': pcd_days,
                            'tna_code': tna_code,
                        }
                        return JsonResponse(context,safe=False)
                    else:
                        print('else----')
                        return JsonResponse([],safe=False)
                
        
        context = {
            "show_input_block": True,
            "dropdown_buyer": buyer_name,
            # "style_name": style_no,
            'special': special[0] if special else None,
            # "cbr_code": cbr_code,
            # "order_rcv_date": order_rcv_date,
            "base_rights": request.base_rights,
            
        }
        return render(request,"fit_tna.html",context)
    
    def post(self,request):
        
        tna_code = request.POST.get('tna_code')
        buyer_code = request.POST.get('buyer')
        style_no = request.POST.get('style_no')
        
        order_no = request.POST.get('order_no') or ''
        cbr_code = request.POST.get('cbr_code')
        
        exfactory = request.POST.get('exfactory')
        
        template_mt_id = request.POST.get('templates')
        lead_time = request.POST.get('leadtime')
        counter = request.POST.get('counter') or 0
        
        if not tna_code:
            last_code = Tna_Mt.objects.values('auto_no').last()
            auto_no = int(last_code['auto_no'])+1 if last_code else 1
            current_date = timezone.now().strftime("%d%m%y")
            tna_code = f"TNA/{current_date}/{auto_no}"
            
        data = {
            'buyer_code': Buyer_Mt.objects.get(buyer_code = buyer_code),
            'style_no': style_no,
            'ex_factory_date': exfactory,
            'order_no': order_no,
            'template_mt_id': Tna_Template_Mt.objects.get(tna_template_mt_id = template_mt_id),
            'inq_code': cbr_code,
            'lead_time': lead_time,
        }
        is_data = Tna_Mt.objects.filter(tna_code = tna_code)
        
        if is_data.exists():
            is_data.update(**data)
            messages.warning(request,"updated")
        else:
            
            Tna_Mt.objects.create(auto_no = auto_no,tna_code = tna_code, entry_by = Employee.objects.get(empcode = request.session.get('userid')), **data)
            messages.success(request,f'Data is Saved Successfullly. {tna_code}')
        
        for i in range(int(counter)):
            
            days_from = request.POST.get(f'days_from_{i}')
            days_req = request.POST.get(f'days_{i}') or 0
            activity = request.POST.get(f'activity_{i}')
            sub_activity = request.POST.get(f'sub_activity_{i}')
            base_activity = request.POST.get(f'base_activity_{i}')
            base_sub_activity = request.POST.get(f'base_sub_activity_{i}')       
            plan_date = request.POST.get(f'planDate_{i}')
            tna_status = request.POST.get(f'status_{i}') or 1
            actual_date = request.POST.get(f'actualDate_{i}') or None       
            template_dt_id = request.POST.get(f'tna_dt_id_{i}')
            existing_pdf = request.POST.get(f'existing_pdf_{i}')
            is_approved = 1 if request.POST.get(f'is_approved_{i}') else 0
            
            if not existing_pdf:
                comment_pdf = request.FILES.get(f'buyer_cmt_{i}') or None
            else:
              comment_pdf = existing_pdf
            
            data = {
                'days_from': days_from,
                'days_req': days_req,
                'activity': Activity.objects.get(activity_id = activity),
                'sub_activity': SubActivity.objects.get(sub_activity_id = sub_activity),
                'base_activity': Activity.objects.get(activity_id = base_activity),
                'base_sub_activity': SubActivity.objects.get(sub_activity_id = base_sub_activity),
                'plan_date': plan_date,
                'tna_status': tna_status,
                'actual_date': actual_date,
                'comment_pdf': comment_pdf,
                'is_approved' : is_approved,
            }
            
            is_data = Tna_Dt.objects.filter(tna_code = tna_code, activity = Activity.objects.get(activity_id=activity), sub_activity = SubActivity.objects.get(sub_activity_id=sub_activity))
            
            if is_data.exists():
                design_instance = is_data.first()  # Get the existing instance

                # Update the instance fields with new data
                for field, value in data.items():
                    setattr(design_instance, field, value)

                # Set additional fields if images are present
                if comment_pdf:
                    design_instance.comment_pdf = comment_pdf  # Will save to upload_to directory
                if actual_date:
                    design_instance.actual_date = actual_date
                
                # Set the update metadata
                design_instance.updated_by = Employee.objects.get(empcode=request.session['userid'])
                design_instance.update_date = timezone.now()
                design_instance.save()  # This will save the instance and handle file uploads

                # is_data.update(**data,updated_by=Employee.objects.get(empcode = request.session.get('userid')))
            else:
                Tna_Dt.objects.create(**data,
                                tna_code = Tna_Mt.objects.get(tna_code=tna_code),
                                auto_no = Tna_Mt.objects.get(auto_no=auto_no),
                                # order_no = CBRMt.objects.get(order_no = order_no),
                                order_no = order_no,
                                # style_no = CBRMt.objects.get(style_no = style_no),
                                style_no = style_no,
                                buyer_code = Buyer_Mt.objects.get(buyer_code = buyer_code),
                                template_mt_id = Tna_Template_Mt.objects.get(tna_template_mt_id = template_mt_id),
                                template_dt_id = Tna_Template_Dt.objects.get(id = template_dt_id),
                                entry_by = Employee.objects.get(empcode = request.session.get('userid')))
        
        return redirect('FitTNAPage')