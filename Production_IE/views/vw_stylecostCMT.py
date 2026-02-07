from Database.models import *
from django.views import View
from django.shortcuts import render , redirect
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import IntegerField, Value , F , Q
from django.db.models.functions import Cast, Substr

class StyleCostCMTView(View):
    def get(self , request):
        
        if call:= request.GET.get('call'):
            
            # ========================= [ ajax for StyleNo Dropdown ] ========================
            
            if call == "get_BuyerStyle" :
                buyer = request.GET.get('buyer')
                status = request.GET.get('Style_Status')
                SelectedUnit = request.GET.get('Selected_Unit')
                if status == "running" and buyer :
                    # style_data = list(StyleCostCMT.objects.filter(buyer = buyer, unit=SelectedUnit).values_list('style_no' , flat=True).order_by('style_no').distinct())
                    style_data = list(StyleCostCMT.objects.filter(buyer = buyer,closed_status = False).values_list('style_no' , flat=True).order_by('style_no').distinct())
                    print('style_data',style_data)
                    return JsonResponse(style_data, safe=False)
                else:
                    return JsonResponse([],safe=False)
                
                
            # ======================== [ ajax for entry Showing ] ==========================
            elif call == "Get_Details" :
                CostDate = request.GET.get('costdate')
                units = request.GET.get('unit')
                line = request.GET.get('line')
                buyers = request.GET.get('buyer')
                style = request.GET.get('style')  
                # print(CostDate,units,line,buyers,style)     
                
                filters = Q()

                # Apply filters based on user input
                if CostDate:
                    filters &= Q(running_date=CostDate)
                if units:
                    filters &= Q(unit=units)  # You may want to adjust this to unit__unit_name if using names
                if line:
                    filters &= Q(line_name=line)
                if buyers:
                    filters &= Q(buyer=buyers)
                if style:
                    filters &= Q(style_no=style)
                # if CostDate and units and line and buyers and style:
                last_record = list(StyleCostCMT.objects.filter(filters, closed_status = False)
                .annotate(
                    buyer_name=F('buyer__buyer_name'),  # Annotate with related buyer name
                    unit_name=F('unit__unit_name'),       # Annotate with related unit name
                    lines_name = F('line_name__line_name'),
                ).values().order_by('style_no'))
                    
                return JsonResponse(last_record,safe=False)
            
            # ==========================[ ajax for style check ] ==============================
            
            elif call == 'gets_data': # yha p bss vo value pass kr jis ajax ko call kranan h bar bar call ki value nhi lete
                #  yeh jo call ki value lata h isse related name dia kr jiss trha ka data le jaa rha h taki baad m yaad rhe k kya ho rha h isme vrna bhul jayega or presham hoga
                # smjha haaa
                checkstyle = request.GET.get('checkStyle')
                if checkstyle:
                    existing_style = list(StyleCostMt.objects.filter(style_no = checkstyle).values_list('style_no',flat=True))
                    return JsonResponse(existing_style,safe=False)
                else:
                    return JsonResponse([],safe=False)

        
            # ========================== [ ajax for LineNo DropDown ]===============
            
            elif call == 'get_line':
                unit = request.GET.get('unit')
                print(unit)
                if unit :
                    # line_dtl = list(Line.objects.filter(unit = unit,active=True).values('line_code','line_name'))


                    line_dtl = list(
                        Line.objects.filter(unit=unit, active=True)
                            .annotate(
                                line_number=Cast(Substr('line_name', 2), IntegerField())  # Extract and cast the number
                            )
                            .order_by('line_number')  # Order by the extracted number
                            .values('line_code', 'line_name')
                    )

                    return JsonResponse(line_dtl, safe=False)
                else:
                    return JsonResponse([],safe=False)
                
            # =========================== [ ajax for AutoSelect the buyer as per the line and unit] =========================    
                
            elif call == 'get_autoselectbuyer':
                SelectedLine = request.GET.get('line')
                SelectedUnit = request.GET.get('unit')
                if SelectedLine and SelectedUnit:
                    buyertoselect = StyleCostCMT.objects.filter(line_name = SelectedLine,unit = SelectedUnit).values('buyer').last()
                    return JsonResponse(buyertoselect,safe=False)
                else:
                    return JsonResponse({},safe=False)
                
            # ========================= [ ajax to autofill the orderqty and sam for buyer's paticular styleNo]
            
            elif call == 'get_orderData':
                fetchedstyle = request.GET.get('fetchedstyle')
                fetchedbuyer = request.GET.get('fetchedbuyer')
                if fetchedstyle and fetchedbuyer:
                    orderqty = list(StyleCostMt.objects.filter(style_no=fetchedstyle).values('order_qty','Season'))
                    ordersam = StyleCostCMT.objects.filter(style_no=fetchedstyle,buyer=fetchedbuyer).values('sam').last()
                    # style_season = StyleCostMt.objects.filter(style_no = fetchedstyle )
                    
                    orderdata = {
                        'orderqty': orderqty or 0,
                        'ordersam': ordersam if ordersam else '',
                    }
                    return JsonResponse(orderdata,safe=False)
                else:
                    return JsonResponse({'orderqty':0,'ordersam':''},safe=False)
            else:
                return JsonResponse([],safe=False)
                


        # ==========================[ Default ] =================================

        # unit_data = Unit.objects.filter(active=True).values('unit_code','unit_name').order_by('unit_name')
        unit_data = GlobalPermissions.objects.filter(deleted = False,perm_type = "Unit",user_id = request.session.get('userid')).values("unit_code",unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
        buyer_data = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code",buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
        style_cost_data = StyleCostCMT.objects.all().order_by('style_no')
        style_Data = StyleCostCMT.objects.filter().values('style_no').order_by('style_no')
        line_data = Line.objects.filter(active=True).values("line_code","line_name").order_by("line_name")
        dropdown_season = Season_Mt.objects.filter(active=True).values("season_name")
        
        context = {
            "show_input_block": True,
            'base_rights': request.base_rights,
            "style_cost_data":style_cost_data,
            "unit_data":unit_data,
            "style_Data":style_Data,
            "buyer_data":buyer_data,
            "line_data":line_data,
            'dropdown_season' : dropdown_season,
        }
        return render(request,"styleCostCMT.html",context)

    def post(self ,request):

        date = request.POST.get("cost_date")
        unit = request.POST.get("unit")
        line = request.POST.get("line")
        buyer = request.POST.get("buyer")
        sam = request.POST.get("sam")
        cut_pressman = request.POST.get("press_men")
        tailors = request.POST.get("tailors")
        helpers = request.POST.get("helpers")
        checkers = request.POST.get('checkers')
        superwiser = request.POST.get('superwiser')
        target_output = request.POST.get('target_output')
        actual_output = request.POST.get("actual_output")
        target_efficiency = request.POST.get("target_line_eff")
        achieved_line_efficiency = request.POST.get('achieved_line_eff')
        total_expense =request.POST.get("total_expense")
        achieved_cost =request.POST.get("achieved_cost")
        target_cost = request.POST.get("target_cost")
        cost_difference = request.POST.get("cost_difference")
        remarks = request.POST.get("remarks")
        style_no = request.POST.get("style_no")
        stylecost_code =request.POST.get("stylecost_code")
        
        season_code =request.POST.get("season_code")
        print(line)

        if not style_no:
            style_no = request.POST.get("new_style")
            if StyleCostMt.objects.filter(style_no = style_no).exists():
                messages.warning(request , f"The style no {style_no} already exists")
                return redirect("StyleCostCMTPage")
            
        if not stylecost_code:
            last_code = StyleCostCMT.objects.values('code_id').last()
            code_id = int(last_code['code_id']) + 1 if last_code else 1
            stylecost_code = f'CMT{code_id}'
        

        data = {
            "running_date": date,
            "unit": Unit.objects.get(unit_code = unit),
            'buyer': Buyer_Mt.objects.get(buyer_code = buyer),
            'sam': sam,
            'cut_pressman': cut_pressman,
            'tailors': tailors,
            'helpers': helpers,
            'checkers':checkers,
            'superwiser':superwiser,
            'target_output': target_output,
            'actual_output': actual_output,
            'target_line_efficiency':target_efficiency,
            'achieved_line_efficiency':achieved_line_efficiency,
            'total_expense':total_expense,
            'achieved_cost':achieved_cost,
            'target_cost': target_cost,
            'cost_difference':cost_difference,
            'remarks':remarks,
            "style_no":style_no,
            "line_name": Line.objects.get(line_code = line),
            "Season" : season_code,
        }

        style_Data = StyleCostMt.objects.filter(style_no = style_no).values_list('style_no', flat=True)

        if StyleCostCMT.objects.filter(running_date = date,unit = unit,buyer=buyer,style_no = style_no,line_name = line).exists():
            print("exists")
            messages.warning(request , f"The Entry For the Same Record already exists")
        else:
            print("else")
            try:
                print("try 1")
                try:
                    print("try 2")
                    StyleCostCMT.objects.create(**data,code_id=code_id,stylecost_code = stylecost_code,entry_by = Employee.objects.get(empcode = request.session['userid']))
                    print("new")
                    messages.success(request,f"The Data has been saved Successfully")
                except:
                    print("except 1")
                    messages.warning(request,f"Failed to Save the the Data")
                if style_no not in style_Data:
                    try:
                        print("try 3")
                        ob_attached = request.FILES.get('OB_attached')
                        garment_pic =request.FILES.get("garment_image")
                        order_qty = request.POST.get('order_qty')

                        data = {
                            'ob_attached':ob_attached,
                            'garment_pic':garment_pic,
                            'style_no': style_no,
                            'order_qty':order_qty,
                            "stylecost_code": StyleCostCMT.objects.get(stylecost_code = stylecost_code),
                            "Season" : season_code,
                        }
                        print(data)
                        if ob_attached and garment_pic and style_no:
                            print("saced 2")
                            StyleCostMt.objects.create(**data,entry_by = Employee.objects.get(empcode = request.session['userid']))
                        else:
                            messages.warning(request,"Oops! Data not saved in secondary table")
                    except:
                        print("exception 3")
                        messages.warning(request,"Unable to save the images")

                else: 
                    pass
            except:
                messages.warning(request,"Failed to Save the the Data simultaneously ")

        return redirect("StyleCostCMTPage")