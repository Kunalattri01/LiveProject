from django.views import View
from django.shortcuts import render, redirect
from datetime import datetime, timedelta
from django.db import connection
from Database.models import *
from django.db.models import F
from django.http import JsonResponse, HttpResponse
from UserInterface.utils import Export_Excel

class PPMReportView(View):
    def get(self,request):
        
        from_date =  request.GET.get('from_date') or datetime.now().date() - timedelta(30)
        to_date =  request.GET.get('to_date') or datetime.now().date() 
        
        flag = request.GET.get('view') or 'BuyerWise'
        unit_code = request.GET.get('unit_code') or None
        Style_Status = None if flag !='NotRequired' else 'N'
        Shipped_Status = 'I' if flag !='Shipped' else 'S'
        UserId = request.session.get('userid')

        tr_head = []
        common_thead = ['TOTAL STYLES','PENDING REQUEST','ONTIME REQUEST','DELAY REQUEST','DELAY REQUEST %', 'ONTIME PPM', 'DELAY PPM', 
                            'DELAY PPM %', 'MERCHANT QUES %', 'QA MANAGER QUES %', 'QA TECH QUES %']
        
        if flag in 'BuyerWise':
            tr_head = ['#','BUYER'] + common_thead
            
        elif flag == 'MerchantWise':
            tr_head = ['#','MERCHANT'] + common_thead
            
        elif flag == 'UnitWise':
            tr_head = ['#','Unit'] + common_thead
            
        elif flag in ['AllDetails', 'NotRequired', 'Shipped']:
            
            tr_head = ['#','PPM Code','UNIT NAME','BUYER','STYLE NO','ORDER NO','MERCHANT', 'FILE HANDOVER DATE', 'PPM REQUEST DATE', 
                            'REQUEST DELAY', 'PPM SCHEDULE DATE', 'PPM ACTUAL DATE', 'PPM LINK', 'PPM DELAY', 'PPM QUES', 
                            'MERCHANT', 'QA MANAGER', 'QA TECH', 'RESCHEDULE', 'HO ABORT', 'UNIT ABORT', 'DELAY REASON MERCHANT', 
                            'DELAY REASON UNIT']
        
        with connection.cursor() as cursor:
            
            # ------------------------- [ Special Rights ] ---------------------------
            rights = """ select P.Perm_Code, P.Perm_Name  from GlobalPermissions G
                Join PermissionList P on G.Menu_Code = P.Menu_Code and G.Perm_Code = P.Perm_Code 
                and G.Perm_Type = 'Other' and P.Active = 1 and P.Deleted = 0
                where G.Menu_Code = 'MU0134' and G.Deleted = 0 and G.User_Id = %s """
            cursor.execute(rights, (UserId,))
            rights_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.execute(""" EXEC PPM_REPORT @flag= %s, @Start_Date = %s, @End_Date = %s, @Unit = %s, @Shipped_Status = %s,  @Style_Status = %s, @User_Id = %s  """, 
                            [flag, from_date, to_date, unit_code, Shipped_Status, Style_Status, UserId] )
            report_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

            
            if call := request.GET.get('call'):
                if call == 'fetch_comment':
                    ppm_code = request.GET.get('ppm_code')
                    
                    if ppm_code:
                        sql = """ select P.PPM_CODE, P.Comment, FORMAT(P.Entry_On, 'dd-MMM-yy') as Entry_On, E.EmpName as Entry_By
                                    from PPM_Comment P 
                                    JOIN EmployeeDetails E on P.Entry_by = E.EmpCode
                                    where PPM_CODE = %s """
                        cursor.execute(sql,(ppm_code, ))
                        saved_comments = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

                        return JsonResponse(saved_comments, safe = False)
                        
                elif call == 'get_excel':
                    try:   
                        if flag in ['AllDetails', 'NotRequired', 'Shipped']:

                            datas = [[ id + 1, row['PPM_CODE'], row['Unit_Name'], row['Buyer_Name'], row['STYLE_NO'], row['ORDER_NO'], 
                                        row['Merchant_Name'], row['Min_File_Handover_Date'], row['PPM_DATE'], row['REQUEST_DELAY'], 
                                        row['SCHEDULE_DATE'], row['ACTUAL_DATE'], row['MEET_LINK'], row['PPM_DELAYS'], 'Btn',
                                        
                                        "DONE" if row['Total_Merchant_Ques'] == row['Total_Merchant_Ans'] 
                                        else f"{row['Total_Merchant_Ans']}/{row['Total_Merchant_Ques']}",
                                        
                                        "DONE" if row['Total_Manager_Ques'] == row['Total_Manager_Ans'] 
                                        else f"{row['Total_Manager_Ans']}/{row['Total_Manager_Ques']}",
                                        
                                        "DONE" if row['Total_Tech_Ques'] == row['Total_Tech_Ans'] 
                                        else f"{row['Total_Tech_Ans']}/{row['Total_Tech_Ques']}", 
                                        
                                        'Re-Scheduled Already' if row['HO_RESCHEDULE_STATUS'] else '',
                                        'ABORTED' if row['HO_ABORT_STATUS'] else '', 
                                        'ABORTED' if row['UNIT_ABORT_STATUS'] else '', '', '' ] for id, row in enumerate(report_data) ]
                            
                        else:
                            datas = [[id + 1, list(row.values())[1], row['TOTAL_STYLES'], row['PENDING_REQUEST'], row['ONTIME_REQUEST'], 
                                        row['DELAY_REQUEST'], f"{float(row['DELAY_REQUEST_PERCENT']):.2f}%", row['ONTIME_PPM'], row['DELAY_PPM'], 
                                                f"{float(row['DELAY_PPM_PERCENT']):.2f}%", f"{float(row['MERCHANT_PERCENT']):.2f}%",
                                                f"{float(row['QA_TECH_PERCENT']):.2f}%", f"{float(row['QA_MANAGER_PERCENT']):.2f}%"]  
                                        for id, row in enumerate(report_data) ]

                        headers = tr_head
                                                
                        # # 👉 Assign the return value to excel_buffer
                        excel_buffer = Export_Excel(datas, headers)
                        excel_buffer.seek(0)

                        response = HttpResponse(
                            excel_buffer.getvalue(),
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                        )
                        response['Content-Disposition'] = 'attachment; filename="ppm_report.xlsx"'
                        return response

                    except Exception as e:
                        return JsonResponse({"error": str(e)})

        search_indices = list(range(len(tr_head)))
        dropdown_unit = GlobalPermissions.objects.filter(deleted = False,perm_type = "Unit",user_id = request.session.get('userid')).values("unit_code",unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
        print(rights_data)
        
        context = {
            'base_rights': request.base_rights,
            'main_buttons': True,
            'first_report': True,
            'second_report': True,
            'third_report': True,
            'fourth_report': True,
            'fifth_report': True,
            'sixth_report': True,
            'tr_head': tr_head,
            'search_indices' : search_indices,
            'from_date': from_date,
            'to_date': to_date,
            'dropdown_unit': dropdown_unit,
            'report_data': report_data,
            'rights_data': rights_data
        }
        
        return render(request, 'reports/ppm_report.html',context)
    
    def post(self, request):
        
        entry_by = request.session.get('userid')
        entry_on = datetime.now()
        
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            # AJAX POST
            with connection.cursor() as cursor:
                
                if call:= request.POST.get('call'):
                    
                    if call == 'save_actual':
                        ppm_code = request.POST.get('ppm_code')
                        actual_date = request.POST.get('actual_date')
                        parsed_date = datetime.strptime(actual_date, "%Y-%m-%d").date()

                        if ppm_code and actual_date:
                            update_actual = """ update PPM_MT set ACTUAL_DATE = %s, ACTUAL_DATE_BY = %s, ACTUAL_DATE_TIME = %s 
                                                    where PPM_CODE = %s """
                            
                            cursor.execute(update_actual, (actual_date, entry_by, entry_on, ppm_code))
                            
                            return JsonResponse({'status': 1, 'message': 'Acutal Date Updated Successfully', 'saved_date' : parsed_date.strftime("%d-%b-%y")})
                        
                    elif call == 're-schedule':
                        
                        ppm_code = request.POST.get('reschedule_ppm')
                        reschedule_date = request.POST.get('reschedule_date') 
                        reschedule_date = datetime.strptime(reschedule_date, '%Y-%m-%dT%H:%M:%S')
                        meeting_type = request.POST.get('meeting_type')
                        meeting_link = request.POST.get('meeting_link')
                        meeting_remark = request.POST.get('meeting_remark')
                        
                        if ppm_code and reschedule_date and meeting_type:
                            
                            update_schedule = """ update PPM_MT SET HO_RESCHEDULE_STATUS = 1, MEET_LINK = %s,
                                                        SCHEDULE_DATE = %s, HO_RESCHEDULE_BY = %s, HO_RESCHEDULE_DATETIME = %s, 
                                                        HO_RESCHEDULE_REMARKS = %s where PPM_Code = %s """
                                                        
                            cursor.execute(update_schedule,(meeting_link, reschedule_date, entry_by, entry_on, meeting_remark, ppm_code))
                            return JsonResponse({'status': 1, 'message': 'Meeting Has Been Re-Scheduled Successfully'})
                    
                    elif call == 'cancel_ppm':
                        abort_ppm_code = request.POST.get('abort_ppm_code')
                        abort_remark = request.POST.get('abort_remark')
                        abort_by = request.POST.get('abort_by')
                        
                        if abort_ppm_code and abort_remark and abort_by:
                            if abort_by == 'HO':
                                abort_ppm = """ update PPM_MT SET HO_ABORT_STATUS = 1, HO_ABORT_BY = %s, HO_ABORT_DATETIME = %s, HO_ABORT_REMARKS = %s where PPM_CODE = %s """
                                
                            elif abort_by == 'UNIT':
                                abort_ppm = """ update PPM_MT SET UNIT_ABORT_STATUS = 1, UNIT_ABORT_BY = %s, UNIT_ABORT_DATETIME = %s, UNIT_ABORT_REMARKS = %s where PPM_CODE = %s """
                                
                            cursor.execute(abort_ppm, (entry_by, entry_on, abort_remark, abort_ppm_code))
                            
                            return JsonResponse({'status': 1, 'message': 'PPM Has Been Aborted Successfully'})
                        
                    elif call == 'comment_save':
                        comment_ppm_code = request.POST.get('ppm_code')
                        comment_by = request.POST.get('comment_by')
                        delay_comment = request.POST.get('delay_comment')

                        if comment_ppm_code and comment_by and delay_comment:
                            insert_cmt = """ insert into PPM_Comment(PPM_CODE, Comment, Comment_Person, Entry_On, Entry_By) Values(%s, %s, %s, %s, %s) """
                            cursor.execute(insert_cmt, (comment_ppm_code, delay_comment, comment_by, entry_on, entry_by))
                            return JsonResponse({'status': 1, 'message': 'Comments has been Updated Succesfully'})
            return JsonResponse({'status': 'error', 'message': 'Invalid Request'})
        
        return redirect('PPMReportPage')