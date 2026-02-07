from django.db import models
from Database.models import Buyer_Mt,Currency,Employee

class SalesEntry(models.Model):
    id = models.AutoField(primary_key=True,db_column="Id")
    buyer = models.ForeignKey(Buyer_Mt,on_delete=models.CASCADE,db_column='Buyer_Code',to_field="buyer_code")
    invoice_no = models.CharField(max_length=50,db_column='Invoice_No')
    invoice_date = models.DateField(db_column='Invoice_Date')
    invoice_qty = models.IntegerField(db_column='Invoice_Qty',default=0)
    fob_amt = models.IntegerField(db_column='FOB_Amount',default=0)
    currency = models.ForeignKey(Currency,on_delete=models.CASCADE,db_column='Currency',to_field='auto_currency_code')
    ship_date = models.DateField(db_column='Ship_Date')
    style_no = models.CharField(max_length=50,db_column='Style_No')
    remarks = models.CharField(max_length=500,db_column='Remarks',null=True,blank=True)
    entry_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column='Entry_by',to_field='empcode')
    entry_date = models.DateTimeField(auto_now_add=True,db_column='Entry_Date')
    is_deleted = models.BooleanField(default=0,db_column="Is_Deleted")
    delete_remark = models.CharField(max_length=50,db_column='Delete_Remark',null=True,blank=True)
    inr_amt = models.IntegerField(db_column='INR_Amount')
    cartons = models.IntegerField(db_column="Cartoons_Count")
    packinglist_no = models.CharField(max_length=50,db_column="PackingList_No")
    
    class Meta:
        db_table = 'Sales_Entry'
    