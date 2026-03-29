from django.contrib import admin
from .models import *


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ['wallet_id', 'user', 'current_balance', 'expense', 'feedback_coin', 'purchased_coin', 'earned_coin', 'usd_wallet']
    list_filter = ['wallet_id', 'user']


@admin.register(TatMarket)
class TatMarketAdmin(admin.ModelAdmin):
    list_display = ["title", "price", "talent_token", "token_bonus"]
