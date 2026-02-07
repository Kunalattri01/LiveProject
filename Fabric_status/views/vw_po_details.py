from django.views import View
from django.db import connections
from django.shortcuts import render, redirect
from datetime import datetime

class PODetailsView(View):
    
    def get(self,request):
        
        today = datetime.today()
        
        if today.month < 4:
            start_year = today.year - 1
        else:
            start_year = today.year

        from_date = request.GET.get('from_date') or datetime(start_year, 4, 1).date()
        to_date = request.GET.get("to_date") or datetime.now().date()
        vendor_code = request.GET.get("vendor") or ''
        po_type = request.GET.get("po_type") or ''
        
        po_type_list = po_type.split(',')
        po_type_str = ",".join([f"'{p}'" for p in po_type_list])
        
        vendor_code_list = vendor_code.split(',')
        vendor_code_str = ",".join([f"'{p}'" for p in vendor_code_list])
        
        item_subgrp = request.GET.get("item_subgrp") or ''
        item_subgrp_list  = item_subgrp.split(',')
        
        special_mappings = {
            "20S SHEETING": "20,S SHEETING",
            "30S SHEETING": "30,S SHEETING",
            "60S CAMBRIC": "60,S CAMBRIC",
            "60S MODAL DOBBY MD-1": "60,S MODAL DOBBY MD-1",
        }
  
        # Normalize / map special cases
        normalized_list = []

        for item in item_subgrp_list:
            item_clean = item.strip()
            # Replace known alias with correct value
            corrected = special_mappings.get(item_clean, item_clean)
            normalized_list.append(corrected)
        
        # Build SQL string
        item_subgrp_str = ",".join([f"'{p}'" for p in normalized_list])
        
        with connections["ORACLE"].cursor() as cursor:
            
            sql_vendor = f"""SELECT VENDOR_CODE,VENDOR_NAME FROM APVENDOR_MT  where vendor_type in('F', 'J', 'R') ORDER BY 2 """
            cursor.execute(sql_vendor)
            dropdown_vendors = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_vendor = f"""SELECT DISTINCT ITEM_GROUP, REPLACE(ITEM_SUBGROUP, ',', '') as ITEM_SUBGROUP FROM ITEM_MT WHERE ITEM_GROUP = 'FABRIC' ORDER BY ITEM_SUBGROUP """
            cursor.execute(sql_vendor)
            dropdown_Qlty = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_report = f""" select m.po_date, m.inh_duedate, m.po_no, m.vendor_code, V.VENDOR_NAME,  
                                d.style_no, d.order_no, i.ITEM_GROUP, D.ITEM_SUBGROUP, d.item_code, D.UOM, d.quantity   
                                ,d.price  
                                ,DECODE(M.PO_TYPE, 'P', 'PROCESS PO', 'G', 'GREIGE PO', 'O', 'GENERAL PO', 'A', 'ACCESSORY PO') AS PO_TYPE    
                                ,m.user_name, m.verify, m.print_status, M.PRICE_VERIFY, m.price_verify_by ,M.REMARKS, M.PROGRAM, om.merchandiser 
                                from po_mt m
                                join po_dt d on m.po_no = d.po_no
                                join apvendor_mt v on m.vendor_code = v.vendor_code
                                join item_mt i on d.item_subgroup = i.item_subgroup AND D.ITEM_CODE = I.ITEM_CODE  
                                left join order_mt om on om.order_no = d.order_no  
                                where m.po_date >= '{from_date}' and m.po_date <= '{to_date}' 
                                AND ('{vendor_code}' IS NULL OR M.vendor_code IN ({vendor_code_str})) """
                                
            if po_type:
                sql_report += f""" and M.PO_TYPE IN ({po_type_str}) """
            
            if item_subgrp:
                sql_report += f""" AND I.item_subgroup IN ({item_subgrp_str}) """
                
            sql_report += f""" ORDER BY 1 """
            
            cursor.execute(sql_report)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
        search_indices = list(range(17))
        
        context = {
            'base_rights' : request.base_rights,
            'main_buttons': True,
            'dropdown_vendors' : dropdown_vendors,
            'from_date': from_date,
            'to_date': to_date,
            'report_data': report_data,
            'search_indices': search_indices,
            'dropdown_Qlty': dropdown_Qlty,
        }
        return render(request, 'po_details.html', context)
    
    
    def post(self,request):
        return redirect('PODetailsPage')