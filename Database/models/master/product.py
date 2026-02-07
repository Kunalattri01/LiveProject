from django.db import models
from Database.models import *

class Product_Mt(models.Model):
    
    id = models.AutoField(db_column='Id',primary_key=True)
    code_id = models.IntegerField(db_column='Code_Id',unique=True)
    product_name = models.CharField(max_length=100,db_column='Product_Name',unique=True)
    entry_date = models.DateTimeField(db_column='Entry_Date',auto_now_add=True)
    entry_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column='Entry_By',to_field='empcode')
    modified_at = models.DateTimeField(db_column='Modified_At',blank=True,null=True)
    modified_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column='Modified_By',to_field='empcode',related_name='product_mt_modified',null=True,blank=True)
    active = models.BooleanField(db_column='Active',default=True)
    
    class Meta:
        db_table = 'Product_Mt'
    
