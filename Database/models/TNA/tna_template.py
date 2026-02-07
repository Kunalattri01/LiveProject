from django.db import models
from Database.models import *

class Tna_Template_Mt(models.Model):
    id = models.AutoField(db_column="Id",primary_key=True)
    tna_template_mt_id = models.IntegerField(db_column='Tna_Template_Mt_Id',unique=True)
    description = models.CharField(max_length=150,db_column="Description",unique=True)
    days_from = models.IntegerField(db_column='Days_From')
    days_to = models.IntegerField(db_column='Days_To')
    buyer_code = models.ForeignKey(Buyer_Mt,on_delete=models.CASCADE,db_column='Buyer_Code',to_field='buyer_code')
    order_grp = models.ForeignKey(OrderGroup,on_delete=models.CASCADE,db_column='Order_Grp',to_field='order_group_code')
    dgm = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column='DGM',to_field='empcode')
    created_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column='Created_By',to_field='empcode',related_name='Tna_Creator')
    created_at = models.DateTimeField(db_column='Created_At',auto_now_add=True)
    updated_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column='Updated_By',to_field='empcode',null=True,blank=True,related_name='Tna_Updator')
    updated_at = models.DateTimeField(db_column='Updated_At',null=True,blank=True)
    
    class Meta:
        db_table = 'Tna_Template_Mt'
        
        
class Tna_Template_Dt(models.Model):
    
    id = models.AutoField(db_column='Id',primary_key=True)
    tna_template_mt_id = models.ForeignKey(Tna_Template_Mt,on_delete=models.CASCADE,db_column='Tna_Template_Mt_Id',to_field='tna_template_mt_id')
    seq_no = models.IntegerField(db_column='Seq_No')
    activity = models.ForeignKey(Activity,on_delete=models.CASCADE,db_column='Activity_Name',to_field='activity_id')
    sub_activity = models.ForeignKey(SubActivity,on_delete=models.CASCADE,db_column="Sub_Activity_Name",to_field='sub_activity_id')
    days_from = models.CharField(max_length=50,db_column='Days_From')
    days_req = models.IntegerField(db_column='Days_Req')
    base_activity = models.ForeignKey(Activity,on_delete=models.CASCADE,db_column='Base_Activity',to_field='activity_id',related_name='tna_base_activity')
    base_sub_activity = models.ForeignKey(SubActivity,on_delete=models.CASCADE,db_column='Base_Sub_Activity',to_field='sub_activity_id',related_name='tna_sub_base_activity')
    display_status = models.BooleanField(default=0,db_column="Display_Status")
    created_at = models.DateTimeField(auto_now_add=True,db_column='Created_At')
    created_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Created_By",to_field='empcode')
    updated_at = models.DateTimeField(db_column='Updated_At',null=True,blank=True)
    Updated_By = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column="Updated_By",to_field='empcode',related_name='tna_dt_updated_by',null=True,blank=True)
    
    class Meta:
        db_table = 'Tna_Template_Dt'
    
    
    
    
    
    