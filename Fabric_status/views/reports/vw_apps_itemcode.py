from django.views import View
from django.shortcuts import render, redirect
from django.db import connections, connection
from datetime import datetime
from django.http import JsonResponse

class AppsItemCodeView(View):
    def get(self, request):
        
        item_group = request.GET.get('item_group')
        sub_grp = request.GET.get('sub_grp')
        
        with connections['ORACLE'].cursor() as cursor:
            
            sql_itemcode = """ Select distinct item_group from item_mt """
            cursor.execute(sql_itemcode)
            dropdown_itemcode = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            sql_report = f""" Select I.item_group, I.item_subgroup, I.ITEM_CODE, I.harmonized_code, I.OPENING_DATE,
                                    CASE 
                                        WHEN I.active = 'A' THEN 'ACTIVE'
                                        WHEN I.active = 'I' THEN 'INACTIVE'
                                        ELSE 'N'
                                    END AS STATUS
                                    from item_mt I where I.item_group = '{item_group}' """
                                
            if sub_grp:
                sql_report += f""" and I.item_subgroup = '{sub_grp}' """
            
            sql_report += """ order by I.item_group, I.item_subgroup """    
            
            cursor.execute(sql_report)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            print('report_data :', report_data)
            
            if call := request.GET.get('call'):
                
                if call == 'get_subgroup':
                    
                    item_grp = request.GET.get('item_grp')
                
                    sql_subgroup = """ Select distinct ITEM_SUBGROUP from item_mt where item_group = %s order by 1 """
                    cursor.execute(sql_subgroup, (item_grp, ))
                    dropdown_subgroup = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    return JsonResponse(dropdown_subgroup, safe=False)
            
            print(dropdown_itemcode)
            
        search_indices = list(range(7))
        
        context = {
            'base_rights' : request.base_rights,
            'main_buttons': True,
            'dropdown_itemcode' : dropdown_itemcode,
            'report_data' : report_data,
            'search_indices' : search_indices
        }
        
        return render(request, 'reports/apps_itemcode.html', context)
    
    
    def post(self, request):
        
        return redirect('AppsItemCodePage')