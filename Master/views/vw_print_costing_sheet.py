from django.views import View
from django.shortcuts import render
from django.db import connection
from Database.models import *

class PrintCostingView(View):
    def get(self, request):
        
        result = {}
        
        upper_data = {
            'Style_Details' : []
        }
        
        costing_no = request.GET.get('costing_no', 'RI')

        with connection.cursor() as cursor:
            
            sql_report = """
                    SELECT Mt.Code_Id, Mt.Costing_Date, Mt.Buyer_Code, B.Buyer_Name, Mt.Style_No, S.Season_Name, Mt.Shipment_Mode,
                        CASE 
                            WHEN Mt.Description = 'D' THEN 'DYEING'
                            WHEN Mt.Description = 'PR' THEN 'PRINTING ( Rotary )'
                            WHEN Mt.Description = 'PD' THEN 'PRINTING ( Digital )'
                            WHEN Mt.Description = 'YD' THEN 'YARN DYED'
                            ELSE ''
                        END AS Descs,
                        CASE 
                            WHEN Mt.Costing_Type = 'I' THEN 'INITIAL'
                            WHEN Mt.Costing_Type = 'F' THEN 'FINAL'
                            ELSE ''
                        END AS Costing_Type,
                        Mt.Sub_Total, Mt.Conversion_Rate, Mt.Remarks, Mt.Qty, Mt.SAM,
                        Mt.Margin_Perc, Mt.SP_INR, Mt.Fin_Costing, Mt.SP_CURR, Mt.Final_Selling_Price, Mt.Commission_Perc, E.EmpName,
                        Dt.Item_Head, Dt.Description, ISNULL(Dt.Item_SubGrp, '') AS Category, U.UOM, Dt.Avg_Pcs, Dt.Rate, Dt.Shrinkage,
                        Dt.Break_Up, Dt.Width, Dt.Wastage, Dt.Amount, Dt.Current_Amt, Dt.Gross_Avg, Dt.Item_Code, Dt.Dyeing_Rate, Dt.Emb_Rate, Dt.Remarks,
						ISNULL(P.Product_Name, '') AS Product_Name, B.Currecy_code as Currency_Code
                        ,SUM(Dt.Amount) OVER (PARTITION BY Dt.Item_Head) AS Amount_Cumm,
                        SUM(Dt.Current_Amt) OVER (PARTITION BY Dt.Item_Head) AS Current_Amount_Cumm,
                        D.Final_Garment_Pic
                    FROM Style_Costing_Mt Mt
                    JOIN Style_Costing_Dt Dt ON Mt.Code_Id = Dt.Code_Id
                    JOIN Buyer_Mt B ON Mt.Buyer_Code = B.App_Buyer_Code
                    JOIN Season_Mt S ON Mt.Season_Code = S.Code_Id
                    JOIN EmployeeDetails E ON Mt.Entry_By = E.EmpCode
                    JOIN Design_Dt D ON D.Style_NO = Mt.Style_NO
                    LEFT JOIN UOM U ON Dt.UOM = U.Id
					LEFT JOIN Sample_Inquiry_Mt SM ON Mt.Style_No = SM.Style_No
					LEFT JOIN Product_Mt P ON SM.Category_Code = P.Code_Id
                    WHERE Mt.Costing_No = %s
                    ORDER BY 
						Dt.Id
            """
            cursor.execute(sql_report, [costing_no,])
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # -------------------------------- [ Summary Data ] --------------------------
            sql_summary = """ Select SUM(Current_Amt) as Total_Currency, SUM(Amount) as Total_Amount, Dt.Item_Head
                                from Style_Costing_Mt Mt
                                JOIN Style_Costing_Dt Dt on Mt.Costing_No = Dt.Costing_No
                                WHERE Mt.Costing_No = %s
                                Group by
                                    Dt.Item_Head """
            
            cursor.execute(sql_summary, (costing_no, ))
            summary_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
        # Example in Python
        grand_total_amount = sum(row['Total_Amount'] for row in summary_data)
        grand_total_currency = sum(row['Total_Currency'] for row in summary_data)

        for row in report_data:
            # Add style-level details once
            if not upper_data['Style_Details']:
                upper_data['Style_Details'].append({
                    'Buyer_Name': row.get('Buyer_Name'),
                    'Product_Name': row.get('Product_Name'),
                    'Style_No': row.get('Style_No'),
                    'Season_Name': row.get('Season_Name'),
                    'Qty': row.get('Qty'),
                    'Costing_Type': row.get('Costing_Type'),
                    'SAM': row.get('SAM') or '',
                    'Costing_Date': row.get('Costing_Date'),
                    'Currency_Code': row.get('Currency_Code'),
                    'Desc': row.get('Descs'),
                    'Remarks': row.get('Remarks'),
                    'Sub_Total': row.get('Sub_Total'),
                    'Conversion_Rate': row.get('Conversion_Rate'),
                    'Margin_Perc': row.get('Margin_Perc'),
                    'Commission_Perc': row.get('Commission_Perc') or '',
                    'SP_INR': row.get('SP_INR'),
                    'Fin_Costing': row.get('Fin_Costing'),
                    'SP_CURR': row.get('SP_CURR'),
                    'Final_Selling_Price': row.get('Final_Selling_Price'),
                    'Final_Garment_Pic': row.get('Final_Garment_Pic'),
                })
                
            # Safely extract item head
            item_head = (
                row.get('Details', {}).get('Item_Head')
                if isinstance(row.get('Details'), dict)
                else row.get('Item_Head')
            )

            if not item_head:
                continue  # skip if missing

            # ✅ Initialize a new list directly under result if not already there
            if item_head not in result:
                result[item_head] = []

            # Build detail record
            detail_entry = {
                'Item_Head': row.get('Item_Head'),
                'Category': row.get('Category'),
                'Item_Code': row.get('Item_Code'),
                'Description': row.get('Description') or '',
                'Avg_Pcs': row.get('Avg_Pcs'),
                'Rate': row.get('Rate'),
                'Dyeing_Rate': row.get('Dyeing_Rate') or '',
                'Emb_Rate': row.get('Emb_Rate') or '',
                'Shrinkage': row.get('Shrinkage') or '',
                'Break_Up': row.get('Break_Up'),
                'Remarks': row.get('Remarks'),
                'Width': row.get('Width') or '',
                'Wastage': row.get('Wastage') or '',
                'Amount': row.get('Amount'),
                'Current_Amt': row.get('Current_Amt'),
                'Amount_Cumm': row.get('Amount_Cumm', 0) ,
                'Current_Amount_Cumm': row.get('Current_Amount_Cumm', 0),
            }

            # ✅ Append directly under the Item_Head key
            result[item_head].append(detail_entry)

        
        print('tabular_data : ', result)
        
        context = {
            "base_rights" : request.base_rights,
            'upper_data' : upper_data,
            'tabular_data' : result,
            'summary_data' : summary_data,
            'grand_total_amount': grand_total_amount,
            'grand_total_currency': grand_total_currency,
        }
        
        return render(request,'print_costing_sheet.html', context)
    
    
    
    
    
