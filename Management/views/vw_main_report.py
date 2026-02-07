from django.views import View
from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from Database.models import *
from django.db.models import F
from django.db import connection, connections
import pandas as pd
from UserInterface.utils import Export_Excel
from datetime import datetime, date
import json
import random

class MainReportView(View):
    
    def get(self, request):
        
        final_data = []
        
        planning_units = ''
        order_confirm_date = ''
        apps_make_date = ''
        carriage_by = ''
        
        entry_on = datetime.now()
        entry_by = request.session.get('userid')
        
        today = datetime.today()
        
        if today.month < 4:
            start_year = today.year - 1
        else:
            start_year = today.year

        from_date = request.GET.get('from_date') or datetime(start_year, 4, 1).date()
        to_date = request.GET.get('to_date') or datetime.now().date()
        season_code = request.GET.get('season_code')
        buyer_code = request.GET.get('buyer_code')
        style_no = request.GET.get('style_no')
        style_status = request.GET.get('style_status')
        
        SelectedStyle = request.GET.get('StyleNo')
        SelectedOrder = request.GET.get('SelectedOrder') or ''
        
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
            
        dropdown_season = Season_Mt.objects.filter(active=True).values('code_id','season_name').order_by('season_name')
        
        # dropdown_unit = GlobalPermissions.objects.filter(deleted = False, perm_type = "Unit", 
        #                     user_id = request.session.get('userid')).values("unit_code",
        #                     unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
            
        login_person = request.session.get('userid')                
                            
        with connection.cursor() as cursor:
            
            sql_unit = """ SELECT DISTINCT P.PLANNING_UNIT as unit_code, U.UNIT_NAME as unit_name FROM PPC_ALLOCATE P
                                join Unit U on P.PLANNING_UNIT = U.UNIT_CODE
                                join GlobalPermissions G on P.PLANNING_UNIT = G.Unit_Code and G.User_Id = %s and G.Deleted = 0
                                ORDER BY U.UNIT_NAME """
                    
            cursor.execute(sql_unit,(login_person, ))
            dropdown_unit = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            if style_status and style_status != 'All':
                
                sql_7 = """ SELECT DISTINCT STYLE_NO, ORDER_NO FROM PPC_ALLOCATE 
                                WHERE Buyer_Name = 'RI' AND Planning_Unit != '' OR Planning_Unit IS NOT NULL """
                                
                cursor.execute(sql_7)
                style_stage = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

                stage_order_list = [row['ORDER_NO']  for row in style_stage]
                stage_style_str = ','.join(f"'{o}'" for o in stage_order_list) or "'N/A'"
            
        with connections['ORACLE'].cursor() as cursor:
            
            sql_report = f""" select DISTINCT 
                    (SELECT MERCHANDISER FROM ORDER_MT WHERE ORDER_NO=A.ORDER_NO) AS MERCHANT, S.PRE_CARRIAGEBY
                    ,(select MIN(SHIP_DATE) AS SHIP_DATE from ORDER_DT WHERE ORDER_NO = A.order_no) AS act_delV_date
                    ,A.STYLE_NO,A.ORDER_NO, S.ORDER_DATE
                    ,(select item_subgroup from item_mt where item_code=a.process_item) as FAB_GROUP
                    ,A.process_item as ITEM_CODE, A.order_color, A.patt_avg as AVERAGE, A.CUT_EXCESS
                    ,(SELECT SUM(ADJ_QUANTITY) FROM ORDER_DT WHERE STYLE_NO=A.STYLE_NO AND ORDER_NO=A.ORDER_NO AND COLOR_COMBO=A.ORDER_COLOR) AS NO_OF_PCS
                    ,(A.patt_avg * (SELECT SUM(ADJ_QUANTITY) FROM ORDER_DT WHERE STYLE_NO=A.STYLE_NO AND ORDER_NO=A.ORDER_NO AND COLOR_COMBO=A.ORDER_COLOR))
                        + ((A.patt_avg * (SELECT SUM(ADJ_QUANTITY) FROM ORDER_DT WHERE STYLE_NO=A.STYLE_NO AND ORDER_NO=A.ORDER_NO AND COLOR_COMBO=A.ORDER_COLOR))* A.CUT_EXCESS/100) AS REQ_QTY
                    ,(SELECT NVL(SUM(QUANTITY),0) FROM PO_DT  WHERE  STYLE_NO=A.STYLE_NO AND ORDER_NO=A.ORDER_NO AND ITEM_CODE=A.PROCESS_ITEM) AS PO_QTY
                    ,(( select nvl(SUM(RD.QTY),0)  from RECEIVE_MT R JOIN RCV_ORD_DT RD ON R.RCV_NO=RD.RCV_NO   where RD.ORDER_NO =A.ORDER_NO and trim(RD.ITEM_CODE) =trim(A.PROCESS_ITEM))
                    -
                    (select NVL(SUM(RD.OK_QTY),0) + NVL(SUM(RD.REJ_QTY),0) + NVL(SUM(RD.DISP_QTY),0)  from RETURN_ORD_DT RD  JOIN RETURN_MT RM ON RD.RTN_NO = RM.RTN_NO  
                    where  RD.ORDER_NO =A.ORDER_NO   and rd.item_code=A.PROCESS_ITEM)) as RECEIVE_QTY
                    ,( SELECT NVL(SUM(FD.QTY),0)  FROM FAB_CUT_ISSUE_DT FD WHERE ORDER_NO=A.ORDER_NO AND ITEM_CODE=A.PROCESS_ITEM) AS PROD_ISSUE_QTY
                    --,(select WM_CONCAT(DISTINCT m.po_no||' ' || ' ' ||v.vendor_name || '(  ' || M.PROCESS || ')  ' ) from po_mt m , po_dt d,apvendor_mt v  ,ITEM_MT I
                    --where m.vendor_code=v.vendor_code and m.po_no=d.po_no and  d.STYLE_NO=A.STYLE_NO AND d.ORDER_NO=A.ORDER_NO AND D.ITEM_CODE=I.ITEM_CODE AND I.ITEM_GROUP='FABRIC' )  as po_no
                    --,S.REMARKS1
                    from MERCH_ORDER_FABRIC_AVG_DT A 
                    JOIN ORDER_ST_MT S ON S.SHIPPED_STATUS = 'I' AND A.STYLE_NO=S.STYLE_NO AND A.ORDER_NO=S.ORDER_NO AND 
                    TRIM(S.BUYER_CODE) IN ('{buyer_code}') and S.order_date between '{from_date}' AND '{to_date}'
                    AND (
                        '{season_code}' IS NULL OR S.DUE_SEASON = '{season_code}'
                    )
                    AND (
                        '{style_no}' IS NULL OR S.STYLE_NO = '{style_no}'
                    )
                    Where A.order_no LIKE '%ISH/F-38%' """
                
                    
            if style_status and style_status != 'All':
                
                if style_status == 'Pre':
                    sql_report += f""" AND A.order_no NOT IN ({stage_style_str}) """
                    
                elif style_status == 'Post':
                    sql_report += f""" AND A.order_no IN ({stage_style_str}) """
                    
                    
            sql_report +=  """ ORDER BY act_delv_date 
                    -- To_NUMBER(REGEXP_SUBSTR(A.ORDER_NO, '[0-9]+$', 1, 1)),A.ORDER_NO """
                
            cursor.execute(sql_report)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            order_no_list = [row['ORDER_NO']  for row in report_data]
            where_clause = " OR ".join([f"',' + S.Order_No + ',' LIKE '%,{order},%'" for order in order_no_list])
            order_no_str = ', '.join(f"'{o}'" for o in order_no_list) or "'N/A'"
            
            # ----------------------------------- [ changes last ] --------------------------
            all_proc_oracle = f""" 
                        SELECT AAA.*, (SELECT SUM(ADJ_QUANTITY) AS ORDER_QTY  FROM ORDER_DT WHERE ORDER_NO = AAA.ORDER_NO ) AS ORDER_QTY
                        FROM (
                        SELECT C.STYLE_NO,C.ORDER_NO,SUM(QTY) TOTAL_QTY,'CUTTING' AS PROCESS
                        ,U_ID ,'1' AS SNO 
                        ,((SELECT SUM(O.ADJ_QUANTITY) FROM ORDER_DT O WHERE ORDER_NO IN ({order_no_str})) - SUM(QTY) ) AS BALANCE_QTY
                        FROM ACTCUT_MT  C
                        JOIN ACTCUT_DT D ON C.ACTCUT_NO = D.ACTCUT_NO
                        WHERE C.ORDER_NO IN ({order_no_str})
                        GROUP BY C.STYLE_NO,C.ORDER_NO,U_ID

                        UNION

                        SELECT STYLE_NO,ORDER_NO,SUM(TOTAL_QTY), process
                        ,u_id,'2' AS SNO 
                        ,((SELECT SUM(O.ADJ_QUANTITY) FROM ORDER_DT O WHERE ORDER_NO IN ({order_no_str})) - SUM(TOTAL_QTY) ) AS BALANCE_QTY
                        FROM PRODUCTION_RECEIPT_MT WHERE  ORDER_NO IN ({order_no_str}) AND RCV_TYPE='F'
                        GROUP BY STYLE_NO,ORDER_NO,U_ID,process

                        union
                            
                        SELECT STYLE_NO,ORDER_NO,SUM(TOTAL_QTY),'FINISHING' as process
                        ,u_id,'3' AS SNO 
                        ,((SELECT SUM(O.ADJ_QUANTITY) FROM ORDER_DT O WHERE ORDER_NO IN ({order_no_str})) - SUM(TOTAL_QTY) ) AS BALANCE_QTY
                        FROM FINISHING_RECEIPT_MT WHERE ORDER_NO IN ({order_no_str})   AND RCV_TYPE='F'
                        GROUP BY STYLE_NO, ORDER_NO, u_id) AAA 
                        ORDER BY SNO, STYLE_NO, ORDER_NO """

            cursor.execute(all_proc_oracle)
            all_proc_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # ----------------------------------- [ changes last ends ] --------------------------
            sql_app_date = """ SELECT CAST(SAVE_DATE AS DATE) AS SAVE_DATE, PRE_CARRIAGEBY FROM ORDER_ST_MT WHERE ORDER_NO = %s """
            cursor.execute(sql_app_date,(SelectedOrder, ))
            general_data = cursor.fetchone()
            
            if general_data:
                
                carriage_by  = general_data[1]
                apps_make_date = general_data[0].date()

            sql_trims = """  select O.AUTHENTICATE,O.ITEM_VERIFY_DATE, I.ITEM_GROUP,D.SUB_DESC AS ITEM_CODE,D.AVERAGE,D.RATE AS ITEM_PRICE,PD.PRICE AS PO_PRICE,d.UOM,O.ADJUSTED_QUANTITY AS REQ_QTY,NVL(SUM(DISTINCT PD.QUANTITY),0) AS PO_QTY, NVL(SUM(RD.QTY),0) AS RCV_QTY
                                ,V.VENDOR_NAME,PM.PO_NO,PM.PO_DATE
                                ,PD.UOM AS PO_UOM, D.TRIM_SNO,
                                (NVL(SUM(DISTINCT PD.QUANTITY),0) - NVL(SUM(RD.QTY),0)) AS  BAL_QTY,
                                ROUND((NVL(SUM(RD.QTY), 0) / NVL(SUM(DISTINCT PD.QUANTITY), 1)) * 100 / 0.05) * 0.05 AS BAL_PERC
                                
                                From OM_TRIM_DT D
                                JOIN ITEM_MT I ON D.SUB_DESC=I.ITEM_CODE
                                
                                LEFT JOIN ORDER_REQ O ON O.ORDER_NO=D.ORDER_NO AND O.SUB_DESCRIPTION=D.SUB_DESC AND I.ITEM_GROUP=O.ITEM_GROUP
                                LEFT JOIN  po_dt PD ON D.ORDER_NO=PD.ORDER_NO AND D.SUB_DESC=PD.ITEM_CODE
                                LEFT JOIN PO_MT PM ON PD.PO_NO=PM.PO_NO
                                LEFT JOIN APVENDOR_MT V ON PM.VENDOR_CODE=V.VENDOR_CODE
                                LEFT JOIN RCV_ORD_DT RD ON D.SUB_DESC=RD.ITEM_CODE AND PD.ITEM_CODE=RD.ITEM_CODE AND PD.PO_NO=RD.PO_NO AND D.ORDER_NO=RD.ORDER_NO

                                Where  D.order_no= %s
                                GROUP BY I.ITEM_GROUP,D.SUB_DESC ,D.AVERAGE,D.RATE,PD.PRICE,d.UOM,O.ADJUSTED_QUANTITY  
                                ,V.VENDOR_NAME,PM.PO_NO,PM.PO_DATE
                                ,PD.UOM ,I.BUY_UOM, D.TRIM_SNO, O.AUTHENTICATE, O.ITEM_VERIFY_DATE
                                ORDER BY I.ITEM_GROUP """
            
            cursor.execute(sql_trims,(SelectedOrder,))
            trims_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_greige_trims = f"""  SELECT DISTINCT --- m.style_no,M.ORDER_NO,
                                            PM.PO_NO,PM.PO_DATE,
                                            I.ITEM_GROUP,d.org_item_code AS GREIGE_ITEM,D.PROCESS,d.proc_item_code AS PROCESS_ITEM ,pd.price as PO_PRICE,
                                            PD.QUANTITY AS PO_QTY,NVL(SUM(R.QTY),0) AS RCV_QTY,V.VENDOR_NAME, pd.uom as PO_UOM
                                            FROM ACCESSORY_planning_mt m
                                            join ACCESSORY_planning_dt d on m.id=d.mt_id
                                            JOIN ITEM_MT I ON D.ORG_ITEM_CODE=I.ITEM_CODE
                                            left join po_dt pd on d.org_item_code=pd.item_code AND PD.ORDER_NO=M.ORDER_NO
                                            left join po_mt pm on pd.po_no=pm.po_no
                                            LEFT JOIN APVENDOR_MT V ON PM.VENDOR_CODE=V.VENDOR_CODE
                                            LEFT JOIN  RCV_ORD_DT R ON M.ORDER_NO=R.ORDER_NO AND D.ORG_ITEM_CODE=R.ITEM_CODE AND PD.PO_NO=R.PO_NO AND PD.ITEM_CODE=R.ITEM_CODE
                                            WHERE m.order_no = '{SelectedOrder}'
                                            GROUP BY -- m.style_no,M.ORDER_NO,
                                            D.PROCESS,d.org_item_code,d.proc_item_code ,pd.price,pd.uom ,PM.PO_NO,
                                            PM.PO_DATE,V.VENDOR_NAME,PD.QUANTITY,I.ITEM_GROUP  """
                                            
            cursor.execute(sql_greige_trims)
            greige_trims_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            

            sql_dtls = """ Select STYLE_NO, ORDER_NO, SHIP_DATE, PO_BO_NO, SUM(Quantity) AS QUANTITY, SUM(ADJ_QUANTITY) AS ADJ_QUANTITY, COLOR_COMBO, EXCESS_PER 
                                    from ORDER_DT 
                                    WHERE ORDER_NO = %s
                                    GROUP BY SHIP_DATE, PO_BO_NO, STYLE_NO, ORDER_NO, COLOR_COMBO, EXCESS_PER """
                                    
            cursor.execute(sql_dtls,(SelectedOrder,))
            common_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_dtls_all = f""" SELECT 
                                    STYLE_NO, 
                                    ORDER_NO, 
                                    MIN(SHIP_DATE) AS SHIP_DATE,
                                    WM_CONCAT(COLOR_QTY) AS COLOR_COMBO
                                FROM (
                                    SELECT 
                                        STYLE_NO, 
                                        ORDER_NO, 
                                        COLOR_COMBO || ':' || SUM(ADJ_QUANTITY) AS COLOR_QTY,
                                        MIN(SHIP_DATE) AS SHIP_DATE
                                    FROM ORDER_DT
                                    WHERE ORDER_NO IN ({order_no_str})
                                    GROUP BY STYLE_NO, ORDER_NO, COLOR_COMBO
                                ) sub
                                GROUP BY STYLE_NO, ORDER_NO

                            """
                                    
            cursor.execute(sql_dtls_all)
            common_data_all = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        
        
        total_actual = 0
        total_adj_qty = 0
        
        color_Wise_data = []
        
        min_ship_date = ''
        Color_Combo_Str = ''
        
        if common_data:
            
            Color_Combo_list = set(row['COLOR_COMBO'] for row in common_data)
            Color_Combo_Str = ', '.join(f"{c}" for c in Color_Combo_list)
            
            min_ship_date = min(common_data, key=lambda x: x['SHIP_DATE'])['SHIP_DATE']

        for row in common_data:
            is_exists = False
            
            total_actual += row.get('QUANTITY')
            total_adj_qty += row.get('ADJ_QUANTITY')
            
            for val in color_Wise_data:
                
                if row['COLOR_COMBO'] == val['COLOR_COMBO']:
                    
                    val['QUANTITY'] += row['QUANTITY']
                    val['ADJ_QUANTITY'] += row['ADJ_QUANTITY']
                    is_exists = True
            
            if not is_exists:
                color_Wise_data.append({
                    'S No': '',
                    'COLOR_COMBO': row['COLOR_COMBO'],
                    'QUANTITY': row['QUANTITY'],
                    'ADJ_QUANTITY': row['ADJ_QUANTITY'],
                })
                
        if len(color_Wise_data) > 1:
            
            color_Wise_data.append({
                'S No': '',
                'COLOR_COMBO': 'Grand Total',
                'QUANTITY': total_actual,
                'ADJ_QUANTITY': total_adj_qty,
            })
                
        common_data.append({
            'STYLE_NO': '-',
            'ORDER_NO': '-', 
            'SHIP_DATE': '-', 
            'PO_BO_NO': 'Grand Total',
            'QUANTITY': total_actual,
            'ADJ_QUANTITY': total_adj_qty,
            'COLOR_COMBO': '-',
            'EXCESS_PER': '-'
        })

        order_no_list = [row['ORDER_NO']  for row in report_data]
        where_clause = " OR ".join([f"',' + S.Order_No + ',' LIKE '%,{order},%'" for order in order_no_list])
        
        color_classes = [
            "bg-red-200", "bg-green-200", "bg-blue-200", "bg-yellow-200", "bg-pink-200",
            "bg-purple-200", "bg-indigo-200", "bg-gray-200", "bg-rose-200", "bg-lime-200",
            "bg-amber-200", "bg-cyan-200", "bg-fuchsia-200", "bg-orange-200", "bg-teal-200",
        ]

        random.shuffle(color_classes)       
    


        # ----------------------------------------------------------------------------------------------
        
        # Calculate totals using float and int
        total_no_of_pcs = 0
        total_req_qty = 0.0
        total_po_qty = 0.0
        total_receive_qty = 0.0
        total_prod_issue_qty = 0.0
        total_bal = 0.0
        
        # order_no_color_map = {}
        # color_index = 0
        
        # for row in report_data:
            
        #     order_no = row.get("ORDER_NO")
            
        #     if order_no not in order_no_color_map:
        #         order_no_color_map[order_no] = color_classes[color_index % len(color_classes)]
        #         color_index += 1
                
        #     row["row_color"] = order_no_color_map[order_no]
            
        #     row['Balance_Qty'] = row.get('REQ_QTY') - row.get('PROD_ISSUE_QTY') if row.get('PROD_ISSUE_QTY') else row.get('REQ_QTY')
        #     total_no_of_pcs      += int(row.get('NO_OF_PCS') or 0)
        #     total_req_qty        += float(row.get('REQ_QTY') or 0)
        #     total_po_qty         += float(row.get('PO_QTY') or 0)
        #     total_receive_qty    += float(row.get('RECEIVE_QTY') or 0)
        #     total_prod_issue_qty += float(row.get('PROD_ISSUE_QTY') or 0)
        #     total_bal += float(row.get('Balance_Qty') or 0)
        #     Total_Rcv_Perc = ((total_receive_qty / total_po_qty) * 100) if total_po_qty else 0
            
        #     row['Rcv_Perc'] = (float(row.get('RECEIVE_QTY') or 0) / float(row.get('PO_QTY')) * 100) if row.get('PO_QTY') else 0
        
        # ----------------------------------------------------------------------------------------------
        # Assuming report_data is a list of dictionaries you already have

        if report_data:
            report_df = pd.DataFrame(report_data)

            numeric_cols = ['REQ_QTY', 'PROD_ISSUE_QTY', 'NO_OF_PCS', 'PO_QTY', 'RECEIVE_QTY']

            for col in numeric_cols:
                if col not in report_df.columns:
                    report_df[col] = 0

            report_df[numeric_cols] = report_df[numeric_cols].fillna(0)
            report_df['NO_OF_PCS'] = report_df['NO_OF_PCS'].astype(int)
            for col in ['REQ_QTY', 'PROD_ISSUE_QTY', 'PO_QTY', 'RECEIVE_QTY']:
                report_df[col] = report_df[col].astype(float)

            if 'ORDER_NO' not in report_df.columns:
                raise KeyError("ORDER_NO column missing from report_df.")

            unique_orders = report_df['ORDER_NO'].dropna().unique()

            # Use the shuffled original color_classes here
            order_no_color_map = {
                order: color_classes[i % len(color_classes)] for i, order in enumerate(unique_orders)
            }
            report_df['row_color'] = report_df['ORDER_NO'].map(order_no_color_map)

            report_df['Balance_Qty'] = report_df['REQ_QTY'] - report_df['PROD_ISSUE_QTY']

            total_no_of_pcs = report_df['NO_OF_PCS'].sum()
            total_req_qty = report_df['REQ_QTY'].sum()
            total_po_qty = report_df['PO_QTY'].sum()
            total_receive_qty = report_df['RECEIVE_QTY'].sum()
            total_prod_issue_qty = report_df['PROD_ISSUE_QTY'].sum()
            total_bal = report_df['Balance_Qty'].sum()

            Total_Rcv_Perc = (total_receive_qty / total_po_qty * 100) if total_po_qty else 0

            report_df['Rcv_Perc'] = report_df.apply(
                lambda row: (row['RECEIVE_QTY'] / row['PO_QTY'] * 100) if row['PO_QTY'] else 0,
                axis=1
            )

            report_data = report_df.to_dict(orient='records')
        
        # Append a total row to the report data
        
        grand_total = {
            'MERCHANT': '',
            'Garment_Img': '',
            'STYLE_NO': '',
            'ORDER_NO': '',
            'ORDER_DATE': '',
            'ACT_DELV_DATE': '',
            'FAB_GROUP': '',
            'ITEM_CODE': 'Grand Total',
            'ORDER_COLOR': '',
            'AVERAGE': '',
            'CUT_EXCESS': '',
            'NO_OF_PCS': total_no_of_pcs,
            'REQ_QTY': total_req_qty,
            'PO_QTY': total_po_qty,
            'RECEIVE_QTY': total_receive_qty,
            'PROD_ISSUE_QTY': total_prod_issue_qty,
            'Balance_Qty': total_bal,
            # 'Total_Rcv_Perc': Total_Rcv_Perc,
        }
         

        if call:= request.GET.get('call'):
            if call == 'get_style':
                
                buyer_code = request.GET.get('buyer_code')
                season_code = request.GET.get('season_code') if request.GET.get('season_code') != 'Select an option' else None
                
                if buyer_code:
                    with connections['ORACLE'].cursor() as cursor:
                        
                        sql_style = """ select DISTINCT  STYLE_NO from ORDER_ST_MT where SHIPPED_STATUS = 'I' AND TRIM(BUYER_CODE) = %s AND (%s IS NULL OR DUE_SEASON = %s) """
                        cursor.execute(sql_style,(buyer_code, season_code, season_code))
                        dropdown_style = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()    
                    
                        return JsonResponse(dropdown_style, safe=False)
                    
            elif call == 'get_excel':
                
                img_max_size = (90, 90)
                cell_height = 80
                cell_width = 30
                
                try:
                                                
                    headers = [ 'S No', 'Merchant', 'Style No', 'Order No', 'Order Date', 'Delv Date', 'Fabric Group',' Item Code', 'Order Color', 
                               'Average', 'Cut Excess', 'No of Pcs', 'Req QTY (mtr)', 'PO QTY', 'RCV QTY', 'Prod Issue QTY', 'Bal Issue QTY' ]
                    
                    img_index = []

                    datas = [ [ i + 1, row['MERCHANT'], row['STYLE_NO'], row['ORDER_NO'], row['ORDER_DATE'], row['ACT_DELV_DATE'], row['FAB_GROUP'], row['ITEM_CODE'], row['ORDER_COLOR'], 
                               row['AVERAGE'], row['CUT_EXCESS'], row['NO_OF_PCS'], row['REQ_QTY'], row['PO_QTY'], row['RECEIVE_QTY'], row['PROD_ISSUE_QTY'], row.get('Balance_Qty') ] 
                                for i , row in enumerate(report_data)]
                    
                    grand_total_row = [
                        '', grand_total['MERCHANT'], grand_total['STYLE_NO'], grand_total['ORDER_NO'], grand_total['ORDER_DATE'],  grand_total['ACT_DELV_DATE'], 
                            grand_total['FAB_GROUP'], grand_total['ITEM_CODE'], grand_total['ORDER_COLOR'], grand_total['AVERAGE'], 
                            grand_total['CUT_EXCESS'], grand_total['NO_OF_PCS'], grand_total['REQ_QTY'], grand_total['PO_QTY'], 
                            grand_total['RECEIVE_QTY'], grand_total['Balance_Qty'], grand_total['PROD_ISSUE_QTY']
                    ]

                    datas.append(grand_total_row)
                    
                    # # 👉 Assign the return value to excel_buffer
                    excel_buffer = Export_Excel(datas, headers, image_indixes= img_index, max_size = img_max_size, img_cell_width = cell_width, img_cell_height = cell_height)
                    excel_buffer.seek(0)

                    response = HttpResponse(
                        excel_buffer.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = 'attachment; filename="order_summary.xlsx"'
                    return response

                except Exception as e:
                    return JsonResponse({"error": str(e)})
                
            elif call == 'submit_comment':
                remarks = request.GET.get('remarks').strip()
                buyer_code = request.GET.get('Buyer_Code') or ''

                if remarks:
                    with connection.cursor() as cursor:
                        
                        fetch_remark = """ Select Comment from Order_Summary_Comment where Style_No = %s and Order_No = %s order by Id desc """
                        cursor.execute(fetch_remark, (SelectedStyle, SelectedOrder))
                        last_comment = cursor.fetchone()
                        
                        if last_comment:
                            last_comment = last_comment[0]
                            
                        if remarks != last_comment:
                        
                        
                            insert_remark = """
                                INSERT INTO Order_Summary_Comment (Buyer_Code, Style_No, Order_No, Comment, Entry_On, Entry_By)
                                VALUES (%s, %s, %s, %s, %s, %s)
                            """
                            cursor.execute(insert_remark, [buyer_code, SelectedStyle, SelectedOrder, remarks, entry_on, entry_by])
                            
                            cursor.close()
                            
                            return JsonResponse({'message': 'Comment saved successfully'})

                        else:
                            return JsonResponse({'message': 'Current Comment is Same as last Comment'})
                else:
                    return JsonResponse({'error': 'Missing required fields'}, status=400)
                
            elif call == 'get_remarks':
                
                with connection.cursor() as cursor:
                    
                    get_remark = """ Select O.Comment, O.Entry_On, E.EmpName from Order_Summary_Comment O
                                        JOIN EmployeeDetails E ON O.Entry_By = E.EmpCode
                                        where Style_No = %s and Order_No = %s """
                    cursor.execute(get_remark, (SelectedStyle, SelectedOrder))
                    comment_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    cursor.close()
                
                return JsonResponse(comment_data, safe=False)
                
        # if SelectedOrder:
            
        with connections['ORACLE'].cursor() as cursor:
            
            sql_fab = f""" SELECT
                        M.PO_NO,MIN(M.PO_DATE) as PO_DATE, MAX(M.INH_DUEDATE) as INH_DUEDATE, V.VENDOR_NAME,-- M.VENDOR_CODE,
                        CASE 
                            WHEN M.PO_TYPE = 'P' THEN 'P'
                            WHEN M.PO_TYPE = 'G' THEN 'G'
                            ELSE 'N/A'
                        END AS PO_TYPE, M.PROCESS, D.STYLE_NO, D.ORDER_NO, D.ITEM_CODE, SUM(D.QUANTITY) AS PO_QTY, D.PRICE
                        ,(( select nvl(SUM(RD.QTY),0)  from RECEIVE_MT R JOIN RCV_ORD_DT RD ON R.RCV_NO=RD.RCV_NO   where RD.PO_NO=M.PO_NO AND RD.ORDER_NO =D.ORDER_NO  AND R.vendor_code=M.vendor_code and trim(RD.ITEM_CODE) =trim(D.ITEM_CODE))
                        -
                        (select NVL(SUM(RD.OK_QTY),0) + NVL(SUM(RD.REJ_QTY),0) + NVL(SUM(RD.DISP_QTY),0)  from RETURN_ORD_DT RD  JOIN RETURN_MT RM ON RD.RTN_NO = RM.RTN_NO  
                        where RD.PO_NO=M.PO_NO AND  RD.ORDER_NO =D.ORDER_NO and rd.item_code=D.ITEM_CODE AND RM.vendor_code=M.vendor_code)) as RECEIVE_QTY 
                        --- ,( SELECT NVL(SUM(FD.QTY),0)  FROM FAB_CUT_ISSUE_DT FD WHERE ORDER_NO=D.ORDER_NO AND ITEM_CODE=D.ITEM_CODE) AS PROD_ISSUE_QTY
                        FROM PO_DT D 
                        JOIN PO_MT M ON M.PO_NO=D.PO_NO 
                        JOIN APVENDOR_MT V ON M.VENDOR_CODE=V.VENDOR_CODE
                        --- LEFT JOIN MERCH_ORDER_FABRIC_AVG_DT A ON A.STYLE_NO = D.STYLE_NO AND A.ORDER_NO = D.ORDER_NO AND D.ITEM_CODE = A.PROCESS_ITEM
                        
                        WHERE M.PO_STOP='N' AND D.ORDER_NO = '{SelectedOrder}'
                        AND D.ITEM_CODE IN(SELECT ITEM_CODE FROM ITEM_MT WHERE ITEM_GROUP='FABRIC')
                        GROUP BY 
                        --M.PO_NO, M.PO_DATE, M.INH_DUEDATE,
                           M.PO_NO, M.VENDOR_CODE, V.VENDOR_NAME, M.PO_TYPE, M.PROCESS, D.STYLE_NO, D.ORDER_NO, D.ITEM_CODE, D.PRICE --, A.PROCESS_ITEM, A.ORDER_NO
                        ORDER BY 
                            M.PO_TYPE """
                        
            cursor.execute(sql_fab)
            fabric_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

            oracle_proc = f""" 
                    SELECT AAA.*, (SELECT SUM(ADJ_QUANTITY) AS ORDER_QTY  FROM ORDER_DT WHERE ORDER_NO = AAA.ORDER_NO ) AS ORDER_QTY
                    FROM (
                    SELECT C.STYLE_NO,C.ORDER_NO,SUM(QTY) TOTAL_QTY,'CUTTING' AS PROCESS
                    ,U_ID ,'1' AS SNO 
                    ,((SELECT SUM(O.ADJ_QUANTITY) FROM ORDER_DT O WHERE ORDER_NO='{SelectedOrder}') - SUM(QTY) ) AS BALANCE_QTY
                    FROM ACTCUT_MT  C
                    JOIN ACTCUT_DT D ON C.ACTCUT_NO = D.ACTCUT_NO
                    WHERE C.ORDER_NO='{SelectedOrder}'
                    GROUP BY C.STYLE_NO,C.ORDER_NO,U_ID

                    UNION

                    SELECT STYLE_NO,ORDER_NO,SUM(TOTAL_QTY), process
                    ,u_id,'2' AS SNO 
                    ,((SELECT SUM(O.ADJ_QUANTITY) FROM ORDER_DT O WHERE ORDER_NO='{SelectedOrder}') - SUM(TOTAL_QTY) ) AS BALANCE_QTY
                    FROM PRODUCTION_RECEIPT_MT WHERE  ORDER_NO='{SelectedOrder}' AND RCV_TYPE='F'
                    GROUP BY STYLE_NO,ORDER_NO,U_ID,process

                    union
                        
                    SELECT STYLE_NO,ORDER_NO,SUM(TOTAL_QTY),'FINISHING' as process
                    ,u_id,'3' AS SNO 
                    ,((SELECT SUM(O.ADJ_QUANTITY) FROM ORDER_DT O WHERE ORDER_NO='{SelectedOrder}') - SUM(TOTAL_QTY) ) AS BALANCE_QTY
                    FROM FINISHING_RECEIPT_MT WHERE ORDER_NO='{SelectedOrder}'   AND RCV_TYPE='F'
                    GROUP BY  STYLE_NO,ORDER_NO,u_id) AAA 
                    ORDER BY  SNO,STYLE_NO,ORDER_NO """

            cursor.execute(oracle_proc)
            proc_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

            cursor.close()
                
            
        with connections['APPSDATA'].cursor() as cursor:
            
            sql_allocation = """ Select SUM(Allocate_Qty) as Allocate_Qty, ITEM_CODE, ORDER_NO
                                    from ISHMAN.dbo.Bulk_Allocation_Mt 
                                    where Order_No IN ('ISH/F-38/37', 'ISH/F-38/575')
                                    GROUP BY 
                                    PO_No, Item_Code, Order_No """
                                    
            cursor.execute(sql_allocation)
            allocation_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                   
            
            # qpprovals_sql = f""" select TRIM(s.Buyer_Code) as Buyer_Code, V.BUYER_NAME, S.STYLE_NO, S.ORDER_NO, M.ITEM_CODE,IM.Activity_Seq, IM.COLOR,IM.FABRIC_TYPE
            #                         ,CASE 
            #                             WHEN IM.CP_Type='F' THEN 'FRESH' 
            #                             WHEN IM.CP_Type='R' THEN 'RESUBMISSION'
            #                             WHEN IM.CP_Type='M' THEN 'MODIFIED BY BUYER'
            #                         END AS FORMATTED_CP_TYPE
            #                         ,IM.CP_Type as CP_TYPE
            #                         ,IM.Activity_Code, IM.Inq_style_No
            #                         ,upper(F.ACTIVITY_NAME) as ACTIVITY_NAME
            #                         , O.MERCHANDISER
            #                         ,(select COUNT(*) from MERCH_ORDER_COLOR_DT where order_no = s.order_no and PATT_ADJ_QUANTITY > 0) fabric_count
            #                         ,(select Attached_Image from ISHMAN.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code and Attached_Image is not null) as Images
            #                         ,(select DropdownValue from ishman.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code AND PROCESS=12 ) ACTIVITY_APPROVAL_STATUS
            #                         ,(select DropdownValue from ishman.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code AND PROCESS=13 )FOB_APPROVAL_STATUS
                                    
            #                         from Order_St_Mt S 
            #                         Join MERCH_ORDER_COLOR_DT M 
            #                                     On S.Style_No = M.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS
            #                                     and S.Order_No = M.Order_No  COLLATE SQL_Latin1_General_CP1_CI_AS
            #                                     and M.PATT_ADJ_QUANTITY > 0
            #                         Join ISHMAN.DBO.Buyer_Mt V 
            #                                     on TRIM(S.Buyer_Code) = V.App_Buyer_Code  COLLATE SQL_Latin1_General_CP1_CI_AS
            #                         Join Order_Mt O on S.Order_No = O.Order_No
            #                         LEFT JOIN ISHMAN.dbo.Internal_CP_Mt IM  
            #                                     ON S.STYLE_NO=IM.Style_No  COLLATE SQL_Latin1_General_CP1_CI_AS 
            #                                     AND S.ORDER_NO=IM.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS 
            #                                     AND M.STYLE_NO=IM.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS  
            #                                     AND M.ORDER_NO=IM.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS  
            #                                     AND IM.Item_Code=M.ITEM_CODE COLLATE SQL_Latin1_General_CP1_CI_AS 
            #                         LEFT JOIN ISHMAN.DBO.FabricActivity F 
            #                                     ON F.Code_Id=IM.Activity_Code
            #                         where 
            #                             S.Shipped_Status = 'I' and
            #                                 S.Buyer_Code = '{buyer_code}' COLLATE SQL_Latin1_General_CP1_CI_AS 
            #                             AND S.Order_No = '{SelectedOrder}' """
            
            qpprovals_sql = f""" SELECT 
                    IM.CP_Id,
                    TRIM(s.Buyer_Code) AS Buyer_Code,
                    V.BUYER_NAME,
                    S.STYLE_NO,
                    S.ORDER_NO,
                    M.ITEM_CODE,
                    IM.Activity_Seq,
                    IM.COLOR,
                    IM.FABRIC_TYPE,
                    CASE 
                        WHEN IM.CP_Type = 'F' THEN 'FRESH' 
                        WHEN IM.CP_Type = 'R' THEN 'RESUBMISSION'
                        WHEN IM.CP_Type = 'M' THEN 'MODIFIED BY BUYER'
                    END AS FORMATTED_CP_TYPE,
                    IM.CP_Type AS CP_TYPE,
                    IM.Activity_Code,
                    IM.Inq_style_No,
                    IM.Cut_Approval_Date,
                    UPPER(F.ACTIVITY_NAME) AS ACTIVITY_NAME,
                    O.MERCHANDISER,

                    -- Fabric Count
                    (
                        SELECT COUNT(*) 
                        FROM MERCH_ORDER_COLOR_DT 
                        WHERE order_no = s.order_no 
                        AND PATT_ADJ_QUANTITY > 0
                    ) AS fabric_count,

                    -- Attached Image
                    (
                        SELECT Attached_Image 
                        FROM ISHMAN.dbo.Internal_CP_Dt 
                        WHERE 
                            CP_Id = IM.CP_Id 
                            AND Activity_Code = IM.Activity_Code 
                            AND CP_Type = IM.CP_Type 
                            AND Color = IM.Color 
                            AND Item_Code = IM.Item_Code 
                            AND Attached_Image IS NOT NULL
                    ) AS Images,

                    -- Activity Approval
                    act_dt.DropdownValue AS ACTIVITY_APPROVAL_STATUS,
                    appr_dt.Completion_Date AS APPROVAL_DATE,
                    appr_dt.Status AS ACT_REQ_STATUS,
                    act_rem.Remark AS ACTIVITY_APPROVAL_REMARK,
                    act_rem.Entry_By AS ACTIVITY_APPROVAL_REMARK_BY,
                    act_rem.Entry_On AS ACTIVITY_APPROVAL_REMARK_ON,

                    -- FOB Approval
                    --fobapp_dt.Completion_Date as FOB_APPROVAL_DATE,
                    --fobapp_dt.Status AS FOB_REQ_DATE,
                    
                    fob_dt.DropdownValue AS FOB_APPROVAL_STATUS,
					FOB_APPROVAL_DATE.FOB_Approval_Date AS FOB_APPROVAL_DATE,
     
                    fob_rem.Remark AS FOB_APPROVAL_REMARK,
                    fob_rem.Entry_By AS FOB_APPROVAL_REMARK_BY,
                    fob_rem.Entry_On AS FOB_APPROVAL_REMARK_ON
                    
                FROM Order_St_Mt S 

                JOIN MERCH_ORDER_COLOR_DT M 
                    ON S.Style_No = M.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS
                    AND S.Order_No = M.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS
                    AND M.PATT_ADJ_QUANTITY > 0

                JOIN ISHMAN.DBO.Buyer_Mt V 
                    ON TRIM(S.Buyer_Code) = V.App_Buyer_Code COLLATE SQL_Latin1_General_CP1_CI_AS

                JOIN Order_Mt O 
                    ON S.Order_No = O.Order_No

                LEFT JOIN ISHMAN.dbo.Internal_CP_Mt IM  
                    ON S.STYLE_NO = IM.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS 
                    AND S.ORDER_NO = IM.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS 
                    AND M.STYLE_NO = IM.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS  
                    AND M.ORDER_NO = IM.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS  
                    AND IM.Item_Code = M.ITEM_CODE COLLATE SQL_Latin1_General_CP1_CI_AS 

                LEFT JOIN ISHMAN.DBO.FabricActivity F 
                    ON F.Code_Id = IM.Activity_Code

                -- Join for Activity Approval Status (PROCESS = 12)
                LEFT JOIN ISHMAN.dbo.Internal_CP_Dt act_dt 
                    ON act_dt.CP_Id = IM.CP_Id 
                    AND act_dt.Activity_Code = IM.Activity_Code 
                    AND act_dt.CP_Type = IM.CP_Type 
                    AND act_dt.Color = IM.Color 
                    AND act_dt.Item_Code = IM.Item_Code 
                    AND act_dt.PROCESS = 12
                    
                -- Join for Activity Approval DATE (PROCESS = 7)
                LEFT JOIN ISHMAN.dbo.Internal_CP_Dt appr_dt 
                    ON appr_dt.CP_Id = IM.CP_Id 
                    AND appr_dt.Activity_Code = IM.Activity_Code 
                    AND appr_dt.CP_Type = IM.CP_Type 
                    AND appr_dt.Color = IM.Color 
                    AND appr_dt.Item_Code = IM.Item_Code 
                    AND appr_dt.PROCESS = 7

                LEFT JOIN ISHMAN.dbo.Internal_CP_Remark act_rem 
                    ON act_rem.CP_Dt_Id = act_dt.Id

                -- Join for FOB Approval Status (PROCESS = 13)
                LEFT JOIN ISHMAN.dbo.Internal_CP_Dt fob_dt 
                    ON fob_dt.CP_Id = IM.CP_Id 
                    AND fob_dt.Activity_Code = IM.Activity_Code 
                    AND fob_dt.CP_Type = IM.CP_Type 
                    AND fob_dt.Color = IM.Color 
                    AND fob_dt.Item_Code = IM.Item_Code 
                    AND fob_dt.PROCESS = 13
                    
                -- Join for FOB Approval Date (PROCESS = 11)
                --LEFT JOIN ISHMAN.dbo.Internal_CP_Dt fobapp_dt 
                --    ON fobapp_dt.CP_Id = IM.CP_Id 
                --    AND fobapp_dt.Activity_Code = IM.Activity_Code 
                --    AND fobapp_dt.CP_Type = IM.CP_Type 
                --    AND fobapp_dt.Color = IM.Color 
                --    AND fobapp_dt.Item_Code = IM.Item_Code 
                --    AND fobapp_dt.PROCESS = 11
                
                OUTER APPLY (
					SELECT TOP 1 dt.Completion_Date AS FOB_Approval_Date
					FROM ISHMAN.dbo.Internal_CP_Dt dt
					JOIN ISHMAN.dbo.Input_Generation ig 
						ON dt.PROCESS = ig.Field_Id and IM.Activity_Code = ig.Description
					WHERE 
						dt.CP_Id = IM.CP_Id AND 
						dt.Activity_Code = IM.Activity_Code AND 
						dt.CP_Type = IM.CP_Type AND 
						dt.Color = IM.Color AND 
						dt.Item_Code = IM.Item_Code 
						--AND ig.Field_Title =  IN (11, 14, 15) -- AND ig.Field_Value = ''
						AND ig.Field_Title = 'FOB APPROVAL DATE'
				) AS FOB_APPROVAL_DATE

                LEFT JOIN ISHMAN.dbo.Internal_CP_Remark fob_rem 
                    ON fob_rem.CP_Dt_Id = fob_dt.Id

                where 
                    S.Shipped_Status = 'I' and
                    S.Buyer_Code = '{buyer_code}' COLLATE SQL_Latin1_General_CP1_CI_AS 
                    AND S.Order_No = '{SelectedOrder}' """
                                        
            cursor.execute(qpprovals_sql)
            approvals_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]    

            cursor.close()
            
        with connection.cursor() as cursor:
            # ----------------------------------- [ changes last ] --------------------------
            sql_ = f""" select dt.Process_Seq, MIN(dt.Plan_Date) AS START_DATE, MAX(dt.Plan_Date) AS END_DATE, dt.Process_Name as PROCESS, mt.Unit_Name as Unit_Code, U.Unit_Name,
                            mt.EX_Qty as Order_Qty, SUM(dt.Plan_Qty) as Plan_Qty, Mt.STYLE_NO, mt.ORDER_NO, Mt.DELIVERY_DATE
                            from Production_TNA_Mt mt 
                            join Production_TNA_Dt dt on mt.Tna_Id = dt.Tna_Id
                            JOIN UNIT U ON mt.Unit_Name = U.Unit_Code
                            where mt.ORDER_NO IN ({order_no_str})
                            --- AND ('unit/3' IS NULL OR mt.Unit_Name = 'unit/3')
                            GROUP BY
                                dt.Process_Name, mt.EX_Qty, Mt.STYLE_NO, mt.ORDER_NO, Mt.DELIVERY_DATE, U.Unit_Name, mt.Unit_Name, dt.Process_Seq
                            ORDER BY dt.Process_Seq  --- , START_DATE ASC """
                                
            cursor.execute(sql_)
            all_production_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
             

            sql_audit = """ Select RIGHT(F.FILE_NAME, LEN(F.FILE_NAME) - 6) AS FILE_NAME, RIGHT(F.FILE_NAME2, LEN(F.FILE_NAME2) - 6) AS FILE_NAME2, F.Audit_No, F.AUDIT_DATE, F.QTY, 
                                I.INSEPCTION_TYPE,
                                CASE
                                    WHEN F.Audit_Result = 'F' THEN 'FAIL'
                                    WHEN F.Audit_Result = 'P' THEN 'PASS'
                                END AS Audit_Result,
                                F.REMARKS, A.Party_Name,
                                CASE 
                                    WHEN F.AUDIT_TYPE = 'INH' THEN 'INHOUSE AUDIT'
                                    WHEN F.AUDIT_TYPE = 'EX' THEN 'EXTERNAL AUDIT'
                                    WHEN F.AUDIT_TYPE = 'TH' THEN 'THIRD PARTY AUDIT'
                                END AS AUDIT_TYPE 
                                -- F.INSP_TYPE, F.Party_Code,
                                from final_inspection_Ext F
                                JOIN INSPECTION_TYPE I ON F.INSP_TYPE = I.Id
                                Left Join Audit_Party A ON F.Party_Code = A.Party_Code
                                where F.BUYER_CODE = %s and F.STYLE_NO = %s and F.ORDER_NO = %s and F.Is_Deleted = 0 """
                                
            cursor.execute(sql_audit, (buyer_code, SelectedStyle ,SelectedOrder))
            audit_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            # ----------------------------------- [ changes last ends ] --------------------------
        
            sql_bom = """ Select B.Style_No, B.Order_No, B.Bom_Entry_Date, B.bom_submitted, CAST(B.bom_submit_date as Date) AS Submission_Date , 
                                B.bom_received, CAST(B.bom_receive_date AS DATE) AS Receive_Date, B.buyer_code, M.Buyer_Name, 
                                B.handover_by, E.EmpName as Handover_Person, B.receive_by , E1.EmpName as Receiving_Person
                                from bomhandover B 
                                join Buyer_Mt M on B.buyer_code = M.App_Buyer_Code
                                LEFT JOIN EMPLOYEEDETAILS E ON B.handover_by = E.EmpCode
                                LEFT JOIN EMPLOYEEDETAILS E1 ON B.receive_by = E1.EmpCode
                                where B.order_no = %s """
                                
            cursor.execute(sql_bom, (SelectedOrder, ))
            bom_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_trims_saved = """ 
                            Select Mt.Trims_Status_Id, Mt.Buyer_Code, Mt.Style_No, Mt.Order_No, Dt.TRIM_SNO, Dt.Item_Group, Dt.Item_Code, 
                                Dt.Approval_Status, Dt.PO_Reason, Dt.Remarks, Dt.APPROVAL_DATE from Trims_Status_Mt Mt
                                JOIN Trims_Status_Dt Dt ON  Mt.Trims_Status_Id = Dt.Trims_Status_Id
                                where Mt.Order_No = %s 
                        """
                                
            cursor.execute(sql_trims_saved, (SelectedOrder, ))
            saved_trims = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            sql_fab_allocation = """ Select SUM(Allocate_Qty) as Allocate_Qty, PO_No, Item_Code, Order_No
                                        from Bulk_Allocation_Mt 
                                        where Order_No = %s
                                        GROUP BY PO_No, Item_Code, Order_No """
            
            cursor.execute(sql_fab_allocation, (SelectedOrder, ))
            fab_allocation = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            cmt_sql = """ Select COUNT(*) AS COMMENT_COUNT from Order_Summary_Comment WHERE Style_No = %s AND Order_No = %s """
            cursor.execute(cmt_sql, (SelectedStyle, SelectedOrder))
            cmt_count = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

            fit_sql = """ select * from Tna_Mt where Order_No = %s """
            cursor.execute(fit_sql, (SelectedOrder, ))
            fit_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            size_set_sql = """ Select
                                    Dt.Title, Dt.Plan_Date, Dt.Actual_Date, Dt.Approve_Status, Dt.Approval_Date
                                    from RND_SZ_Approval_Mt Mt
                                JOIN RND_SZ_Approval_Dt Dt on Mt.RND_SZ_Id = Dt.RND_SZ_Id 
                                where Mt.Order_No = %s """
                                
            cursor.execute(size_set_sql, (SelectedOrder, ))
            Sz_rnd_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            size_set_all = f""" Select Mt.STYLE_NO, Mt.ORDER_NO,
                                    Dt.Title, Dt.Plan_Date, Dt.Actual_Date, Dt.Approve_Status, Dt.Approval_Date
                                    from RND_SZ_Approval_Mt Mt
                                JOIN RND_SZ_Approval_Dt Dt on Mt.RND_SZ_Id = Dt.RND_SZ_Id 
                                where Mt.Order_No IN ({order_no_str}) """
                                
            cursor.execute(size_set_all)
            Sz_rnd_all = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            approvals_labels, approvals_plan_dates, approvals_actual_dates, approvals_comments = [], [], [], []
            sql_approvals_graph = """ SELECT Mt.CP_Id, Mt.Buyer_Code, Mt.Style_No, Mt.Order_No, Mt.Item_Code, Mt.Color, Mt.Fabric_Type, -- Mt.CP_Type, 
                                            CASE 
                                                WHEN Mt.CP_Type = 'F' THEN 'FRESH' 
                                                WHEN Mt.CP_Type = 'R' THEN 'RESUBMISSION'
                                                WHEN Mt.CP_Type = 'M' THEN 'MODIFIED BY BUYER'
                                            END AS CP_Type,
                                            Mt.Activity_Code, F.Activity_Name, I.Field_Title, 
                                                CASE WHEN I.Field_Title = 'INFORMATION RECEIVE DATE' THEN DATEADD(DAY, -10, Dt.Completion_Date) 
                                                    ELSE Dt.Completion_Date END AS Completion_Date, ISNULL(R.Remark, '') AS Remark
                                            FROM Internal_CP_Mt Mt
                                            JOIN Internal_CP_Dt Dt
                                                ON 
                                                Mt.Style_No COLLATE Latin1_General_CI_AS = Dt.Style_No
                                                AND Mt.Order_No COLLATE Latin1_General_CI_AS = Dt.Order_No
                                                AND Mt.Item_Code COLLATE Latin1_General_CI_AS = Dt.Item_Code
                                                AND Mt.CP_Type COLLATE Latin1_General_CI_AS = Dt.CP_Type
                                                AND Mt.Color COLLATE Latin1_General_CI_AS = Dt.Color
                                                AND Mt.Fabric_Type COLLATE Latin1_General_CI_AS = Dt.Fabric_Type
                                                AND Mt.CP_Id = Dt.CP_Id  -- no COLLATE here
                                                AND Mt.Activity_Code = Dt.Activity_Code  -- no COLLATE here
                                            Left JOIN Internal_CP_Remark R ON Dt.CP_Id = R.CP_Id and Dt.Id = R.CP_Dt_Id

                                            JOIN Input_Generation I
                                                ON Mt.Activity_Code = I.Description
                                                and Dt.Process = I.Field_id AND I.Id <> 36 AND I.Field_Type = 'Date' AND I.Active = 1

                                            JOIN FabricActivity F ON Mt.Activity_Code = F.Code_Id and F.Active = 1
                                            WHERE
                                                Mt.Style_No = %s
                                                AND Mt.Order_No = %s

                                                AND Dt.Status = 1
                                            Order by I.Seq_No """
                                            
            cursor.execute(sql_approvals_graph, (SelectedStyle, SelectedOrder))          
            approvals_graph = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            

            if report_data:
                
                sql_img = f"""
                    SELECT S.ORDER_NO, D.Final_Garment_Pic AS Garment_Img
                    FROM Sample_Inquiry_Mt S
                    JOIN Design_Dt D ON S.Dev_Code = D.Dev_Code
                    WHERE {where_clause}
                """
                cursor.execute(sql_img)
                img_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
            if SelectedOrder: 
                sql_proc = """ select MIN(dt.Plan_Date) AS START_DATE, MAX(dt.Plan_Date) AS END_DATE, dt.Process_Name as PROCESS, 
                                    mt.EX_Qty as Order_Qty, SUM(dt.Plan_Qty) as Plan_Qty, mt.Order_No, dt.Process_Seq
                                    from Production_TNA_Mt mt 
                                    join Production_TNA_Dt dt on mt.Tna_Id = dt.Tna_Id
                                    where mt.Order_No = %s
                                    GROUP BY 
                                        dt.Process_Name, mt.EX_Qty, mt.Order_No, dt.Process_Seq
                                    ORDER BY 
                                        dt.Process_Seq --- , MIN(dt.Plan_Date) ASC """
                                    
                cursor.execute(sql_proc, (SelectedOrder, ))
                production_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_design = """ select D.Dev_Code, M.INQ_Code, M.Order_Rcv_Date, M.Ex_Factory_Date, M.Buyer_Code, B.Buyer_Name, M.Style_No, M.Order_Group, O.Order_Group_Name , D.Selection_Date, D.Rcv_Date, D.Courier_Date, D.Tracking_No, D.Panel_Code,P.Panel_Name, D.Shell_Fab_Qlty, 
                                    D.Lining_Fab_Qlty, M.Order_Qty, D.Merchant_Name AS MERCHANT_CODE, E.EmpName AS MerchantName,  D.Rcv_Date, D.Ready_Target_Date, D.Ready_Date, S.Buyer_Price, S.ISHMAN_Price, S.Cost_Price, S.Closed_Price, S.Buyer_Price_Date, S.Closed_Date, D.Final_Garment_Pic, S.Remarks
                                    from Sample_Inquiry_Mt M
                                    JOIN Design_Dt D ON M.Dev_Code = D.Dev_Code
                                    JOIN Sample_Inquiry_Dt S ON M.INQ_Code = S.INQ_Code AND S.Closed_Status = 1
                                    JOIN Buyer_Mt B ON M.Buyer_Code = B.App_Buyer_Code 
                                    JOIN OrderGroup O ON M.Order_Group = O.Order_Group_Code
                                    JOIN EmployeeDetails E ON D.Merchant_Name  = E.EmpCode
                                    LEFT JOIN Pannel_Mt P ON D.Panel_Code = p.Panel_Code 
                                    WHERE M.Order_No like %s """
            cursor.execute(sql_design, (f"%{SelectedOrder}%", ))
            design_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            if SelectedOrder:
                sql_ppc = """ SELECT 
                                    A.Style_No, 
                                    A.Order_No,
                                    STRING_AGG(A.Planning_Unit, ', ') AS Planning_Units_Code,
                                    STRING_AGG(U.Unit_Name, ', ') AS Planning_Units,
                                    MIN(A.File_Handover_Date) AS Handover_Date,
                                    MIN(A.Plan_Delivery_Date) AS Ex_Factory_Date,
                                    MIN(A.Ex_Factory) AS Actual_Delv
                                FROM (
                                    SELECT DISTINCT Style_No, Order_No, Planning_Unit, File_Handover_Date, Plan_Delivery_Date, Ex_Factory
                                    FROM PPC_ALLOCATE
                                    WHERE Order_No = %s
                                ) AS A
                                LEFT JOIN Unit AS U ON A.Planning_Unit = U.Unit_Code
                                GROUP BY A.Style_No, A.Order_No; """
                                
                cursor.execute(sql_ppc, (SelectedOrder, ))
                ppc_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_ppm = """ select PPM_CODE, STYLE_NO, ORDER_NO, PPM_DATE, SCHEDULE_DATE, ACTUAL_DATE from PPM_MT where ORDER_NO = %s """
            cursor.execute(sql_ppm, (SelectedOrder, ))
            ppm_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            labels, plan_dates, actual_dates, comments, fit_app_status = [], [], [], [], []
            sql_fitgraph = """ SELECT act_mt.Activity_Name AS activity, Sact_mt.Sub_Activity_Name AS sub_activity, dt.Plan_Date AS paln, dt.Actual_Date as actual , ISnull(c.Comment, '') as Comment, dt.Is_Approved
                                    FROM Sample_Inquiry_Mt AS c_mt (NOLOCK)
                                    JOIN Sample_Inquiry_Dt AS sdt ON c_mt.INQ_Code = sdt.INQ_Code AND sdt.Closed_Status = 1
                                    LEFT JOIN Tna_Mt AS mt ON mt.INQ_Code = c_mt.INQ_Code
                                    LEFT JOIN Tna_Dt AS dt ON mt.Tna_code = dt.Tna_Code and dt.Tna_Status = 1
                                    LEFT JOIN Buyer_Mt AS b ON b.App_Buyer_Code = c_mt.Buyer_Code
                                    LEFT JOIN Activity_Mt AS act_mt ON dt.Activity = act_mt.Activity_Id  and act_mt.Activity_Id not in(5,17,18,20) 
                                    LEFT JOIN Sub_Activity_Mt AS Sact_mt ON dt.Sub_Activity = Sact_mt.Sub_Activity_Id  and Sact_mt.Sub_Activity_Id not in(52,53,54)
                                    LEFT JOIN Tna_Comm_History AS C ON dt.Tna_code = C.Tna_Code and act_mt.Activity_Id = c.Activity and Sact_mt.Sub_Activity_Id = C.Sub_Activity
                                    WHERE b.App_Buyer_Code = %s AND c_mt.Is_Drop = 0 and mt.Order_No Like %s
                                    AND act_mt.Activity_Name IS NOT NULL
                                    AND Sact_mt.Sub_Activity_Name IS NOT NULL
                                    ORDER BY dt.id
                                """
                            
            cursor.execute(sql_fitgraph, (buyer_code, f"%{SelectedOrder}%"))
            fitgraph_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            if fitgraph_data:
                
                for row in fitgraph_data:
                    labels.append(f"{row['activity']} – {row['sub_activity']}")
                    plan = row['paln']
                    actual = row['actual']
                    comment = row['Comment']

                    plan_dates.append(plan.strftime('%Y-%m-%d') if plan else None)
                    actual_dates.append(actual.strftime('%Y-%m-%d') if actual else None)
                    comments.append(comment)
                    fit_app_status.append(row['Is_Approved'])
                        
        trims_group = {
            'BOM STATUS' : [],
            'TRIMS GREIGE STATUS' : greige_trims_data,
            'TRIMS & ACCESSORIES' : [],
        }
                
        total_trims = 0
        po_created = 0
        po_pending = 0
             
        for row in trims_data:
            
            approval_status = ''
            po_reason = ''
            remarks = ''

            for val in saved_trims:
                if (
                    val.get('Item_Group') == row['ITEM_GROUP']
                    and val.get('Item_Code') == row['ITEM_CODE']
                    and val.get('TRIM_SNO') == row['TRIM_SNO']
                ):
                    approval_status = val.get('Approval_Status', '')
                    row['PO_Reason'] = val.get('PO_Reason', '')
                    row['Remarks'] = val.get('Remarks', '')
                    
                    po_reason = val.get('PO_Reason', '')
                    remarks = val.get('Remarks', '')
                    break  # Exit after match is found to avoid duplicates
                
            total_trims += 1
            
            if (row.get("PO_NO") and row.get("PO_DATE")) or (row.get('PO_Reason') or row.get('Remarks')):
            # if (row["PO_NO"] and row["PO_DATE"]) or (row['PO_Reason'] or row['Remarks']):
                po_created += 1
            elif row["AUTHENTICATE"] == 'N' and not row["ITEM_VERIFY_DATE"]:
                po_pending += 1

            trims_group['TRIMS & ACCESSORIES'].append({
                'PO_NO': row['PO_NO'],
                'PO_DATE': row['PO_DATE'],
                'ITEM_GROUP': row['ITEM_GROUP'],
                'ITEM_CODE': row['ITEM_CODE'],
                'AVERAGE': row['AVERAGE'],
                'PO_PRICE': row['PO_PRICE'],
                'UOM': row['UOM'],
                'REQ_QTY': row['REQ_QTY'],
                'PO_QTY': row['PO_QTY'],
                'RCV_QTY': row['RCV_QTY'],
                'BAL_QTY': row['BAL_QTY'],
                'BAL_PERC': f"{row['BAL_PERC']} %",
                'VENDOR_NAME': row['VENDOR_NAME'],
                'PO_UOM': row['PO_UOM'],
                'TRIMS_STATUS' : f'{row["AUTHENTICATE"]} - {row["ITEM_VERIFY_DATE"].strftime("%d-%b-%y") if isinstance(row.get("ITEM_VERIFY_DATE"), datetime) else "NOT YET"}',
                'PO_Reason': po_reason,
                'Remarks': remarks,
            })


        for row in bom_data:
            trims_group['BOM STATUS'].append({
                'Bom_Entry_Date': row['Bom_Entry_Date'],
                'BOM_SUBMITTED': row['bom_submitted'],
                'SUBMISSION_dATE': row['Submission_Date'],
                'BOM_RECEIVED': row['bom_received'],
                'RECEIVED_DATE': row['Receive_Date'],
                'HANDOVER_BY': row['Handover_Person'],
                'RECEIVING_BY': row['Receiving_Person'],
            })

        final_design = {}
        
        garment_pic = {'Image': ''}
        
        final_common = []
        
        for row in design_data:
            final_design = {
                'Dev_Code': row['Dev_Code'],
                'Buyer_Name': row['Buyer_Name'],
                'Style_No': row['Style_No'],
                'Group': row['Order_Group_Name'],
                'Rcv_Date': row['Rcv_Date'],
                'Ready_Target_Date': row['Ready_Target_Date'],
                'Ready_Date': row['Ready_Date'],
                'Courier_Date': row['Courier_Date'],
                'Tracking_No': row['Tracking_No'],
                'Selection_Date': row['Selection_Date'],
                'Panel_Name': row['Panel_Name'],
                # 'Shell_Fab_Qlty': row['Shell_Fab_Qlty'],
                # 'Lining_Fab_Qlty': row['Lining_Fab_Qlty'],
                # 'Order_Qty': row['Order_Qty'],
                # 'MerchantName': row['MerchantName'],
            }
            
            garment_pic = {
                'Image' : row['Final_Garment_Pic']
            }

        for row in common_data:
            excess_per = row.get('EXCESS_PER', 0)

            try:
                excess_float = float(excess_per)
                formatted_excess = f"{excess_float:.2f}"
            except (ValueError, TypeError):
                formatted_excess = "0.00"  # fallback if conversion fails

            key = f"EXCESS_QTY ({formatted_excess}%)"

            final_common.append({
                'SHIP_DATE': row['SHIP_DATE'],
                'BUYER_PO_NO': row['PO_BO_NO'],
                'ACTUAL_QTY': row['QUANTITY'],
                key: row['ADJ_QUANTITY'],
                'COLORS': row['COLOR_COMBO'],
                # 'namaste':'',
                # 'S NO':'fa',
                # 'COLOR':'fda',
                # 'QTY':'fda',
            })      
            
        for i, row in enumerate(color_Wise_data):
            if i < len(final_common):
                final_common[i]['namaste'] = ''
                final_common[i]['S No'] = i + 1 if row['COLOR_COMBO'] != 'Grand Total' else ' '
                final_common[i]['Color'] = row['COLOR_COMBO']
                final_common[i]['QTY'] = row['QUANTITY']
                final_common[i]['ADJ_QTY'] = row['ADJ_QUANTITY']

        # Optionally, clear 'namaste' from all remaining rows too
        for j in range(len(color_Wise_data), len(final_common)):
            final_common[j]['namaste'] = ''


            
            # final_common.append({
            #     # 'STYLE_NO': row['STYLE_NO'],
            #     # 'ORDER_NO': row['ORDER_NO'],
            #     # 'PLANNING_UNITS': '',
            #     'SHIP_DATE': row['SHIP_DATE'],
            #     'PO_BO_NO': row['PO_BO_NO'],
            #     'ACTUAL_QTY': row['QUANTITY'],
            #     'EXCESS_QTY': row['ADJ_QUANTITY'],
            #     f"COLOR-{row['EXCESS_PER']} %": row['COLOR_COMBO'],
            # })
            
            # planning_units = row.get('Planning_Units')
        
        # Initialize the grouped data
        merchant_group = {
            'INQ DETAILS': [],
            'FIT CYCLE': [{
                'labels': json.dumps(labels),
                'plan_dates': json.dumps(plan_dates),
                'actual_dates': json.dumps(actual_dates),
                'comments': json.dumps(comments),
                'fit_app_status' : json.dumps(fit_app_status),
            }],
            'APPROVALS': {
                'Graph': {},
                'Tabular': []
            },
            'FACTORY PLANNING': [],
            'PPM': [],
        }

        # 1. INQ DETAILS
        for row in design_data:
            merchant_group['INQ DETAILS'].append({
                'INQ_Code': row.get('INQ_Code', ''),
                'PO_Date': row.get('Order_Rcv_Date', ''),
                'X-Factory': row.get('Ex_Factory_Date', ''),
                'Buyer_Price': row.get('Buyer_Price', ''),
                'Ishman_Price': row.get('ISHMAN_Price', ''),
                'Cost_Price': row.get('Cost_Price', ''),
                'Closed_Price': row.get('Closed_Price', ''),
                'Closed_Date': row.get('Closed_Date', ''),
                'Remark': row.get('Remarks', ''),
            })
            
            order_confirm_date = row.get('Order_Rcv_Date', '')

        # 2. FACTORY PLANNING
        if SelectedOrder:
            for row in ppc_data:
                merchant_group['FACTORY PLANNING'].append({
                    'Style_No': row['Style_No'],
                    'Order_No': row['Order_No'],
                    'Actual_Delv': row['Actual_Delv'],
                    'Planning_Units': row['Planning_Units'],
                    'Handover_Date': row['Handover_Date'],
                    'Ex_Factory_Date': row['Ex_Factory_Date'],
                })
                
            planning_units = row.get('Planning_Units')

        # 3. PPM
        for row in ppm_data:
            merchant_group['PPM'].append({
                'PPM_CODE': row['PPM_CODE'],
                'STYLE_NO': row['STYLE_NO'],
                'ORDER_NO': row['ORDER_NO'],
                'PPM_ENTRY_DATE': row['PPM_DATE'],
                'SCHEDULE_DATE': row['SCHEDULE_DATE'],
                'ACTUAL_DATE': row['ACTUAL_DATE']
            })

        # 4. APPROVALS — Tabular data (Collect first)
        for row in approvals_data:
            merchant_group['APPROVALS']['Tabular'].append({
                'CP_Id': row['CP_Id'],
                'ITEM_CODE': row['ITEM_CODE'],
                'COLOR': row['COLOR'],
                'FABRIC_TYPE': row['FABRIC_TYPE'],
                'CP_TYPE': row['FORMATTED_CP_TYPE'],
                'ACTIVITY_NAME': row['ACTIVITY_NAME'],
                'STATUS': (
                    f"{row['ACTIVITY_APPROVAL_STATUS']} - {row['ACTIVITY_APPROVAL_REMARK'] or '💬'}"
                    if row['ACTIVITY_APPROVAL_STATUS'] or row['ACTIVITY_APPROVAL_REMARK']
                    else ''
                ),
                'APPROVAL_DATE': row['APPROVAL_DATE'],
                'FOB_STATUS': (
                    f"{row['FOB_APPROVAL_STATUS']} - {row['FOB_APPROVAL_REMARK'] or '💬'}"
                    if row['FOB_APPROVAL_STATUS'] or row['FOB_APPROVAL_REMARK']
                    else ''
                ),
                'FOB_APPROVAL_DATE': row['FOB_APPROVAL_DATE'],
                'CUT_APPROVAL_DATE': row['Cut_Approval_Date'],
            })

        # 5. APPROVALS — Graph data
        for row in approvals_graph:
            cp_id = row.get('CP_Id')

            if cp_id not in merchant_group['APPROVALS']['Graph']:
                merchant_group['APPROVALS']['Graph'][cp_id] = {
                    'cp_id': cp_id,
                    'title': f"{row.get('Item_Code')} | ( {row.get('Color')} ) | ( {row.get('CP_Type')} ) | ( {row.get('Activity_Name')} )",
                    'labels': [],
                    'plan_dates': [],
                    'actual_dates': [],
                    'comments': []
                }

            merchant_group['APPROVALS']['Graph'][cp_id]['labels'].append(row.get('Field_Title'))

            date_val = row.get('Completion_Date')
            formatted_date = date_val.strftime('%Y-%m-%d') if date_val else None
            merchant_group['APPROVALS']['Graph'][cp_id]['plan_dates'].append(formatted_date)
            merchant_group['APPROVALS']['Graph'][cp_id]['actual_dates'].append(None)
            merchant_group['APPROVALS']['Graph'][cp_id]['comments'].append(row.get('Remark'))

        # Convert dict to list for Graph and add JSON fields
        approval_graph_list = []
        for g in merchant_group['APPROVALS']['Graph'].values():
            g['labels_json'] = json.dumps(g['labels'])
            g['plan_dates_json'] = json.dumps(g['plan_dates'])
            g['actual_dates_json'] = json.dumps(g['actual_dates'])
            g['comments_json'] = json.dumps(g['comments'])
            approval_graph_list.append(g)

        # Merge Graph + Tabular by CP_Id
        graph_by_cp = {g['cp_id']: g for g in approval_graph_list}
        merged_approvals = []

        for tab in merchant_group['APPROVALS']['Tabular']:
            cp_id = tab['CP_Id']
            graph = graph_by_cp.get(cp_id)

            merged_approvals.append({
                'cp_id': cp_id,
                'graph': graph,
                'table': tab
            })

        # Replace 'APPROVALS' with merged list
        merchant_group['APPROVALS'] = merged_approvals

        # Final structure for template rendering
        final_merchant = [{section: rows} for section, rows in merchant_group.items()]

        
        # ------------------------------------ [ approvals table ends ] ---------------------------

        fabric_group = {
            'G' : [],
            'P' : []
        }

        for row in fabric_data:
            row['Bulk_Allocate'] = 0
            for val in fab_allocation:
                if row['ORDER_NO'] == val['Order_No'] and row['ITEM_CODE'] == val['Item_Code']:
                    row['Bulk_Allocate'] = val['Allocate_Qty']
                
            po_type = row['PO_TYPE']

            if po_type not in fabric_group:
                fabric_group[po_type] = []

            fabric_group[po_type].append(row)

        # Convert the result into a list of dicts with single keys like {'G': [...]}
        final_fabric = [{po_type: data_list} for po_type, data_list in fabric_group.items()]
        
        final_proc = [] 
        
        if SelectedOrder:            
            if production_data and proc_data:
                for row in production_data:
                    is_exists = False
                    for val in proc_data:
                        if row['PROCESS'] == val['PROCESS']:

                            final_proc.append({
                                'PROCESS': row['PROCESS'],
                                'START_DATE': row['START_DATE'],
                                'END_DATE': row['END_DATE'],
                                'ORDER_QTY': row['Order_Qty'],
                                'TILL_DATE': val['TOTAL_QTY'],
                                'BALANCE_QTY': val['BALANCE_QTY'],
                            })
                            
                            is_exists = True
                            break
                        
                    if not is_exists:
                            final_proc.append({
                                'PROCESS': row['PROCESS'],
                                'START_DATE': row['START_DATE'],
                                'END_DATE': row['END_DATE'],
                                'ORDER_QTY': row['Order_Qty'],
                                'TILL_DATE': 0,
                                'BALANCE_QTY': row['Order_Qty'],
                            })
                        
            elif production_data and not proc_data:
                for row in production_data:
                    
                    final_proc.append({
                        'PROCESS': row['PROCESS'],
                        'START_DATE': row['START_DATE'],
                        'END_DATE': row['END_DATE'],
                        'ORDER_QTY': row['Order_Qty'],
                        'TILL_DATE': 0,
                        'BALANCE_QTY': row['Plan_Qty'],
                    })
            
            elif proc_data and not production_data:
                
                for row in proc_data:
                    
                    final_proc.append({
                        'PROCESS': row['PROCESS'],
                        'START_DATE': None,
                        'END_DATE': None,
                        'ORDER_QTY': row['ORDER_QTY'],
                        'TILL_DATE': row['TOTAL_QTY'],
                        'BALANCE_QTY': row['BALANCE_QTY'],
                    })
        
        
        production_grp = {
            'Size Set and R&D ( 2 Pcs )': [
                {'Title': 'Size Set', 'Plan_Date': None, 'Actual_Date': None, 'Approve_Status': '', 'Approval_Date': None},
                {'Title': 'R&D (2 Pcs)', 'Plan_Date': None, 'Actual_Date': None, 'Approve_Status': '', 'Approval_Date': None}
            ],
            'Production TNA': final_proc,
        }

        # If real data is available, override the placeholder
        if Sz_rnd_data:
            production_grp['Size Set and R&D ( 2 Pcs )'] = Sz_rnd_data
                    
        
        # production_grp = {
        #     'Size Set and R&D ( 2 Pcs )' : Sz_rnd_data,
        #     'Production TNA' : final_proc,
        # }
        
        final_data = {}

        final_data['Picture'] = garment_pic
        final_data['BUYER PO/HIT WISE DETAIL'] = final_common
        final_data['DESIGNER'] = final_design
        final_data['MERCHANT'] = final_merchant
        final_data['FABRIC'] = final_fabric
        final_data['BOM & TRIMS'] = trims_group
        final_data['PRODUCTION'] = production_grp
        final_data['AUDIT'] = audit_data
        
        # ----------------------------------------------------------------    
        # for row in report_data:
        #     order_no = row.get('ORDER_NO')
            
        #     for val in img_data:
                
        #         if order_no in val['ORDER_NO']:
                    
        #             row['Garment_Img'] = val['Garment_Img']
        # ------------------------------------------------------------------      
        if report_data:
            report_df = pd.DataFrame(report_data)
            
            if img_data:
                img_df = pd.DataFrame(img_data)

                def find_garment_img(order_no):
                    # Return the 'Garment_Img' where order_no is substring of val['ORDER_NO']
                    # If multiple matches, take first, else None
                    matches = img_df[img_df['ORDER_NO'].str.contains(order_no, na=False)]
                    if not matches.empty:
                        return matches.iloc[0]['Garment_Img']
                    return None

                report_df['Garment_Img'] = report_df['ORDER_NO'].apply(find_garment_img)

                # report_data = report_df.to_dict(orient='records')
                
            if allocation_data:
                    allocation_df = pd.DataFrame(allocation_data)

                    # Only keep necessary columns in allocation_df
                    allocation_df = allocation_df[['ITEM_CODE', 'ORDER_NO', 'Allocate_Qty']]

                    # Merge it into report_df
                    report_df = report_df.merge(allocation_df, on=['ITEM_CODE', 'ORDER_NO'], how='left')
                    report_df['Allocate_Qty'] = report_df['Allocate_Qty'].fillna(0)

                    
            report_data = report_df.to_dict(orient='records')
                

        search_indices = list(range(19))
        
        if isinstance(order_confirm_date, date) and isinstance(apps_make_date, date):
            bom_days_diff = abs((order_confirm_date - apps_make_date).days)
        else:
            bom_days_diff = 0
            


            
        all_final_proc = {}
        
        if (all_production_data and all_proc_data) or (all_production_data and not all_proc_data):
            
            df_all_production = pd.DataFrame(all_production_data)
            
            if common_data_all:
                
                common_df = pd.DataFrame(common_data_all)
                df_all_production = df_all_production.merge(common_df, on=["ORDER_NO", "STYLE_NO"], how="left")
            
            # Sort by SHIP_DATE after merging
            if 'SHIP_DATE' in df_all_production.columns:
                
                df_all_production['SHIP_DATE'] = pd.to_datetime(df_all_production['SHIP_DATE'], errors='coerce')  # Ensure proper datetime
                df_all_production = df_all_production.sort_values(by=['SHIP_DATE', 'Process_Seq']) 

            
            if img_data:
                
                img_df = pd.DataFrame(img_data)

                def find_garment_img(order_no):
                    
                    matches = img_df[img_df['ORDER_NO'].str.contains(order_no, na=False)]
                    
                    if not matches.empty:
                        return matches.iloc[0]['Garment_Img']
                    return None

                df_all_production['Garment_Img'] = df_all_production['ORDER_NO'].apply(find_garment_img)
                
            all_production_data = df_all_production.to_dict(orient='records')
                
        elif all_proc_data and not all_production_data:
            
            df_all_proc = pd.DataFrame(all_proc_data)
            
            if common_data_all:
                
                common_df = pd.DataFrame(common_data_all)
                df_all_production = df_all_production.merge(common_df, on=["ORDER_NO", "STYLE_NO"], how="left")
                
                
            # Sort by SHIP_DATE after merging
            if 'SHIP_DATE' in df_all_proc.columns:
                
                df_all_proc['SHIP_DATE'] = pd.to_datetime(df_all_proc['SHIP_DATE'], errors='coerce')  # Ensure proper datetime
                df_all_proc = df_all_proc.sort_values(by=['SHIP_DATE', 'Process_Seq'])
            
            if img_data:
                
                img_df = pd.DataFrame(img_data)

                def find_garment_img(order_no):
                    
                    matches = img_df[img_df['ORDER_NO'].str.contains(order_no, na=False)]
                    
                    if not matches.empty:
                        return matches.iloc[0]['Garment_Img']
                    return None

                df_all_proc['Garment_Img'] = df_all_proc['ORDER_NO'].apply(find_garment_img)
            
            
            all_proc_data = df_all_proc.to_dict(orient='records')  
            
            
        if all_production_data and all_proc_data:
            
            for row in all_production_data:
                
                order_no = f"{row['STYLE_NO']} | {row['ORDER_NO']}"
                # order_no = f"{row['ORDER_NO']}"
                
                if order_no not in all_final_proc:
                    all_final_proc[order_no] = {}
                    all_final_proc[order_no]['Production'] = {
                        'STYLE_NO': row['STYLE_NO'],
                        'ORDER_NO': row['ORDER_NO'],
                        'SHIP_DATE': row['SHIP_DATE'],
                        'Unit_Name': row['Unit_Name'],
                        'COLOR_COMBO': row['COLOR_COMBO'],
                        'DELIVERY_DATE': row['DELIVERY_DATE'],
                        'PROCESSES': []
                    }

                is_exists = False
                for val in all_proc_data:
                    if row['PROCESS'] == val['PROCESS'] and row['ORDER_NO'] == val['ORDER_NO']:
                        order_qty = row['Order_Qty']
                        till_date = val['TOTAL_QTY']
                        completion_percent = round((till_date / order_qty) * 100, 2) if order_qty else 0.0

                        all_final_proc[order_no]['Production']['PROCESSES'].append({
                            'PROCESS': row['PROCESS'],
                            'Garment_Img': row['Garment_Img'],
                            'START_DATE': row['START_DATE'],
                            'END_DATE': row['END_DATE'],
                            'ORDER_QTY': order_qty,
                            'TILL_DATE': till_date,
                            'BALANCE_QTY': order_qty - till_date,
                            'COMPLETION_PERCENT': completion_percent
                        })
                        is_exists = True
                        break

                if not is_exists:
                    order_qty = row['Order_Qty']
                    all_final_proc[order_no]['Production']['PROCESSES'].append({
                        'PROCESS': row['PROCESS'],
                        'Garment_Img': row['Garment_Img'],
                        'START_DATE': row['START_DATE'],
                        'END_DATE': row['END_DATE'],
                        'ORDER_QTY': order_qty,
                        'TILL_DATE': 0,
                        'BALANCE_QTY': order_qty,
                        'COMPLETION_PERCENT': 0.0
                    })

        elif all_production_data and not all_proc_data:
            
            for row in all_production_data:
                
                order_no = f"{row['STYLE_NO']} | {row['ORDER_NO']}"
                # order_no = f"{row['ORDER_NO']}"
                
                if order_no not in all_final_proc:
                    all_final_proc[order_no] = {}
                    
                    all_final_proc[order_no]['Production'] = {
                        'STYLE_NO': row['STYLE_NO'],
                        'ORDER_NO': row['ORDER_NO'],
                        'SHIP_DATE': row['SHIP_DATE'],
                        'Unit_Name': row['Unit_Name'],
                        'COLOR_COMBO': row['COLOR_COMBO'],
                        'DELIVERY_DATE': row['DELIVERY_DATE'],
                        'PROCESSES': []
                    }
                
                plan_qty = row['Plan_Qty']
                all_final_proc[order_no]['Production']['PROCESSES'].append({
                    'PROCESS': row['PROCESS'],
                    'Garment_Img': row['Garment_Img'],
                    'START_DATE': row['START_DATE'],
                    'END_DATE': row['END_DATE'],
                    'ORDER_QTY': row['Order_Qty'],
                    'TILL_DATE': 0,
                    'BALANCE_QTY': plan_qty,
                    'COMPLETION_PERCENT': 0.0
                })

        elif all_proc_data and not all_production_data:
            
            for row in all_proc_data:
                
                order_no = f"{row['STYLE_NO']} | {row['ORDER_NO']}"
                # order_no = f"{row['ORDER_NO']}"
                
                if order_no not in all_final_proc:
                        all_final_proc[order_no] = {}
                        all_final_proc[order_no]['Production'] = {
                            'STYLE_NO': row['STYLE_NO'],
                            'ORDER_NO': row['ORDER_NO'],
                            'SHIP_DATE': row['SHIP_DATE'],
                            'Unit_Name': row['Unit_Name'],
                            'COLOR_COMBO': row['COLOR_COMBO'],
                            'DELIVERY_DATE': row['DELIVERY_DATE'],
                            'PROCESSES': []
                        }

                order_qty = row['ORDER_QTY']
                till_date = row['TOTAL_QTY']
                completion_percent = round((till_date / order_qty) * 100, 2) if order_qty else 0.0

                all_final_proc[order_no]['Production']['PROCESSES'].append({
                    'PROCESS': row['PROCESS'],
                    'Garment_Img': row['Garment_Img'],
                    'START_DATE': None,
                    'END_DATE': None,
                    'ORDER_QTY': order_qty,
                    'TILL_DATE': till_date,
                    'BALANCE_QTY': row['BALANCE_QTY'],
                    'COMPLETION_PERCENT': completion_percent
                })
                
        # Step 1: Initialize empty Size Set and R&D ( 2 Pcs ) for all orders
        for order_no in all_final_proc:
            all_final_proc[order_no]['Size Set and R&D ( 2 Pcs )'] = [{
                'Title': 'Size Set',
                'Plan_Date': '',
                'Actual_Date': '',
                'Approve_Status': '',
                'Approval_Date': '',
            },
            {
                'Title': 'R&D (2 Pcs)',
                'Plan_Date': '',
                'Actual_Date': '',
                'Approve_Status': '',
                'Approval_Date': '',
            }]

        for val in Sz_rnd_all:
            order_no = f"{val['STYLE_NO']} | {val['ORDER_NO']}"

            if order_no in all_final_proc:
                existing_list = all_final_proc[order_no]['Size Set and R&D ( 2 Pcs )']

                # Replace the matching title (Size Set or R&D (2 Pcs))
                for item in existing_list:
                    if item['Title'] == val['Title']:
                        item['Plan_Date'] = val['Plan_Date']
                        item['Actual_Date'] = val['Actual_Date']
                        item['Approve_Status'] = val['Approve_Status']
                        item['Approval_Date'] = val['Approval_Date']


        context = {
            'base_rights': request.base_rights,
            'main_buttons': True,
            "table_report": True,
            "secondary_report": True,
            "tertiary_report": True,
            'dropdown_buyer': dropdown_buyer,
            'dropdown_season': dropdown_season,
            'dropdown_unit': dropdown_unit,
            'to_date': to_date,
            'from_date': from_date,
            'report_data': report_data,
            'search_indices': search_indices,
            'final_data': final_data ,
            'grand_total' : grand_total,
            'planning_units' : planning_units,
            'order_confirm_date': order_confirm_date,
            'apps_make_date': apps_make_date,
            'min_ship_date': min_ship_date,
            'carriage_by': carriage_by,
            'Color_Combo_Str': Color_Combo_Str,
            'bom_days_diff': bom_days_diff,
            'cmt_count': cmt_count,
            'total_trims': total_trims,
            'po_created': po_created,
            'po_pending': po_pending,
            'all_final_proc': all_final_proc,
            # "tertiary_report": True,
        }
        return render(request, 'main_report.html', context)

    def post(self, request):
        
        return redirect('MainReportPage')