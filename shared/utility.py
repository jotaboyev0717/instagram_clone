import re
from rest_framework.exceptions import ValidationError
from django.core.mail import EmailMessage 
import threading
from django.template.loader import render_to_string
import phonenumbers
from phonenumbers import is_valid_number
from decouple import config
from twilio.rest import Client

email_regex = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')  
phone_regex = re.compile(r'^\+?[1-9]\d{1,14}$')
username_regex = re.compile(r'^[a-zA-Z0-9_.-]+$')

def check_email_or_phone(email_or_phone):
    phone_number = phonenumbers.parse(email_or_phone)

    if re.fullmatch(email_regex, email_or_phone):
        email_or_phone = 'email'
    elif phonenumbers.is_valid_number(phone_number):
        email_or_phone = 'phone'
    else:
        data = {
            'status': 'error',
            'message': 'Invalid email or phone number'
        }
        raise ValidationError(data)
    return email_or_phone

def check_user_type(user_input):
    if re.fullmatch(username_regex, user_input):
        return 'username'
    elif re.fullmatch(email_regex, user_input):
        return 'email'
    elif re.fullmatch(phone_regex, user_input):
        return 'phone'
    else:
        data = {
            'status': 'error',
            'message': 'Invalid username, email or phone number'
        }
        raise ValidationError(data)
    return user_input

class EmailThread(threading.Thread):
    def __init__(self, email):
        self.email = email
        threading.Thread.__init__(self)

    def run(self):
        self.email.send()

class Email:
    @staticmethod
    def send_email(data):
        email = EmailMessage(
            subject = data['subject'],
            body = data['body'],
            to = [data['to_email']]
        )
        
        if data.get('content_type') == 'html':
            email.content_subtype = 'html'

        EmailThread(email).start()

def send_email(email, code):
    html_content = render_to_string(
        'email/authentication/activate_account.html',
        {'code': code}
    )
    Email.send_email({
        'subject': 'Register your email',
        'to_email': email,
        'body': html_content,
        'content_type': 'html'
    })

def send_phone_number(phone, code):
    account_sid = config('account_sid')
    auth_token = config('auth_token')
    client = Client(account_sid, auth_token)
    client.messages.create(
        body = f"Your verification code is {code}",
        from_ = "+998502223966",
        to = phone
    )
