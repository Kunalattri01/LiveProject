from django.shortcuts import render, redirect
from django.views import View
from django.db import connection

class PrintProductionIssueView(View):
    def get(self, request):
        
        issue_no = request.GET.get('issue_no')
        entry_by = request.session.get('userid')

        with connection.cursor() as cursor:
            sql = """ select Mt.Issue_Date, Mt.Issue_No, Mt.Unit_Code, U.Unit_Name, Mt.Vendor_Code, V.VENDOR_NAME, Mt.Buyer_Code, 
                            B.Buyer_Name, Mt.Style_No, Mt.Order_No, 
                            CASE
                                WHEN Mt.Issue_Type = 'F' THEN 'FRESH'
                                WHEN Mt.Issue_Type = 'A' THEN 'ALTER'
                                ELSE 'N/A'
                            END as Issue_Type,
                            Mt.Process_Id, P.Process_Type_Name, Mt.Challan_Date, Mt.Challan_No,
                            Mt.Total_Issue_Qty, Mt.Total_Amount, Mt.Net_Amount as Total_Net_Amount, Mt.HSN_Code,
                            Dt.Color, Dt.Size, Dt.Issue_Qty, Dt.Rate, Dt.Total_Amount as Amount, Dt.Tax_Perc, Dt.Net_Amount, U.Unit_Address1, U.Unit_Address2, 
                            C.City_Name, S.State_Name, U.ZIP_Code, U.Tel_No, U.TIN_Code, U.CST_No, S.State_Code, U.GST_NO, U.IE_Code, U.Company_Name,
                            V.ADDRESS1, V.ADDRESS2, V.ADDRESS3, V.ADDRESS4, V.GST_REG_NO, V.STATE_CODE as Vendor_State, V.POSTAL_CODE
                        from Production_Issue_SZ_Mt Mt
                        JOIN Production_Issue_SZ_Dt Dt on Mt.Issue_No = Dt.Issue_No
                        JOIN Unit U on Mt.Unit_Code = U.Unit_Code
                        join appsdata.dbo.APVENDOR_MT V on Mt.Vendor_Code COLLATE SQL_Latin1_General_CP1_CI_AS = V.VENDOR_CODE
                        join Buyer_Mt B on Mt.Buyer_Code = B.App_Buyer_Code
                        join ProcessType P on Mt.Process_Id = P.Code_Id
                        join City C on U.Unit_City = C.City_Code
                        join State S on U.Unit_State = S.Auto_State_Code
                        Where Mt.Issue_No = %s """
                        
            cursor.execute(sql,(issue_no,))
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            # ------------[ Special Rights ]-----------------------------
            rights = """ select P.Perm_Code, P.Perm_Name  from GlobalPermissions G
                            Join PermissionList P on G.Menu_Code = P.Menu_Code and G.Perm_Code = P.Perm_Code 
                            and G.Perm_Type = 'Other' and P.Active = 1 and P.Deleted = 0
                            where G.Menu_Code = 'MU0140' and G.Deleted = 0 and G.User_Id = %s """
            cursor.execute(rights, (entry_by,))
            rights_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            if rights_data:
                rights_data = [row['Perm_Code'] for row in rights_data]
                
            cursor.close()

        result = []
        for row in data:
            is_exists = False
            for val in result:
                if row['Issue_No'] == val['Issue_No']:
                    val['table_data'].append({
                        'Style_No' : row['Style_No'],
                        'Order_No' : row['Order_No'],
                        'Color' : row['Color'],
                        'Size' : row['Size'],
                        'Issue_Qty' : row['Issue_Qty'],
                        'Rate' : row['Rate'],
                        'Tax_Perc' : row['Tax_Perc'],
                        'Amount' : row['Amount'],
                        'Net_Amount' : row['Net_Amount']
                    })
                    is_exists = True
                    break
                
            if not is_exists:
                result.append({
                    'Issue_No' : row['Issue_No'],
                    'Total_Issue_Qty' : row['Total_Issue_Qty'],
                    'Total_Amount' : row['Total_Amount'],
                    'Total_Net_Amount' : row['Total_Net_Amount'],
                    
                    'title' : [{
                        'Company_Name' : row['Company_Name'],
                        'Unit_Address1' : row['Unit_Address1'],
                        'Unit_Address2' : row['Unit_Address2'],
                        'State_Name' : row['State_Name'],
                        'City_Name' : row['City_Name'],
                        'State_Code' : row['State_Code'],
                        'ZIP_Code' : row['ZIP_Code'],
                        'Tel_No' : row['Tel_No'],
                        'GST_REG_NO' : row['GST_REG_NO'],
                        'CST_No' : row['CST_No'],
                        'GST_NO' : row['GST_NO'],
                        'IE_Code' : row['IE_Code'],
                        'Process_Type_Name' : row['Process_Type_Name'],
                        'Challan_No' : row['Challan_No'],
                        'Challan_Date' : row['Challan_Date'],
                        
                        'VENDOR_NAME' : row['VENDOR_NAME'],
                        'POSTAL_CODE' : row['POSTAL_CODE'],
                        'Vendor_State' : row['Vendor_State'],
                        'ADDRESS1' : row['ADDRESS1'],
                        'ADDRESS2' : row['ADDRESS2'],
                        'ADDRESS3' : row['ADDRESS3'],
                        'ADDRESS4' : row['ADDRESS4'],
                        'Issue_Date' : row['Issue_Date'],
                        'Issue_No' : row['Issue_No'],
                        'Issue_Type' : row['Issue_Type'],
                        'HSN_Code' : row['HSN_Code']
                    }],
                    'table_data' : [{
                        'Style_No' : row['Style_No'],
                        'Order_No' : row['Order_No'],
                        'Color' : row['Color'],
                        
                        'Size' : row['Size'],
                        'Issue_Qty' : row['Issue_Qty'],
                        'Rate' : row['Rate'],
                        
                        'Tax_Perc' : row['Tax_Perc'],
                        'Amount' : row['Amount'],
                        'Net_Amount' : row['Net_Amount']
                    }]
                })

        context = {
            'base_rights': request.base_rights,
            'result' : result,
            'rights_data': rights_data
        }
        
        return render(request, 'print_production_issue.html',context)
    
    def post(self, request):
        return redirect('')
        