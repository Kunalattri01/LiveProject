from django.shortcuts import render,redirect
from django.views import View 
from Database.models import *
from django.utils import timezone
from django.http import JsonResponse
from django.core.exceptions import ValidationError
from datetime import datetime, timedelta
from django.contrib import messages
# from django.core.mail import EmailMultiAlternatives
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.conf import settings
from django.db.models import F
from django.db import connections, connection
import os
# from Merchant.views import send_cbr_reminder
# from Merchant.views.vw_today_CBR import TodayCBR

# from django.core.mail import EmailMessage
# from django.template.loader import render_to_string
# from django.utils.html import strip_tags

class OrderdetailsView(View):
    def get(self,request):

        # ============================================= [ajax data] =============================================
        if call := request.GET.get('call'):
            cbr_code = request.GET.get("cbr_code")
            if call == 'get_data':
                hdr_data = list(CBRMt.objects.filter(cbr_code = cbr_code).values(
                            'cbr_date','buyer_code', 'style_no', 'order_no', 'order_rcv_date','product_category','season', 'order_group','contains_lining',
                            'shell_fab_type','shell_fab_qlty','shell_sustainable_fab','shell_fab_width','shell_fab_avg','lining_fab_qlty','lining_sustainable_fab',
                            'lining_fab_width','lining_fab_avg','process_type','pcd_date', 'garment_pic' , 'confirm_mail','dgm'
                        ))
                dtl_data = list(CBRDt.objects.filter(cbr_code = cbr_code).values(
                            'hit','ex_factory_date', 'qty', 'id'
                        ))                
                context = {
                    'hdr_data' : hdr_data,
                    'dtl_data' : dtl_data,
                    'base_rights' : request.base_rights, 
                }
                return JsonResponse(context,safe = False)
            
            elif call == 'get_selectedstyle':
                buyer = request.GET.get('buyer')
                
                if buyer:
                    
                    with connection.cursor() as cursor:
                        
                        sql_1 = """ select * from Sample_Inquiry_Mt Mt
                                        join Buyer_Mt B on Mt.Buyer_Code = B.App_Buyer_Code
                                        where B.Buyer_Code = %s """
                        cursor.execute(sql_1,(buyer,))
                        data_1 = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                        return JsonResponse(data_1,safe=False)
                    
                else:
                    return JsonResponse([],safe=False)
                
            
            elif call == 'get_fillDtls':
                Style = request.GET.get('Style')
                buyer = request.GET.get('buyer')
                
                if Style and buyer:
                    
                    with connection.cursor() as cursor:
                        
                        sql_2 = """ select * from Sample_Inquiry_Mt Mt
                                        join Buyer_Mt B on Mt.Buyer_Code = B.App_Buyer_Code
                                        where B.Buyer_Code = %s and Mt.Style_No = %s """
                        cursor.execute(sql_2,(buyer,Style))
                        fill_details = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                        return JsonResponse(fill_details,safe=False)
                    
                else:
                     return JsonResponse([],safe=False)
                        
                    
            
        # ============================================ [ajax to validate Style No] =================================
        if Call := request.GET.get('Call'):
            styleNo = request.GET.get('styleNo')
            if Call == 'get_data':
                old_style_no = list(CBRMt.objects.filter(style_no = styleNo).values('style_no'))

            return JsonResponse(old_style_no,safe=False)

        # ============================================= [default data] =============================================
        certificate_data = Certificate.objects.filter(active = True).values('certificate_name','certificate_code').order_by('certificate_name')
        sustainable_fabric_data = SustainableFabric.objects.filter(active = True).values('su_fabric_name','su_fabric_code').order_by("su_fabric_name")
        process_type_data = ProcessType.objects.filter(active=True,process_type = 'CBR').values('process_type_name','process_type_code').order_by("process_type_name")
        # buyer_data = Buyer_Mt.objects.values('buyer_name','buyer_code').order_by("buyer_name")
        buyer_data = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code",buyer_name =F("buyer_code__buyer_name")).order_by('buyer_name')
        fabric_quality_data = FabricQuality.objects.filter(active = True).values('quality_name','quality_code').order_by("quality_name")
        fabric_type_data = FabricType.objects.filter(active = True).values("fabric_type_name",'fabric_type_code').order_by("fabric_type_name")
        order_group_data = OrderGroup.objects.filter(active = True).values("order_group_code" , "order_group_name").order_by("order_group_name")
        currency_data = Currency.objects.filter(active = True).values("auto_currency_code","currency_code")
        product_categories = Product_Mt.objects.filter(active = True).values('code_id','product_name').order_by('product_name')
        seasons = Season_Mt.objects.filter(active=True).values('code_id','season_name').order_by('season_name')
        head_merchant = Employee.objects.filter(active=True,dgm=True).values('empname','empcode').order_by('empname')
        cbr_code_list = CBRMt.objects.values('cbr_code')  # filters := financial year ka, month (2 month data)

        process_type_values = CBRMt.objects.values_list('process_type')

        special = GlobalPermissions.objects.filter(deleted=False,user_id=request.session.get('userid'),perm_type = "Other").values_list('perm_code',flat=True)

        with connections['ORACLE'].cursor() as cursor:
            sql = f""" select distinct REPLACE(item_subgroup, ',', '') AS item_subgroup from item_mt where item_group='FABRIC' order by REPLACE(item_subgroup, ',', '') """
            cursor.execute(sql)
            dropdown_fabqlty = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            # print(dropdown_fabqlty)
            
            cursor.close()
            
        
        with connection.cursor() as cursor:
            sql_3 = """ select Quality_Name as ITEM_SUBGROUP from FabricQuality where Active = 1 and Is_Lining = 0 """
            cursor.execute(sql_3)
            shell_fabric = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_4 = """ select Quality_Name as ITEM_SUBGROUP from FabricQuality where Active = 1 and Is_Lining = 1 """
            cursor.execute(sql_4)
            lining_fabric = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
        # to show the distinct or non duplicte fabric quality for Shell   
        combined_shell = dropdown_fabqlty + shell_fabric

        shell_qlty =  []
        for row in combined_shell:
            is_exists = False
            for item in shell_qlty:
                if row['ITEM_SUBGROUP'] == item['ITEM_SUBGROUP']:
                    is_exists = True
                    break
            
            if not is_exists:    
                shell_qlty.append({
                    'ITEM_SUBGROUP': row['ITEM_SUBGROUP']
                })
                
        # to show the distinct or non duplicte fabric quality for Lining           
        combined_lining = dropdown_fabqlty + lining_fabric

        lining_qlty =  []
        for row in combined_lining:
            is_exists = False
            for item in lining_qlty:
                if row['ITEM_SUBGROUP'] == item['ITEM_SUBGROUP']:
                    is_exists = True
                    break
            
            if not is_exists:    
                lining_qlty.append({
                    'ITEM_SUBGROUP': row['ITEM_SUBGROUP']
                })     
              
        context = {
            'base_rights': request.base_rights,
            "certificate_data": certificate_data,
            "sustainable_fabric_data": sustainable_fabric_data,
            "process_type_data": process_type_data,
            "buyer_data": buyer_data,
            "fabric_quality_data": fabric_quality_data,
            "fabric_type_data": fabric_type_data,
            "cbr_code_list" : cbr_code_list,
            "order_group_data" : order_group_data,
            "currency_data": currency_data,
            "product_categories": product_categories,
            # "dropdown_fabqlty": dropdown_fabqlty,
            "shell_qlty": shell_qlty,
            "lining_qlty": lining_qlty,
            "seasons": seasons,
            "head_merchant":head_merchant,
            "show_input_block": True,
        }
        # send_cbr_reminder()
        # TodayCBR()
        return render(request, "orderdetails.html", context)
    

    def post(self,request):
        if counter := request.POST.get("counter"):
            
            counter = int(counter) + 1
            cbr_date = request.POST.get("cbr_date") or None
            cbr_code = request.GET.get("cbr_code")
            buyer_code = request.POST.get("buyer_code")
            style_no = request.POST.get("style_no")
            order_no = request.POST.get("order_no")
            order_rcv_date = request.POST.get("rcv_date") or None
            order_group = request.POST.get("order_group")
            product_category = request.POST.get("product_category")
            contains_lining = request.POST.get("is_lining") 
            season = request.POST.get("season")
            shell_fab_type = request.POST.getlist("shell_fab_type")
            shell_fab_qlty = request.POST.getlist("shell_fab_qlty")
            shell_sustainable_fab = request.POST.getlist("shell_sustainable")
            shell_fab_width = request.POST.get("shell_width") or None
            shell_fab_avg = request.POST.get("shell_average") or None
            lining_fab_qlty = request.POST.getlist("lining_fab_qlty")
            lining_sustainable_fab = request.POST.getlist("lining_sustainability")
            lining_fab_width = request.POST.get("lining_width") or None
            lining_fab_avg = request.POST.get("lining_average") or None
            process_type = request.POST.getlist("process_type")
            pcd_date = request.POST.get("pcd_date") or None
            garment_pic = request.FILES.get("garment_pickup")
            confirm_mail = request.FILES.get("confirm_mail")
            currency_code = Buyer_Mt.objects.filter(buyer_code = buyer_code).values('currency_code').first()
            currency_code = currency_code['currency_code']
            garment_pic_existing = request.POST.get("garment_pic_path")
            confirm_pic_existing = request.POST.get("confirm_pic_path")
            
            current_date = datetime.now()
            dgm = request.POST.get('merchant_head')
            
            # ======================= form Dates validation ========================================== 

            special = GlobalPermissions.objects.filter(deleted=False,user_id=request.session.get('userid'),perm_type = "Other").values_list('perm_code',flat=True)
                        
            cbr_date_formatted = datetime.strptime(cbr_date, "%Y-%m-%d").date()

            if 'Perm0075' not in special:
                if cbr_date_formatted < current_date.date():
                    messages.warning(request, "You't have right to do back date entry.")
                    return redirect('OrderDetailsPage')
            
                order_rcv_date_formatted = datetime.strptime(order_rcv_date, "%Y-%m-%d").date()  # Assuming order_date_str is in "YYYY-MM-DD" format
                pcd_date_formatted = datetime.strptime(pcd_date, "%Y-%m-%d").date()
                today = timezone.now().date()

                if cbr_date_formatted != today:
                    messages.warning(request,"Kindly Don't Do this")
                    return redirect('OrderDetailsPage') 

                elif pcd_date_formatted < cbr_date_formatted:
                    messages.warning(request,"Kindly Don't Do this 01")
                    return redirect('OrderDetailsPage') 
                
                # elif fod_date_formatted < cbr_date_formatted:
                #     messages.warning(request,"Kindly Don't do this 02")
                #     return redirect('OrderDetailsPage') 

                elif order_rcv_date_formatted < (cbr_date_formatted - timedelta(days=2)):
                    messages.warning(request, "Order received date cannot be more than 2 days back.")
                    return redirect('OrderDetailsPage') 
            
            
            
            # ===================== Form Images Validation ===========================================
            valid_extensions = ['.jpg', '.jpeg']
            max_size = 2 * 1024 * 1024

            # garment picture
            # if garment_pic and garment_pic_existing:
            #     garment_pic_ext = os.path.splitext(garment_pic.name)[1].lower()

            #     if garment_pic.size > max_size:
            #         return JsonResponse({'error': 'Excess file size for garment_pic.'})

            #     if garment_pic_ext not in valid_extensions:
            #         return JsonResponse({'error': 'Unsupported file extension for garment_pic.'})

            #     new_garment_pic_path = f"uploaded_images/{cbr_code}{garment_pic_ext}"
            #     renamed_garment_pic = new_garment_pic_path

            if garment_pic:
                garment_pic_ext = os.path.splitext(garment_pic.name)[1].lower()

                if garment_pic.size > max_size:
                    return JsonResponse({'error': 'Excess file size for garment_pic.'})

                if garment_pic_ext not in valid_extensions:
                    return JsonResponse({'error': f'Unsupported file extension for confirm_mail. Allowed extensions are: {", ".join(valid_extensions)}.'}, status=400)

                renamed_garment_pic = garment_pic
            else:
                renamed_garment_pic = garment_pic_existing


            # =====================[confirm mail Image validation]=========================

            # if confirm_mail and confirm_pic_existing:
            #     confirm_mail_ext = os.path.splitext(confirm_mail.name)[1].lower()

            #     if confirm_mail.size > max_size:
            #         return JsonResponse({'error': 'Excess file size for garment_pic.'})

            #     if confirm_mail_ext not in valid_extensions:
            #         return JsonResponse({'error': 'Unsupported file extension for garment_pic.'})

            #     new_confirm_pic_path = f"confirm_mail/{cbr_code}{confirm_mail_ext}"
            #     renamed_confirm_pic = new_confirm_pic_path


            if confirm_mail:
                confirm_mail_ext = os.path.splitext(confirm_mail.name)[1].lower()

                if confirm_mail.size > max_size:
                    return JsonResponse({'error': 'Excess file size for garment_pic.'})

                if confirm_mail_ext not in valid_extensions:
                    return JsonResponse({'error': f'Unsupported file extension for confirm_mail. Allowed extensions are: {", ".join(valid_extensions)}.'}, status=400)
                renamed_confirm_pic = confirm_mail
            else:
                renamed_confirm_pic = confirm_pic_existing


            #   =============== save and update form if valid ===============

            if not cbr_code :
                last_cbr = CBRMt.objects.values('code_id').last()
                code_id = int(last_cbr['code_id']) + 1 if last_cbr else 1
                current_date = timezone.now().strftime("%d%m%y")
                cbr_code = f"CBR/{current_date}/{code_id}"

            try:
                if style_no and order_rcv_date and pcd_date:
                    is_data = CBRMt.objects.filter(cbr_code = cbr_code)

                    data = {
                        'buyer_code': Buyer_Mt.objects.get(buyer_code=buyer_code),
                        'style_no': style_no,
                        'order_no': order_no,
                        'order_rcv_date': order_rcv_date,
                        'product_category': Product_Mt.objects.get(code_id=product_category),
                        'season': Season_Mt.objects.get(code_id = season),
                        'order_group': OrderGroup.objects.get(order_group_code=order_group),
                        'contains_lining': contains_lining,
                        'garment_pic': renamed_garment_pic,
                        'confirm_mail': renamed_confirm_pic,
                        'shell_fab_type': ','.join(shell_fab_type),
                        'shell_fab_qlty': ','.join(shell_fab_qlty),
                        'shell_sustainable_fab': ','.join(shell_sustainable_fab),
                        'shell_fab_width': shell_fab_width,
                        'shell_fab_avg': shell_fab_avg,
                        'lining_fab_qlty': ','.join(lining_fab_qlty),
                        'lining_sustainable_fab': ','.join(lining_sustainable_fab),
                        'lining_fab_width': lining_fab_width,
                        'lining_fab_avg': lining_fab_avg,
                        'pcd_date': pcd_date,
                        'dgm': Employee.objects.get(empcode=dgm),
                        'process_type': ','.join(process_type),
                        'currency_code': currency_code,
                    }

                    if is_data.exists():
                        
                        try:        
                            # if 'M' in base_rights:               
                            is_data.update(**data,update_by = Employee.objects.get(empcode = request.session['userid']),update_date = current_date)
                        except Exception:
                            messages.warning(request,f'Oops! Unable to update. {cbr_code}')
                            
                    else:
                        try:                         
                            # if 'W' in base_rights:
                            CBRMt.objects.create(
                                cbr_date = cbr_date,
                                cbr_code = cbr_code,
                                code_id = code_id,
                                entry_by = Employee.objects.get(empcode = request.session['userid']),
                                **data
                                )
                        except Exception:
                            messages.warning(request,"Failed to Saved Data in Main CBR")
                    
                    for x in range(counter):
                        hit = request.POST.get(f"hit[{x}]")
                        ex_factory_date = request.POST.get(f"ex_factory_date[{x}]") or None
                        hit_quantity = request.POST.get(f"hit_quantity[{x}]")
                        dtid = request.POST.get(f"dtid[{x}]")

                        if hit and ex_factory_date and hit_quantity:
                            dtl_data = {
                                "cbr_code": CBRMt.objects.get(cbr_code = cbr_code),
                                "hit": hit,
                                "ex_factory_date": ex_factory_date,
                                "qty": hit_quantity,
                            }
                            if is_dtl:= CBRDt.objects.filter(cbr_code = cbr_code, id = dtid):
                                try:
                                    is_dtl.update(**dtl_data)
                                    # messages.success(request,f'Data is updated successfully. {cbr_code}')
                                except Exception:
                                    messages.warning(request,f"Unable to Update the CBR.{cbr_code}")
                            else:
                                try:
                                    CBRDt.objects.create(**dtl_data)
                                except Exception:
                                    messages.warning(request,"Unable to Save the Data in Secondary CBR.")
                                    messages.success(request,f'Data is saved successfully. {cbr_code}')
            except Exception:
                    messages.error(request,'Unable to save data.')
            else:
                messages.success(request,f'Data is saved successfully. {cbr_code}')
                # from_email = settings.EMAIL_HOST_USER
                # subject = f'CBR Booked by {buyer_code}'
                # # message = f'This mail is to let you all know about that a new cbr code{cbr_code} has been genrated'
                # recipient_list = ['2000singrohit@gmail.com',]  # Replace with the actual recipient's email
                # html_content = render_to_string( 'base/components/mailing.html',{
                #     'cbr_code': cbr_code, 
                #     'cbr_date':cbr_date,
                #     'buyer_code':buyer_code , 
                #     'style_no':style_no 
                #     }
                # )

                # # Send email
                # email = EmailMessage(
                #     subject,
                #     html_content,
                #     from_email,
                #     recipient_list
                # )
                # email.content_subtype = 'html'  # Set the content type to HTML
                # email.send()

        return redirect("OrderDetailsPage")