from django.views import View
from django.shortcuts import render,redirect
from django.utils import timezone
from Database.models import *
from django.http import JsonResponse
import datetime
from django.db.models import F


class CbrReportView(View):
    def get(self,request):
        # sourcery skip: inline-variable, remove-unnecessary-else, remove-unreachable-code, swap-if-else-branches

        # ================================= [ajax for Cancel Cbr] ====================================
        if call := request.GET.get("call"):
            cancel_cbr = request.GET.get("cancel_cbr")
            if call == "get_data" and cancel_cbr:
                is_data = CBRMt.objects.filter(cbr_code = cancel_cbr , is_cancel = False)
                if is_data.exists():
                    try:
                        print("entered")
                        is_data.update(is_cancel=True,cancel_by = request.session.get('userid'), cancel_date = timezone.now())
                        msg = f'{cancel_cbr} is Cancelled successfully.'
                        return JsonResponse(msg,safe=False)
                    except Exception:
                        msg = 'Unable to cancel the CBR'
                        return JsonResponse(msg,safe=False)
                else:
                    msg = "CBR is already Cancelled Or Doesn't Exists"
                    return JsonResponse(msg,safe=False)

       # ========================== [Default Data] ======================================
       
        from_date = request.GET.get('from_date') or (datetime.datetime.now().date() - datetime.timedelta(30))
        to_date = request.GET.get('to_date') or (datetime.datetime.now()).date()
        # select_buyer = request.GET.get('buyer')
        
        buyer_code = GlobalPermissions.objects.filter(perm_type = 'Buyer',deleted = False,user_id = request.session['userid']).values_list('buyer_code',flat=True)
        # working_cbr = CBRMt.objects.exclude(is_cancel = True)
        condition_filter = {}

        condition_filter = {
            'cbr_code__cbr_date__gte' : from_date,
            'cbr_code__cbr_date__lte' : to_date,
            'cbr_code__buyer_code__buyer_code__in' : buyer_code,
            # 'cbr_code': working_cbr,
        }
        data = CBRDt.objects.filter(**condition_filter,cbr_code__is_cancel = False,cbr_code__cancel_date = None,cbr_code__cancel_by = None)
        # for row in data:
        #     print(row)
        search_indices = list(range(25))
        
        # =============== [for dropdown to filter the buyer in report ( future )] ===============
        # dropdown_buyers = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code",buyer_name =F("buyer_code__buyer_name")).order_by('buyer_name')
        
        context = {
            # 'working_cbr': working_cbr,
            'data' : data,
            'from_date': from_date,
            'to_date': to_date,
            'base_rights': request.base_rights,
            'search_indices': search_indices,
            # 'dropdown_buyers':dropdown_buyers,
            'main_buttons':True,
        }

        return render(request, 'reports/cbr_report.html',context)

    def post(self,request):
        return redirect('CbrReportPage')