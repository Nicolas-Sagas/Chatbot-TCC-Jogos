import requests

CLIENT_ID = "4u17z8s4sjzcyq7nw2dzgjput1jgst"   # ← use o mesmo ID da sua app Twitch
ACCESS_TOKEN = "uksdjlazeq0pi7c3x0mz05su3lmlzp"     # ← copie o access_token retornado no teste anterior

headers = {
    "Client-ID": CLIENT_ID,
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Accept": "application/json",
    "Content-Type": "text/plain"
}

query = "fields name, summary, first_release_date; limit 5;"
resp = requests.post("https://api.igdb.com/v4/games", headers=headers, data=query)

print("Status:", resp.status_code)
print("Resposta:")
print(resp.text)
