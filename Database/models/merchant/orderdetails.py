from django.db import models
from Database.models import Buyer_Mt, Employee, OrderGroup, Product_Mt, Season_Mt

class CBRMt(models.Model):
    
    cbr_date = models.DateField(null=True, blank=True,db_column="CBR_Date")
    cbr_code = models.CharField(max_length=100, db_column="CBR_Code",unique = True)
    code_id = models.IntegerField(db_column='Code_Id')
    buyer_code = models.ForeignKey(Buyer_Mt, on_delete = models.CASCADE,db_column="Buyer_code", to_field = "buyer_code")
    style_no = models.CharField(max_length=35, db_column="Style_No",unique=True)
    order_no = models.CharField(max_length=100, db_column="Order_No",unique=True)
    order_rcv_date = models.DateField(db_column="Order_RCV_Date")
    product_category = models.ForeignKey(Product_Mt,on_delete=models.CASCADE,db_column='Product_Category',to_field='code_id')
    season = models.ForeignKey(Season_Mt,on_delete=models.CASCADE,db_column='Season',to_field='code_id')
    order_group = models.ForeignKey(OrderGroup,on_delete=models.CASCADE, to_field="order_group_code", db_column='Order_Group',blank=True, null=True)
    
    shell_fab_type = models.TextField(blank=True, null=True,db_column="Shell_Fabric_Type")
    shell_fab_qlty = models.TextField(blank=True, null=True,db_column="Shell_Fabric_Quality")
    shell_sustainable_fab = models.TextField(blank=True, null=True,db_column="Shell_Sustainable_Fabric")
    shell_fab_width = models.FloatField(db_column="Shell_Fabric_Width")
    shell_fab_avg = models.FloatField(db_column="Shell_Fabric_Average")
    # shell_fab_width = models.CharField(max_length=200,db_column="Shell_Fabric_Width",default = 0)
    # shell_fab_avg = models.CharField(max_length=200,db_column="Shell_Fabric_Average",default = 0)
    
    lining_fab_qlty = models.TextField(blank=True, null=True,db_column="Lining_Fabric_Quality")
    lining_sustainable_fab = models.TextField(blank=True, null=True,db_column="Lining_Sustainable_Fabric")
    lining_fab_width = models.FloatField(db_column="Lining_Fabric_Width",blank=True, null=True)
    lining_fab_avg = models.FloatField(db_column="Lining_Fabric_Average",blank=True, null=True)
    
    process_type = models.TextField(blank=True, null=True,db_column="Process_Type")
    pcd_date = models.DateField(db_column="PCD_Date")
    contains_lining = models.BooleanField(default=0,db_column="Contains_Lining")
    currency_code = models.CharField(max_length=50,db_column="Currency_Code")
    
    dgm = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="DGM", to_field="empcode", related_name="cbr_dgm")
    entry_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Entry_By", to_field="empcode", related_name="cbr_entry_by")
    entry_date = models.DateTimeField(db_column="Entry_Date", auto_now_add = True)
    update_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Update_By", to_field="empcode", related_name="cbr_update_by",blank=True, null = True)
    update_date = models.DateTimeField(null=True, blank=True,db_column="Update_Date")
    garment_pic = models.ImageField(null=True, blank=True,db_column="Garment_Pic",upload_to='uploaded_images/')  # nvarchar(max) maps to TextField
    confirm_mail = models.ImageField(null=True, blank=True,db_column="Confirm_Mail", upload_to='confirm_mail/')
    is_cancel = models.BooleanField(default = False, db_column="Is_Cancel")
    cancel_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Cancel_By", to_field="empcode", related_name="cbr_cancel_by",blank=True, null = True)
    cancel_date = models.DateTimeField(null=True, blank=True,db_column="Cancel_Date")
    
    
    # description = models.TextField(db_column="Description")
    # fod_date = models.DateField(db_column="FOD_Date",blank=True,null= True)
    # fabric_type = models.TextField(blank=True, null=True,db_column="Fabric_Type")
    # fabric_quality = models.TextField(blank=True, null=True,db_column='Fabric_Quality')
    # fabric_quality = models.ManyToManyField(FabricQuality, blank=True,null=True,db_column="Fabric_Quality")
    # width = models.CharField(max_length=200,db_column="Width",default = 0)
    # avg = models.CharField(max_length=200,db_column="Average",default = 0)
    # trims = models.TextField(blank=True, null=True,db_column="Trims",default = 0)  # nvarchar(max) maps to TextField
    # remarks = models.TextField(null=True, blank=True,db_column="Remarks")  # nvarchar(max) maps to TextField
    # approx_sam = models.FloatField(db_column="Approx_Sample",default = 0)   
    # rate = models.FloatField(db_column="Rate",default=0)
    # sustanable_fab = models.TextField(blank=True, null=True,db_column="Sustainable_Fabric")
    # greige_status = models.CharField(max_length=100,db_column="greige_status")
    # certificate_code = models.TextField(db_column="Certificate_Code",blank=True,null = True)


    #  ----------------------- for future need ----------------------- 
    # pay_code = models.CharField(max_length=100, null=True, blank=True,db_column="Pay_Code")
    
    # ------------------------------ need masters ------------------------------  
    

    class Meta:
        db_table = 'CBR_Mt' 



class CBRDt(models.Model):
    cbr_code = models.ForeignKey(CBRMt, on_delete= models.CASCADE, db_column="CBR_Code", to_field="cbr_code", related_name="cbr_dt")
    hit = models.CharField(db_column="HIT", max_length=25)
    ex_factory_date = models.DateField(db_column="Ex_Factory_Date")
    qty = models.IntegerField(default = 0, db_column="Qty")
    
    class Meta:
        db_table = 'CBR_Dt'
