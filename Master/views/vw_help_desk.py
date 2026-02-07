from django.views import View
from django.shortcuts import render, redirect
from django.db import connection, connections
import pandas as pd
from django.http import JsonResponse

class HelpDeskView(View):
    def get(self, request):
        
        def get_mismatch_styles(cursor, table_name):
            
            
            sql = f""" SELECT O.BUYER_CODE, B.BUYER_NAME, F.STYLE_NO AS SAVED_STYLE, F.Order_No as SAVED_ORDER_NO, O.STYLE_NO AS NEW_STYLE_NO, O.ORDER_NO as REAL_ORDER_NO
                            FROM {table_name} F
                            JOIN appsdata.dbo.order_st_mt O 
                                ON F.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = O.ORDER_NO AND O.SHIPPED_STATUS = 'I'
                            JOIN BUYER_MT B ON TRIM(O.BUYER_CODE) COLLATE SQL_Latin1_General_CP1_CI_AS = TRIM(B.APP_BUYER_CODE)
                            WHERE 
                                F.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS <> O.STYLE_NO
                                AND F.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = O.ORDER_NO
                    """
            cursor.execute(sql)
            return [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]


        with connection.cursor() as cursor:
            
            # ------------------------ [ Item_Code Replace in Case of EMBROIDERY TNA ] ----------------------
            sql_emb = """ Select DISTINCT Mt.BUYER_CODE, Mt.STYLE_NO, Mt.ORDER_NO, Dt.ITEM_CODE, B.Buyer_Name
                                from Fabric_TNA_Mt Mt
                                JOIN appsdata.dbo.order_st_mt O ON Mt.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = O.ORDER_NO and O.SHIPPED_STATUS = 'I'
                                JOIN Fabric_TNA_Dt Dt ON Mt.Tna_Id = Dt.Tna_Id
								JOIN Buyer_Mt B ON Mt.Buyer_Code = B.App_Buyer_Code
                                Where Mt.Is_Process = 'E'
								ORDER BY 
									Mt.ORDER_NO """
                                
            cursor.execute(sql_emb)
            sql_emb_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            order_no_list = [row['ORDER_NO']  for row in sql_emb_data]
            order_no_str = ', '.join(f"'{o}'" for o in order_no_list)
            
            # ------------------------ [ Item_Code Replace in Case of Process TNA ] ----------------------
            sql_item = """ SELECT M.STYLE_NO, M.ORDER_NO, Mt.BUYER_CODE, B.Buyer_Name, M.ITEM_CODE AS REAL_ITEM_CODE, 'N/A' AS SAVE_ITEM_CODE
                                FROM appsdata.dbo.MERCH_ORDER_COLOR_DT M
                                JOIN Fabric_TNA_Mt Mt 
                                    ON M.STYLE_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Mt.Style_No
                                AND M.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Mt.Order_No
                                AND Mt.Is_Process = 'P'
                                JOIN Buyer_Mt B ON TRIM(Mt.Buyer_Code) = B.App_Buyer_Code
                                WHERE NOT EXISTS (
                                    SELECT 1 
                                    FROM Fabric_TNA_Dt Dt
                                    WHERE Dt.Tna_Id = Mt.Tna_Id
                                    AND Dt.Item_Code COLLATE SQL_Latin1_General_CP1_CI_AS = M.ITEM_CODE
                                )
                                Order By M.ORDER_NO """
                                
            cursor.execute(sql_item)
            process_item_replace = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # ------------------------ [ Item_Code Replace in Case of Greige TNA ] ----------------------
            sql_item_1 = """ SELECT M.STYLE_NO, M.ORDER_NO, Mt.BUYER_CODE, B.Buyer_Name, M.ITEM_CODE AS REAL_ITEM_CODE, 'N/A' AS SAVE_ITEM_CODE
                                FROM appsdata.dbo.ORDER_REQ M
                                JOIN Fabric_TNA_Mt Mt 
                                    ON M.STYLE_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Mt.Style_No
                                AND M.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Mt.Order_No
                                AND Mt.Is_Process = 'G'
                                JOIN Buyer_Mt B 
                                    ON TRIM(Mt.Buyer_Code) = B.App_Buyer_Code
                                WHERE NOT EXISTS (
                                    SELECT 1 
                                    FROM Fabric_TNA_Dt Dt
                                    WHERE Dt.Tna_Id = Mt.Tna_Id
                                    AND Dt.Item_Code COLLATE SQL_Latin1_General_CP1_CI_AS = M.ITEM_CODE
                                ) AND M.ITEM_GROUP = 'FABRIC' AND M.PROCESS_NAME IS NULL 
                                Order By M.ORDER_NO """
                                
            cursor.execute(sql_item_1)
            Greige_Item_Replace = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # ------------------------ [ Item_Code Replace in Case of fabric approvals ] ----------------------
            sql_item_2 = """ SELECT DISTINCT  M.STYLE_NO, M.ORDER_NO, Mt.BUYER_CODE, B.Buyer_Name, M.ITEM_CODE AS REAL_ITEM_CODE, 'N/A' AS SAVE_ITEM_CODE
                                --- Mt.ITEM_CODE AS SAVE_ITEM_CODE
                                FROM appsdata.dbo.MERCH_ORDER_COLOR_DT M
                                JOIN Internal_CP_Mt Mt 
                                    ON M.STYLE_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Mt.Style_No and M.PATT_ADJ_QUANTITY > 0
                                AND M.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Mt.Order_No
                                JOIN Buyer_Mt B ON TRIM(Mt.Buyer_Code) = B.App_Buyer_Code
								JOIN appsdata.dbo.order_st_mt O ON M.ORDER_NO = O.ORDER_NO and O.SHIPPED_STATUS = 'I'
                                WHERE NOT EXISTS (
                                    SELECT 1 
                                    FROM Internal_CP_Dt Dt
                                    WHERE M.Item_Code COLLATE SQL_Latin1_General_CP1_CI_AS = Dt.ITEM_CODE
											AND M.STYLE_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Dt.Style_No
											AND M.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Dt.Order_No
                                )
                                Order By M.ORDER_NO """
                                
            cursor.execute(sql_item_2)
            Approvals_Item_Replace = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # ------------------------ [ Item_Code Replace in Case of MANUAL FABRIC STATUS REPORT ] ----------------------
            sql_item_manual = """ SELECT DISTINCT M.STYLE_NO, M.ORDER_NO, Mt.BUYER_CODE, B.Buyer_Name, M.ITEM_CODE AS REAL_ITEM_CODE, 'N/A' AS SAVE_ITEM_CODE
                                    FROM appsdata.dbo.MERCH_ORDER_COLOR_DT M
                                    JOIN STYLE_STATUS_MT Mt 
                                        ON M.STYLE_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Mt.Style_No
                                    AND M.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Mt.Order_No
                                    JOIN Buyer_Mt B ON TRIM(Mt.Buyer_Code) = B.App_Buyer_Code
                                    WHERE NOT EXISTS (
                                        SELECT 1 
                                        FROM STYLE_STATUS_MT Dt
                                        WHERE M.STYLE_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Dt.Style_No
                                            AND M.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Dt.Order_No
                                            AND M.ITEM_CODE COLLATE SQL_Latin1_General_CP1_CI_AS = Dt.Item_Code
                                    )
                                    Order By M.ORDER_NO """

            cursor.execute(sql_item_manual)
            manual_item = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # ------------------------ [ Color Replace in Case of MANUAL FABRIC STATUS REPORT ] ----------------------
            sql_color_manual = """ SELECT distinct M.STYLE_NO, M.ORDER_NO, Mt.BUYER_CODE, B.Buyer_Name, M.ORDER_COLOR AS REAL_ITEM_CODE, Mt.Color AS SAVE_ITEM_CODE
                                    FROM appsdata.dbo.MERCH_ORDER_COLOR_DT M
                                    JOIN STYLE_STATUS_MT Mt 
                                        ON M.STYLE_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Mt.Style_No
                                    AND M.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = Mt.Order_No
                                    JOIN Buyer_Mt B ON TRIM(Mt.Buyer_Code) = B.App_Buyer_Code
                                    WHERE M.ORDER_COLOR COLLATE SQL_Latin1_General_CP1_CI_AS <> Mt.Color
                                    Order By M.ORDER_NO """

            cursor.execute(sql_color_manual)
            manual_color = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # ----------------------- [ fetch data for multiple screen ] --------------------------
            fabric_tna = get_mismatch_styles(cursor, "Fabric_TNA_Mt")
            trims_tna = get_mismatch_styles(cursor, "Trims_TNA_Mt")
            production_tna = get_mismatch_styles(cursor, "Production_TNA_Mt")
            internal_cp = get_mismatch_styles(cursor, "Internal_CP_dt")
            ppc_planning = get_mismatch_styles(cursor, "PPC_ALLOCATE")
            style_status_excel = get_mismatch_styles(cursor, "STYLE_STATUS_MT")
            

            # -------------------------- [ AJAX TO PERFORM THE REPLACEMENT ] -------------------------
            if call := request.GET.get('call'):
                
                if call == 'replace_style':
                    
                    Screen = request.GET.get('table')
                    
                    if Screen == 'FABRIC STYLE': # for fabric tna
                        table_name = ['Fabric_TNA_Mt']
                        
                    elif Screen == 'APPROVALS STYLE':
                        table_name = ['Internal_CP_Dt', 'Internal_CP_Mt']
                        
                    elif Screen == 'PPC PLANNING':
                        table_name = ['PPC_ALLOCATE']
                        
                    elif Screen == 'PRODUCTION TNA':
                        table_name = ['Production_TNA_Mt']
                    
                    elif Screen == 'TRIMS TNA':
                        table_name = ['Trims_TNA_Mt']
                        
                    elif Screen == 'MANUAL STATUS STYLE':
                        table_name = ['STYLE_STATUS_MT']
                        
                    
                    for tbl in table_name:
                        
                        sql_update = """ UPDATE F
                                            SET F.STYLE_NO = O.STYLE_NO """
                                            
                        sql_update += f""" FROM {tbl} F """
                        
                        sql_update += """ JOIN appsdata.dbo.order_st_mt O ON F.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = O.ORDER_NO
                                            WHERE F.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS <> O.STYLE_NO 
                                            AND F.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = O.ORDER_NO """
                         
                        cursor.execute(sql_update)
                        
                    context = { 'status' : 1, 'message' : f'Style in the {Screen} has been Replaced' }

                    return JsonResponse(context, safe=False)
                
                elif call == 'get_item':
                    
                    Screen = request.GET.get('table')
                    Selected_Style = request.GET.get('style')
                    Selected_Order = request.GET.get('order')

                    if Screen in ['GREIGE ITEM', 'PROCESS ITEM', 'EMBROIDERY ITEM']:
                        
                        if Screen == 'GREIGE ITEM':
                            Is_Process = 'G'
                            
                        elif Screen == 'PROCESS ITEM':
                            Is_Process = 'P'
                            
                        elif Screen == 'EMBROIDERY ITEM':
                            Is_Process = 'E'
                            
                        sql_fetch = """ SELECT DISTINCT Mt.TNA_ID as Mt_Id, Mt.Buyer_Code, B.Buyer_Name, Mt.Style_No, Mt.Order_No, Dt.ITEM_CODE 
                                            FROM Fabric_TNA_Mt Mt
                                            JOIN Fabric_TNA_Dt Dt ON Mt.Tna_Id = Dt.Tna_Id
                                            JOIN Buyer_Mt B ON Mt.Buyer_Code =  B.App_Buyer_Code
                                            WHERE 
                                                Mt.Style_No = %s AND Mt.Order_No = %s AND Mt.Is_Process = %s """
                        cursor.execute(sql_fetch, (Selected_Style, Selected_Order, Is_Process))
                        saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(saved_data, safe=False)
                        
                        
                    elif Screen in ['APPROVALS ITEM']:
                        
                        sql_fetch = """ SELECT DISTINCT Mt.CP_Id as Mt_Id, Mt.Buyer_Code, B.Buyer_Name, Mt.Style_No, Mt.Order_No, Dt.ITEM_CODE 
                                            FROM Internal_CP_Mt Mt
                                            JOIN Internal_CP_Dt Dt on Mt.CP_Id = Dt.CP_Id
                                            JOIN Buyer_Mt B ON Mt.Buyer_Code =  B.App_Buyer_Code
                                            WHERE Mt.Style_No = %s AND Mt.Order_No = %s """
                        cursor.execute(sql_fetch, (Selected_Style, Selected_Order))
                        saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(saved_data, safe=False)
                    
                    elif Screen in ['MANUAL STATUS ITEM CODE']:
                        
                        sql_fetch = """ SELECT DISTINCT Mt.Id as Mt_Id, Mt.Buyer_Code, B.Buyer_Name, Mt.Style_No, Mt.Order_No, Mt.ITEM_CODE 
                                            FROM STYLE_STATUS_MT Mt
                                            JOIN Buyer_Mt B ON Mt.Buyer_Code =  B.App_Buyer_Code
                                            WHERE Mt.Style_No = %s AND Mt.Order_No = %s """
                                            
                        cursor.execute(sql_fetch, (Selected_Style, Selected_Order))
                        saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(saved_data, safe=False)
                    
                    elif Screen in ['COLOR REPLACE']:
                        
                        sql_fetch = """ SELECT DISTINCT Mt.Id as Mt_Id, Mt.Buyer_Code, B.Buyer_Name, Mt.Style_No, Mt.Order_No, Mt.Color as ITEM_CODE 
                                            FROM STYLE_STATUS_MT Mt
                                            JOIN Buyer_Mt B ON Mt.Buyer_Code =  B.App_Buyer_Code
                                            WHERE Mt.Style_No = %s AND Mt.Order_No = %s """
                                            
                        cursor.execute(sql_fetch, (Selected_Style, Selected_Order))
                        saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(saved_data, safe=False)
                        
                    
                elif call == 'replace_item':
                    
                    Screen_Name = request.GET.get('Screen_Name')
                    
                    style = request.GET.get('style')
                    order = request.GET.get('order')
                    itemCode = request.GET.get('itemCode')
                    newItemCode = request.GET.get('newItemCode')
                    mt_id = request.GET.get('mt_id')
                    
                    
                    print('Screen_Name : ', Screen_Name)
                    print('style : ', style)
                    print('order : ', order)
                    print('itemCode : ', itemCode)
                    print('newItemCode : ', newItemCode)
                    print('mt_id : ', mt_id)
                        
                    if Screen_Name in ['GREIGE ITEM', 'PROCESS ITEM', 'EMBROIDERY ITEM']:
                        
                        sql_update_item = """ update Fabric_TNA_Dt set Item_Code = %s
                                                WHERE Tna_Id = %s AND Item_Code = %s """
                                                
                        cursor.execute(sql_update_item, (newItemCode, mt_id, itemCode))
                        
                        context = { 'status' : 1, 'message' : f"ITEM in the {Screen_Name}'s Order No {order} has been Replaced" }
                        
                        return JsonResponse(context, safe=False)
                    
                    elif Screen_Name in ['APPROVALS ITEM']:
                        
                        table_name = ['Internal_CP_Dt', 'Internal_CP_Mt']
                        
                        for tbl in table_name:
                            
                            sql_update_item = f""" update {tbl} set Item_Code = '{newItemCode}' Where Style_No = '{style}' and Order_No = '{order}' and Item_Code = '{itemCode}' """         
                            cursor.execute(sql_update_item)
                        
                        context = { 'status' : 1, 'message' : f"ITEM in the {Screen_Name}'s Order No {order} has been Replaced" }
                        
                        return JsonResponse(context, safe=False)
                    
                    elif Screen_Name in ['MANUAL STATUS ITEM CODE']:
                        
                        sql_update_item = """ update STYLE_STATUS_MT set Item_Code = %s
                                                WHERE Id = %s AND Item_Code = %s """
                                                
                        cursor.execute(sql_update_item, (newItemCode, mt_id, itemCode))
                        
                        context = { 'status' : 1, 'message' : f"ITEM in the {Screen_Name}'s Order No {order} has been Replaced" }
                        
                        return JsonResponse(context, safe=False)
                    
                    elif Screen_Name in ['COLOR REPLACE']:
                        
                        sql_update_item = """ update STYLE_STATUS_MT set Color = %s
                                                WHERE Id = %s AND Color = %s """
                                                
                        cursor.execute(sql_update_item, (newItemCode, mt_id, itemCode))
                        
                        context = { 'status' : 1, 'message' : f"ITEM in the {Screen_Name}'s Order No {order} has been Replaced" }
                        
                        return JsonResponse(context, safe=False)
                    
            cursor.close()


        with connections['ORACLE'].cursor() as cursor:

            # --------------- [ APPLY ALL CHECK] ----------------------
            sql_ = """ select distinct STYLE_NO, ORDER_NO from order_dt where order_no like '%ISH/F-38%' and excess_per = 0 """
            cursor.execute(sql_)
            apply_all = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # --------------- [ TO CHECK CUT EXCESS 6% AND ZERO IN SCHIFFLY/EMB --------------
            sql_exc_prec = """ SELECT * FROM MERCH_ORDER_FABRIC_AVG_DT
                                    WHERE (PROCESS_ITEM LIKE'%SCHI%' OR PROCESS_ITEM LIKE '%EMB%' OR PROCESS_ITEM LIKE'%Shiff%' or process_item like'%Emb.%')
                                    AND ORDER_NO LIKE'%ISH/F-38%' AND CUT_EXCESS=0  and TO_NUMBER(REGEXP_SUBSTR(ORDER_NO, '\d+$')) > 500 """
            
            cursor.execute(sql_exc_prec)
            exc_prec_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # ----------------- [ TO CHECK COST CENTER NAME UPDATE ] -----------------------
            sql_cost_center = """ SELECT * FROM ORDER_ST_MT WHERE COST_CENTERNAME IS NULL AND ORDER_NO LIKE '%ISH/F-38%' """
            cursor.execute(sql_cost_center)
            cost_center_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            sql_item_emb = f""" SELECT distinct Mt.STYLE_NO, Mt.ORDER_NO, Dt.PROC_ITEM_CODE AS ITEM_CODE
                                    FROM FABRIC_PLANNING_MT Mt
                                    JOIN FABRIC_PLANNING_DT Dt ON Mt.ID = Dt.MT_ID
                                    WHERE 
                                        Mt.ORDER_NO IN ({order_no_str}) 
                                        AND dt.PROCESS IN('EMBROIDERY','COMP EMB')
                                        order by Mt.ORDER_NO """
                                        
            cursor.execute(sql_item_emb)
            oracle_emb_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
        if sql_emb_data:
            df_sql_emb = pd.DataFrame(sql_emb_data)

            if oracle_emb_data:
                df_oracle_emb = pd.DataFrame(oracle_emb_data)

                # Merge on STYLE_NO and ORDER_NO
                df_merged = df_sql_emb.merge(
                    df_oracle_emb,
                    on=['STYLE_NO', 'ORDER_NO'],
                    suffixes=('_sql', '_oracle')
                )

                # Filter where ITEM_CODEs do NOT match
                df_formatted = df_merged[
                    df_merged['ITEM_CODE_sql'] != df_merged['ITEM_CODE_oracle']
                ].copy()

                # Rename columns properly (no inplace)
                df_formatted = df_formatted.rename(columns={
                    'ITEM_CODE_sql': 'SAVE_ITEM_CODE',
                    'ITEM_CODE_oracle': 'REAL_ITEM_CODE'
                })

                # Convert to list of dicts
                emb_item_replace = df_formatted.to_dict(orient='records')

                

        report_data = {
            
            'KPI DETAILS' : {
                
                'MANUAL STYLE STATUS' : {
                    'MANUAL STATUS STYLE' : style_status_excel,
                    'ITEM REPLACE' : {
                        'MANUAL STATUS ITEM CODE' : manual_item,
                        'COLOR REPLACE' : manual_color
                    }
                },
                'FABRIC / EMBROIDERY TNA' : {
                    'FABRIC STYLE' : fabric_tna,
                    'ITEM REPLACE' : {
                        'GREIGE ITEM' : Greige_Item_Replace,
                        'PROCESS ITEM' : process_item_replace,
                        'EMBROIDERY ITEM' : emb_item_replace
                    }
                },
                'PPC PLANNING' : ppc_planning,
                'TRIMS TNA' : trims_tna,
                # 'FABRIC APPROVALS' : internal_cp,
                'FABRIC APPROVALS' : {
                    'APPROVALS STYLE' : internal_cp,
                    'ITEM REPLACE' : {
                        'APPROVALS ITEM' : Approvals_Item_Replace,
                    }
                },
                'PRODUCTION TNA' : production_tna,
            },
            
            'APPS DETAILS' : {
                'APPPLY ALL' : apply_all,
                'EXCESS PERC (6 %)' : exc_prec_data,
                'COST CENTER' : cost_center_data,
            }
        }
        
        context = {
            "base_rights": request.base_rights,
            'report_data': report_data
        }
                
        return render(request, 'help_desk.html', context)
    

    def post(self, request):
        
        return redirect('HelpDeskPage')