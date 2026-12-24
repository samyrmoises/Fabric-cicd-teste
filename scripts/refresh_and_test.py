"""Atualiza os dados do modelo e confere se ele responde a uma consulta DAX."""
import os
import time

from fabric_api import FABRIC, POWERBI, call

workspace, name = os.environ["WORKSPACE_ID"], os.environ["MODEL_NAME"]
models = call("GET", f"{FABRIC}/workspaces/{workspace}/semanticModels").json()["value"]
model = next(m["id"] for m in models if m["displayName"] == name)
dataset = f"{POWERBI}/groups/{workspace}/datasets/{model}"


def last_refresh():
    history = call("GET", f"{dataset}/refreshes?$top=1").json()["value"]
    return history[0] if history else {}


before = last_refresh().get("requestId")
call("POST", f"{dataset}/refreshes")
while True:
    time.sleep(int(os.getenv("POLL_SECONDS", 20)))
    now = last_refresh()
    if now.get("requestId") == before or now.get("status") == "Unknown":
        continue                               # Unknown = ainda em andamento
    if now["status"] != "Completed":
        raise SystemExit(f"Refresh falhou: {now.get('serviceExceptionJson')}")
    break

answer = call("POST", f"{dataset}/executeQueries",
              {"queries": [{"query": os.environ["DAX_TEST"]}]}).json()
value = next(iter(answer["results"][0]["tables"][0]["rows"][0].values()))
print("Resultado do teste DAX:", value)
if not value:
    raise SystemExit("O modelo respondeu vazio.")