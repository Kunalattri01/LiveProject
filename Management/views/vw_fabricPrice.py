from django.views import View
from django.shortcuts import render , redirect
from django.db import connections
from django.http import JsonResponse

class FabricPriceView(View):
    def get(self,request):
        
        # =========================== [ Oracle Connection / Ajax for dropdown options ] ==========================
        
        with connections['ORACLE'].cursor() as cursor:
            
            sql_itemgroup = f"""select distinct item_group from item_mt where item_group='FABRIC' """
            cursor.execute(sql_itemgroup)
            dropdown_itemgroup = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            if calls:= request.GET.get('calls'):
                item_group = request.GET.get('item_group')
                item_subgroup = request.GET.get('item_subgroup')
                
                if calls == 'gets_data':
                    
                    sql_subgroup = f"""select distinct ITEM_SUBGROUP from item_mt where item_group='{item_group}' order by 1"""
                    cursor.execute(sql_subgroup)
                    dropdown_subgroup = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    sql_itemcode = f"""select distinct ITEM_CODE from item_mt where item_group='{item_group}' AND ITEM_SUBGROUP = '{item_subgroup}'"""
                    cursor.execute(sql_itemcode)
                    dropdown_itemcode = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    result = {
                        "dropdown_itemgroup":dropdown_itemgroup,
                        "dropdown_subgroup":dropdown_subgroup,
                    }
                    return JsonResponse(result,safe=False)
                
            elif callz:= request.GET.get('callz'):
                item_group = request.GET.get('item_group')
                item_subgroup = request.GET.get('item_subgroup')
                
                if callz == 'gets_datas':
                    
                    sql_itemcode = f"""select distinct ITEM_CODE from item_mt where item_group='{item_group}' AND ITEM_SUBGROUP = '{item_subgroup}' order by item_subgroup"""
                    cursor.execute(sql_itemcode)
                    dropdown_itemcode = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    result = {
                        "dropdown_itemgroup":dropdown_itemgroup,
                        'dropdown_itemcode':dropdown_itemcode,
                    }
                    return JsonResponse(result,safe=False)
                
        cursor.close() 
        # =========================== [ ajax for report ] ============================
        
        if call:= request.GET.get('call'):
            ItemGroup = request.GET.get('ItemGroup')
            ItemSubgroup = request.GET.get('ItemSubgroup')
            ItemCode = request.GET.get('ItemCode')
            
            if call == 'get_data' :
                condition_filtration = data = None
                if ItemGroup and ItemSubgroup and ItemCode:
                    condition_filtration = f"AND I.ITEM_GROUP='{ItemGroup}' and i.item_subgroup='{ItemSubgroup}' and i.item_code='{ItemCode}'"
                elif ItemGroup and ItemSubgroup:
                    condition_filtration = f"AND I.ITEM_GROUP='{ItemGroup}' and i.item_subgroup='{ItemSubgroup}'"
                elif ItemGroup:
                    condition_filtration = f"AND I.ITEM_GROUP='{ItemGroup}'"
                
                if condition_filtration:
                    with connections['ORACLE'].cursor() as cursor:
                        
                        sql_report = f""" select M.po_no,M.po_date,M.VENDOR_CODE,V.VENDOR_NAME,DECODE(M.PO_TYPE, 'P', 'PROCESS', 'G', 'GREIGE') PO_TYPE,M.PROCESS,I.ITEM_GROUP,I.ITEM_SUBGROUP, DECODE(I.IS_RAW,'P','PROCESS','G','GREIGE') PURCHASE_TYPE,
                                        D.ITEM_CODE AS FABRIC_CODE,D.QUANTITY,D.PRICE,D.UOM,DECODE(M.BULK_PO_TYPE, 'B', 'BULK') BULK_PO_TYPE from po_mt m 
                                        JOIN PO_DT D ON M.PO_NO=D.PO_NO
                                        JOIN APVENDOR_MT V ON M.VENDOR_CODE=V.VENDOR_CODE
                                        JOIN ITEM_MT I ON D.ITEM_CODE=I.ITEM_CODE
                                        WHERE PO_TYPE IN('P','G')
                                        {condition_filtration} """
                        
                        cursor.execute(sql_report)
                        data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    cursor.close()
                return JsonResponse(data,safe=False)
            else:
                return JsonResponse(data='',safe=False)
        
        context = {
            "main_buttons":True,     
            "dropdown_itemgroup":dropdown_itemgroup,    
            'base_rights': request.base_rights,
        }  
                
        return render(request,"fabricPrice.html",context)
     
    def post(self, request):
        return redirect("FabricPricePage")
    