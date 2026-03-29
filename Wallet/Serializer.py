from rest_framework import serializers
from .models import Wallet, TatMarket


class WalletSerializer(serializers.ModelSerializer):

    class Meta:
        model = Wallet
        exclude = ["id"]


class TatMarketSerializer(serializers.ModelSerializer):

    class Meta:
        model = TatMarket
        fields = "__all__"
