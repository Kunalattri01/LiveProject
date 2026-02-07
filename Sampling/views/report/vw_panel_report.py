from django.views import View
from django.shortcuts import render , redirect
from django.db import connection
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from datetime import datetime, timedelta, date
from Database.models import *
from django.db.models import F
from UserInterface.utils import Export_Excel

class PannelReportView(View):
    def get(self,request):
        
        from_date = request.GET.get('from_date') or datetime.now().date() - timedelta(30)
        to_date = request.GET.get('to_date') or datetime.now().date()
        buyer_code = request.GET.get('buyer') or '' 
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False, perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code", buyercode = F("buyer_code__app_buyer_code"),buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')

        right_buyer_list = [row['buyercode'] for row in dropdown_buyer ]
        right_buyer_str = ", ".join(f"'{b}'" for b in right_buyer_list)

        with connection.cursor() as cursor:
            sql_report = f""" select M.Panel_Code, M.Panel_Name, M.Panel_Type, M.Buyer_Code, B.Buyer_Name, M.Order_Group_Code, G.Order_Group_Name, M.Lining_Fabric, M.Shell_Fabric, M.Qty, M.Rcv_Date as Receiving_Date, 
                                    M.Buyer_Submission_Date, M.Ready_Target_Date, M.Ready_Date, M.Courier_Date, M.Tracking_No, M.Comments, -- M.Rcv_Pic, M.Final_Pic, M.artwork_pic, 
                                    SUBSTRING(M.Rcv_Pic, 22, LEN(M.Rcv_Pic)) AS Rcv_Pic,
                                    SUBSTRING(M.Final_Pic, 22, LEN(M.Final_Pic)) AS Final_Pic,
                                    SUBSTRING(M.artwork_pic, 22, LEN(M.artwork_pic)) AS artwork_pic,
                                    D.Activity_Id, A.Activity_Name, D.Process , D.Vendor_Code, V.VENDOR_NAME,  D.Send_Date, D.Rcv_Date, M.Entry_By, CAST(M.Entry_On AS date) AS Entry_On, E.EmpName, DS.Style_Nos
                                    from Pannel_Mt M
                                    JOIN Pannel_Dt D ON M.Panel_Code = D.Panel_Code AND D.Status = 1
                                    JOIN FabricActivity A ON D.Activity_Id = A.Code_Id
                                    JOIN Buyer_Mt B ON M.Buyer_Code = B.App_Buyer_Code
                                    JOIN OrderGroup G ON M.Order_Group_Code = G.Order_Group_Code
                                    JOIN EmployeeDetails E ON M.Entry_By = E.EmpCode
                                    LEFT JOIN appsdata.dbo.APVENDOR_MT V ON D.Vendor_Code COLLATE SQL_Latin1_General_CP1_CI_AS = V.VENDOR_CODE
									LEFT JOIN
										(
											SELECT
												Panel_Code,
												STRING_AGG(STYLE_NO, ',') AS Style_Nos
											FROM Design_Dt
											WHERE Is_Deleted = 0
											GROUP BY Panel_Code
										) AS DS
											  ON DS.Panel_Code = M.Panel_Code
                                    WHERE CAST(M.Entry_On AS DATE) BETWEEN '{from_date}' AND '{to_date}'
                                    AND (
                                        ('{buyer_code}' <> '' AND M.Buyer_Code = '{buyer_code}') OR
                                        ('{buyer_code}' = '' AND M.Buyer_Code IN ({right_buyer_str}))
                                    ) """
                                    
            cursor.execute(sql_report)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            result = []
            for row in report_data:
                is_exist = False
                for val in result:
                    if row['Panel_Code'] == val['Panel_Code']:
                        val['Activities'].append(row['Activity_Name'])
                        val['Processes'].append(row['Process'])
                        val['Vendors'].append(row['VENDOR_NAME'])
                        val['Send_On'].append(row['Send_Date'])
                        val['Rcv_On'].append(row['Rcv_Date'])
                        
                        is_exist = True
                        break
            
                if not is_exist :
                    
                    show_yellow = (
                        row['Buyer_Submission_Date'] > date.today() and 
                        row['Buyer_Submission_Date'] < date.today() + timedelta(2)
                    )
                    
                    result.append({
                        'Panel_Code': row['Panel_Code'], 
                        'Panel_Name': row['Panel_Name'],
                        'Panel_Type': row['Panel_Type'],
                        'Buyer_Name': row['Buyer_Name'],
                        'Order_Group_Name': row['Order_Group_Name'],
                        'Rcv_Pic': row['Rcv_Pic'],
                        'Final_Pic': row['Final_Pic'],
                        'artwork_pic': row['artwork_pic'],
                        'Lining_Fabric': row['Lining_Fabric'],
                        'Shell_Fabric': row['Shell_Fabric'],
                        'Qty': row['Qty'],
                        'Receiving_Date': row['Receiving_Date'],
                        'Buyer_Submission_Date': row['Buyer_Submission_Date'],
                        'Ready_Target_Date': row['Ready_Target_Date'],
                        'Ready_Date': row['Ready_Date'],
                        'Courier_Date': row['Courier_Date'],
                        'Tracking_No': row['Tracking_No'],
                        'Comments': row['Comments'],
                        'Style_Nos': row['Style_Nos'],
                        'Activities' : [row['Activity_Name']],
                        'Processes' : [row['Process']],
                        'Vendors' : [row['VENDOR_NAME']],
                        'Send_On' : [row['Send_Date']],
                        'Rcv_On' : [row['Rcv_Date']],
                        'Entry_On' : row['Entry_On'],
                        'EmpName' : row['EmpName'],
                        'show_yellow' : show_yellow
                    })
                    
            if call:= request.GET.get('call'):
                if call == 'get_excel':
                    
                    headers = ['S No', 'Panel Name', 'Panel Type', 'Buyer Name', 'Order Group', 'Rcv Pic', 'Final Pic', 'artwork pic', 
                                'Courier Date', 'Tracking No', 'Receiving Date', 'Buyer Submission Date', 'Ready Target Date', 'Ready Date', 
                                'Comments', 'Shell Fabric', 'Lining Fabric', 'Qty', 'Activity Name', 'Process', 'VENDOR NAME', 'Send Date', 
                                'Rcv Date', 'Style No', 'Entry On', 'Entry By']
            
                    img_index = [5,6,7]  # Adjust indexes to match your image columns

                    datas = [[idx + 1, row['Panel_Name'], row['Panel_Type'], row['Buyer_Name'], row['Order_Group_Name'], row['Rcv_Pic'], 
                              row['Final_Pic'], row['artwork_pic'], row['Courier_Date'], row['Tracking_No'], row['Receiving_Date'], 
                              row['Buyer_Submission_Date'], row['Ready_Target_Date'], row['Ready_Date'], row['Comments'], row['Shell_Fabric'], 
                              row['Lining_Fabric'], row['Qty'], ','.join(filter(None, row.get('Activities', []))), 
                              ','.join(filter(None, row.get('Processes', []))), ','.join(filter(None, row.get('Vendors',[]))),
                              ', '.join(d.strftime('%d-%b-%y') for d in row.get('Send_On', []) if d), 
                              ', '.join(d.strftime('%d-%b-%y') for d in row.get('Rcv_On', []) if d), 
                              row['Style_Nos'], row['Entry_On'], row['EmpName']] for idx ,row in enumerate(result)]
                    
                    # datas = []
                    
                    # # 👉 Assign the return value to excel_buffer
                    excel_buffer = Export_Excel(datas, headers, image_indixes= img_index, max_size = (90, 90), img_cell_width = 30, img_cell_height = 80)
                    excel_buffer.seek(0)

                    response = HttpResponse(
                        excel_buffer.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = 'attachment; filename="pannel_report.xlsx"'
                    return response
                    
        print('result : ', result)

        search_indices = list(range(26))
        context = {
            "base_rights": request.base_rights,
            "main_buttons": True,
            'dropdown_buyer': dropdown_buyer,
            'from_date': from_date,
            'to_date': to_date,
            'search_indices': search_indices,
            'report_data': result,
            'today': date.today()
        }
        return render(request,"report/pannel_report.html",context)
    
    def post(self,request):
        
        counter = int(request.POST.get('counter'))
        update_flag = False
        
        with connection.cursor() as cursor:
            
            for i in range(counter):
                courier_date = request.POST.get(f'courier_date_{i + 1}')
                tracking_no = request.POST.get(f'tracking_no_{i + 1}')
                panel_code = request.POST.get(f'panel_code_{i + 1}')
                
                if courier_date and tracking_no:
                    
                    update_mt = """ update Pannel_Mt set Courier_Date = %s, Tracking_No = %s where Panel_Code = %s """ 
                    cursor.execute(update_mt, (courier_date, tracking_no, panel_code))

                    update_flag = True
                    
            cursor.close()
        
        if update_flag:
            messages.warning(request, 'Details has been Updated Successfully')
            
        return redirect(request.get_full_path())