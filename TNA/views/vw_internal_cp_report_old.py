from django.shortcuts import render, redirect
from django.views import View
from django.db import connections, connection
from Database.models import *
from django.http import JsonResponse
from django.contrib import messages

class InternalCpReportView(View):
    def get(self,request):
        
        rights_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code__app_buyer_code")
        rights_buyer = tuple([row['buyer_code__app_buyer_code'] for row in rights_buyer])
        rights_buyer_str = ",".join([f"'{buyer}'" for buyer in rights_buyer])
        
        with connections['ORACLE'].cursor() as cursor:
            
            # ================================== [ Dropdown Options ] ============================
            
            sql_buyers = f""" SELECT DISTINCT BUYER_NAME, TRIM(BUYER_CODE) AS BUYER_CODE FROM BUYER_MT where buyer_name <>'DUMMY' AND TRIM(BUYER_CODE) IN ({rights_buyer_str}) ORDER BY  BUYER_NAME """
            cursor.execute(sql_buyers)
            dropdown_buyers = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # ==================================== [ Ajax for Style and Order No ] ========================
            if call:= request.GET.get('call'):
                
                if call == 'get_style':
                    buyer_code = request.GET.get('buyer_code')
                    
                    sql_style = f"""select DISTINCT STYLE_NO FROM order_st_mt where SHIPPED_STATUS ='I' and Order_No Like '%ISH/F-38/%' and TRIM(BUYER_CODE) = '{buyer_code}' order by STYLE_NO """
                    cursor.execute(sql_style)
                    dropdown_styleNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    context = {
                        'dropdown_styleNo': dropdown_styleNo
                    }
                    
                    return JsonResponse(dropdown_styleNo,safe=False)
                
                if call == 'get_order':
                    buyer_code = request.GET.get('buyer_code')
                    Style_No = request.GET.get('Style_No')
                    
                    sql_Order = f""" select DISTINCT ORDER_NO FROM order_st_mt where SHIPPED_STATUS = 'I' AND TRIM(BUYER_CODE) = '{buyer_code}' and STYLE_NO = '{Style_No}' """
                    cursor.execute(sql_Order)
                    dropdown_OrderNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    return JsonResponse(dropdown_OrderNo,safe=False)
                
                else:
                    return JsonResponse([],safe=False)
                
            cursor.close()
                    
            
            # ================================== [ Report Data ] ===========================
        
        with connections['APPSDATA'].cursor() as cursor:
        
            if call := request.GET.get('get'):

                if call == 'get_report':
                    
                    BuyerCode = request.GET.get("buyer_code")
                    StyleNo = request.GET.get('Style_No')
                    OrderNo = request.GET.get('order_no')
                    from_date = request.GET.get('from_date') 
                    to_date = request.GET.get('to_date')         

                    if BuyerCode :
                        
                        sql_data = f""" select TRIM(s.Buyer_Code) as Buyer_Code, V.BUYER_NAME, S.STYLE_NO, S.ORDER_NO, M.ITEM_CODE,IM.Activity_Seq, IM.COLOR,IM.FABRIC_TYPE
                                                ,CASE 
                                                    WHEN IM.CP_Type='F' THEN 'FRESH' 
                                                    WHEN IM.CP_Type='R' THEN 'RESUBMISSION'
                                                    WHEN IM.CP_Type='M' THEN 'MODIFIED BY BUYER'
                                                END AS FORMATTED_CP_TYPE
                                                ,IM.CP_Type as CP_TYPE
                                                ,IM.Activity_Code, IM.Inq_style_No, IM.Cut_Approval_Date
                                                ,upper(F.ACTIVITY_NAME) as ACTIVITY_NAME
                                                , O.MERCHANDISER
                                                ,(select COUNT(*) from MERCH_ORDER_COLOR_DT where order_no = s.order_no and PATT_ADJ_QUANTITY > 0) fabric_count
                                                ,(select Attached_Image from ISHMAN.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code and Attached_Image is not null) as Images
                                                ,(select DropdownValue from ishman.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code AND PROCESS=12 ) ACTIVITY_APPROVAL_STATUS
		                                        ,(select DropdownValue from ishman.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code AND PROCESS=13 )FOB_APPROVAL_STATUS
                                                
                                                from Order_St_Mt S 
                                                Join MERCH_ORDER_COLOR_DT M 
                                                            On S.Style_No = M.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS
                                                            and S.Order_No = M.Order_No  COLLATE SQL_Latin1_General_CP1_CI_AS
                                                            and M.PATT_ADJ_QUANTITY > 0
                                                Join ISHMAN.DBO.Buyer_Mt V 
                                                            on TRIM(S.Buyer_Code) = V.App_Buyer_Code  COLLATE SQL_Latin1_General_CP1_CI_AS
                                                Join Order_Mt O on S.Order_No = O.Order_No
                                                LEFT JOIN ISHMAN.dbo.Internal_CP_Mt IM  
                                                            ON S.STYLE_NO=IM.Style_No  COLLATE SQL_Latin1_General_CP1_CI_AS 
                                                            AND S.ORDER_NO=IM.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS 
                                                            AND M.STYLE_NO=IM.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS  
                                                            AND M.ORDER_NO=IM.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS  
                                                            AND IM.Item_Code=M.ITEM_CODE COLLATE SQL_Latin1_General_CP1_CI_AS 
                                                LEFT JOIN ISHMAN.DBO.FabricActivity F 
                                                            ON F.Code_Id=IM.Activity_Code
                                                where 
                                                        S.Shipped_Status = 'I' 
                                                        and S.Buyer_Code = '{BuyerCode}' COLLATE SQL_Latin1_General_CP1_CI_AS 
                                                        AND ('{StyleNo}' = '' OR S.Style_No = '{StyleNo}') 
                                                        AND ('{OrderNo}' = '' OR S.Order_No = '{OrderNo}')
                                        
                                                        ---and S.Style_No = '{StyleNo}' COLLATE SQL_Latin1_General_CP1_CI_AS  
                                                        ---and S.Order_No = '{OrderNo}' COLLATE SQL_Latin1_General_CP1_CI_AS 
                                                        
                                                order by 
                                                        ---S.style_no
                                                        CASE 
                                                            WHEN IM.Order_No IS NOT NULL THEN 0 
                                                            ELSE 1 
                                                        END,
                                                        S.Order_No """
                        
                        cursor.execute(sql_data)
                        data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        print('data',data)
                        return JsonResponse(data, safe=False)
                    
                    if BuyerCode and from_date and to_date:
                        
                        sql_data = f""" select s.Buyer_Code, V.Buyer_Name, S.Style_No, S.Order_No, M.Item_Code 
                                        from Order_St_Mt S 
                                        Join MERCH_ORDER_COLOR_DT M On S.Style_No = M.Style_No and S.Order_No = M.Order_No and M.PATT_ADJ_QUANTITY > 0
                                        Join Buyer_Mt V on S.Buyer_Code = V.Buyer_Code 
                                        where S.Shipped_Status = 'I' and S.Order_Date between '{from_date}' and '{to_date}' 
                                        and S.Buyer_Code = '{BuyerCode}'"""
                        
                        cursor.execute(sql_data)
                        data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        print('ddd',data)
                        return JsonResponse(data, safe=False)

                    else:
                        return JsonResponse([], safe=False)
                        
                elif call == 'get_comments':
                        
                        Buyer = request.GET.get('Buyer')
                        Style = request.GET.get('Style')
                        Order = request.GET.get('Order')
                        Item_Code = request.GET.get('Item_Code')
                        CP_Type = request.GET.get('CP_Type')
                        Activity_Code = request.GET.get('Activity_Code')
                        
                        if Buyer and Style and Order and Item_Code and CP_Type and Activity_Code:
                            
                            sql_comments = """ select R.CP_Dt_Id, R.Remark, R.Entry_By,E.EmpName, CAST(R.Entry_On as DATE) as Entry_Date, 
                                                I.Field_Title, M.Buyer_Code, M.Style_No, M.Order_No, B.Buyer_Name 
                                                    from 
                                                        ISHMAN.dbo.Internal_CP_Remark R
                                                    join ISHMAN.dbo.Internal_CP_Mt M on R.CP_Id = M.CP_Id
                                                    join ISHMAN.dbo.Internal_CP_Dt D on R.CP_Dt_Id = D.Id and R.CP_Id = D.CP_Id
                                                    join ISHMAN.dbo.Buyer_Mt B on M.Buyer_Code = B.App_Buyer_Code
                                                    join ISHMAN.dbo.EmployeeDetails E on R.Entry_By = E.EmpCode 
                                                    join ISHMAN.dbo.Input_Generation I on D.Process = I.Field_id and D.Activity_Code = I.Description 
                                                        and I.Field_Type <> 'file'
                                                    where 
                                                        M.Buyer_Code = %s and D.Style_No = %s and D.Order_No = %s
                                                        and D.Item_Code = %s and D.CP_Type = %s
                                                        and D.Activity_Code = %s """

                            cursor.execute(sql_comments,(Buyer,Style,Order,Item_Code,CP_Type,Activity_Code))
                            saved_cmts = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                            
                            return JsonResponse(saved_cmts,safe=False)
                else:
                    return JsonResponse([],safe=False)
                
        search_indices = list(range(9))
        
        context = {
            'main_buttons': True,
            'base_rights': request.base_rights,
            'dropdown_buyers': dropdown_buyers,
            'search_indices': search_indices,
        }
        
        return render(request,'internal_cp_report.html',context)
    
    def post(self,request):
        
        count =  int(request.POST.get('count'))
        saved_flag = False
        
        with connection.cursor() as cursor:
            
            for i in range(count):
                
                style_no = request.POST.get(f'style_no_{i}')
                order_no = request.POST.get(f'order_no_{i}')
                approval_date = request.POST.get(f'cut_aprv_{i}')
                
                if style_no and order_no and approval_date:
                    
                    update_date = """ Update Internal_CP_Mt set Cut_Approval_Date = %s where Style_No = %s and Order_No = %s """
                    cursor.execute(update_date, (approval_date, style_no, order_no))
                    
                    saved_flag = True
                    
            cursor.close()
            
            if saved_flag:
                
                messages.success(request, 'Dates are Updated Successfully')

        
        return redirect('InternalCpReportPage')