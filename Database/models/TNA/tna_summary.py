from django.db import models
from Database.models import *

class Tna_Comm_History(models.Model):
    id = models.AutoField(db_column="Id",primary_key=True)
    # order_no = models.ForeignKey(CBRMt,on_delete=models.CASCADE,db_column='Order_No',to_field='order_no', related_name='tna_comm_histories')
    order_no = models.CharField(max_length=100,db_column="Order_No")
    # cbr_code = models.ForeignKey(CBRMt,on_delete=models.CASCADE,db_column='Cbr_Code',to_field='cbr_code', related_name='tna_comm_histories_cbr')
    inq_code =  models.CharField(max_length=100,db_column="INQ_Code")
    tna_code = models.ForeignKey(Tna_Mt,on_delete=models.CASCADE,db_column='Tna_Code',to_field='tna_code', related_name='tna_comm_histories_tna')
    activity = models.ForeignKey(Activity,on_delete=models.CASCADE,db_column='Activity',to_field='activity_id')
    sub_activity = models.ForeignKey(SubActivity,on_delete=models.CASCADE,db_column='Sub_Activity',to_field='sub_activity_id')
    comment = models.TextField(db_column='Comment')
    entry_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column='Entry_By',to_field='empcode')
    entry_date = models.DateTimeField(auto_now_add=True,db_column="Entry_Date")
    comm_person = models.CharField(max_length=20,db_column='Comm_Person',null=True,blank=True)
    
    class Meta:
        db_table = 'Tna_Comm_History'