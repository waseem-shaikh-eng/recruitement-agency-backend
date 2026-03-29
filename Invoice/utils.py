import random
import re
from django.utils.text import slugify


def create_new_ref_number():
    return str(random.randint(1000000000, 9999999999))

def unique_invoice_id(instance, new_slug='NA'):
    invoice = f"{instance.purchased_by.first_name[0]}{instance.purchased_by.last_name[0]}{instance.billing_date}"
    Klass = instance.__class__
    qs_exists = Klass.objects.filter(invoice_id=invoice).exists()
    if qs_exists:
        return unique_invoice_id(instance, new_slug=new_slug)
    return invoice
