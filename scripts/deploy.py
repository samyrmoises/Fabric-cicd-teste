"""Publica modelos semânticos e relatórios (PBIP) com o fabric-cicd."""
import os
from pathlib import Path

from azure.identity import AzureCliCredential
from fabric_cicd import (FabricWorkspace, append_feature_flag,
                         publish_all_items, unpublish_all_orphan_items)

# Sem esta flag, uma conexão que não vincula vira só um aviso no log.
append_feature_flag("enable_strict_semantic_model_binding")

# Ambiente fora do parameter.yml só gera aviso, e o valor de dev iria para o destino.
target = os.environ["TARGET_ENV"]
if f"{target}:" not in Path("src/parameter.yml").read_text("utf-8"):
    raise SystemExit(f"O ambiente '{target}' não existe em src/parameter.yml.")

workspace = FabricWorkspace(
    workspace_id=os.environ["WORKSPACE_ID"],
    environment=target,                        # igual às chaves do parameter.yml
    repository_directory="src",
    item_type_in_scope=["SemanticModel", "Report"],
    token_credential=AzureCliCredential(),
)
publish_all_items(workspace)

# Remove do workspace o que saiu do Git. Ligue só depois de validar o fluxo.
if os.getenv("REMOVE_ORPHANS") == "true":
    unpublish_all_orphan_items(workspace)