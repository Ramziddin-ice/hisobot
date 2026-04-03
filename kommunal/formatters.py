from decimal import Decimal

def format_money(value, digits=0):
    if value is None:
        return "0"
    return f"{Decimal(value):,.{digits}f}"