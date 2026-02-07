from django.views import View
from django.shortcuts import render, redirect
from django.db import connection, transaction
from Database.models import *
from django.db.models import F
from django.http import JsonResponse
from datetime import datetime, date
from django.contrib import messages
from collections import defaultdict
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings

class PPMEntryView(View):
    def get(self, request):
    
        current_date = date.today()
        current_datetime = current_date.strftime('%Y-%m-%d') + 'T00:00'
        
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
                            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
                            
        dropdown_merchant = Employee.objects.filter(active=True,emp_desg__desg_name='MERCHANT').values('empcode','empname').order_by('empname')
        dropdown_unit = Unit.objects.filter(active = True).values('unit_code','unit_name')
        
        with connection.cursor() as cursor:
            
            if call:= request.GET.get('call'):
                if call == 'get_style':
                    buyer_code = request.GET.get('buyer_code')
                    
                    sql_style = """ select Distinct A.Style_No, A.Order_No from PPC_ALLOCATE A
                                        LEFT JOIN PPM_MT P on A.Style_No = P.STYLE_NO and A.Order_No = P.Order_No
                                        JOIN appsdata.DBO.order_st_mt O ON A.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS = O.STYLE_NO 
                                            and A.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS = O.Order_No and SHIPPED_STATUS = 'I'
                                        where 
                                            A.Planning_Unit is not null and A.File_Handover_Date is not null AND P.Style_No IS NULL
                                            and A.Buyer_Name = %s """
                                    
                    cursor.execute(sql_style,(buyer_code,))
                    dropdown_style = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    return JsonResponse(dropdown_style, safe=False)
                
                elif call == 'get_order':
                    buyer_code = request.GET.get('buyer_code')
                    style_no = request.GET.get('style_no')
                    
                    if buyer_code and style_no:
                        
                        # sql_order = """ select Distinct Order_No 
                        #                     from PPC_ALLOCATE 
                        #                     where 
                        #                         Planning_Unit is not null and File_Handover_Date is not null
                        #                         and Buyer_Name = %s and Style_No = %s """
                        
                        sql_order = """ select Distinct A.Style_No, A.Order_No from PPC_ALLOCATE A
                                            LEFT JOIN PPM_MT P on A.Style_No = P.STYLE_NO and A.Order_No = P.Order_No
                                            where 
                                                A.Planning_Unit is not null and A.File_Handover_Date is not null AND P.Style_No IS NULL
                                                and A.Buyer_Name = %s AND A.Style_No = %s """
                                    
                        cursor.execute(sql_order,(buyer_code, style_no))
                        dropdown_order = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
        
                        return JsonResponse(dropdown_order, safe=False)
                    
                elif call == 'input_dtls':
                    buyer_code = request.GET.get('buyer_code')
                    style_no = request.GET.get('style_no')
                    order_no = request.GET.get('order_no')
                    
                    if buyer_code and style_no and order_no:
                        sql_input = """ select Buyer_Name as Buyer_Code, Style_No, Order_No, Planning_Unit, Plan_User, 
                                            SUM(Qty) as Order_Qty 
                                        from PPC_ALLOCATE 
                                        where 
                                           Buyer_Name = %s and Style_No = %s and Order_No = %s
                                        GROUP BY 
                                            Buyer_Name, Style_No, Order_No, Planning_Unit, Plan_User """
                                            
                        cursor.execute(sql_input, (buyer_code, style_no, order_no))
                        
                        input_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]             
                                            
                        return JsonResponse(input_data, safe=False)
                    
        context = {
            'base_rights': request.base_rights,
            'show_input_block': True,
            'dropdown_buyer' : dropdown_buyer,
            'current_date' : current_date,
            'current_datetime' : current_datetime,
            'dropdown_merchant' : dropdown_merchant,
            'dropdown_unit' : dropdown_unit,
        }
        
        return render(request, 'ppm_entry.html', context)
    
    def post(self, request):
        
        current_date = date.today().strftime('%d%m%y')
        entry_by = request.session.get('userid')
        entry_on = datetime.now()
        
        ppm_code = request.POST.get('ppm_code')
        
        ppm_date = request.POST.get('ppm_date') or None
        buyer_code = request.POST.get('buyer_code')
        style_no = request.POST.get('style_no')
        order_no = request.POST.get('order_no')
        unit_code_list = request.POST.getlist('unit_code')
        
        unit_code = ",".join(unit_code_list)
        
        merchant = request.POST.get('merchant')
        order_qty = request.POST.get('order_qty')
        style_Status = request.POST.get('fresh_nr')
        schedule_on_str = request.POST.get('schedule_on')
        
        schedule_all = request.POST.get('schedule_all')
        
        mailing_data = defaultdict(lambda: defaultdict(list))
        print('actual_date :', schedule_on_str)
        
        saved_ppm_list = []
        
        if schedule_on_str:
            schedule_on = schedule_on = datetime.strptime(schedule_on_str, '%Y-%m-%dT%H:%M')
            actual_date = schedule_on_str.split('T')[0]
        else :
            schedule_on = None
            actual_date = None
          
        print('actual_date :', actual_date)
        meeting_type = request.POST.get('meeting_type')
        meeting_link = request.POST.get('meeting_link')
        
        try:
            with transaction.atomic():  # start transaction block
        
                with connection.cursor() as cursor:
                    
                    if schedule_all: # to schedule ppm for all Order Nos
                                    
                        # --------------------------------- [ Order Nos Whose PPM is not Scheduled Yet ] -----------------------------               
                        all_OrderNo = """ select P.Buyer_Name as Buyer_Code, P.Style_No, P.Order_No, P.Planning_Unit, P.Plan_User,
                                                SUM(P.Qty) as Order_Qty

                                            from PPC_ALLOCATE P
                                            Where 
                                                P.Buyer_Name = %s and P.Style_No = %s
                                                AND NOT EXISTS ( SELECT 1 FROM PPM_MT Mt WHERE 
                                                	Mt.BUYER_CODE = P.Buyer_Name 
                                                	AND Mt.STYLE_NO = P.Style_No 
                                                	AND Mt.ORDER_NO = P.Order_No )
                                            GROUP BY
                                                P.Buyer_Name, P.Style_No, P.Order_No, P.Planning_Unit, P.Plan_User """
                                                
                        cursor.execute(all_OrderNo, (buyer_code, style_no))
                        to_schedule = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                            
                        for i in range(len(to_schedule)):
                            
                            order_no = to_schedule[i]['Order_No']
                            unit_code = to_schedule[i]['Planning_Unit']
                            
                            # ----------------------- [ To Generate the PPM Code ] ----------------------                        
                            last_code = """ SELECT 
                                            COALESCE(MAX(CAST(RIGHT(PPM_CODE, CHARINDEX('/', REVERSE(PPM_CODE)) - 1) AS INT)), 0) + 1 AS NextNumber
                                        FROM 
                                            PPM_MT """
                            cursor.execute(last_code)
                            code_id = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                                
                            code_id = [row['NextNumber'] for row in code_id][0]
                            ppm_code = f'PPM/{current_date}/{code_id}'

                            # To Store all the PPM_Code Currently Generated                     
                            saved_ppm_list.append(ppm_code)


                            # ------------------------------- [ Insert in PPM_MT ] -------------------------
                            insert = """ insert into PPM_Mt( PPM_CODE, PPM_DATE, BUYER_CODE, STYLE_NO, ORDER_NO, UNIT_CODE, MERCHANT_CODE, 
                                                STYLE_STATUS, SCHEDULE_DATE, ACTUAL_DATE, MEET_TYPE, MEET_LINK, ENTRY_BY, ENTRY_DATE ) 
                                                values ( %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s ) """
                                                
                            cursor.execute(insert,( ppm_code, ppm_date, buyer_code, style_no, order_no, unit_code, merchant, style_Status, 
                                                    schedule_on, actual_date, meeting_type, meeting_link, entry_by, entry_on ))
                            
                            unit_code_list = [unit_code]
                            
                            # ----------------------- [ Preparing for Meeting Schedular data insertion ] ----------------------
                            title = f'{buyer_code} ({order_no}) PPM MEETING'
                            visitors = 'PPM TEAM'
                                    
                            factory_gm = list(Employee.objects.filter(emp_unit__in = unit_code_list, emp_desg__in = ['desg/0013']).values('empname'))
                            factory_gm_list = [row['empname'] for row in factory_gm]
                            factory_gm_str = ", ".join(f"{u}" for u in factory_gm_list)
                                    
                            merchant_name = list(Employee.objects.filter(empcode__in = [merchant, entry_by]).values('empname'))
                            merchant_name_list = [row['empname'] for row in merchant_name]
                            merchant_name_str = ", ".join(f"{u}" for u in merchant_name_list)
                                    
                            ishman_team = f"{merchant_name_str}, {factory_gm_str}, VIVEK KUMAR GUPTA, DEVENDRA"

                            unit_name = list(Unit.objects.filter(unit_code__in = unit_code_list).values('unit_name'))
                            unit_name_list = [row['unit_name'] for row in unit_name]
                            location = ", ".join(f"{u}" for u in unit_name_list)
                                    
                            end_on = schedule_on.replace(hour=18, minute=0, second=0, microsecond=0)              
                            rcv_mail = 0
                            description = f"PPM ON {buyer_code}'s {style_no} {order_no}"
                            
                                    
                            # -------------------------------------- [ Inserting into Meeting Calendar ] ---------------------------
                            insert = """ insert into Meeting_Schedule_Mt(Title, Visitor, Ishman_Team, Location, Links, Start_On, End_On, Rcv_Mail,
                                            Description, Entry_On, Entry_by)
                                            values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                                                
                            cursor.execute(insert,(title, visitors, ishman_team, location, meeting_link, schedule_on, end_on, rcv_mail, description, 
                                                entry_on, entry_by))
                    
                    else:
                        
                        # ----------------------- [ To Generate the PPM Code ] ----------------------                        
                        last_code = """ SELECT 
                                        COALESCE(MAX(CAST(RIGHT(PPM_CODE, CHARINDEX('/', REVERSE(PPM_CODE)) - 1) AS INT)), 0) + 1 AS NextNumber
                                    FROM 
                                        PPM_MT """
                        cursor.execute(last_code)
                        code_id = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                            
                        code_id = [row['NextNumber'] for row in code_id][0]
                        ppm_code = f'PPM/{current_date}/{code_id}'

                        # To Store all the PPM_Code Currently Generated                     
                        saved_ppm_list.append(ppm_code)
                        

                        # ------------------------------- [ Insert in PPM_MT ] -------------------------
                        insert = """ insert into PPM_Mt( PPM_CODE, PPM_DATE, BUYER_CODE, STYLE_NO, ORDER_NO, UNIT_CODE, MERCHANT_CODE, 
                                            STYLE_STATUS, SCHEDULE_DATE, ACTUAL_DATE, MEET_TYPE, MEET_LINK, ENTRY_BY, ENTRY_DATE ) 
                                            values ( %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s ) """
                                            
                        cursor.execute(insert,( ppm_code, ppm_date, buyer_code, style_no, order_no, unit_code, merchant, style_Status, 
                                                schedule_on, actual_date, meeting_type, meeting_link, entry_by, entry_on ))
                        
                        
                        # ----------------------- [ Preparing for Meeting Schedular data insertion ] ----------------------
                        title = f'{buyer_code} ({order_no}) PPM MEETING'
                        visitors = 'PPM TEAM'
                        
                        factory_gm = list(Employee.objects.filter(emp_unit__in = unit_code_list, emp_desg__in = ['desg/0013']).values('empname'))
                        factory_gm_list = [row['empname'] for row in factory_gm]
                        factory_gm_str = ", ".join(f"{u}" for u in factory_gm_list)
                        
                        merchant_name = list(Employee.objects.filter(empcode__in = [merchant, entry_by]).values('empname'))
                        merchant_name_list = [row['empname'] for row in merchant_name]
                        merchant_name_str = ", ".join(f"{u}" for u in merchant_name_list)
                        
                        ishman_team = f"{merchant_name_str}, {factory_gm_str}, VIVEK KUMAR GUPTA, DEVENDRA"

                        unit_name = list(Unit.objects.filter(unit_code__in = unit_code_list).values('unit_name'))
                        unit_name_list = [row['unit_name'] for row in unit_name]
                        location = ", ".join(f"{u}" for u in unit_name_list)
                        
                        end_on = schedule_on.replace(hour=18, minute=0, second=0, microsecond=0)              
                        rcv_mail = 0
                        description = f"PPM ON {buyer_code}'s {style_no} {order_no}"
                        
                        
                        # -------------------------------------- [ Inserting into Meeting Calendar ] ---------------------------
                        insert = """ insert into Meeting_Schedule_Mt(Title, Visitor, Ishman_Team, Location, Links, Start_On, End_On, Rcv_Mail,
                                            Description, Entry_On, Entry_by)
                                            values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                                    
                        cursor.execute(insert,(title, visitors, ishman_team, location, meeting_link, schedule_on, end_on, rcv_mail, description, 
                                                entry_on, entry_by))
                                        
                    ppm_code_str = ', '.join(f"'{ppm}'" for ppm in saved_ppm_list)
                    
                    sql = f""" select P.*, M.Mail_To, M.Mail_CC, M.QA_Tech_Mail, M.Accessories_Mail, U.PPM_MAIL_CC, U.PPM_MAIL_TO, 
                                M.Fabric_Head_Mail, M.Fabric_Merch_Mail, B.Buyer_Name, N.UNIT_NAME
                                from PPM_MT P
                                JOIN Mails_Mt M ON P.BUYER_CODE = M.App_Buyer_Code AND M.Status = 1
                                JOIN Buyer_Mt B ON P.BUYER_CODE = B.App_Buyer_Code
                                JOIN Unit_Mails_Mt U ON P.UNIT_CODE = U.UNIT_CODE AND UNIT_STATUS = 1
                                JOIN Unit N ON P.UNIT_CODE = N.UNIT_CODE
                                where 
                                    P.PPM_CODE IN ({ppm_code_str}) """ # ppm_code_str
                                    
                    cursor.execute(sql)
                    ppm_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    
                    for row in ppm_data:
                        emails = []
                        
                        if row['Mail_To']:
                            emails += [e.strip() for e in row['Mail_To'].split(',')]
                        if row['Mail_CC']:
                            emails += [e.strip() for e in row['Mail_CC'].split(',')]
                        if row['QA_Tech_Mail']:
                            emails += [e.strip() for e in row['QA_Tech_Mail'].split(',')]
                        if row['Accessories_Mail']:
                            emails += [e.strip() for e in row['Accessories_Mail'].split(',')]
                        if row['PPM_MAIL_CC']:
                            emails += [e.strip() for e in row['PPM_MAIL_CC'].split(',')]
                        if row['PPM_MAIL_TO']:
                            emails += [e.strip() for e in row['PPM_MAIL_TO'].split(',')]
                        if row['Fabric_Head_Mail']:
                            emails += [e.strip() for e in row['Fabric_Head_Mail'].split(',')]
                        if row['Fabric_Merch_Mail']:
                            emails += [e.strip() for e in row['Fabric_Merch_Mail'].split(',')]
                                    
                        unique_mails = set(filter(None, emails))
                        
                        for email in unique_mails:
                            mailing_data[email][row['Buyer_Name']].append({
                                'STYLE_NO': row['STYLE_NO'],
                                'ORDER_NO': row['ORDER_NO'],
                                'UNIT_NAME': row['UNIT_NAME'],
                                'PPM_DATE': row['PPM_DATE'],
                                'SCHEDULE_DATE': row['SCHEDULE_DATE'],
                                'MEET_LINK': row['MEET_LINK'],
                            })
                    
                    
                    for email , details in mailing_data.items():
                        
                        # recipient = 'developer1@ishman.net'
                        recipient = email
                        email_subject = "Reminder : The PPM for the Mentioned Styles has Succesfully Scheduled"
                        
                        mail_title = 'Note : Reminder for the PPM Scheduled'
                        email_body = render_to_string('base/mail_templates/ppm_reminder.html',{'email_data': dict(details), 'recipient': email, 'mail_title': mail_title})
                        
                        send_mail(
                            email_subject,
                            "",
                            settings.EMAIL_HOST_USER,
                            [recipient],
                            html_message = email_body,
                            fail_silently=True,
                        )
                    
                    messages.success(request, 'Data has been Saved Successfully')
                    
        except Exception as e:
            messages.warning(request, 'Failed to Save data or Send email')
                        
        return redirect('PPMEntryPage')