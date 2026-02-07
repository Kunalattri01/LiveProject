from django import template
from datetime import date, datetime

register = template.Library()

@register.filter
def indian_format(value):
    if value is None:
        return "0"  # Handle None case
    
    # Remove commas from the entire value first
    if isinstance(value, str):
        value = value.replace(',', '')
    
    try:
        # Convert value to a string, handle potential decimal values
        value = str(int(float(value)))
    except (ValueError, TypeError):
        return value  # Return original value if there's an error

    # Prepare the result
    if len(value) <= 3:
        return value  # If the number has 3 or fewer digits, return it as is

    # Split into last three digits and the rest
    last_three_digits = value[-3:]  # Get last three digits
    remaining_digits = value[:-3]  # Get all but the last three digits
    # updated_remaining_digits = remaining_digits.replace(',', '')  # Remove this , comma from the remaining_digits

    # Add commas for the Indian numbering system
    if remaining_digits:
        # Add commas for every two digits in the remaining part
        remaining_digits = remaining_digits[::-1]  # Reverse the remaining digits for easier processing
        groups = [remaining_digits[i:i+2] for i in range(0, len(remaining_digits), 2)]  # Group every 2 digits
        result = ','.join(groups)[::-1]  # Join and reverse back to original order
        result += ',' + last_three_digits  # Combine with last three digits
    else:
        result = last_three_digits

    return result  # Return the formatted number



@register.filter
def format_number(value):
    try:
        # Remove existing commas, if any
        value = str(value).replace(',', '')
        
        # Separate integer and decimal parts
        if '.' in value:
            integer_part, decimal_part = value.split('.')
            decimal_part = '.' + decimal_part[:2]  # Keep only 2 decimal digits
        else:
            integer_part = value
            decimal_part = ''

        # Reverse the integer part for processing
        rev = integer_part[::-1]

        # First group (3 digits), then every 2 digits
        groups = [rev[:3]]
        rev = rev[3:]
        while rev:
            groups.append(rev[:2])
            rev = rev[2:]

        formatted_int = ','.join(groups)[::-1]

        return formatted_int + decimal_part
    except (ValueError, TypeError):
        return value
    
    
@register.filter(name="truncate_chars")
def truncate_chars(value,length=15):
    """ Truncate the text if longer than the specified length and adds ellipsis if needed  """
         
    return value[:length] + "..." if isinstance(value, str) and len(value) > length else value # Output: This is a... 
    

@register.filter
def split(value, separator=','):
    return value.split(separator) if value else []

@register.filter
def has_permission(rights_data, perm_code):
    return any(item['Perm_Code'] == perm_code for item in rights_data)

@register.filter
def to_dict(value):
    return dict(value)

@register.filter
def to_date(value):
    if isinstance(value, date):
        return value.strftime("%d-%b-%y")  # format as 15-Aug-25
    if isinstance(value, str):
        try:
            parsed_date = datetime.strptime(value, "%Y-%m-%d").date()
            return parsed_date.strftime("%d-%b-%y")
        except ValueError:
            return ""
    return ""