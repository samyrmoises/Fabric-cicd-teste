"""Cliente mínimo das APIs do Fabric e do Power BI para usar no pipeline."""
import os
import time

import requests
from azure.identity import AzureCliCredential

FABRIC = os.getenv("FABRIC_API", "https://api.fabric.microsoft.com") + "/v1"
POWERBI = os.getenv("POWERBI_API", "https://api.powerbi.com") + "/v1.0/myorg"
_credential = AzureCliCredential()


def _token(url):
    host = "https://api.fabric.microsoft.com" if url.startswith(FABRIC) \
        else "https://analysis.windows.net/powerbi/api"
    return _credential.get_token(f"{host}/.default").token


def call(method, url, body=None):
    """Faz a chamada e respeita o Retry-After quando a API responde 429."""
    for _ in range(6):
        r = requests.request(method, url, json=body, timeout=120,
                             headers={"Authorization": f"Bearer {_token(url)}"})
        if r.status_code != 429:
            break
        time.sleep(int(r.headers.get("Retry-After", 30)))
    if not r.ok:
        raise SystemExit(f"{method} {url} -> HTTP {r.status_code}\n{r.text}")
    return r


def run(method, url, body=None, result=False):
    """Executa e, se vier 202, acompanha a operação de longa duração até o fim."""
    r = call(method, url, body)
    if r.status_code != 202:
        return r.json() if r.content else {}
    operation = f"{FABRIC}/operations/{r.headers['x-ms-operation-id']}"
    wait = int(r.headers.get("Retry-After", 10))
    while True:
        time.sleep(wait)
        state = call("GET", operation).json()
        print("Operação:", state["status"])
        if state["status"] == "Failed":
            raise SystemExit(f"A operação falhou: {state.get('error')}")
        if state["status"] == "Succeeded":
            return call("GET", f"{operation}/result").json() if result else state