from django.shortcuts import render , redirect
from django.views import View
from Database.models import *
from django.contrib import messages
from django.utils import timezone
from django.db.models import F
from django.db import connections, connection
from django.http import JsonResponse
from Sampling.utils import compress_uploaded_image


class DesingView(View):
    def get(self,request):
        
        with connection.cursor() as cursor:
            sql = """ select Panel_Code, Panel_Name from Pannel_Mt where Status = 1 """
            cursor.execute(sql)
            dropdown_panel = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
        if call:= request.GET.get('call'):
            # ======================== [ ajax for the updation ] ========================== 
            # if call =='get_record':
            #     dev_code = request.GET.get('dev_code')
            #     updating_record = list(Design.objects.filter(dev_code=dev_code).values('style_no','buyer_code','shell_fab_qlty','lining_fab_qlty',
            #                                 'quantity','program_rcv_date','buyer_comment','ready_target_date','ready_date','courier_date',
            #                                 'tracking_no','ishman_comment','remark','designer','final_garment_pic','rcv_pic','booking_type',
            #                                 'existing_style', 'target_submission_date','design_type','order_grp','merchant_name','process_type'))
            #     return JsonResponse(updating_record,safe=False)
            
            if call == 'get_record':
                dev_code = request.GET.get('dev_code')

                # Get the main design record
                design_data = Design.objects.filter(dev_code=dev_code).values(
                    'style_no', 'buyer_code', 'shell_fab_qlty', 'lining_fab_qlty',
                    'quantity', 'program_rcv_date', 'buyer_comment', 'ready_target_date',
                    'ready_date', 'courier_date', 'tracking_no', 'ishman_comment', 'remark',
                    'designer', 'final_garment_pic', 'rcv_pic', 'booking_type',
                    'existing_style', 'target_submission_date', 'design_type',
                    'order_grp', 'merchant_name', 'panel_code', 'cloth_source'
                ).first()


                if design_data:
                    # Get all process_type values related to this dev_code
                    process_types = DesingProcess.objects.filter(dev_code=dev_code).values_list('process_type', flat=True)
                    process_type_str = ','.join([pt for pt in process_types if pt])  # Join and skip None values

                    # Add to the result
                    design_data['process_type'] = process_type_str

                    return JsonResponse([design_data], safe=False)
                else:
                    return JsonResponse([], safe=False)
            
            # ======================= [ ajax to fetch the styleNo of buyer to show in dropdown ] ==============================
            elif call=='get_oldStyle':
                
                buyer = request.GET.get('buyer')
                bookingtype = request.GET.get('bookingtype')
                buyer_styles = list(Design.objects.filter(buyer_code=buyer,is_deleted=0).values('style_no'))
                
                return JsonResponse(buyer_styles,safe=False)
            
            # ======================= [ ajax to check the styleNo already exists or not ] ==============================
            elif call == 'check_style':
                
                filledStyle = request.GET.get('filledStyle')
                
                if filledStyle:
                    matching_style =  list(Design.objects.filter(is_deleted = False, style_no = filledStyle).values('style_no'))
                    
                    return JsonResponse(matching_style,safe=False)
                
            else:
                return JsonResponse([],safe=False)
            
        # =============================== [ PAYROLL Connection ] ======================================
        
        with connections['PAYROLL'].cursor() as cursor:
            # =========================== [ To Fetch the Designer name for the dropdown ] ================================
            
            sql_designers = f"""select E.pay_code as emp_code, e.name ---,e.tot_sal, e.emp_code as EmpCode
                                    ,e.dep_code,p.desc1 AS DEPT,e.des_code,d.desc1 AS DESIGNATION,e.g_code,e.doj,e.doj1
                                    ,CAST(e.dob AS DATE) dob
                                    ,e.earn_el,e.earn_el1,e.pay_code
                                    ,E.resign,e.reason
                                    from employee e
                                    join designation d on d.des_code=e.des_code
                                    join department p on p.dep_code=e.dep_code
                                    WHERE 
                                    E.resign=0
                                    ---AND D.desc1 LIKE'%DESIGNER%' 
                                    AND E.des_code IN(26,121,128,131,29,2,110)
                                    AND e.name NOT IN ('Mukula Arora', 'Soniya Arora', 'LAXMI GUPTA') 
                                    order by 2 """
            
            cursor.execute(sql_designers)
            dropdown_designers = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            cursor.close()

        # ================================= [ Default Data ] ========================================
        
        process_type_data = ProcessType.objects.filter(active=True,process_type = 'CBR').values('process_type_name','process_type_code').order_by("process_type_name")
        shell_fab_qlty = FabricQuality.objects.filter(active = True,is_lining=False).values('quality_name').order_by('quality_name')
        lining_fab_qlty = FabricQuality.objects.filter(active = True,is_lining=True).values('quality_name').order_by('quality_name')
        buyer_data = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code",buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
        order_grp = OrderGroup.objects.filter(active=True).values('order_group_code','order_group_name').order_by('order_group_name')
        merchant_data = Employee.objects.filter(active=True,emp_desg__desg_name='MERCHANT').values('empcode','empname').order_by('empname')
        
        context = {
            "show_input_block": True,
            "shell_fab_qlty": shell_fab_qlty,
            "lining_fab_qlty":lining_fab_qlty,
            "buyer_data": buyer_data,
            "base_rights": request.base_rights,
            "dropdown_designers": dropdown_designers,
            'merchant_data': merchant_data,
            "order_grp": order_grp,
            "process_type_data": process_type_data,
            "dropdown_panel": dropdown_panel,
        }
        return render(request,"design.html",context)
    
    def post(self, request):

        def compress_file(file_obj):
            if not file_obj:
                return None
            ext = file_obj.name.split('.')[-1].upper()
            if ext == 'JPG':
                ext = 'JPEG'
            compressed_file = compress_uploaded_image(file_obj, ext)
            if compressed_file:
                compressed_file.name = file_obj.name
                return compressed_file
            return file_obj

        dev_code = request.POST.get('dev_code')
        merchant = request.POST.get('merchant')
        design_type = request.POST.get('design_type')
        booking_type = request.POST.get('booking_type')
        buyer = request.POST.get('buyer')
        existing_style = request.POST.get('existing_style')
        style_no = request.POST.get('style_no', '').strip()
        shell_fab_qlty = request.POST.getlist('shell_fab_qlty')
        lining_fab_qlty = request.POST.getlist('lining_fab_qlty')
        quantity = request.POST.get('qty')
        program_rcv_date = request.POST.get('prg_rcv_date') or None
        buyer_comment = request.POST.get('byr_cmts')
        ready_target_date = request.POST.get('ready_target_date') or None
        ready_date = request.POST.get('ready_date')
        Courier_date = request.POST.get('courier_date')
        tracking_no = request.POST.get('tracking_no')
        ishman_comment = request.POST.get('ishman_cmt')
        remark = request.POST.get('remarks')
        designers = request.POST.getlist('designers')
        target_submission_date = request.POST.get('target_submission_date')
        order_grp = request.POST.get('order_grp')
        process_type = request.POST.getlist('process_type')
        panel_code = request.POST.get('panel_code')
        cloth_source = request.POST.get('cloth_source')

        recieve_pic = request.FILES.get('rcv_pic')
        final_pic = request.FILES.get('final_pic') or None
        rcv_pic_fab = request.FILES.get('rcv_pic_fab')
        rcv_pic_trims = request.FILES.get('rcv_pic_trims')
        rcv_pic_extra = request.FILES.get('rcv_pic_extra')
        rcv_pic_cad = request.FILES.get('rcv_pic_cad')

        print('rcv_pic_fab : ', rcv_pic_fab)
        print('rcv_pic_trims : ', rcv_pic_trims)
        print('rcv_pic_extra : ', rcv_pic_extra)

        shell_fab_qlty = ','.join(shell_fab_qlty)
        lining_fab_qlty = ','.join(lining_fab_qlty)

        saved_flag = False
        update_flag = False

        if not dev_code:
            last_code = Design.objects.values('code_id').last()
            code_id = int(last_code['code_id']) + 1 if last_code else 1
            current_date = timezone.now().strftime("%d%m%y")
            dev_code = f"DEV/{current_date}/{code_id}"
        else:
            # You should define code_id if dev_code exists (for update)
            code_id = None  # You can fetch if needed for update but likely unused

        data = {
            "buyer_comment": buyer_comment,
            "tracking_no": tracking_no,
            "courier_date": Courier_date if Courier_date else None,
            "ishman_comment": ishman_comment,
            "remark": remark,
            "ready_date": ready_date if ready_date else None,
            "target_submission_date": target_submission_date if target_submission_date else None,
        }

        is_data = Design.objects.filter(dev_code=dev_code)

        if is_data.exists():

            design_instance = is_data.first()  # Get the existing instance

            # Compress and assign files if they exist
            if recieve_pic:
                design_instance.rcv_pic = compress_file(recieve_pic)
            if rcv_pic_fab:
                design_instance.rcv_pic2 = compress_file(rcv_pic_fab)
            if rcv_pic_trims:
                design_instance.rcv_pic3 = compress_file(rcv_pic_trims)
            if rcv_pic_extra:
                design_instance.rcv_pic4 = compress_file(rcv_pic_extra)
            if rcv_pic_cad:
                design_instance.rcv_pic5 = compress_file(rcv_pic_cad)
            if final_pic:
                design_instance.final_garment_pic = compress_file(final_pic)

            # Update other fields
            design_instance.shell_fab_qlty = shell_fab_qlty
            design_instance.lining_fab_qlty = lining_fab_qlty
            design_instance.design_type = design_type
            design_instance.panel_code = panel_code
            design_instance.cloth_source = cloth_source
            design_instance.ishman_comment = ishman_comment
            design_instance.order_grp = OrderGroup.objects.get(order_group_code=order_grp)
            design_instance.merchant_name = Employee.objects.get(empcode=merchant) if merchant else None
            design_instance.updated_by = Employee.objects.get(empcode=request.session['userid'])
            design_instance.update_date = timezone.now()

            # Update fields from data dict
            for field, value in data.items():
                setattr(design_instance, field, value)

            design_instance.save()

            update_flag = True

        else:

            Design.objects.create(
                **data,
                code_id=code_id,
                dev_code=dev_code,
                booking_type=booking_type,
                buyer_code=Buyer_Mt.objects.get(buyer_code=buyer) if buyer else None,
                order_grp=OrderGroup.objects.get(order_group_code=order_grp),
                merchant_name=Employee.objects.get(empcode=merchant) if merchant else None,
                existing_style=existing_style,
                style_no=style_no,
                shell_fab_qlty=shell_fab_qlty,
                lining_fab_qlty=lining_fab_qlty,
                quantity=quantity,
                program_rcv_date=program_rcv_date,
                ready_target_date=ready_target_date,
                design_type=design_type,
                final_garment_pic=compress_file(final_pic),
                rcv_pic=compress_file(recieve_pic),
                rcv_pic2=compress_file(rcv_pic_fab),
                rcv_pic3=compress_file(rcv_pic_trims),
                rcv_pic4=compress_file(rcv_pic_extra),
                rcv_pic5=compress_file(rcv_pic_cad),
                panel_code=panel_code,
                cloth_source=cloth_source,
                designer=','.join(designers),
                entry_by=Employee.objects.get(empcode=request.session['userid'])
            )

            saved_flag = True

        # Process Types handling
        for process in process_type:

            is_process = DesingProcess.objects.filter(dev_code=dev_code, process_type=process)

            if is_process.exists():
                is_process.update(process_type=process)
                update_flag = True
            else:
                DesingProcess.objects.create(dev_code=Design.objects.get(dev_code=dev_code), process_type=process)
                saved_flag = True

        last_comment = DesignComment.objects.filter(dev_code=dev_code).last()

        comment_data = {
            "buyer_comment": buyer_comment,
            "ishman_comment": ishman_comment,
            "remark": remark,
            "dev_code": Design.objects.get(dev_code=dev_code),
        }

        changes_exist = (
            not last_comment or
            any(getattr(last_comment, field) != value for field, value in comment_data.items())
        )

        if changes_exist:
            DesignComment.objects.create(
                dev_code=Design.objects.get(dev_code=dev_code),
                buyer_comment=buyer_comment,
                ishman_comment=ishman_comment,
                remark=remark,
                comment_by=Employee.objects.get(empcode=request.session['userid']),
            )

        if update_flag:
            messages.warning(request, "Data has been updated Successfully")
        elif saved_flag:
            messages.success(request, "Data has been saved Successfully")

        return redirect("DesignPage")