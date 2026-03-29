from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated
from .Serializer import WalletSerializer, TatMarketSerializer
from DocumentExtraction.helpers import get_network_value
from .models import TTTWallet, Wallet, TatMarket
from rest_framework.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404


class ConvertTTTtoTAT(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        data = request.data
        try:
            tat = Wallet.objects.get(user=user)
        except Wallet.DoesNotExist:
            raise PermissionDenied({"message":"Wallet Does not Exist"})
        try:
            ttt = TTTWallet.objects.get(user=user)
        except Wallet.DoesNotExist:
            raise PermissionDenied({"message":"Wallet Does not Exist"})

        TAT = tat.earned_coin
        network = get_network_value()


        if data.get("tat") and data.get("tat") > TAT:
            tat.earned_coin -= TAT
            ttt.balance += (TAT * network)
            tat.save()
            ttt.save()
            return Response({"message": f"Your current balance is {tat.current_balance}"})
        else:
            raise PermissionDenied({"message": f"You have insufficient balance"})


class ConvertTATtoTTT(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        data = request.data
        try:
            tat = Wallet.objects.get(user=user)
        except Wallet.DoesNotExist:
            raise PermissionDenied({"message":"Wallet Does not Exist"})
        try:
            ttt = TTTWallet.objects.get(user=user)
        except Wallet.DoesNotExist:
            raise PermissionDenied({"message":"Wallet Does not Exist"})

        TTT = ttt.balance
        network = get_network_value()

        if data.get("ttt") and data.get("ttt") > TTT:
            ttt.balance -= TTT
            tat.current_balance += (TTT / network)
            tat.save()
            ttt.save()
            return Response({"message": f"Your current balance is {tat.current_balance}"})
        else:
            raise PermissionDenied({"message": f"You have insufficient balance"})


class WalletView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        wallet = get_object_or_404(Wallet, user=request.user)
        ttt = wallet.earned_coin * get_network_value()
        wallet = WalletSerializer(instance=wallet).data
        return Response({**wallet, "ttt":ttt}, status=200)


class TatMarketView(ModelViewSet):
    queryset = TatMarket.objects.all()
    serializer_class = TatMarketSerializer
