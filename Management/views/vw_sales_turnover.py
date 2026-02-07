from django.views import View
from django.shortcuts import render , redirect
from django.db import connection , connections
import datetime
from Database.models import *
from django.db.models import F, Q
import json

class SalesTurnOverView(View):
    def get(self,request):
        
        from_date = request.GET.get('from_date') or datetime.datetime.now().date() - datetime.timedelta(30)
        to_date = request.GET.get('to_date') or datetime.datetime.now().date()
        buyer = request.GET.get('buyer') or ''
        search_indices = list(range(15))
        
        if buyer:
            report_data = SalesEntry.objects.filter(
                    Q(ship_date__gte=from_date) & Q(ship_date__lte=to_date),
                    Q(buyer = buyer),Q(is_deleted = False)
                ).annotate(
                    buyer_name=F('buyer__buyer_name'),
                    currency_code=F('currency__currency_code'),
                    entry_person =F('entry_by__empname')
                ).values()
        else:   
            report_data = SalesEntry.objects.filter(
                    Q(ship_date__gte=from_date) & Q(ship_date__lte=to_date),Q(is_deleted = False)
                ).annotate(
                    buyer_name=F('buyer__buyer_name'),
                    currency_code=F('currency__currency_code'),
                    entry_person =F('entry_by__empname')
                ).values()
        print('report_data',report_data)
                    
        # with connections['ORACLE'].cursor() as cursor:
        #     sql_buyers = f"""SELECT DISTINCT BUYER_NAME, BUYER_CODE FROM BUYER_MT where buyer_name <>'DUMMY' ORDER BY  BUYER_NAME"""
        #     cursor.execute(sql_buyers)
        #     dropdown_buyers = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
        
        
        with connection.cursor() as cursor:
            # sql_graph = f"""SELECT s.INR_Amount, s.FOB_Amount, b.Buyer_Name
            #                     FROM Sales_Entry s
            #                     JOIN Buyer_Mt b ON b.Buyer_Code = s.Buyer
            #                     WHERE Ship_Date BETWEEN '{from_date}' AND '{to_date}'
            #                     AND s.Buyer = 'B-0004'; """
            sql_graph = f"""SELECT 
                            SUM(s.INR_Amount) AS Total_INR_Amount, 
                            SUM(s.FOB_Amount) AS Total_FOB_Amount, 
                            ---LEFT(b.Buyer_Name, 30) AS Buyer_Name
                            b.Buyer_Name
                        FROM 
                            Sales_Entry s
                        JOIN 
                            Buyer_Mt b ON b.Buyer_Code = s.buyer_code
                        WHERE 
                            (s.buyer_code = '{buyer}' OR '{buyer}' IS NULL OR '{buyer}' = '') AND
                            s.Ship_Date BETWEEN '{from_date}' AND '{to_date}'
                            and s.Is_Deleted = 0
                        GROUP BY 
                            b.Buyer_Name
                            ---LEFT(b.Buyer_Name, 30) AS Buyer_Name
                        ORDER BY
                           Total_FOB_Amount ASC;
                        """
            # print(sql_graph)
            cursor.execute(sql_graph)
            graph_data = cursor.fetchall()
            # print('graph_data',graph_data)
            
            buyer_names = []
            fob_amount = []
            inr_amt = []
            
            for row in graph_data:
                inr_amt.append(row[0])
                fob_amount.append(row[1])
                buyer_names.append(row[2])
            
            dropdown_buyers = Buyer_Mt.objects.filter(active=True).values('buyer_code','buyer_name').order_by('buyer_name')
                        
            context = {
                "main_buttons":True,
                "from_date":from_date,
                "to_date":to_date,
                "dropdown_buyers":dropdown_buyers,
                'buyer_names':json.dumps(buyer_names),
                'fob_amount':json.dumps(fob_amount),
                'inr_amt':json.dumps(inr_amt),
                'report_data': report_data,
                'search_indices': search_indices,
            }
        
        return render(request,'sales_turnover.html', context)
    
    def post(self,request):
        return redirect('SalesTurnOverPage')