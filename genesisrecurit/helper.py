import regex as re

from django.conf import settings
from twilio.rest import Client
from plivo import RestClient
from django.contrib.sites.shortcuts import get_current_site
from django.core.mail import EmailMultiAlternatives
from django.template.loader import get_template
from django.utils import timezone
from django.core import mail
from django.core.mail.backends.smtp import EmailBackend
from django.core.mail import EmailMessage
import random
import hashlib
import uuid
from math import cos, asin, sqrt, pi

def distance(lat1, lon1, lat2, lon2):
    r = 6371 # km
    p = pi / 180

    a = 0.5 - cos((lat2-lat1)*p)/2 + cos(lat1*p) * cos(lat2*p) * (1-cos((lon2-lon1)*p))/2
    return 2 * r * asin(sqrt(a))

def create_uuid(**kwargs):
    data_string = f"".join([str(value) for value in kwargs.values()])
    hash_value = hashlib.sha256(data_string.encode()).digest()
    generated_uuid = uuid.UUID(bytes=hash_value[:16])
    return generated_uuid


def GenerateOTP(n:int = 4):
    start = 10 ** (n - 1)
    end = (10 ** n) - 1
    return random.randint(start,end)


def send_otp_twilio(otp, mobile):
    try:
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        message = client.messages.create(body=f'Twilio -> Your one time password is {otp}',
                                         from_=settings.TWILIO_PHONE_NO,
                                         to=mobile)
        return message.sid
    except Exception as e:
        print(e)
        return e


def send_otp_by_plivo(otp, mobile):
    client = RestClient(settings.PLIVO_ACCOUNT_SID, settings.PLIVO_AUTH_TOKEN)
    message_created = client.messages.create(
        src='72728436367',
        dst=mobile,
        text=f'PLIVO -> Your one time password is {otp}',
    )
    return message_created.api_id


def call_for_otp_by_twilio(otp, mobile):
    client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    response = 'media/response.xml'
    with open(response, 'w+') as file:
        var = file.read()
        file.write(
            f'<?xml version="1.0" encoding="UTF-8"?><Response><Say loop="2">Hello,This is lock trust.Your Login One Time Password Is:-  <prosody rate="70%"><say-as interpret-as="telephone"> {otp}</say-as></prosody></Say></Response>')
    call = client.calls.create(
        to=mobile,
        from_=settings.TWILIO_PHONE_NO,
        url=settings.URL + response
    )
    return call.status


def send_email_otp(name, otp, email):
    message = {
        'user': name,
        'site_name': "Xtalentru",
        'otp': otp,
    }
    mail_subject = "Verify you Xtalentru Account"
    plain_text = get_template('Email/EmailVerification/email_one_time_password_template.txt').render(message)
    htmly = get_template('Email/EmailVerification/email_one_time_password_template.html').render(message)

    msg = EmailMultiAlternatives(mail_subject, plain_text, settings.EMAIL_HOST_USER,
                                 [email])
    msg.attach_alternative(htmly, "text/html")
    msg.send()


def send_email(context, subject, tosend, html_template, txt_template):
    # Hello World
    mail_subject = subject
    plain_text = get_template(txt_template).render(context)
    htmly = get_template(html_template).render(context)

    msg = EmailMultiAlternatives(mail_subject, plain_text, settings.EMAIL_HOST_USER,
                                 [tosend])
    msg.attach_alternative(htmly, "text/html")
    msg.send()


def date_difference(duration: int, by: str):
    ##############################
    # by:=> second, minute, hours, day, week, month, year
    ##############################
    kwarg = {
        f"{by}": int(duration)
    }
    return timezone.now() - timezone.timedelta(**kwarg)


def send_manual_mail(context, subject, to, user_detail, html_template, txt_template):
    plain_text = get_template(txt_template).render(context)
    htmly = get_template(html_template).render(context)
    con = mail.get_connection()
    con.open()
    print('Django connected to the SMTP server')
    host = user_detail.host
    host_user = user_detail.username
    host_pass = user_detail.password
    host_port = user_detail.port
    mail_obj = EmailBackend(
        host=host,
        port=host_port,
        password=host_pass,
        username=host_user,
        timeout=10)
    msg = EmailMultiAlternatives(subject, plain_text, host_user,
                                 [to])
    msg.attach_alternative(htmly, "text/html")
    mail_obj.send_messages([msg])
    mail_obj.close()


def send_email_dynamic(config,  to, subject, body):
    backend = EmailBackend(host=config.host, port=config.port, username=config.username,
                           password=config.password, fail_silently=False)
    email = EmailMessage(subject=subject, body=body, from_email=config.username, to=[to],
                         connection=backend)
    return email.send()


def send_sms_by_twillio(config, mobile, body):
    client = Client(config.sid, config.token)
    message = client.messages.create(body=body,
                                     from_=config.phone,
                                     to=mobile)
    print(message)


def send_sms_by_plivo(config, mobile, body):
    client = RestClient(config.sid, config.token)
    message_created = client.messages.create(
        src=config.phone,
        dst=mobile,
        text=body,
    )
    print(message_created)


def replace_data(from_str, to_str, data):
    compileObj = re.compile(re.escape(from_str), re.IGNORECASE)

    resultantStr = compileObj.sub(to_str, data)

    return resultantStr


class Stack:

    def __init__(self):
        self.num = []

    def push(self, n):
        self.num.append(n)

    def pop(self):
        self.num.pop()

    def top(self):
        if len(self.num) > 0:
            return self.num[-1]
        else:
            return False

    def isEmpty(self):
        n = len(self.num)
        if n > 0:
            return True
        return False

    def __str__(self):
        return ", ".join(self.num)

def prepare_graph(expense, earning):
    context = {"timestamp": [], "earning": [], "expense":[]}
    i,j = 0,0
    m = len(expense)
    n = len(earning)
    while i < m and j<n:
        expense1 = expense[i]
        earning1 = earning[j]
        if expense1["day"].date() == earning1['day'].date():
            context["timestamp"].append(expense1["day"].date())
            context["expense"].append(expense1["total"])
            context["earning"].append(earning1["total"])
            i+=1
            j+=1
        elif expense1["day"].date() < earning1['day'].date():
            context["timestamp"].append(expense1["day"].date())
            context["earning"].append(0)
            context["expense"].append(expense1["total"])
            i+=1
        elif expense1["day"].date() > earning1['day'].date():
            context["timestamp"].append(earning1["day"].date())
            context["expense"].append(0)
            context["earning"].append(earning1["total"])
            j+=1

    while i < m:
        expense1 = expense[i]
        context["timestamp"].append(expense1["day"].date())
        context["expense"].append(expense1["total"])
        context["earning"].append(0)
        i+=1

    while j < n:
        earning1 = earning[j]
        context["timestamp"].append(earning1["day"].date())
        context["expense"].append(0)
        context["earning"].append(earning1["total"])
        j+=1

    return context
