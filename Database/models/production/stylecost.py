from django.db import models
from Database.models import Unit, Buyer_Mt , Line,Employee

class StyleCostCMT(models.Model):
    id = models.AutoField(primary_key=True ,db_column="Id")
    code_id = models.IntegerField(db_column='Code_id')
    stylecost_code = models.CharField(max_length=150,db_column="StyleCost_Code",unique=True)
    running_date = models.DateField(db_column="Running_Date")
    sam = models.FloatField(db_column="Sam",default=0)
    cut_pressman = models.FloatField(default=0,db_column="Cut_PressMan")
    tailors = models.FloatField(db_column="Tailors",default=0)
    helpers = models.FloatField(default=0,db_column="Helpers")
    checkers = models.FloatField(default=0,db_column="Checkers")
    superwiser = models.FloatField(default=0,db_column="SuperWiser")
    target_output = models.IntegerField(db_column="Target_Output")
    actual_output = models.IntegerField(db_column="Actual_Output")
    target_line_efficiency = models.FloatField(db_column="Target_Line_Efficiency")
    achieved_line_efficiency = models.FloatField(db_column="Achieved_Line_Efficiency")
    total_expense = models.FloatField(db_column="Total_Expense")
    achieved_cost = models.FloatField(db_column="Achieved_Cost")
    target_cost = models.FloatField(db_column="Target_Cost")
    cost_difference = models.FloatField(db_column="Cost_Difference")
    remarks = models.CharField(db_column="Remarks", max_length=150)
    entry_on = models.DateTimeField(db_column="Entry_on",auto_now_add=True)
    unit = models.ForeignKey(Unit, on_delete=models.CASCADE , db_column="Unit", to_field="unit_code")
    buyer = models.ForeignKey(Buyer_Mt, on_delete=models.CASCADE , db_column="Buyer", to_field="buyer_code")
    style_no = models.CharField(max_length=150,db_column="Style_No")
    line_name = models.ForeignKey(Line,on_delete=models.CASCADE,db_column="Line_Name",null=True , blank = True , to_field="line_code")
    entry_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Entry_By", to_field="empcode",null=True ,blank = True)
    closed_status = models.BooleanField(db_column="Closed_Status",default=False,null=True,blank=True)
    Season = models.CharField(max_length=15,db_column="Season",null=True,blank=True)

    class Meta:
        db_table = "StyleCostCMT"


class StyleCostMt(models.Model):
    stylecost_code = models.ForeignKey(StyleCostCMT,on_delete=models.CASCADE,to_field="stylecost_code", db_column="StyleCost_Code",related_name="StyleCostCMT")
    order_qty = models.IntegerField(default=0,db_column="Order_Qty")
    # running_date = models.DateField(db_column="Running_Date")
    style_no = models.CharField(max_length=150,db_column="Style_No")
    # buyer = models.ForeignKey(Buyer_Mt, on_delete=models.CASCADE , db_column="Buyer", to_field="buyer_code")
    ob_attached = models.ImageField(db_column="OB_Attached",upload_to='IE/OB/')
    garment_pic = models.ImageField(db_column="Garment_Pic", upload_to='IE/Garment/')
    entry_on = models.DateTimeField(db_column="Entry_on",auto_now_add=True,null=True , blank = True)
    entry_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Entry_By", to_field="empcode",null=True,blank = True)
    closed_status = models.BooleanField(db_column="Closed_Status", default=False, null=True, blank=True)
    Season = models.CharField(max_length=15,db_column="Season",null=True,blank=True)
    
    class Meta:
        db_table = "StyleCostMt"

