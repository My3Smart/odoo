import requests


class CBSApi:

    def __init__(self, base_url, api_key):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key

    def login(self, password, email=None, merchant_code=None):

        url = f"{self.base_url}/api/v1/merchants/auth/login"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        body = {
            "password": password,
        }

        if email:
            body["email"] = email
        elif merchant_code:
            body["merchantCode"] = merchant_code
        else:
            raise ValueError("Email or merchant code is required.")

        response = requests.post(
            url,
            json=body,
            headers=headers,
            timeout=15,
        )

        response.raise_for_status()

        return response.json()

    def get_balance(self, access_token):

        url = f"{self.base_url}/api/v1/merchants/me/balance"

        headers = {
            "Authorization": f"Bearer {access_token}",
        }

        response = requests.get(
            url,
            headers=headers,
            timeout=15,
        )

        response.raise_for_status()

        return response.json()