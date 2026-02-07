from django.views import View
from django.shortcuts import render, redirect
from Database.models import *
from django.http import JsonResponse
from django.contrib import messages 
from django.db.models import F
import numpy as np
from django.db import connection
from datetime import datetime
import pandas as pd
import datetime as datetimess

class TnaSummaryView(View):
    def get(self,request):
        
        from_date = request.GET.get('from_date') or datetimess.datetime.now().date() - datetimess.timedelta(120)
        to_date = request.GET.get('to_date') or datetimess.datetime.now().date()+ datetimess.timedelta(1)
        buyer = request.GET.get('buyer')
        shipped_status = request.GET.get('shipped_status')
        dropdown_buyers = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code",buyer_name =F("buyer_code__buyer_name")).order_by('buyer_name')
        cmt_person = Employee.objects.filter(active=True, empcode=request.session.get('userid')).values(user_desg=F('emp_desg__desg_name'))
        
        print(shipped_status)
        # =========================================== [ Ajax ] ======================
        if call := request.GET.get('call'):
            if call == 'get_comments':
                tna_code = request.GET.get('tna_code')
                
                if tna_code:
                    comments = list(Tna_Comm_History.objects.filter(tna_code = tna_code).values('comment','activity__activity_name','sub_activity__sub_activity_name','entry_date','entry_by__empname'))
                    # input_data = list(Tna_Mt.objects.filter(tna_code = tna_code).values('cbr_code','dgm','buyer_code__buyer_name','buyer_code','style_no','tna_code','order_no'))
                    input_data = list(Tna_Mt.objects.filter(tna_code = tna_code).values('inq_code','dgm','buyer_code__buyer_name','buyer_code','style_no','tna_code','order_no'))
                    activites = list(Activity.objects.filter(active=True).values('activity_id','activity_name'))
                    
                    context = {
                        'comments': comments,
                        'input_data': input_data,
                        'activites': activites,
                    }
                    return JsonResponse(context,safe=False)
                else:
                    return JsonResponse([],safe=False)
                
                
            elif call == 'get_Subactivity':
                activity = request.GET.get('activity')
                
                if activity:
                    subactivity = list(SubActivity.objects.filter(activity_id=activity,active=True).values('sub_activity_id','sub_activity_name'))
                    return JsonResponse(subactivity,safe=False)
                else:
                    return JsonResponse([],safe=False)
        
        with connection.cursor() as cursor:            
            # ======================================== [ For Getting the Table Data ] ====================================
            
            # sql_report = f"""select mt.Tna_code, mt.DGM, c_mt.Buyer_Code, b.Buyer_Name, c_mt.Style_No, c_mt.Order_No, c_mt.Cbr_Code, c_mt.Garment_Pic, 
            #                     c_mt.Order_RCV_Date, dt.Tna_Status, min(c_dt.Ex_Factory_Date) as Ex_Factory_Date,c_mt.PCD_Date,sum(c_dt.qty) as Order_Qty, 
            #                     dt.Plan_Date,dt.Actual_Date, dt.Activity, act_mt.Activity_Name, dt.Sub_Activity,Sact_mt.Sub_Activity_Name,mt.Lead_Time,
            #                     dt.Comment_PDF,
            #                     (select top 1 cmt.comment from Tna_Comm_History cmt where mt.Tna_code = cmt.Tna_Code and c_mt.Cbr_Code = cmt.Cbr_Code and c_mt.Order_No = cmt.Order_No and cmt.Comm_Person='M'   ORDER BY Entry_Date DESC) as Merchant_Comment,
            #                     (select top 1 cmt.comment from Tna_Comm_History cmt where mt.Tna_code = cmt.Tna_Code and c_mt.Cbr_Code = cmt.Cbr_Code and c_mt.Order_No = cmt.Order_No and cmt.Comm_Person='P'   ORDER BY Entry_Date DESC) as PPC_Comment
            #                     from 
            #                         CBR_Mt as c_mt (NOLOCK)
            #                     left join Tna_Mt as mt (NOLOCK) ON mt.Cbr_Code = c_mt.Cbr_Code
            #                     left join Tna_Dt as dt (NOLOCK) ON mt.Tna_code = dt.Tna_Code 
            #                     left join CBR_Dt as c_dt (NOLOCK) ON c_mt.Cbr_Code = c_dt.Cbr_Code
            #                     left join Buyer_Mt as b on b.Buyer_Code = c_mt.Buyer_Code
            #                     left join Activity_Mt as act_mt (NOLOCK) ON dt.Activity = act_mt.Activity_Id
            #                     left join Sub_Activity_Mt as Sact_mt (NOLOCK) on dt.Sub_Activity = Sact_mt.Sub_Activity_Id
            #                     where 
            #                         c_mt.Buyer_Code = '{buyer}' AND
            #                         c_mt.Is_Cancel = 0 AND
            #                         CAST(c_mt.Entry_Date AS DATE) BETWEEN '{from_date}' AND '{to_date}'
            #                     group by 
            #                         mt.Tna_code, mt.DGM,dt.id, c_mt.Buyer_Code, c_mt.Style_No, c_mt.Order_No, c_mt.Cbr_Code, c_mt.Garment_Pic, 
            #                         c_mt.Order_RCV_Date,dt.Comment_PDF,dt.Actual_Date, c_mt.PCD_Date, dt.Activity, act_mt.Activity_Name, 
            #                         dt.Sub_Activity,Sact_mt.Sub_Activity_Name,dt.Plan_Date, b.Buyer_Name,mt.Lead_Time,dt.Tna_Status
            #                     order by 
            #                         dt.id"""
            
            sql_report = f""" select 
                                O.SHIPPED_STATUS,
                                mt.Tna_code, 
                                mt.DGM, 
                                --- c_mt.Buyer_Code,
                                b.Buyer_Code,
                                b.Buyer_Name, 
                                c_mt.Style_No,
                                c_mt.Order_No, 
                                c_mt.INQ_Code, 
                                c_dt.Final_Garment_Pic as Garment_Pic, 
                                c_mt.Order_RCV_Date, 
                                dt.Tna_Status,
                                c_mt.Ex_Factory_Date,
                                --- c_mt.PCD_Date,
                                c_mt.Order_Qty,
                                dt.Plan_Date,
                                dt.Actual_Date, 
                                dt.Activity, 
                                act_mt.Activity_Name, 
                                dt.Sub_Activity,
                                Sact_mt.Sub_Activity_Name,
                                mt.Lead_Time,
                                dt.Comment_PDF,
                                dt.Is_Approved,
                                (select top 1 cmt.comment from Tna_Comm_History cmt where mt.Tna_code = cmt.Tna_Code and c_mt.INQ_Code = cmt.INQ_Code and c_mt.Order_No = cmt.Order_No and cmt.Comm_Person='M'   ORDER BY Entry_Date DESC) as Merchant_Comment,
                                (select top 1 cmt.comment from Tna_Comm_History cmt where mt.Tna_code = cmt.Tna_Code and c_mt.INQ_Code = cmt.INQ_Code and c_mt.Order_No = cmt.Order_No and cmt.Comm_Person='P'   ORDER BY Entry_Date DESC) as PPC_Comment
                                from 
                                    Sample_Inquiry_Mt as c_mt (NOLOCK)
                                join Sample_Inquiry_Dt as sdt ON c_mt.INQ_Code = sdt.INQ_Code and sdt.Closed_Status = 1
                                LEFT JOIN appsdata.DBO.order_st_mt O 
                                    ON ',' + c_mt.Order_No COLLATE Latin1_General_CI_AS + ',' 
                                    LIKE '%,' + O.ORDER_NO COLLATE Latin1_General_CI_AS + ',%' 
                                    --- AND O.SHIPPED_STATUS = 'I'
                                left join Tna_Mt as mt (NOLOCK) ON mt.INQ_Code = c_mt.INQ_Code
                                left join Tna_Dt as dt (NOLOCK) ON mt.Tna_code = dt.Tna_Code 
                                ---left join CBR_Dt as c_dt (NOLOCK) ON c_mt.Cbr_Code = c_dt.Cbr_Code
                                left join Design_Dt c_dt ON c_mt.Dev_Code = c_dt.Dev_Code
                                left join Buyer_Mt as b on b.App_Buyer_Code = c_mt.Buyer_Code
                                left join Activity_Mt as act_mt (NOLOCK) ON dt.Activity = act_mt.Activity_Id
                                left join Sub_Activity_Mt as Sact_mt (NOLOCK) on dt.Sub_Activity = Sact_mt.Sub_Activity_Id
                                where 
                                    b.Buyer_Code = '{buyer}' AND
                                    c_mt.Is_Drop = 0 AND
                                    CAST(c_mt.Entry_On AS DATE) BETWEEN '{from_date}' AND '{to_date}'
                                order by 
                                    dt.id"""
            
            cursor.execute(sql_report)
            report_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            if report_data:
                df_report = pd.DataFrame(report_data)

                if shipped_status == 'I':
                    # Show rows where SHIPPED_STATUS is 'I' or null (None / NaN)
                    df_report = df_report[df_report['SHIPPED_STATUS'].isin(['I', None, np.nan])]
                else:
                    # Show only rows where SHIPPED_STATUS is 'S'
                    df_report = df_report[df_report['SHIPPED_STATUS'] == 'S']
                
                report_data = df_report.to_dict(orient='records')
                
                        
            thead = []  
            for row in report_data:
                if row['Activity_Name'] != None and row['Sub_Activity_Name'] != None:
                    value = f"{row['Activity_Name']} ({row['Sub_Activity_Name']})"
                    if value not in thead:
                        thead.append(value)
                    # if (row['Activity_Name'] not in thead):
                    #     thead.append(row['Activity_Name'])
                    # if (row['Sub_Activity_Name'] not in thead) : 
                    #     thead.append(row['Sub_Activity_Name'])
                
                
            # thead = []  
            # for row in report_data:
            #     activity = row['Activity_Name']
            #     sub_activity = row['Sub_Activity_Name']
            #     value = f"{activity}<br>({sub_activity})"  # Add line break here
            #     if value not in thead:
            #         thead.append(value)
                                
            result = [] 
            for row in report_data:       
                existing_entry = None
                
                is_tna_status_zero = row['Tna_Status'] == 0
                
                for item in result:
                    # if item['Tna_code'] == row['Tna_code'] and item['Cbr_Code'] == row['Cbr_Code']:
                    if item['Tna_code'] == row['Tna_code'] and item['INQ_Code'] == row['INQ_Code']:
                        existing_entry = item
                        break

                if existing_entry:   
                    if row['Activity_Name'] != None and row['Sub_Activity_Name'] != None: 
                        activity_key = f"{row['Activity_Name']} ({row['Sub_Activity_Name']})"
                        for item in item['data']:
                            if item['name'] == activity_key:
                                # item['Plan_Date'] = row['Plan_Date']
                                item['Plan_Date'] = None if is_tna_status_zero else row['Plan_Date']
                                item['Is_Approved'] = None if is_tna_status_zero else row['Is_Approved']
                                # item['Actual_Date'] = row['Actual_Date']
                                item['Actual_Date'] = None if is_tna_status_zero else row['Actual_Date']
                                
                                item['Attachment'] = row['Comment_PDF']
                                # Calculate the difference in days and add to the item
                                item['Diff_Days'] = self.calculate_date_diff(item['Plan_Date'], item['Actual_Date'])
                                # = {
                                #     'name' :  activity_key,
                                #     'Plan_Date': row['Plan_Date'],
                                #     'Actual_Date': row['Actual_Date'],
                                # }
                else:
                    
                    new_entry = {
                        'Tna_code': row['Tna_code'],
                        'DGM': row['DGM'],
                        'Buyer': row['Buyer_Name'],
                        'Buyer_Code': row['Buyer_Code'],
                        'Style': row['Style_No'],
                        'Order': row['Order_No'],
                        # 'Cbr_Code': row['Cbr_Code'],
                        'INQ_Code': row['INQ_Code'],
                        'Garment_Pic': row['Garment_Pic'],
                        'Order_RCV_Date': row['Order_RCV_Date'],
                        'Ex_Factory_Date': row['Ex_Factory_Date'],
                        # 'PCD_Date': row['PCD_Date'],
                        'Order_Qty': row['Order_Qty'],
                        'Lead_Time': row['Lead_Time'],
                        'PPC_Comment': row['PPC_Comment'],
                        'Merchant_Comment': row['Merchant_Comment'],
                        'data' : []
                    }
                    for val in thead:
                        new_entry['data'].append({
                            'name' :  val,
                            'Plan_Date': None,
                            'Is_Approved': None,
                            'Actual_Date': None,
                            'Diff_Days': None,  # Initialize with None
                            'Attachment' : '',
                        })
                    # Add the activity dynamically
                    activity_key = f"{row['Activity_Name']} ({row['Sub_Activity_Name']})"
                    for item in new_entry['data']:
                        if item['name'] == activity_key:
                            item = {
                                'name' :  activity_key,
                                # 'Plan_Date': row['Plan_Date'],
                                'Plan_Date': None if is_tna_status_zero else row['Plan_Date'],
                                'Is_Approved': None if is_tna_status_zero else row['Is_Approved'],
                                # 'Actual_Date': row['Actual_Date'],
                                'Actual_Date': None if is_tna_status_zero else row['Actual_Date'],
                                'Attachment' : row['Comment_PDF'],
                                'Diff_Days': self.calculate_date_diff(item['Plan_Date'], item['Actual_Date'])
                            }
                    result.append(new_entry)


            cursor.close() 
        search_count =  len(thead)
        if not search_count:
            search_indices = list(range(15))
        else:
            search_indices = list(range(search_count+14))
        context = {
            "from_date": from_date,
            "to_date": to_date,
            'dropdown_buyers': dropdown_buyers,
            "base_rights": request.base_rights,
            'main_buttons':True,
            'thead': thead,
            'result': result,
            'cmt_person': cmt_person,
            'search_indices': search_indices,
        }
        
        return render(request,'tna_summary.html',context)
    
    def post(self,request):
        
        order_no = request.POST.get('md_order')
        # cbr_code = request.POST.get('md_cbr_code')
        inq_code = request.POST.get('md_inq_code')
        tna_code = request.POST.get('md_tna_code')
        activity = request.POST.get('activity')
        sub_activity = request.POST.get('md_sub_activity')
        comment = request.POST.get('md_comment')
        comment_person = 'M' if request.POST.get('cmt_person') == 'MERCHANT' else 'P'
        # comment_person = request.POST.get('cmt_person') 
        
        data = {
            # 'order_no': CBRMt.objects.get(order_no = order_no),
            'order_no': order_no,
            # 'cbr_code': CBRMt.objects.get(cbr_code = cbr_code),
            'inq_code': inq_code,
            'tna_code': Tna_Mt.objects.get(tna_code = tna_code),
            'activity': Activity.objects.get(activity_id = activity),
            'sub_activity': SubActivity.objects.get(sub_activity_id = sub_activity),     
            'comment': comment,
            'comm_person': comment_person,       
        }
        Tna_Comm_History.objects.create(**data,entry_by =Employee.objects.get(empcode = request.session.get('userid')))
        messages.success(request,'Comment has been added successfully')
        
        return redirect('TnaSummaryPage')
    
        # Function to calculate the difference in days
    def calculate_date_diff(self,plan_date, actual_date):
        if plan_date and actual_date:
            return (plan_date - actual_date).days
        return None