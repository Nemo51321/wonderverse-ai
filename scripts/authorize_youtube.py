"""Run locally once to authorize YouTube upload and thumbnail permissions."""
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
SCOPES=["https://www.googleapis.com/auth/youtube.upload","https://www.googleapis.com/auth/youtube.force-ssl"]
def main():
    client=Path("client_secret.json")
    if not client.is_file():
        raise SystemExit("Download your OAuth Desktop client JSON from Google Cloud and save it as client_secret.json. Never commit it.")
    flow=InstalledAppFlow.from_client_secrets_file(str(client),SCOPES)
    credentials=flow.run_local_server(port=0,access_type="offline",prompt="consent")
    Path("token.json").write_text(credentials.to_json(),encoding="utf-8")
    print("Authorization saved to token.json. Keep it secret; do not commit or share it.")
if __name__=="__main__": main()
