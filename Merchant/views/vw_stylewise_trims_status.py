from django.views import View
from django.shortcuts import render, redirect
from datetime import datetime, timedelta
from django.db import connection, connections
from Database.models import *
from django.db.models import F
from django.contrib import messages
import pandas as pd
from collections import OrderedDict

class TrimsPOs(View):
    def get(self,request):
        
        current_date = datetime.today()
        
        if current_date.month < 4:
            start_year = current_date.year - 1
        else:
            start_year = current_date.year

        from_date = request.GET.get('from_date') or datetime(start_year, 4, 1).date()
        to_date = request.GET.get('to_date') or datetime.now().date()
        buyer_code = request.GET.get('buyer_code')
        
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
            
        UserId = request.session.get('userid')
            
        with connections['ORACLE'].cursor() as cursor:
            
            sql_report = """ Select TRIM(O.BUYER_CODE) as BUYER_CODE, B.BUYER_NAME, O.STYLE_NO, O.ORDER_NO, O.ORDER_DATE 
                                from ORDER_ST_MT O
                                JOIN BUYER_MT B ON TRIM(O.BUYER_CODE) = TRIM(B.BUYER_CODE)
                                where TRIM(O.BUYER_CODE) = %s and O.SHIPPED_STATUS = 'I'  """
            
            cursor.execute(sql_report, (buyer_code, ))
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # print('report_data : ', report_data)
            
            if report_data:
                order_no_list = set(row['ORDER_NO'] for row in report_data)
                order_no_str = ', '.join(f"'{o}'" for o in order_no_list)
            
                sql_trims = f"""  select O.AUTHENTICATE,O.ITEM_VERIFY_DATE, I.ITEM_GROUP, D.SUB_DESC AS ITEM_CODE, D.AVERAGE, D.RATE AS ITEM_PRICE, PD.PRICE AS PO_PRICE, d.UOM, O.ADJUSTED_QUANTITY AS REQ_QTY, NVL( SUM(DISTINCT PD.QUANTITY),0) AS PO_QTY, NVL(SUM(RD.QTY),0) AS RCV_QTY
                                        ,V.VENDOR_NAME, PM.PO_NO, PM.PO_DATE
                                        ,PD.UOM AS PO_UOM, D.ORDER_NO, D.STYLE_NO, D.TRIM_SNO,
                                        (NVL(SUM(DISTINCT PD.QUANTITY),0) - NVL(SUM(RD.QTY),0)) AS  BAL_QTY,
                                        ROUND((NVL(SUM(RD.QTY), 0) / NVL(SUM(DISTINCT PD.QUANTITY), 1)) * 100 / 0.05) * 0.05 AS BAL_PERC
                                    
                                        From OM_TRIM_DT D
                                        JOIN ITEM_MT I ON D.SUB_DESC=I.ITEM_CODE
                                        
                                        LEFT JOIN ORDER_REQ O ON O.ORDER_NO = D.ORDER_NO AND O.SUB_DESCRIPTION=D.SUB_DESC AND I.ITEM_GROUP=O.ITEM_GROUP
                                        LEFT JOIN  po_dt PD ON D.ORDER_NO = PD.ORDER_NO AND D.SUB_DESC=PD.ITEM_CODE
                                        LEFT JOIN PO_MT PM ON PD.PO_NO = PM.PO_NO
                                        LEFT JOIN APVENDOR_MT V ON PM.VENDOR_CODE = V.VENDOR_CODE
                                        LEFT JOIN RCV_ORD_DT RD ON D.SUB_DESC = RD.ITEM_CODE AND PD.ITEM_CODE=RD.ITEM_CODE AND PD.PO_NO=RD.PO_NO AND D.ORDER_NO=RD.ORDER_NO

                                        Where  D.order_no IN ({order_no_str}) 
                                        GROUP BY I.ITEM_GROUP,D.SUB_DESC ,D.AVERAGE,D.RATE,PD.PRICE,d.UOM,O.ADJUSTED_QUANTITY  
                                        ,V.VENDOR_NAME,PM.PO_NO,PM.PO_DATE
                                        ,PD.UOM ,I.BUY_UOM, D.ORDER_NO, D.STYLE_NO, D.TRIM_SNO, O.AUTHENTICATE,O.ITEM_VERIFY_DATE
                                        ORDER BY I.ITEM_GROUP
                                """
                
                cursor.execute(sql_trims)
                trims_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
        with connection.cursor() as cursor:
            
            rights = """ select P.Perm_Code, P.Perm_Name  from GlobalPermissions G
                            Join PermissionList P on G.Menu_Code = P.Menu_Code and G.Perm_Code = P.Perm_Code 
                            and G.Perm_Type = 'Other' and P.Active = 1 and P.Deleted = 0
                            where G.Menu_Code = 'MU0154' and G.Deleted = 0 and G.User_Id = %s """
            cursor.execute(rights, (UserId,))
            rights_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            if report_data:
                sql_saved = f""" Select Mt.Trims_Status_Id, Mt.Buyer_Code, Mt.Style_No, Mt.Order_No, Dt.TRIM_SNO, Dt.Item_Group, Dt.Item_Code, 
                                    Dt.PO_Reason, Dt.Remarks from Trims_Status_Mt Mt
                                    JOIN Trims_Status_Dt Dt ON  Mt.Trims_Status_Id = Dt.Trims_Status_Id
                                    where Mt.Order_No IN ({order_no_str}) """
                                    
                cursor.execute(sql_saved)
                saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # print('saved_data : ', saved_data)
            
        # for row in report_data:
            
        #     row['PO_Pending'] = 0
        #     row['PO_Updated'] = 0
            
        #     row['trims'] = {
        #         'TRIMS & ACCESSORIES': [{
        #                 'S_No': None,
        #                 'PO_NO': None,
        #                 'PO_DATE': None,
        #                 'TRIM_SNO': None,
        #                 'ITEM_GROUP': None,
        #                 'APPROVAL_STATUS': None,
        #                 'ITEM_CODE': None,
        #                 'AVERAGE': None,
        #                 'PO_PRICE': None,
        #                 'UOM': None,
        #                 'REQ_QTY': None,
        #                 'PO_QTY': None,
        #                 'RCV_QTY': None,
        #                 'VENDOR_NAME': None,
        #                 'PO_UOM': None,
        #                 'PO_Reason': None,
        #                 'Remarks': None,
        #             }],
        #         # 'TRIMS GREIGE STATUS': [{
        #         #     'S_No': None,
        #         #     'PO_NO': None,
        #         #     'PO_DATE': None,
        #         #     'ITEM_GROUP': None,
        #         #     'GREIGE ITEM': None,
        #         #     'PROCESS': None,
        #         #     'APPROVAL_STATUS': None,
        #         #     'PROCESS ITEM': None,
        #         #     'PO_PRICE': None,
        #         #     'PO_QTY': None,
        #         #     'RCV_QTY': None,
        #         #     'VENDOR_NAME': None,
        #         #     'PO_UOM': None,
        #         #     'PO_Reason': None,
        #         #     'Remarks': None,
        #         # }]
        #     }
        
        #     trim_no = 0
            
        #     for trim in trims_data:
                
        #         for save in saved_data:
        #             # print('fdahfak')
        #             if ( 
        #                 trim.get('STYLE_NO') == save['Style_No'] 
        #                 and trim.get('ORDER_NO') == save['Order_No'] 
        #                 and trim.get('ITEM_GROUP') == save['Item_Group']
        #                 and trim.get('ITEM_CODE') == save['Item_Code']
        #                 and trim.get('TRIM_SNO') == save['TRIM_SNO']
        #             ):
                        
        #                 # trim['APPROVAL_STATUS'] = save['Approval_Status']
        #                 trim['PO_Reason'] = save['PO_Reason']
        #                 trim['Remarks'] = save['Remarks']
                        
        #         if row['STYLE_NO'] == trim['STYLE_NO'] and row['ORDER_NO'] == trim['ORDER_NO']: 
                    
        #             if trim_no == 0 :
        #                 row['trims']['TRIMS & ACCESSORIES'].clear()
                    
        #             row['PO_Pending'] += 1 if not trim.get('PO_NO') else 0
        #             row['PO_Updated'] += 1 if trim.get('PO_Reason') or trim.get('Remarks') else 0
            
        #             row['trims']['TRIMS & ACCESSORIES'].append({
        #                 'S_No' : trim_no + 1,
        #                 'PO_NO' : trim.get('PO_NO') or '',
        #                 'PO_DATE': trim['PO_DATE'].strftime('%d-%b-%y') if trim.get('PO_DATE') else '',
        #                 'TRIM_SNO' : trim.get('TRIM_SNO') or '' ,
        #                 'ITEM_GROUP' : trim.get('ITEM_GROUP') or '' ,
        #                 'APPROVAL_STATUS': f"{trim.get('AUTHENTICATE')} - {trim.get('ITEM_VERIFY_DATE').strftime('%d-%b-%y') if isinstance(trim.get('ITEM_VERIFY_DATE'), datetime) else 'Not Yet'}",
        #                 'ITEM_CODE' : trim.get('ITEM_CODE') or '' ,
        #                 'AVERAGE' : trim.get('AVERAGE') or '' ,
        #                 'PO_PRICE' : trim.get('PO_PRICE') or '' ,
        #                 'UOM' : trim.get('UOM') or '' ,
        #                 'REQ_QTY' : trim.get('REQ_QTY') or '' ,
        #                 'PO_QTY' : trim.get('PO_QTY') or '' ,
        #                 'RCV_QTY' : trim.get('RCV_QTY') or '' ,
        #                 'BAL_QTY': trim.get('BAL_QTY'),
        #                 'BAL_PERC': f"{trim.get('BAL_PERC')} %",
        #                 'VENDOR_NAME' : trim.get('VENDOR_NAME') or '' ,
        #                 'PO_UOM' : trim.get('PO_UOM') or '' ,
        #                 'PO_Reason' : trim.get('PO_Reason') or '',
        #                 'Remarks' : trim.get('Remarks') or '',
        #             })
        #             trim_no += 1
                    
                    
        #     # greige_no = 0
        #     # for greige in greige_trims_data:
        #     #     if row['STYLE_NO'] == greige['STYLE_NO'] and row['ORDER_NO'] == greige['ORDER_NO']:
        #     #         if greige_no == 0:
        #     #             row['trims']['TRIMS GREIGE STATUS'].clear()
                    
        #     #         row['trims']['TRIMS GREIGE STATUS'].append({
        #     #             'S_No' : greige_no + 1,
        #     #             'PO_NO' : greige.get('PO_NO') or '',
        #     #             'PO_DATE': greige['PO_DATE'].strftime('%d-%b-%y') if greige.get('PO_DATE') else '',
        #     #             'ITEM_GROUP' : greige.get('ITEM_GROUP') or '',
        #     #             'GREIGE ITEM' : greige.get('GREIGE_ITEM') or '',
        #     #             'PROCESS' : greige.get('PROCESS') or '',
        #     #             'APPROVAL_STATUS' : greige.get('APPROVAL_STATUS') or '',
        #     #             'PROCESS ITEM' : greige.get('PROCESS_ITEM') or '',
        #     #             'PO_PRICE' : greige.get('PO_PRICE') or '',
        #     #             'PO_QTY' : greige.get('PO_QTY') or '',
        #     #             'RCV_QTY' : greige.get('RCV_QTY') or '',
        #     #             'VENDOR_NAME' : greige.get('VENDOR_NAME') or '',
        #     #             'PO_UOM' : greige.get('PO_UOM') or '',
        #     #             'PO_Reason' : greige.get('PO_Reason') or '',
        #     #             'Remarks' : greige.get('Remarks') or '',
        #     #         })
        #     #         greige_no += 1
        
        
        key_order = [
            'S_No', 'PO_NO', 'PO_DATE', 'TRIM_SNO', 'ITEM_GROUP',
            'APPROVAL_STATUS', 'ITEM_CODE', 'AVERAGE', 'PO_PRICE', 'UOM',
            'REQ_QTY', 'PO_QTY', 'RCV_QTY', 'BAL_QTY', 'BAL_PERC',
            'VENDOR_NAME', 'PO_UOM', 'PO_Reason', 'Remarks'
        ]

        if report_data:

            df_report = pd.DataFrame(report_data)
            df_trims = pd.DataFrame(trims_data)
            df_saved = pd.DataFrame(saved_data)

            # Normalize saved_data column names
            df_saved = df_saved.rename(columns={
                'Style_No': 'STYLE_NO',
                'Order_No': 'ORDER_NO',
                'Item_Group': 'ITEM_GROUP',
                'Item_Code': 'ITEM_CODE',
                'TRIM_SNO': 'TRIM_SNO',
                'PO_Reason': 'PO_Reason_saved',
                'Remarks': 'Remarks_saved',
            })

            merge_cols = ['STYLE_NO', 'ORDER_NO', 'ITEM_GROUP', 'ITEM_CODE', 'TRIM_SNO']

            # Merge saved fields into trims
            if not df_saved.empty:
                df_trims = df_trims.merge(
                    df_saved[merge_cols + ['PO_Reason_saved', 'Remarks_saved']],
                    how='left',
                    on=merge_cols
                )

            # Ensure 'PO_Reason' and 'Remarks' exist before applying logic
            for col in ['PO_Reason', 'Remarks']:
                saved_col = f'{col}_saved'
                if saved_col in df_trims.columns:
                    # If base col not present, create it
                    if col not in df_trims.columns:
                        df_trims[col] = None
                    df_trims[col] = df_trims[saved_col].combine_first(df_trims[col])
                    df_trims.drop(columns=[saved_col], inplace=True)
                elif col not in df_trims.columns:
                    # Still ensure the base col exists even if no saved column
                    df_trims[col] = None

            # Ensure safe columns for date formatting and flags
            if not df_trims.empty:
                df_trims['PO_DATE'] = pd.to_datetime(df_trims.get('PO_DATE'), errors='coerce')
                df_trims['PO_DATE_STR'] = df_trims['PO_DATE'].dt.strftime('%d-%b-%y').fillna('')
                df_trims['ITEM_VERIFY_DATE'] = pd.to_datetime(df_trims.get('ITEM_VERIFY_DATE'), errors='coerce')

                df_trims['APPROVAL_STATUS'] = df_trims.apply(
                    lambda row: f"{row.get('AUTHENTICATE', '')} - {row['ITEM_VERIFY_DATE'].strftime('%d-%b-%y') if pd.notnull(row['ITEM_VERIFY_DATE']) else 'Not Yet'}",
                    axis=1
                )

                df_trims['BAL_PERC'] = df_trims['BAL_PERC'].apply(lambda x: f"{x} %" if pd.notnull(x) else '')

                df_trims['PO_Pending_Flag'] = df_trims['PO_NO'].isna() | (df_trims['PO_NO'] == '')
                df_trims['PO_Updated_Flag'] = df_trims['PO_Reason'].notna() | df_trims['Remarks'].notna()

                df_trims['PO_DATE'] = df_trims['PO_DATE_STR']
                df_trims['S_No'] = df_trims.groupby(['STYLE_NO', 'ORDER_NO']).cumcount() + 1

                # Reorder and filter columns safely
                df_trims = df_trims.reindex(columns=[
                    'STYLE_NO', 'ORDER_NO', 'S_No', 'PO_NO', 'PO_DATE', 'TRIM_SNO', 'ITEM_GROUP',
                    'APPROVAL_STATUS', 'ITEM_CODE', 'AVERAGE', 'PO_PRICE', 'UOM',
                    'REQ_QTY', 'PO_QTY', 'RCV_QTY', 'BAL_QTY', 'BAL_PERC',
                    'VENDOR_NAME', 'PO_UOM', 'PO_Reason', 'Remarks',
                    'PO_Pending_Flag', 'PO_Updated_Flag'
                ], fill_value='')

                # Group trims into ordered dicts
                def group_trims(grp):
                    records = []
                    for _, row in grp.iterrows():
                        record = OrderedDict()
                        for key in key_order:
                            val = row.get(key, '')
                            if pd.isna(val):
                                val = ''
                            record[key] = val
                        records.append(record)
                    return records

                df_grouped = df_trims.groupby(['STYLE_NO', 'ORDER_NO'])
                df_trims_grouped = df_grouped.apply(group_trims).reset_index(name='TRIMS_ACCESSORIES')

                po_flags_df = df_trims.groupby(['STYLE_NO', 'ORDER_NO'])[['PO_Pending_Flag', 'PO_Updated_Flag']].sum().reset_index()
                po_flags_df = po_flags_df.rename(columns={
                    'PO_Pending_Flag': 'PO_Pending',
                    'PO_Updated_Flag': 'PO_Updated'
                })

            else:
                # Create empty DataFrames to prevent merge issues
                df_trims_grouped = pd.DataFrame(columns=['STYLE_NO', 'ORDER_NO', 'TRIMS_ACCESSORIES'])
                po_flags_df = pd.DataFrame(columns=['STYLE_NO', 'ORDER_NO', 'PO_Pending', 'PO_Updated'])

            # Merge into report
            df_report = df_report.merge(df_trims_grouped, how='left', on=['STYLE_NO', 'ORDER_NO'])
            df_report = df_report.merge(po_flags_df, how='left', on=['STYLE_NO', 'ORDER_NO'])

            # Default values if empty
            df_report['TRIMS_ACCESSORIES'] = df_report['TRIMS_ACCESSORIES'].apply(
                lambda x: x if isinstance(x, list) else [OrderedDict((k, '') for k in key_order)]
            )
            df_report['PO_Pending'] = df_report['PO_Pending'].fillna(0).astype(int)
            df_report['PO_Updated'] = df_report['PO_Updated'].fillna(0).astype(int)

            # Wrap under 'trims'
            df_report['trims'] = df_report.apply(
                lambda r: {'TRIMS & ACCESSORIES': r['TRIMS_ACCESSORIES']}, axis=1
            )

            # Final output
            report_data = df_report.drop(columns=['TRIMS_ACCESSORIES']).to_dict('records')

        total_rows = len(report_data)
        search_indices = list(range(4))
        
        context = {
            'base_rights': request.base_rights,
            'main_buttons': True,
            'total_rows': total_rows,
            'current_date': current_date,
            'search_indices' : search_indices,
            'from_date': from_date,
            'to_date': to_date,
            'dropdown_buyer': dropdown_buyer,
            'report_data': report_data,
            'rights_data': rights_data
        }
        
        return render(request, 'stylewise_trims_status.html',context)
    
    def post(self, request):
        
        Entry_by = request.session.get('userid')
        Entry_On = datetime.now()
        
        buyer_code = request.GET.get('buyer_code')
        row_count = request.POST.get('row_count') or 0
        
        saved_flag = False
        
        with connection.cursor() as cursor:
            
            for i in range(int(row_count)):
                
                Style_No = request.POST.get(f'Style_No_{i+1}')
                Order_No = request.POST.get(f'Order_No_{i+1}')
                
                inner_rows = request.POST.get(f'inner_rows_{i+1}') or 0

                for j in range (int(inner_rows)):
                    
                    trim_sno = request.POST.get(f'trim_sno_{i+1}_{j+1}')
                    item_group = request.POST.get(f'item_group_{i+1}_{j+1}')
                    item_code = request.POST.get(f'item_code_{i+1}_{j+1}')
                    
                    approval_status = request.POST.get(f'approval_status_{i+1}_{j+1}')
                    approval_date = request.POST.get(f'approval_date_{i+1}_{j+1}') or None
                    po_reason = request.POST.get(f'po_reason_{i+1}_{j+1}')
                    remarks = request.POST.get(f'remarks_{i+1}_{j+1}')
                    
                    if approval_status or po_reason or remarks or approval_date:
                        
                        get_id = """ Select ISNULL(MAX(Trims_Status_Id) + 1, 1) AS Trims_Status_Id from Trims_Status_Mt """
                        cursor.execute(get_id)
                        trims_status_id = cursor.fetchone()[0]
                        
                        sql_mt = """
                            IF NOT EXISTS (
                                SELECT 1 FROM Trims_Status_Mt 
                                WHERE Buyer_Code = %s AND Style_No = %s AND Order_No = %s
                            )
                            BEGIN
                                INSERT INTO Trims_Status_Mt (
                                    Trims_Status_Id, Buyer_Code, Style_No, Order_No, Entry_On, Entry_By
                                ) VALUES (%s, %s, %s, %s, %s, %s)
                            END
                        """

                        cursor.execute(sql_mt, (
                            buyer_code, Style_No, Order_No,
                            trims_status_id, buyer_code, Style_No, Order_No, Entry_On, Entry_by
                        ))

                        saved_flag = True
                        
                        saved_id = """ Select Trims_Status_Id from Trims_Status_Mt Where Buyer_Code = %s and Style_No = %s and Order_No = %s """
                        cursor.execute(saved_id, (buyer_code, Style_No, Order_No))
                        trims_status_id = cursor.fetchone()[0]
                        
                        sql_dt = """ 
                                    IF NOT EXISTS (
                                        SELECT 1 FROM Trims_Status_Dt 
                                        WHERE Trims_Status_Id = %s AND TRIM_SNO = %s AND Item_Group = %s AND Item_Code = %s
                                    )
                                    BEGIN 
                                        INSERT INTO Trims_Status_Dt ( 
                                            Trims_Status_Id, TRIM_SNO, Item_Group, Item_Code, Approval_Status, Approval_Date, PO_Reason, Remarks, Entry_On, Entry_By
                                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                    END
                                    ELSE 
                                    BEGIN
                                        UPDATE Trims_Status_Dt
                                        SET Approval_Status = %s, Approval_Date = %s, PO_Reason = %s, Remarks = %s, Entry_On = %s, Entry_By = %s
                                        WHERE Trims_Status_Id = %s AND TRIM_SNO = %s AND Item_Group = %s AND Item_Code = %s
                                        AND (
                                            ISNULL(PO_Reason, '') != ISNULL(%s, '') OR
                                            ISNULL(Remarks, '') != ISNULL(%s, '')
                                        )
                                    END
                                """
                        params = [
                            trims_status_id, trim_sno, item_group, item_code,
                            trims_status_id, trim_sno, item_group, item_code,
                            approval_status, approval_date, po_reason, remarks, Entry_On, Entry_by,
                            approval_status, approval_date, po_reason, remarks, Entry_On, Entry_by,
                            trims_status_id, trim_sno, item_group, item_code,
                            po_reason, remarks
                        ]

                        cursor.execute(sql_dt, params)
                        
                        saved_flag = True
                        
        if saved_flag:
            messages.success(request, 'Data has been Saved Successfully')

        return redirect(request.get_full_path())