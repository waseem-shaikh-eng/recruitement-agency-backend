from masterdata.models import CoinsPerMillion
import json
import requests as req

def uploadCoins():
    query = CoinsPerMillion.objects.all().order_by("resume_permillion")
    for q in query:
        print(q.to_dict())
        res = req.post("https://xtalentru.com/api/api/coins/", data=q.to_dict(), verify=False)
        print(res.status_code)

uploadCoins()
