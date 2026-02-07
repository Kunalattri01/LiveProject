from django.db import models
from Database.models import Unit, Employee, Buyer_Mt

class ppc_allocate(models.Model):
    id = models.AutoField(primary_key=True,db_column="Id")
    allocate_id = models.IntegerField(db_column="Allocate_Id",unique=True)
    buyer_name = models.CharField(max_length=150, db_column="Buyer_Name")
    style_no = models.CharField(max_length=150, db_column="Style_No")
    order_no = models.CharField(max_length=150, db_column="Order_No")
    country_code = models.CharField(max_length=150, db_column="Country_Code")
    order_date = models.DateField(db_column="Order_Date",blank=True,null=True)
    color_combo = models.CharField(max_length=150, db_column="Color_Combo")
    buyer_order_no = models.CharField(max_length=150, db_column="Buyer_Order_No")
    ex_factory = models.DateField(db_column="Ex_Factory",blank=True,null=True)
    quantity = models.IntegerField(db_column="Qty")
    entry_date = models.DateField(max_length=150, db_column="Entry_Date",blank=True,null=True)
    file_handover_date = models.DateField(db_column="File_Handover_Date",blank=True,null=True)
    planning_unit = models.ForeignKey(Unit,on_delete=models.CASCADE,db_column="Planning_Unit",to_field="unit_code",null=True,blank=True)
    plan_date = models.DateField(db_column="Plan_Date",null=True,blank=True)
    plan_user = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Plan_User",to_field="empcode")
    plan_delivery_date = models.DateField(db_column="Plan_Delivery_Date",blank=True,null=True)
    entry_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Entry_By",to_field='empcode',related_name='ppc_entry_person')
    entry_on = models.DateTimeField(db_column="Entry_on",null=True,blank=True)
    attach_file = models.ImageField(upload_to='PPC/',db_column='Attach_File',null=True,blank=True)
    fab_qlty = models.TextField(db_column='Fab_Qlty')
    actual_delv_date = models.DateField(db_column='Actual_Delv_Date',null=True,blank=True)
    pcd_date = models.DateField(db_column='Pcd_Date',null=True,blank=True)
    
    # app_buyer_code = models.ForeignKey(Buyer_Mt,on_delete=models.CASCADE,db_column='App_Buyer_Code',to_field='app_buyer_code')
    # merchant_comment = models.TextField(db_column="Merchant_Comment")
    # ppc_comment = models.TextField(db_column="PPC_Comment")
    
    class Meta:
        db_table = "PPC_ALLOCATE"

class ppc_allocate_log(models.Model):
    id = models.AutoField(primary_key=True,db_column="Id")
    allocate_id = models.ForeignKey(ppc_allocate,on_delete=models.CASCADE,db_column='Allocate_Id', to_field='allocate_id')
    buyer_name = models.CharField(max_length=150, db_column="Buyer_Name")
    style_no = models.CharField(max_length=150, db_column="Style_No")
    order_no = models.CharField(max_length=150, db_column="Order_No")
    country_code = models.CharField(max_length=150, db_column="Country_Code")
    order_date = models.DateField(db_column="Order_Date",blank=True,null=True)
    color_combo = models.CharField(max_length=150, db_column="Color_Combo")
    buyer_order_no = models.CharField(max_length=150, db_column="Buyer_Order_No")
    ex_factory = models.DateField(db_column="Ex_Factory",blank=True,null=True)
    quantity = models.IntegerField(db_column="Qty")
    entry_date = models.DateField(max_length=150, db_column="Entry_Date",blank=True,null=True)
    file_handover_date = models.DateField(db_column="File_Handover_Date",blank=True,null=True)
    planning_unit = models.ForeignKey(Unit,on_delete=models.CASCADE,db_column="Planning_Unit",to_field="unit_code",null=True,blank=True)
    plan_date = models.DateField(db_column="Plan_Date",null=True,blank=True)
    plan_user = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Plan_User",to_field="empcode")
    plan_delivery_date = models.DateField(db_column="Plan_Delivery_Date",blank=True,null=True)
    entry_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Entry_By",to_field='empcode',related_name='ppc_loc_entry_person')
    entry_on = models.DateTimeField(db_column="Entry_on",null=True,blank=True)
    attach_file = models.ImageField(upload_to='PPC/',db_column='Attach_File',null=True,blank=True)
    fab_qlty = models.TextField(db_column='Fab_Qlty')
    actual_delv_date = models.DateField(db_column='Actual_Delv_Date',null=True,blank=True)
    pcd_date = models.DateField(db_column='Pcd_Date',null=True,blank=True)
    # app_buyer_code = models.ForeignKey(Buyer_Mt,on_delete=models.CASCADE,db_column='App_Buyer_Code',to_field='app_buyer_code')
    # merchant_comment = models.TextField(db_column="Merchant_Comment")
    # ppc_comment = models.TextField(db_column="PPC_Comment")
    
    class Meta:
        db_table = "PPC_ALLOCATE_LOG"
        
class ppc_allocate_comment(models.Model):
    id = models.AutoField(db_column="Id",primary_key=True)
    allocate_id = models.ForeignKey(ppc_allocate,on_delete=models.CASCADE,db_column="Allocate_Id",to_field='allocate_id')
    comment = models.TextField(db_column='Comment')
    comm_person = models.CharField(max_length=10,db_column="Comm_Person",null=True,blank=True)
    entry_on = models.DateTimeField(db_column="Entry_on",null=True,blank=True)
    entry_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Entry_By",to_field='empcode')
    
    class Meta:
        db_table = 'PPC_Allocate_Comment'