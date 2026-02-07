from django.shortcuts import render , redirect
from django.views import View
from django.http import JsonResponse
from django.db import connection
from django.db.models import * 
from django.db.models.functions import *
from Database.models import *

class StyleCostReportView(View):
    def get(self,request):

        # ========================= [ ajax for styleNum ] ====================================
        if call := request.GET.get('call'):
            buyer = request.GET.get("buyer")
            Style_status = request.GET.get("style_status")
            Season_Code = request.GET.get("season_code")
            
            if call == "get_data" and buyer and Style_status and Season_Code:
                style_no = list(StyleCostCMT.objects.filter(buyer = buyer, closed_status = Style_status, Season = Season_Code).values_list("style_no").distinct())
                return JsonResponse(style_no , safe=False)
            
            elif call == "get_data" and buyer and Style_status:
                style_no = list(StyleCostCMT.objects.filter(buyer = buyer, closed_status = Style_status).values_list("style_no").distinct())
                return JsonResponse(style_no , safe=False)
            
            else:
                return JsonResponse([],safe=False)
            
            
            
        # ======================== [ ajax for Report Showing ] ================================
        
        if calls := request.GET.get("calls"):
            
            buyerName = request.GET.get("buyer") 
            styleNum = request.GET.get("style")
            Season_Code = request.GET.get("Season_Code")
            Style_Status = request.GET.get("Style_Status")
            
            if calls == "gets_data" and buyerName and styleNum and Season_Code and Style_Status:
                print('if')
                style_cost_data = list(StyleCostMt.objects.filter(stylecost_code__buyer=buyerName,style_no=styleNum, closed_status = Style_Status, Season = Season_Code).annotate(
                    total_expense=Sum('stylecost_code__total_expense'),
                    total_output=Sum('stylecost_code__actual_output'),
                    style_cost=Round(Sum('stylecost_code__total_expense') / Sum('stylecost_code__actual_output'), 2)
                    ).values('ob_attached', 'garment_pic','style_no',
                    unit_code=F('stylecost_code__unit'),unit_name=F('stylecost_code__unit__unit_name'),
                    buyer_code=F('stylecost_code__buyer'),buyer_name=F('stylecost_code__buyer__buyer_name')))
                
                total_expenses = list(
                    StyleCostCMT.objects.filter(buyer = buyerName, closed_status = Style_Status, Season = Season_Code)
                    .values('style_no')
                    .annotate(
                        style_expense=Sum('total_expense'),
                        style_output=Sum('actual_output'),
                        style_cost=Case(
                            When(style_output=0, then=Value(0)),  # Avoid division by zero
                            default=Cast(F('style_expense'), FloatField()) / Cast(F('style_output'), FloatField()),
                            output_field=FloatField()
                        )
                    )
                    .annotate(
                        style_cost=Round(F('style_cost'), 2)
                    )
                )
                
                # Create a mapping of style_no to style_cost
                style_cost_mapping = {item['style_no']: item['style_cost'] for item in total_expenses}

                # Add style_cost to style_cost_data based on the mapping
                for style in style_cost_data:
                    style_no = style['style_no']
                    style['style_cost'] = style_cost_mapping.get(style_no, 0)  # Default to 0 if not found
                
                return JsonResponse({
                    'style_cost_data': style_cost_data,
                    'total_expenses': total_expenses,
                },safe=False)
            
            elif calls =='gets_data' and buyerName and Style_Status and Season_Code:
                print('elif')
                style_cost_data = list(StyleCostMt.objects.filter(stylecost_code__buyer = buyerName, closed_status = Style_Status, Season = Season_Code).values(
                    'ob_attached', 'garment_pic','style_no',
                    unit_code=F('stylecost_code__unit'),unit_name=F('stylecost_code__unit__unit_name'),
                    buyer_code=F('stylecost_code__buyer'),buyer_name=F('stylecost_code__buyer__buyer_name')))
                
                total_expenses = list(
                    StyleCostCMT.objects.filter(buyer = buyerName, closed_status = Style_Status, Season = Season_Code)
                    .values('style_no')
                    .annotate(
                        style_expense=Sum('total_expense'),
                        style_output=Sum('actual_output'),
                        style_cost=Case(
                            When(style_output=0, then=Value(0)),  # Avoid division by zero
                            default=Cast(F('style_expense'), FloatField()) / Cast(F('style_output'), FloatField()),
                            output_field=FloatField()
                        )
                    )
                    .annotate(
                        style_cost=Round(F('style_cost'), 2)
                    )
                )
                
                # Create a mapping of style_no to style_cost
                style_cost_mapping = {item['style_no']: item['style_cost'] for item in total_expenses}

                # Add style_cost to style_cost_data based on the mapping
                for style in style_cost_data:
                    style_no = style['style_no']
                    style['style_cost'] = style_cost_mapping.get(style_no, 0)  # Default to 0 if not found
                
                return JsonResponse({
                    'style_cost_data': style_cost_data,
                    'total_expenses': total_expenses,
                },safe=False)
            
            else:
                return JsonResponse([],safe=False)
            
            
            
        # ================================== [ ajax for Detailed Style Report ] ================
        
        if call := request.GET.get("Calls"):
            style_dtl = request.GET.get("style_dtl")

            if call == "gets_Data" and style_dtl:
                style_cost_data = list(StyleCostCMT.objects.filter(style_no=style_dtl).annotate(buyer_name = F("buyer__buyer_name"), unit_name = F('unit__unit_name'), line = F("line_name__line_name")).values())
                
                return JsonResponse(style_cost_data,safe=False)
            else:
                return JsonResponse([],safe=False)
                
                
                 

        # =================================== [ Default Fetching ] =============================

        style_no = StyleCostMt.objects.values('style_no')
        buyer_data = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code",buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
        dropdown_season = Season_Mt.objects.filter(active=True).values("season_name")
        
        context = {
            "main_buttons":True,
            'style_no':style_no,
            "buyer_data":buyer_data,
            "dropdown_season":dropdown_season,
            'base_rights': request.base_rights,
        }

        return render(request,"reports/stylecostReport.html",context)
    

    def post(self,request):
        return redirect("StyleCostReportPage")
