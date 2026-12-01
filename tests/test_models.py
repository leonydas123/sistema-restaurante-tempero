import pytest
from sistema.models import Cliente, Refeicao, Bebida, Pedido, MovimentacaoCaixa

def test_heranca_e_polimorfismo():
    ref = Refeicao(nome="Costela", preco=25.0, base_arroz="Arroz com feijão")
    beb = Bebida(nome="Coca-Cola", preco=6.0)

    assert isinstance(ref, Refeicao)
    assert isinstance(beb, Bebida)
    assert ref.calcular_subtotal(2) == 50.0
    assert beb.calcular_subtotal(3) == 18.0

def test_encapsulamento_preco_negativo():
    beb = Bebida(nome="Água", preco=4.0)
    assert beb.preco == 4.0

    with pytest.raises(ValueError, match="O preço não pode ser negativo."):
        beb.preco = -10.0

def test_composicao_e_dunder_methods():
    cli = Cliente(nome="João", telefone="99999-9999")
    pedido = Pedido(cliente=cli, modalidade="Retirada")
    ref = Refeicao(nome="Frango", preco=20.0, base_arroz="Sem feijão")

    pedido.adicionar_item(ref, 2)

    assert len(pedido) == 2
    assert pedido.calcular_total() == 40.0
    assert "João" in str(pedido)
    assert "Pedido(" in repr(pedido)

def test_regra_negocio_entrega_sem_endereco():
    cli_sem_end = Cliente(nome="Maria", telefone="98888-8888", endereco="")
    pedido_entrega = Pedido(cliente=cli_sem_end, modalidade="Entrega")
    ref = Refeicao(nome="Panelada", preco=20.0, base_arroz="Arroz")

    with pytest.raises(ValueError, match="RN04"):
        pedido_entrega.adicionar_item(ref, 1)

def test_validacao_movimentacao_caixa():
    with pytest.raises(ValueError, match="RF01"):
        MovimentacaoCaixa(tipo="Entrada", valor=0, descricao="Teste", categoria="Vendas")
