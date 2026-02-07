from django.db import models
from Database.models import Employee

class fabric_tna_mt(models.Model):
    id = models.AutoField(primary_key=True ,db_column="Id")
    tna_id = models.IntegerField(unique=True, db_column='Tna_Id')
    buyer_code = models.CharField(max_length=150,db_column="Buyer_Code")
    style_no = models.CharField(max_length=50,db_column='Style_No')
    order_no = models.CharField(max_length=50,db_column="Order_No")
    delivery_date = models.DateField(db_column="Delivery_Date")
    pcd_date = models.DateField(db_column="Pcd_Date")
    entry_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Entry_by",to_field="empcode")
    entry_date = models.DateTimeField(auto_now_add=True,db_column="Entry_Date")
    is_process = models.CharField(max_length=2,db_column='Is_Process')
    ex_order_qty = models.IntegerField(db_column='Ex_Order_Qty', null=True, blank=True)
    
    class Meta:
        db_table = 'Fabric_TNA_Mt'
        
class fabric_tna_dt(models.Model):
    id = models.AutoField(primary_key=True ,db_column="Id")
    tna_id = models.ForeignKey(fabric_tna_mt,on_delete=models.CASCADE,db_column="Tna_Id",to_field="tna_id",related_name='fabric_tna_mts')
    item_code = models.CharField(max_length=150,db_column="Item_Code")
    plan_date = models.DateField(db_column='Plan_Date')
    plan_qty = models.FloatField(db_column='Plan_Qty',default=0)
    
    class Meta:
        db_table = 'Fabric_TNA_Dt'