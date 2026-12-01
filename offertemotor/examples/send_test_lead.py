"""Send a test lead to a running OfferteMotor server.

Usage (server must be running in another terminal):
  python examples/send_test_lead.py <api-token>
  python examples/send_test_lead.py <api-token> "Uw eigen vraag als klant"
"""
import json
import sys
import urllib.error
import urllib.request

CLIENT_ID = "voorbeeld-warmtepompen"
URL = f"http://127.0.0.1:8080/webhook/lead/{CLIENT_ID}"

if len(sys.argv) < 2:
    sys.exit(__doc__)
token = sys.argv[1]
message = sys.argv[2] if len(sys.argv) > 2 else (
    "Wij willen onze gasketel vervangen door een warmtepomp. Rijwoning uit 1975. Wat kost dat ongeveer?")

lead = {"name": "Sofie Peeters", "email": "sofie@example.com", "postcode": "2440", "message": message}
req = urllib.request.Request(URL, data=json.dumps(lead).encode(), method="POST",
                             headers={"Content-Type": "application/json", "X-Api-Token": token})
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # always talk to localhost directly
try:
    with opener.open(req, timeout=120) as r:
        print("OK:", r.read().decode())
        print("Look at the server terminal for Claude's reply and the alert to the owner.")
except urllib.error.HTTPError as e:
    print("Server answered with an error:", e.code, e.read().decode())
except urllib.error.URLError as e:
    print("Could not reach the server. Is 'python -m offertemotor serve' running in the other terminal?", e.reason)
