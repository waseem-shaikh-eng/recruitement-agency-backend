# authentication_views.py
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.conf import settings
import stripe
from Authentication.models.subscription_model import ActiveSubscription, Subscription
from Payment.models import SubscriptionInvoice, TatCoinInvoice
from Wallet.models import TatMarket, Wallet
from bs4 import BeautifulSoup

from genesisrecurit.JwtAuthentication import JwtCustomAuthentication

stripe.api_key = settings.STRIPE_SECRET_KEY

class CreateCheckoutSessionView(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]


    def get(self, request, session):
        user = request.user
        try:
            invoice = SubscriptionInvoice.objects.get(user=user, session_id=session)
            session = stripe.checkout.Session.retrieve(session)
            invoice.status = session['payment_status']
            invoice.save()
            if session.get("payment_status") == 'paid':
                subscription = ActiveSubscription.objects.get(user=user)
                subscription.subscription = invoice.subscription
                subscription.started = timezone.now()
                subscription.save()
            return Response({"message": session['payment_status']})
        except SubscriptionInvoice.DoesNotExist:
            raise PermissionError({"message": "invalid session id"})

    def post(self, request):
        success = request.data["success"]
        fail = request.data["fail"]
        product = request.data["subscription"]
        subscription = Subscription.objects.get(pk = product)
        soup = BeautifulSoup(subscription.description, 'html.parser')
        try:
            session = stripe.checkout.Session.create(
                payment_method_types=['card', 'us_bank_account'],  # customize as needed
                line_items=[{
                    'price_data': {
                        'currency': 'usd',
                        'product_data': {
                            'name': subscription.name,  # Required
                            'description': soup.get_text(separator='\n', strip=True),  # Optional
                        },
                        'unit_amount': int(float(subscription.amount) * 100),  # Amount in cents
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url=success + "?session_id={CHECKOUT_SESSION_ID}",
                cancel_url=fail + "?session_id={CHECKOUT_SESSION_ID}",
            )
            invoice = SubscriptionInvoice.objects.create(subscription=subscription, user=request.user, session_id=session.id)

            # optional: store the checkout url in DB for future reference
            if getattr(session, "url", None):
                invoice.checkout_url = session.url
                invoice.save()
            return Response({'sessionId': session.id,
                             'url': session.url if getattr(session, "url", None) else session.get('url')})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PurchaseTokenSessionView(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, session):
        user = request.user
        try:
            invoice = TatCoinInvoice.objects.get(user=user, session_id=session)
            tatMarket = invoice.tat
            session = stripe.checkout.Session.retrieve(session)
            invoice.status = session['payment_status']
            invoice.save()
            if session.get("payment_status") == 'paid':
                wallet = Wallet.objects.get(user=user)
                wallet.purchased_coin += (tatMarket.talent_token + tatMarket.token_bonus)
                wallet.save()
            return Response({"message": session['payment_status']})
        except SubscriptionInvoice.DoesNotExist:
            raise PermissionError({"message": "invalid session id"})

    def post(self, request):
        success = request.data["success"]
        fail = request.data["fail"]
        product = request.data["tat_id"]

        tatMarket = TatMarket.objects.get(pk = product)
        soup = BeautifulSoup(tatMarket.description, 'html.parser')
        try:
            session = stripe.checkout.Session.create(
                payment_method_types=['card', 'us_bank_account'],  # customize as needed
                line_items=[{
                    'price_data': {
                        'currency': 'usd',
                        'product_data': {
                            'name': tatMarket.title,  # Required
                            'description': soup.get_text(separator='\n', strip=True),  # Optional
                        },
                        'unit_amount': int(float(tatMarket.price) * 100),  # Amount in cents
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url=success + "?session_id={CHECKOUT_SESSION_ID}",
                cancel_url=fail + "?session_id={CHECKOUT_SESSION_ID}",
            )
            TatCoinInvoice.objects.create(tat=tatMarket, user=request.user, session_id=session.id)
            return Response({'sessionId': session.id})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
