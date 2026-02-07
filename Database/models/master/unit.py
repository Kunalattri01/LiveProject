from django.db import models
from Database.models import * 

class Unit(models.Model):
    id = models.AutoField(primary_key=True,db_column="Id")
    code_id = models.IntegerField(db_column="Code_Id")
    unit_code = models.CharField(max_length=15,db_column="Unit_Code",unique=True)
    unit_name = models.CharField(max_length=500, db_column="Unit_Name")
    unit_address1 = models.CharField(max_length=300 , db_column = "Unit_Address1")
    unit_address2 = models.CharField(max_length=300 ,db_column = "Unit_Address2")
    unit_city = models.ForeignKey(City, on_delete = models.CASCADE , db_column="Unit_City" , to_field="city_code")
    unit_state = models.ForeignKey(State, on_delete = models.CASCADE , db_column="Unit_State" , to_field="auto_state_code")
    unit_country = models.ForeignKey(Country, on_delete = models.CASCADE , db_column="Unit_Country" , to_field="auto_country_code")
    created_at = models.DateField(db_column="Created_At" , auto_now_add = True)
    # created_by = models.ForeignKey(Employee , on_delete=models.CASCADE , db_column="Created_By" , to_field="empcode", related_name="unit_entry_by")
    update_at = models.DateField(db_column="Update_At",blank= True, null = True)
    # update_by = models.ForeignKey(Employee , on_delete=models.CASCADE , db_column = "Update_By",blank= True, null = True, to_field="empcode" , related_name="unit_update_by")
    active = models.BooleanField(default=True,db_column="Active")
    gst_no = models.CharField(max_length=50,db_column="GST_NO",null=True,blank=True)
    email = models.CharField(max_length=50,db_column="Email_Id",null=True,blank=True)
    apps_location = models.CharField(max_length=50,db_column="APPS_Location",null=True,blank=True)
    web_address = models.CharField(max_length=50,db_column="Web_Address",null=True,blank=True)
    zip_code = models.IntegerField(db_column='ZIP_Code',blank=True,null=True)
    tin_no = models.CharField(max_length=50,db_column="TIN_Code",null=True,blank=True)
    cst_no = models.CharField(max_length=50,db_column="CST_No",null=True,blank=True)
    fax = models.CharField(max_length=50,db_column="FAX",null=True,blank=True)
    unit_type = models.CharField(max_length=50,db_column="Unit_Type",null=True,blank=True) 
    tel_no = models.CharField(max_length=50,db_column="Tel_No",null=True,blank=True)
    ie_code = models.CharField(max_length=50,db_column='IE_Code',null=True,blank=True)
    company_name = models.CharField(max_length=100,db_column='Company_Name',null=True,blank=True)
    # unit_name = models.CharField(max_length=150 , db_column="Unit_Name")
    # country_name = models.CharField(max_length=100,db_column='Country_Name')
    # unit_code
    class Meta:
        db_table = "Unit"