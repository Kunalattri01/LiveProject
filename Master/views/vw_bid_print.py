from django.views import View
from django.shortcuts import render, redirect
from django.db import connection

class BidPrintView(View):
    def get(self,request):
        
        Bid_Code =  request.GET.get('Bid_Code')
        Content = request.GET.get('Content')
        
        with connection.cursor() as cursor:
            
            if Bid_Code:
                
                sql_img = """ Select '/media/BID/Trims/' + SUBSTRING(Image, 8, LEN(Image)) AS Image, Bid_Code, Item, Qty
                                    from BidPostEntry where Bid_Code = %s """
                cursor.execute(sql_img, (Bid_Code, ))
                bid_img = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                print(bid_img)
                
                sql_ = """ select '/media/BID/Trims/' + SUBSTRING(P.Image, 8, LEN(P.Image)) AS Image, P.Bid_Code, P.Row_Id, P.Style_No
                                ,BV.Vendor_Code ,BV.Vendor_Name, B.Buyer_Name, M.Mail_Status, M.Mail_Count ,BV.Mobile_No 
                                ,P.Cat_Code ,C.Cat_Name,
                                P.Sub_Cat_Code ,S.Sub_Cat_Name ,P.Item ,P.Size ,P.Brand ,P.Quality ,P.Qty ,V.Vendor_Rate ,V.Vendor_Remark,
                                CASE 
                                    WHEN V.Approved_Status = 1 THEN 'APPROVED' 
                                    ELSE '' END AS  Approved_Status,
                                CAST(V.Entry_On as Date) as Vendor_Entry_datetime ,V.Approved_On,
                                V.Approved_by, E.EmpName ---, ISNULL(P.Approval_Rate, '') as Approval_Rate
                                ,V.Quoted_Rate, V.Revised_Vendor_Rate,
                                (
                                    SELECT TOP 1 P.Approval_Rate FROM Bid_Vendor_Rate VR 
                                    WHERE VR.Bid_Code = P.Bid_Code AND VR.Row_Id = P.Row_Id AND VR.Approved_Status = 1 
                                    AND bv.Vendor_Code = VR.Vendor_Code
                                ) AS Approval_Rate
                                from BidPostEntry P 
                                join BID_Vendor BV on P.Cat_Code = BV.Category and BV.active = 1
                                join Bid_Category C on P.Cat_Code = C.Cat_Code
                                join Bid_Mail_Status M on P.Bid_Code = M.Bid_Code and BV.Vendor_Code = M.Vendor_Code
                                left join Bid_SubCategory S on P.Sub_Cat_Code = S.Sub_Cat_Code
                                left join Bid_Vendor_Rate V on P.Bid_Code = V.Bid_Code and P.Row_Id = V.Row_Id AND BV.Vendor_Code = V.Vendor_Code
                                left join EmployeeDetails E on V.Approved_by = E.EmpCode
                                left join Buyer_Mt B on P.Buyer_Code = B.App_Buyer_Code
                                where P.Bid_Code = %s and M.Mail_Status = 1 """
                                
                if Content == 'Approval':
                    sql_ += """ and V.Approved_Status = 1 """
                                
                sql_ += """ ORDER BY
                                P.Item,  -- Order by Item first
                                CASE 
                                    WHEN V.Vendor_Rate IS NULL THEN 1 ELSE 0 
                                END,  -- Push NULL Vendor_Rate to the end
                                V.Vendor_Rate ASC -- Then order by Vendor_Rate in ascending order """
                                
                                    
                cursor.execute(sql_, (Bid_Code, ))
                all_participants = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                
                formatted_data = []
                
                for row in all_participants:
                    is_exists = False
                    for item in formatted_data:
                        if row['Vendor_Code'] == item['Vendor_Code']:
                            is_exists = True
                            
                            item['Images'].append({ 'Image': row['Image'] })
                            item['Styles'].append({ 'Style_No': row['Style_No'] })
                            item['Categories'].append({ 'Cat_Code': row['Cat_Code'], 'Cat_Name': row['Cat_Name'] })
                            item['SubCategories'].append({ 'Sub_Cat_Code': row['Sub_Cat_Code'], 'Sub_Cat_Name': row['Sub_Cat_Name'] })
                            item['items'].append({ 'Item': row['Item'] })
                            item['Sizes'].append({ 'Size': row['Size'] })
                            item['Brands'].append({ 'Brand': row['Brand'] })
                            item['Qualities'].append({ 'Quality': row['Quality'] })
                            item['Quantites'].append({ 'Qty': row['Qty'] })
                            item['Vendor_Rates'].append({ 'Vendor_Rate': row['Vendor_Rate'] })
                            item['Ishman_Rates'].append({ 'Quoted_Rate': row['Quoted_Rate'] })
                            item['Revised_Vendor_Rates'].append({ 'Revised_Vendor_Rate': row['Revised_Vendor_Rate'] })
                            item['Vendor_Remarks'].append({'Vendor_Remark': row['Vendor_Remark']})
                            item['apr_status'].append({'Approved_Status': row['Approved_Status']})
                            item['Approval_Rate_Remarks'].append({'Approval_Rate': row['Approval_Rate']})
                            item['vendor_entrytime'].append({ 'Vendor_Entry_datetime' : row['Vendor_Entry_datetime'] })
                            break
                            
                    if not is_exists:
                        formatted_data.append({
                            'Bid_Code': row['Bid_Code'],
                            'Row_Id': row['Bid_Code'], 
                            'Vendor_Code': row['Vendor_Code'],
                            'Vendor_Name': row['Vendor_Name'],
                            'Buyer_Name': row['Buyer_Name'],
                            'Mail_Status': row['Mail_Status'],
                            'Mobile_No': row['Mobile_No'],
                            'Images': [{ 'Image': row['Image'] }],
                            'Styles': [{ 'Style_No': row['Style_No'] }],
                            'Categories': [{ 'Cat_Code': row['Cat_Code'], 'Cat_Name': row['Cat_Name'] }],
                            'SubCategories': [{'Sub_Cat_Code': row['Sub_Cat_Code'], 'Sub_Cat_Name': row['Sub_Cat_Name']}],
                            'items': [{ 'Item': row['Item'] }],
                            'Sizes': [{ 'Size': row['Size'] }],
                            'Brands': [{ 'Brand': row['Brand'] }],
                            'Qualities': [{'Quality': row['Quality']}],
                            'Quantites': [{'Qty': row['Qty']}],
                            'Vendor_Rates': [{'Vendor_Rate': row['Vendor_Rate']}],
                            'Ishman_Rates': [{'Quoted_Rate': row['Quoted_Rate']}],
                            'Revised_Vendor_Rates': [{'Revised_Vendor_Rate': row['Revised_Vendor_Rate']}],
                            'Vendor_Remarks': [{'Vendor_Remark': row['Vendor_Remark']}],
                            # 'Approved_Status': row['Approved_Status'],
                            'apr_status': [{'Approved_Status': row['Approved_Status']}],
                            'vendor_entrytime': [{ 'Vendor_Entry_datetime' : row['Vendor_Entry_datetime'] }],
                            'Approval_Rate_Remarks': [{ 'Approval_Rate' : row['Approval_Rate'] }],
                            'Approved_On': row['Approved_On'],
                            'Approved_by': row['Approved_by'],
                            'EmpName': row['EmpName'],
                        })
        
                
                print('all_participants : ', all_participants)
        
        context = {
            "base_rights" : request.base_rights,
            "formatted_data" : formatted_data,
            "bid_img" : bid_img,
        }
        
        return render(request,'bid_print.html' ,context)
    
    def post(self, request):
        return redirect('BidPrintPage')