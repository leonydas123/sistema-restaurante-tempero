from sistema import persistence
from sistema.models import Cliente, Refeicao, Pedido

def test_init_db_e_carregamento():
    persistence.init_db()
    menu = persistence.carregar_config("menu_diario")
    assert isinstance(menu, dict)
    assert "carnes" in menu

def test_salvar_e_consultar_pedido():
    persistence.init_db()
    cli = Cliente(nome="Teste Pytest", telefone="0000-0000")
    ped = Pedido(cliente=cli)
    ped.adicionar_item(Refeicao("Assado", 20.0, "Arroz"), 1)

    persistence.salvar_pedido_db(ped, "Pix")
    pedidos = persistence.carregar_pedidos()
    assert any(p["cliente"] == "Teste Pytest" for p in pedidos)
