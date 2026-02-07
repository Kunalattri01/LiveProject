from django.views import View
from django.shortcuts import render, redirect
from Database.models import *
from django.db.models import F
from django.db import connection, connections, transaction
from django.http import JsonResponse
import pandas as pd
from datetime import date, datetime
from django.contrib import messages

class CostingFormView(View):
    
    current_date = date.today()
    
    def get(self, request):
        
        entry_by = request.session.get('userid')
        costing_no = request.GET.get('costing_no')
        
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
                            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
                            
        drodown_season = Season_Mt.objects.filter(active = True).values('code_id','season_name').order_by('season_name')
        
        # accordion title         
        description_data = ['SHELL', 'LINING', 'EXTRA_PROCESS', 'CUTTING', 'FABRICATION', 'FINISHING', 'GENERAL','PACKING','CMT','LOGISTICS', 'Add_Ons']
        
        # shell/lining Columns title
        shell_lining = [ 'Fabric', 'Width', 'EMB', 'Wastage', 'Dyeing', 'Average', 'Remarks', 'Amount', 'Curr_Amount']
        
        
        with connection.cursor() as cursor:
            
            # ----------------------- [ dropdown Costing No ] --------------------
            sql_costing = """ SELECT Costing_No FROM Style_Costing_Mt Where Entry_By = %s and Is_Approved = 0 """
            cursor.execute(sql_costing,(entry_by, ))
            dropdown_costing = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # ----------------------- [ dropdown Costing No ] --------------------
            sql_subgrp_1 = """ Select DISTINCT Item_SubGrp as ITEM_SUBGROUP from Style_Costing_Dt """
            cursor.execute(sql_subgrp_1)
            Saved_SubGrp = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # ----------------------- [ dropdown for UOM ] -----------------------
            sql_uom = """ SELECT Id, UOM FROM UOM ORDER BY UOM """
            cursor.execute(sql_uom)
            dropdown_uom = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
        
            # ----------------------- [ dropdown for costing_processes ] -----------------------
            sql_1 = """ SELECT SEQ_NO, CATEGORY, VALUE FROM COSTING_PROCESS_MT WHERE ACTIVE = 1 ORDER BY SEQ_NO """
            cursor.execute(sql_1)
            dropdown_process = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
        
            # ----------------------- [ Get Saved Record ] -----------------------
            sql_fetch = """ SELECT Mt.Code_Id, Mt.Costing_Date, Mt.Buyer_Code, Mt.Style_No, Mt.Season_Code, Mt.Shipment_Mode, Mt.Description,
                                Mt.Packing_Type, Mt.SAM, Mt.Remarks, Mt.Sub_Total, Mt.Margin_Perc, Mt.Commission_Perc, Mt.Fin_Costing, Mt.Final_Selling_Price, Mt.SP_INR, Mt.SP_CURR, Mt.COSTING_COUNT, Mt.Costing_Type, Mt.Qty, 
                                Dt.Item_Head, Dt.Item_SubGrp, Dt.Description as Descs, Dt.UOM, Dt.Avg_Pcs, Dt.Rate, Dt.Shrinkage, Dt.Width, Dt.Wastage, Dt.Amount, Dt.Current_Amt, Dt.Item_Code, Dt.Remarks as Dt_Remarks, Dt.Emb_Rate, Dt.Dyeing_Rate
                                FROM Style_Costing_Mt Mt
                                JOIN Style_Costing_Dt Dt on Mt.Code_Id = Dt.Code_Id
                                WHERE Mt.Costing_No = %s and Mt.Is_Approved = 0 """
            cursor.execute(sql_fetch, (costing_no, ))
            saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
        # ------------------------------- [ Data formatting ] ---------------------------
        result = []

        for row in saved_data:
            item_head = row['Item_Head']
            matched_entry = None

            # Find if Buyer_Code and Style_No already exist
            for val in result:
                if row['Buyer_Code'] == val['Buyer_Code'] and row['Style_No'] == val['Style_No']:
                    matched_entry = val
                    break

            if matched_entry:
                # If "Details" dict doesn’t have this item_head yet, initialize it
                if item_head not in matched_entry['Details']:
                    matched_entry['Details'][item_head] = []

                # Append the current detail to the correct item_head list
                matched_entry['Details'][item_head].append({
                    'Item_Head': row['Item_Head'],
                    'Item_SubGrp': row['Item_SubGrp'],
                    'Descs': row['Descs'],
                    'UOM': row['UOM'],
                    'Avg_Pcs': row['Avg_Pcs'],
                    'Rate': row['Rate'],
                    'Emb_Rate': row['Emb_Rate'],
                    'Dyeing_Rate': row['Dyeing_Rate'],
                    'Shrinkage': row['Shrinkage'],
                    'Width': row['Width'],
                    'Wastage': row['Wastage'],
                    'Item_Code': row['Item_Code'],
                    'Amount': row['Amount'],
                    'Current_Amt': row['Current_Amt'],
                    'Dt_Remarks': row['Dt_Remarks'],
                })
            else:
                # Create a new entry for this Buyer_Code + Style_No
                result.append({
                    'Costing_Date': row['Costing_Date'],
                    'Buyer_Code': row['Buyer_Code'],
                    'Style_No': row['Style_No'],
                    'Costing_Type': row['Costing_Type'],
                    'Description': row['Description'],
                    'Season_Code': row['Season_Code'],
                    'Shipment_Mode': row['Shipment_Mode'],
                    'Packing_Type': row['Packing_Type'],
                    'SAM': row['SAM'],
                    'Remarks': row['Remarks'],
                    'Sub_Total': row['Sub_Total'],
                    'Margin_Perc': row['Margin_Perc'],
                    'Commission_Perc': row['Commission_Perc'],
                    'Fin_Costing': row['Fin_Costing'],
                    'SP_INR': row['SP_INR'],
                    'SP_CURR': row['SP_CURR'],
                    'SP_Round': row['Final_Selling_Price'],
                    'Qty': row['Qty'],
                    'Details': {
                        item_head: [{
                            'Item_Head': row['Item_Head'],
                            'Item_SubGrp': row['Item_SubGrp'],
                            'Descs': row['Descs'],
                            'UOM': row['UOM'],
                            'Avg_Pcs': row['Avg_Pcs'],
                            'Rate': row['Rate'],
                            'Emb_Rate': row['Emb_Rate'],
                            'Dyeing_Rate': row['Dyeing_Rate'],
                            'Shrinkage': row['Shrinkage'],
                            'Width': row['Width'],
                            'Wastage': row['Wastage'],
                            'Item_Code': row['Item_Code'],
                            'Amount': row['Amount'],
                            'Current_Amt': row['Current_Amt'],
                            'Dt_Remarks': row['Dt_Remarks'],
                        }]
                    }
                })
                
        
        with connections['ORACLE'].cursor() as cursor:
            
            # ----------------------- [ dropdown for fabric ] -----------------------
            sql_subgrp_2 = """ SELECT DISTINCT ITEM_GROUP, ITEM_SUBGROUP FROM ITEM_MT WHERE ITEM_GROUP = 'FABRIC' ORDER BY ITEM_GROUP, ITEM_SUBGROUP """
            cursor.execute(sql_subgrp_2)
            Oracle_SubGrp = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]            
            
        
        # -------------------------- [ for merging to saved and fetch ITEM_SUBGROUP ] ----------------------
        if Oracle_SubGrp:
            
            df_Oracle_SubGrp = pd.DataFrame(Oracle_SubGrp)

            if Saved_SubGrp:
                df_Saved_SubGrp = pd.DataFrame(Saved_SubGrp)

                # Find rows in Saved_SubGrp that are NOT in Oracle_SubGrp based on ITEM_SUBGROUP
                missing_rows = df_Saved_SubGrp[~df_Saved_SubGrp['ITEM_SUBGROUP'].isin(df_Oracle_SubGrp['ITEM_SUBGROUP'])]

                # Append the missing rows to Oracle_SubGrp
                df_Oracle_SubGrp = pd.concat([df_Oracle_SubGrp, missing_rows], ignore_index=True)

            dropdown_subGrp = df_Oracle_SubGrp.to_dict(orient='records')
            
            
        # ------------ [ AJAX CALL ] -----------------------   
        if call := request.GET.get('call'):
            # ------------ [ To Show the Style_No, Currency_Code, Conversion rate ] ----------------------- 
            if call == 'get_style':
                buyer = request.GET.get('buyer')
                
                if buyer:
                    
                    style = Design.objects.filter(buyer_code__app_buyer_code = buyer).values('style_no')
                    currency_code = Buyer_Mt.objects.filter(app_buyer_code = buyer).values('currency_code').first()
                    
                    currency_code = currency_code['currency_code']
                    # ----------------------- [ dropdown Currency data ] -----------------------
                    with connections['ORACLE'].cursor() as cursor:
                        
                        sql_currency = """ SELECT conversion_rate FROM currency_conversion_mt
                                                WHERE TRIM(UPPER(month)) = TRIM(TO_CHAR(SYSDATE, 'MONTH')) 
                                                AND YEAR = TO_CHAR(sysdate, 'YYYY') AND CURRENCY_CODE = %s """
                                                
                        cursor.execute(sql_currency, (currency_code,))
                        Currency_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]            
                    
                    CONVERSION_RATE = Currency_data[0]['CONVERSION_RATE'] if Currency_data else 0
                    
                    context = { 'currency_code' : currency_code, 'CONVERSION_RATE': CONVERSION_RATE, 'style' : list(style) }
                    
                    return JsonResponse(context, safe=False)
                
            # ------------ [ To Show the Saved data fill ] -----------------------                
            elif call == 'fetch_record':
                
                context = { 'result' : result, 'description_data' : description_data }
                return JsonResponse(context, safe=False)
            
            # ----------------------- [ dropdown for fabric ] -----------------------
            elif call == 'get_itemCode':
                sub_grp = request.GET.get('sub_grp')
                
                if sub_grp:
                    
                    with connections['ORACLE'].cursor() as cursor:
            
                        sql_item_1 = """ SELECT DISTINCT ITEM_CODE, ITEM_SUBGROUP FROM ITEM_MT WHERE ITEM_GROUP = 'FABRIC' and ITEM_SUBGROUP = %s ORDER BY ITEM_GROUP, ITEM_SUBGROUP """
                        cursor.execute(sql_item_1,(sub_grp, ))
                        Oracle_ItemCode = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]    
                        
                    with connection.cursor() as cursor:
                        
                        sql_item_2 = """ Select DISTINCT Item_Code as ITEM_CODE, Item_SubGrp as ITEM_SUBGROUP 
                                                from Style_Costing_Dt where Item_SubGrp = %s """
                        cursor.execute(sql_item_2,(sub_grp, ))
                        Saved_ItemCode = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        

                    # Initialize empty DataFrame to avoid None issues
                    df_Oracle_ItemCode = pd.DataFrame(Oracle_ItemCode) if Oracle_ItemCode else pd.DataFrame(columns=['ITEM_CODE'])
                    df_Saved_ItemCode = pd.DataFrame(Saved_ItemCode) if Saved_ItemCode else pd.DataFrame(columns=['ITEM_CODE'])

                    # Find rows in Saved_ItemCode that are NOT in Oracle_ItemCode
                    if not df_Saved_ItemCode.empty:
                        missing_rows = df_Saved_ItemCode[~df_Saved_ItemCode['ITEM_CODE'].isin(df_Oracle_ItemCode['ITEM_CODE'])]
                        # Append missing rows
                        df_Oracle_ItemCode = pd.concat([df_Oracle_ItemCode, missing_rows], ignore_index=True)

                    # Convert to list of dicts for dropdown
                    dropdown_ItemCode = df_Oracle_ItemCode.to_dict(orient='records')
                    
                    
                    return JsonResponse(dropdown_ItemCode, safe=False)
                        
            # ----------------------- [ Show the fabric rate history ] -----------------------
            elif call == 'item_preview':
                
                qty = request.GET.get('qty')
                inputVal = request.GET.get('inputVal')
                
                if qty and inputVal:
                    
                    with connections['ORACLE'].cursor() as cursor:
                        
                        sql_dtl = """ select m.po_no, TO_CHAR(m.po_date, 'DD-Mon-RR') AS po_date, NVL(m.process, '') as process, v.vendor_name, d.style_no, d.order_no, d.item_code,d.price, d.quantity,     
                                            CASE 
                                                WHEN i.is_raw = 'P' THEN 'PROCESS' 
                                                ELSE 'GREIGE' 
                                            END AS fabric_type
                                            from po_mt m, po_dt d, apvendor_mt v, ITEM_MT I
                                            where m.vendor_code = v.vendor_code and m.po_no = d.po_no and D.ITEM_CODE = I.ITEM_CODE AND I.ITEM_GROUP = 'FABRIC' 
                                            and i.item_subgroup = %s
                                            AND m.po_date >= ADD_MONTHS(TRUNC(SYSDATE), -24) """
                                            
                        cursor.execute(sql_dtl,(inputVal, ))
                        item_dtls = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]    
                        
                        return JsonResponse(item_dtls, safe = False)
                    
                    
            # ----------------------- [ Show the fabric rate history as Per Meterage ] -----------------------
            elif call == 'item_preview_meterage':
                
                selected_grp = request.GET.get('selected_grp')
                fab_mtr = request.GET.get('fab_mtr')
                
                fab_mtr_list = fab_mtr.split(',')
                
                if selected_grp and fab_mtr:
                    
                    with connections['ORACLE'].cursor() as cursor:
                        
                        
                        sql_dtl = """ select m.po_no, TO_CHAR(m.po_date, 'DD-Mon-RR') AS po_date, NVL(m.process, '') as process, v.vendor_name, d.style_no, d.order_no, d.item_code,d.price, d.quantity,     
                                            CASE 
                                                WHEN i.is_raw = 'P' THEN 'PROCESS' 
                                                ELSE 'GREIGE' 
                                            END AS fabric_type
                                            from po_mt m, po_dt d, apvendor_mt v, ITEM_MT I
                                            where m.vendor_code = v.vendor_code and m.po_no = d.po_no and D.ITEM_CODE = I.ITEM_CODE AND I.ITEM_GROUP = 'FABRIC' 
                                            and i.item_subgroup = %s
                                            AND m.po_date >= ADD_MONTHS(TRUNC(SYSDATE), -24)
                                            AND d.quantity BETWEEN %s and %s """
                                            
                        cursor.execute(sql_dtl,(selected_grp, fab_mtr_list[0], fab_mtr_list[1]))
                        item_dtls = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]    
                        
                        return JsonResponse(item_dtls, safe = False)
                   
        modal_indices = list(range(11))   # to show the search input in modal
        column_indices = list(range(3))   # To Generate the multiple fabric in shell/lining
                 
        context = {
            'base_rights': request.base_rights,
            'dropdown_costing': dropdown_costing,
            'dropdown_buyer': dropdown_buyer,
            'drodown_season': drodown_season,
            'current_date' : self.current_date,
            'description_data' : description_data,
            'dropdown_subGrp' : dropdown_subGrp,
            'dropdown_uom' : dropdown_uom,
            'dropdown_process' : dropdown_process,
            'modal_indices' : modal_indices,
            'column_indices' : column_indices,
            'shell_lining' : shell_lining,
            'accordion_count' : len(description_data),
        }

        return render(request, "costing_form.html", context)
    
    def post(self, request):
        
        costing_date = date.today()
        entry_on = datetime.now()
        entry_by = request.session.get('userid')
        
        column_indices = 3
        
        accordion_count = request.POST.get('accordion_count')
        
        buyer_code = request.POST.get('buyer_code')
        style_no = request.POST.get('style_no')
        costing_type = request.POST.get('costing_type')
        description = request.POST.get('description')
        season = request.POST.get('season')
        ship_mode = request.POST.get('ship_mode')
        packing_type = request.POST.get('packing_type')
        sam = request.POST.get('sam') or None
        qty = request.POST.get('qty') or None
        remarks = request.POST.get('remarks')
        
        currency_code = request.POST.get('currency_code')
        conversion_rate = request.POST.get('conversion_rate')
        
        sub_total = request.POST.get('sub_total') or None
        # sub_total = 0
        # sp_inr = 0
        # sp_curr = 0
        
        margin_perc = request.POST.get('margin_perc') or None
        comission_perc = request.POST.get('comission_perc') or None
        fin_costing = request.POST.get('fin_costing') or None
        sp_round = request.POST.get('sp_round') or None
        
        sp_inr = request.POST.get('sp_inr') or None
        sp_curr = request.POST.get('sp_curr') or None
        
        is_saved = False

        try:
            
            with transaction.atomic():
                with connection.cursor() as cursor:
                    
                    # ------------------------ Code_Id ---------------------------
                    sql_mt = """ Select ISNULL(MAX(Code_Id) + 1, 1) AS Code_Id from Style_Costing_Mt """
                    cursor.execute(sql_mt)
                    Code_Id = cursor.fetchone()
                    
                    Code_Id = Code_Id[0]
                    
                    # ------------------------ COSTING_COUNT FOR SELECTED STYLE ---------------------------
                    sql_count = """ Select ISNULL(MAX(COSTING_COUNT) + 1, 1) AS COSTING_COUNT 
                                        From Style_Costing_Mt WHERE Buyer_Code = %s AND Style_No = %s """
                    cursor.execute(sql_count, (buyer_code, style_no))
                    costing_count = cursor.fetchone()
                    
                    costing_count = costing_count[0]
                    
                    Costing_No = f'COG/{style_no}/{costing_count}'
                        
                        
                    sql_insert_mt = """ INSERT INTO Style_Costing_Mt (Code_Id, Costing_No, Costing_Date, Costing_Type, Buyer_Code, Style_No, Season_Code, Shipment_Mode, Description, 
                                            Packing_Type, SAM, Remarks, Sub_Total, Margin_Perc, Commission_Perc, Fin_Costing, 
                                            Final_Selling_Price, Entry_By, Entry_On, SP_INR, SP_CURR, COSTING_COUNT, Qty, Currency_Code, Conversion_Rate) 
                                        VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                    
                    cursor.execute(sql_insert_mt, (Code_Id, Costing_No, costing_date, costing_type, buyer_code, style_no, season, ship_mode, description, 
                                                packing_type, sam, remarks, sub_total, margin_perc, comission_perc, fin_costing,
                                                sp_round, entry_by, entry_on, sp_inr, sp_curr, costing_count, qty, currency_code, conversion_rate))
                    
                    for i in range(1, int(accordion_count) + 1):
                        
                        rows_count = request.POST.get(f'rows_count_{i}') # each table rows 
                        item_head = request.POST.get(f'item_head_{i}') # each title
                        
                        if item_head != 'SHELL' and item_head != 'LINING':
                        
                            for j in range(1, int(rows_count) + 1):
                                
                                sub_grp = request.POST.get(f'sub_grp_{i}_{j}')
                                item_code = request.POST.get(f'item_code_{i}_{j}', '')
                                process = request.POST.get(f'process_{i}_{j}', '')
                                
                                desc = request.POST.get(f'desc_{i}_{j}')
                                uom = request.POST.get(f'uom_{i}_{j}')
                                avg = request.POST.get(f'avg_{i}_{j}') or None
                                rate = request.POST.get(f'rate_{i}_{j}') or None
                                shrinkage = request.POST.get(f'shrinkage_{i}_{j}') or None
                                break_up = request.POST.get(f'break_up_{i}_{j}') or None
                                width = request.POST.get(f'width_{i}_{j}') or None
                                wastage = request.POST.get(f'wastage_{i}_{j}') or None
                                amt = request.POST.get(f'amt_{i}_{j}') or None
                                curr_amt = request.POST.get(f'curr_amt_{i}_{j}') or None
                                gross_avg = request.POST.get(f'gross_avg_{i}_{j}') or None
                                
                                dt_remarks = request.POST.get(f'remarks_{i}_{j}')
                                
                                if desc:
                                    
                                    # sub_total += float(amt)
                                    # sp_curr = sub_total / 119.20 # here show the rate
                                    # sp_inr = sub_total + (sub_total * float(margin_perc)) / 100
                                    
                                    sql_insert_dt = """ INSERT INTO Style_Costing_dt (Code_Id, Costing_No, Item_Head, Item_SubGrp, Description, UOM, Avg_Pcs, Rate, 
                                                            Shrinkage, Break_Up, Width, Wastage, Amount, Current_Amt,
                                                            Gross_Avg, Entry_By, Entry_On, Item_Code, Remarks) 
                                                            Values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                                                            
                                    cursor.execute(sql_insert_dt, (Code_Id, Costing_No, item_head, sub_grp, desc, uom, avg, rate, 
                                                                    shrinkage, break_up, width, wastage, amt, curr_amt,
                                                                    gross_avg, entry_by, entry_on, item_code, dt_remarks))
                                    
                        elif item_head == 'SHELL' or item_head == 'LINING':
                            
                            for j in range(column_indices):
                            
                                sub_grp = request.POST.get(f'fabric_sub_grp_{i}_{j}')
                                item_code = request.POST.get(f'fabric_item_code_{i}_{j}', '')
                                # uom = None
                                avg = request.POST.get(f'average_rate_{i}_{j}') or None
                                rate = request.POST.get(f'fabric_rate_{i}_{j}') or None
                                shrinkage = None
                                break_up = None
                                width = request.POST.get(f'width_rate_{i}_{j}') or None
                                wastage = request.POST.get(f'wastage_rate_{i}_{j}') or None
                                amt = request.POST.get(f'amount_rate_{i}_{j}') or None
                                curr_amt = request.POST.get(f'curr_amount_rate_{i}_{j}') or None
                                gross_avg = None
                                
                                emb_rate = request.POST.get(f'emb_rate_{i}_{j}') or None
                                dyeing_rate = request.POST.get(f'dyeing_rate_{i}_{j}') or None
                                remarks_rate = request.POST.get(f'remarks_rate_{i}_{j}')
                                
                                emb_sub_grp = request.POST.get(f'emb_sub_grp_{i}_{j}')
                                
                                if sub_grp:
                                    sql_insert_dt = """ INSERT INTO Style_Costing_dt (Code_Id, Costing_No, Item_Head, Item_SubGrp, Avg_Pcs, Rate, 
                                                                Width, Wastage, Amount, Current_Amt,
                                                                Entry_By, Entry_On, Item_Code, Emb_Rate, Dyeing_Rate, Remarks, Description) 
                                                                Values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                        
                                    cursor.execute(sql_insert_dt, (Code_Id, Costing_No, item_head, sub_grp, avg, rate,
                                                                    width, wastage, amt, curr_amt,
                                                                    entry_by, entry_on, item_code, emb_rate, dyeing_rate, remarks_rate, emb_sub_grp))
                                
                    # ------------- [ Update Mt Fields here ] -----------------------------
                    update_mt = """ Update Style_Costing_Mt Set Sub_Total = %s, SP_INR = %s, SP_CURR = %s where Costing_No = %s """
                    cursor.execute(update_mt, (sub_total, sp_inr, sp_curr, Costing_No))
                    
                    is_saved = True     
                            
        except Exception as e:
            messages.warning(request, 'Unable to insert the data')              

        if is_saved:
            messages.success(request, 'Data has been saved Successfully')
                                
        
        return redirect(request.get_full_path())