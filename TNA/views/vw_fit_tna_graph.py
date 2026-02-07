from django.views import View
from django.shortcuts import render
from datetime import datetime, timedelta
from django.http import JsonResponse
from django.db import connection
from Database.models import *
from django.db.models import F
import json

class FitTNAGRAPHView(View):
    def get(self, request):
        
        buyer_code = request.GET.get('buyer_code') or ''
        style_no = request.GET.get('style_no') or ''
        from_date = request.GET.get('from_date') or (datetime.today() - timedelta(days=30)).strftime('%Y-%m-%d')
        to_date = request.GET.get('to_date') or datetime.today().strftime('%Y-%m-%d')
        
        dropdown_buyers = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code",buyer_name =F("buyer_code__buyer_name")).order_by('buyer_name')
        
        
        with connection.cursor() as cursor:
            
            if call:= request.GET.get('call'):
                if call == 'get_name':
                    if buyer_code:= request.GET.get('buyer'):

                        sql = """ SELECT Style_No FROM Tna_Mt WHERE INQ_Code <> '1' and Buyer_Code = %s """
                        # sql = """ SELECT Mt.Style_No, D.Final_Garment_Pic FROM Tna_Mt Mt
                        #                 JOIN Sample_Inquiry_Mt S on Mt.INQ_Code = S.INQ_Code
                        #                 JOIN Design_Dt D on S.Dev_Code = D.Dev_Code
                        #             WHERE Mt.INQ_Code <> '1' and Mt.Buyer_Code = %s """
                        cursor.execute(sql,(buyer_code,))
                        data = [{cursor.description[i][0]:  value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(data, safe = False)
                        
                elif call == 'get_img':
                    style_no = request.GET.get('style_no')
                    
                    # sql_img = """ SELECT Final_Garment_Pic from Design_Dt WHERE Style_No = %s """
                    sql_img = """ select S.Style_No, S.Order_No, T.Tna_code, S.Ex_Factory_Date, ADS.Plan_Date AS FILE_HANDOVER_DATE, 
                                    M.Days_To AS TEMPLATE_DAYS, ADS.Plan_Days, D.Final_Garment_Pic 
                                    from Sample_Inquiry_Mt S 
                                    JOIN Design_Dt D on S.Dev_Code = D.Dev_Code
                                    JOIN Tna_Mt T ON S.INQ_Code = T.INQ_Code
                                    JOIN Tna_Template_Mt M ON T.Template_MT_Id = M.Tna_Template_Mt_Id
                                    JOIN ( SELECT SUM(Days_Req) as Plan_Days,  Plan_Date, Tna_Code FROM Tna_Dt WHERE Activity = 17 Group by Plan_Date, Tna_Code ) AS ADS ON T.Tna_code = ADS.Tna_Code
                                    where S.Style_No = %s """
                    cursor.execute(sql_img, (style_no, ))
                    final_img = [{cursor.description[i][0]:  value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    return JsonResponse(final_img, safe = False)
                        
                        
            styles = []
            if buyer_code:
                    cursor.execute(""" SELECT DISTINCT Style_No FROM Tna_Mt WHERE INQ_Code <> '1' and Buyer_Code = %s """, [buyer_code])
                    styles = [row[0] for row in cursor.fetchall()]
                    

            labels, plan_dates, actual_dates, comments = [], [], [], []
            if buyer_code and style_no:
                cursor.execute("""
                    SELECT act_mt.Activity_Name AS activity, Sact_mt.Sub_Activity_Name AS sub_activity, dt.Plan_Date AS paln, dt.Actual_Date as actual , ISnull(c.Comment, '') as Comment
                    FROM Sample_Inquiry_Mt AS c_mt (NOLOCK)
                    JOIN Sample_Inquiry_Dt AS sdt ON c_mt.INQ_Code = sdt.INQ_Code AND sdt.Closed_Status = 1
                    LEFT JOIN Tna_Mt AS mt ON mt.INQ_Code = c_mt.INQ_Code
                    LEFT JOIN Tna_Dt AS dt ON mt.Tna_code = dt.Tna_Code and dt.Tna_Status = 1
                    LEFT JOIN Buyer_Mt AS b ON b.App_Buyer_Code = c_mt.Buyer_Code
                    LEFT JOIN Activity_Mt AS act_mt ON dt.Activity = act_mt.Activity_Id  and act_mt.Activity_Id not in(5,17,18,20) 
                    LEFT JOIN Sub_Activity_Mt AS Sact_mt ON dt.Sub_Activity = Sact_mt.Sub_Activity_Id  and Sact_mt.Sub_Activity_Id not in(52,53,54)
					LEFT JOIN Tna_Comm_History AS C ON dt.Tna_code = C.Tna_Code and act_mt.Activity_Id = c.Activity and Sact_mt.Sub_Activity_Id = C.Sub_Activity
                    WHERE mt.Buyer_Code = %s AND c_mt.Is_Drop = 0 and mt.STYLE_NO = %s
                    AND act_mt.Activity_Name IS NOT NULL
                    AND Sact_mt.Sub_Activity_Name IS NOT NULL
                    ORDER BY dt.id
                """, [buyer_code,  style_no])

                rows = cursor.fetchall()

                for activity, sub_activity, plan, actual, comment in rows:
                    labels.append(f"{activity} – {sub_activity}")
                    plan_dates.append(plan.strftime('%Y-%m-%d') if plan else None)
                    actual_dates.append(actual.strftime('%Y-%m-%d') if actual else None)
                    comments.append(comment)
                    
            cursor.close()

        context = {
            'dropdown_buyers': dropdown_buyers,
            'styles': styles,
            'buyer_code': buyer_code,
            'style_no': style_no,
            'from_date': from_date,
            'to_date': to_date,
            'labels_json': json.dumps(labels),
            'plan_json': json.dumps(plan_dates),
            'actual_json': json.dumps(actual_dates),
            "comments_json": json.dumps(comments),
        }

        return render(request, 'fit_tna_graph.html', context)