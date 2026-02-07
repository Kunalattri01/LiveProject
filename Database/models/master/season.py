from django.db import models
from Database.models import Employee

class Season_Mt(models.Model):
    id = models.AutoField(primary_key=True , db_column= "Id")
    code_id = models.IntegerField(db_column="Code_Id",unique=True)
    season_name = models.CharField(max_length=150,db_column='Season_Name',unique=True)
    entry_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column='Entry_By',to_field='empcode')
    entry_date = models.DateTimeField(auto_now_add=True,db_column="Entry_Date")
    modified_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column='Modified_By',to_field='empcode',null=True,related_name='Season_updated')
    modified_at = models.DateTimeField(db_column='Modified_At',null=True)
    active = models.BooleanField(db_column="Active",default=True)
    year = models.IntegerField(db_column="Year", null=True, blank=True)
    
    class Meta:
        db_table = 'Season_Mt'