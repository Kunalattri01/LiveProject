from django.db import models
from Database.models import *

# Create your models here.

class bomhandover(models.Model): 
    buyer_code = models.ForeignKey(Buyer_Mt, on_delete=models.CASCADE, db_column="buyer_code", to_field="app_buyer_code")
    style_no = models.CharField(max_length=50)
    order_no = models.CharField(max_length=50)
    bom_entry_date = models.DateField()
    bom_submitted = models.BooleanField(default=False)
    bom_submit_date = models.DateTimeField(null=True,blank=True)
    handover_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column='handover_by', to_field='empcode', null=True)
    bom_received = models.BooleanField(default=False, null=True)
    bom_receive_date = models.DateTimeField(null=True) 
    receive_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column='receive_by', to_field='empcode',related_name="bom_received_by", null=True)
    merchandiser=models.CharField(max_length=50)
    shipped_status = models.CharField(max_length=2,db_column='Shipped_Status',null=True,blank=True)
    
    class Meta:
        db_table = 'bomhandover'
    
class bom_handover_comment(models.Model):
    comment_id = models.IntegerField(null=True)
    buyer_code = models.ForeignKey(Buyer_Mt, on_delete=models.CASCADE, to_field="app_buyer_code")
    merchant_date = models.DateTimeField(null=True)
    merchant_comments = models.CharField(max_length=200, null=True, default="None")
    store_date = models.DateTimeField(null=True)
    store_comments = models.CharField(max_length=200,null=True, default="None")

    class Meta:
        db_table = 'bom_handover_comment'

