import sys
import json
from pathlib import Path

root_path = Path(__file__).parent.parent
sys.path.append(str(root_path / "src"))

from sistema import persistence

def executar_seed():
    persistence.init_db()
    dados = persistence.carregar_dados_iniciais_json()

    menu_diario = {
        "carnes": dados["carnes"],
        "tipos_arroz": dados["tipos_arroz"],
        "acompanhamentos_padrao": dados["acompanhamentos_padrao"],
        "preco_marmita": dados["preco_marmita"]
    }
    persistence.salvar_config("menu_diario", menu_diario)
    persistence.salvar_config("precos_sucos", dados["precos_sucos"])
    print("Carga inicial (Seed) realizada com sucesso!")

if __name__ == "__main__":
    executar_seed()
