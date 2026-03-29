from Authentication.models import User
from django.utils import timezone
from genesisrecurit.helper import create_uuid
from .models import Wallet, TTTWallet

user = User.objects.all()

def create_wallet_if_not_exist():
    for instance in user:
        create_walllet(instance)

def create_walllet(instance):
    uid = create_uuid(email=instance.email, current_time=timezone.now, id = instance.uid)
    print("Wallet Creation started")
    try:
        Wallet.objects.get(user = instance)
        print(f"Wallet found for: {instance.full_name()}")
    except Wallet.DoesNotExist:
        wallet = Wallet(user=instance, wallet_id=uid, created_by=instance)
        wallet.save()
        print(f"Wallet created for: {instance.full_name()}")
    try:
        TTTWallet.objects.get(user = instance)
        print(f"TTT Wallet found for: {instance.full_name()}")
    except TTTWallet.DoesNotExist:
        tttwallet = TTTWallet(user=instance, wallet_id=uid, created_by=instance)
        tttwallet.save()
    print("Wallet Creation end")


create_wallet_if_not_exist()
