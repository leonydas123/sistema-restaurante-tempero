from sistema import persistence
from sistema.models import MovimentacaoCaixa

def test_fluxo_caixa():
    persistence.init_db()
    mov = MovimentacaoCaixa(tipo="Entrada", valor=150.0, descricao="Venda Teste", categoria="Vendas")
    persistence.registrar_movimentacao_caixa(mov)
    
    movs = persistence.carregar_movimentacoes_caixa()
    assert any(m["descricao"] == "Venda Teste" and m["valor"] == 150.0 for m in movs)
