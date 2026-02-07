from django.views import View
from django.shortcuts import render , redirect 
from Database.models import *
from django.contrib import messages
from django.db.models import F
from django.http import JsonResponse

class SalesEntryView(View):
    
    def get(self,request):
        
        # ========================================= [ ajax for last record ] ========================================
        if call:= request.GET.get('call'):
            if call == 'get_records':
                invoiceDate = request.GET.get('invoice_date')

                if call and invoiceDate:
                    records = SalesEntry.objects.filter(invoice_date=invoiceDate).annotate(buyer_name= F('buyer__buyer_name'),currency_code = F('currency__currency_code')).values()
                    return JsonResponse(list(records),safe=False)
                else:
                    return JsonResponse([],safe=False)
        
        dropdown_buyers = Buyer_Mt.objects.filter(active = True).values('buyer_code','buyer_name').order_by('buyer_name')
        dropdown_currency = Currency.objects.filter(active = True).values('auto_currency_code','currency_code').order_by('currency_code')
        
        context = {
            "show_input_block": True,
            "dropdown_buyers": dropdown_buyers,
            'dropdown_currency':dropdown_currency,
            "base_rights":request.base_rights,
        }
        return render(request,'sales_entry.html',context)
    
    def post(self,request):
        
        buyer = request.POST.get('buyer_code')
        invoice_no = request.POST.get('invoice_no')
        invoice_date = request.POST.get('invoice_date')
        invoice_qty = request.POST.get('invoice_qty')
        fob_amt = request.POST.get('fob_amt')
        currency = request.POST.get('currency')
        ship_date = request.POST.get('ship_date')
        style_no = request.POST.get('style_no')
        remarks = request.POST.get('remarks')
        inr_amt = request.POST.get('inr_amt')
        cartons = request.POST.get('cartons')
        packinglist_no = request.POST.get('packinglist_no')
        
        data = {
            'buyer': Buyer_Mt.objects.get(buyer_code = buyer),
            'invoice_no': invoice_no,
            'invoice_date': invoice_date,
            'invoice_qty': invoice_qty,
            'fob_amt': fob_amt,
            'currency': Currency.objects.get(auto_currency_code=currency),
            'ship_date':ship_date,
            'style_no':style_no,
            'remarks':remarks,
            'inr_amt':inr_amt,
            'cartons':cartons,
            'packinglist_no':packinglist_no,
        }
        print(data)
        SalesEntry.objects.create(**data,entry_by = Employee.objects.get(empcode= request.session.get('userid')))
        messages.success(request,'Data has Been Saved Successfully')
        
        return redirect('SalesEntryPage')