from django.db import models
from Database.models import *

class Tna_Mt(models.Model):
    id = models.AutoField(db_column="Id",primary_key=True)
    tna_code = models.CharField(max_length=100,db_column="Tna_code",unique=True)
    buyer_code = models.ForeignKey(Buyer_Mt,on_delete=models.CASCADE,db_column="Buyer_Code",to_field="buyer_code")
    # style_no = models.ForeignKey(CBRMt,on_delete=models.CASCADE,db_column="Style_No",to_field="style_no",related_name="CBR_Style")
    # order_no = models.ForeignKey(CBRMt,on_delete=models.CASCADE,db_column="Order_No",to_field="order_no",related_name="CBR_Order")
    style_no = models.CharField(max_length=100,db_column="Style_No")
    order_no = models.CharField(max_length=100,db_column="Order_No")
    lead_time = models.IntegerField(db_column="Lead_Time",null=True,blank=True)
    template_mt_id = models.ForeignKey(Tna_Template_Mt,on_delete=models.CASCADE,db_column="Template_MT_Id",to_field="tna_template_mt_id")
    paycode = models.CharField(db_column="PayCode",max_length=20,null=True,blank=True)
    dgm = models.CharField(db_column="DGM",max_length=20,null=True,blank=True)
    entry_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Entry_By",to_field="empcode",related_name="Entry_on_tnaMt")
    entry_date = models.DateTimeField(auto_now_add=True,db_column="Entry_Date")
    status = models.BooleanField(db_column="Status",default=True)
    auto_no = models.IntegerField(db_column="Auto_No",unique=True)
    # cbr_code = models.ForeignKey(CBRMt,on_delete=models.CASCADE,db_column="Cbr_Code",to_field="cbr_code",related_name="CBR_Unique_Code")
    inq_code =  models.CharField(max_length=100,db_column="INQ_Code")
    updated_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Updated_by",to_field="empcode",null=True,blank=True,related_name="updation_on_tnaMt")
    updated_date = models.DateTimeField(db_column="Updated_Date",null=True,blank=True)
    approved_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Approved_By",null=True,blank=True,to_field="empcode",related_name="tna_mt_approving_person")
    approved_date = models.DateTimeField(db_column="Approved_Date",null=True,blank=True)
    ex_factory_date = models.DateField(db_column='Ex_Factory_Date',null=True,blank=True)
    
    class Meta:
        db_table = "Tna_Mt"
        
class Tna_Dt(models.Model):
    id = models.AutoField(db_column="Id",primary_key=True)
    tna_code = models.ForeignKey(Tna_Mt,on_delete=models.CASCADE,db_column="Tna_Code",to_field="tna_code")
    buyer_code = models.ForeignKey(Buyer_Mt,on_delete=models.CASCADE,db_column="Buyer_Code",to_field="buyer_code")
    style_no = models.CharField(max_length=100,db_column="Style_No")
    order_no = models.CharField(max_length=100,db_column="Order_No")
    # style_no = models.ForeignKey(CBRMt,on_delete=models.CASCADE,db_column="Style_No",to_field="style_no",related_name="styleno_CBR")
    # order_no = models.ForeignKey(CBRMt,on_delete=models.CASCADE,db_column="Order_No",to_field="order_no",related_name="orderno_CBR")
    template_mt_id = models.ForeignKey(Tna_Template_Mt,on_delete=models.CASCADE,db_column="Template_Mt_Id",to_field="tna_template_mt_id")
    template_dt_id = models.ForeignKey(Tna_Template_Dt,on_delete=models.CASCADE,db_column="Template_Dt_Id",to_field="id")
    days_from  = models.CharField(max_length=50,db_column="Days_From")
    days_req = models.IntegerField(db_column="Days_Req",default=0)
    activity = models.ForeignKey(Activity,on_delete=models.CASCADE,db_column="Activity",to_field="activity_id")
    sub_activity = models.ForeignKey(SubActivity,on_delete=models.CASCADE,db_column="Sub_Activity",to_field="sub_activity_id")
    base_activity = models.ForeignKey(Activity,on_delete=models.CASCADE,db_column="Base_Activity",to_field="activity_id",related_name="tna_dt_base_activity")
    base_sub_activity = models.ForeignKey(SubActivity,on_delete=models.CASCADE,db_column="Base_Sub_Activity",to_field="sub_activity_id",related_name="tna_dt_base_sub")
    plan_date = models.DateField(db_column="Plan_Date")
    tna_status = models.BooleanField(db_column="Tna_Status",default=True)
    pay_code = models.CharField(max_length=50,db_column="Pay_Code",null=True,blank=True)
    dgm = models.CharField(max_length=50,db_column="DGM",null=True,blank=True)
    entry_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Entry_By",to_field="empcode")
    entry_date = models.DateTimeField(db_column="Entry_Date",auto_now_add=True)
    auto_no = models.ForeignKey(Tna_Mt,on_delete=models.CASCADE,db_column="Auto_No",to_field='auto_no',related_name="mt_auto_no")
    updated_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Updated_By",to_field="empcode",null=True, blank=True,related_name="tnaDt_updating_person")
    update_date = models.DateTimeField(db_column="Update_date",null=True,blank=True)
    actual_date = models.DateField(db_column="Actual_Date",null=True, blank=True)
    comment_pdf = models.FileField(upload_to='fit_tna', null=True, blank=True,db_column="Comment_PDF")
    is_approved = models.BooleanField(db_column='Is_Approved', default=False)
    
    class Meta:
        db_table = "Tna_Dt"
    
    
    
    