from abc import ABC, abstractmethod
from datetime import datetime

class Usuario:
    def __init__(self, id_usuario: int, nome: str, login: str, perfil: str, status: str = "Ativo"):
        self.id_usuario = id_usuario
        self.nome = nome
        self.login = login
        self._perfil = perfil
        self.status = status

    @property
    def perfil(self) -> str:
        return self._perfil

    def __str__(self) -> str:
        return f"{self.nome} ({self._perfil})"


class Cliente:
    def __init__(self, nome: str, telefone: str, endereco: str = "", referencia: str = ""):
        self.nome = nome
        self.telefone = telefone
        self.endereco = endereco
        self.referencia = referencia

    def validar_endereco_entrega(self) -> bool:
        return bool(self.endereco and self.endereco.strip())

    def __str__(self) -> str:
        return f"{self.nome} - Tel: {self.telefone}"


class ItemCardapio(ABC):
    def __init__(self, nome: str, preco: float):
        self._nome = nome
        self._preco = 0.0
        self.preco = preco

    @property
    def nome(self) -> str:
        return self._nome

    @property
    def preco(self) -> float:
        return self._preco

    @preco.setter
    def preco(self, valor: float):
        if valor < 0:
            raise ValueError("O preço não pode ser negativo.")
        self._preco = float(valor)

    @abstractmethod
    def calcular_subtotal(self, quantidade: int) -> float:
        pass

    def __str__(self) -> str:
        return f"{self._nome} - R$ {self._preco:.2f}"

    def __eq__(self, outro) -> bool:
        if isinstance(outro, ItemCardapio):
            return self._nome.strip().lower() == outro._nome.strip().lower()
        return False


class Refeicao(ItemCardapio):
    def __init__(self, nome: str, preco: float, base_arroz: str, observacao: str = ""):
        super().__init__(nome, preco)
        self.base_arroz = base_arroz
        self.observacao = observacao

    def calcular_subtotal(self, quantidade: int) -> float:
        return self._preco * quantidade

    def __str__(self) -> str:
        obs_txt = f" | Obs: {self.observacao}" if self.observacao else ""
        return f"Marmita de {self._nome} ({self.base_arroz}){obs_txt} - R$ {self._preco:.2f}"


class Bebida(ItemCardapio):
    def __init__(self, nome: str, preco: float, categoria_bebida: str = "Refrigerante"):
        super().__init__(nome, preco)
        self.categoria_bebida = categoria_bebida

    def calcular_subtotal(self, quantidade: int) -> float:
        return self._preco * quantidade

    def __str__(self) -> str:
        return f"{self._nome} [{self.categoria_bebida}] - R$ {self._preco:.2f}"


class Pedido:
    def __init__(self, cliente: Cliente, canal: str = "Balcão", modalidade: str = "Retirada", horario_retirada: str = "12:00"):
        self.cliente = cliente
        self.canal = canal
        self.modalidade = modalidade
        self.horario_retirada = horario_retirada
        self.status = "Aguardando Preparo"
        self.data_hora = datetime.now().strftime("%Y-%m-%d %H:%M")
        self._itens = []

    def adicionar_item(self, item: ItemCardapio, quantidade: int):
        if quantidade <= 0:
            raise ValueError("A quantidade deve ser maior que zero.")
        if self.modalidade == "Entrega" and not self.cliente.validar_endereco_entrega():
            raise ValueError("RN04: Pedidos para entrega exigem endereço válido do cliente.")
        self._itens.append({"item": item, "quantidade": quantidade})

    @property
    def itens(self) -> list:
        return self._itens

    def calcular_total(self) -> float:
        return sum(entry["item"].calcular_subtotal(entry["quantidade"]) for entry in self._itens)

    def __len__(self) -> int:
        return sum(entry["quantidade"] for entry in self._itens)

    def __repr__(self) -> str:
        return f"Pedido(cliente='{self.cliente.nome}', itens={len(self)}, total={self.calcular_total():.2f})"

    def __str__(self) -> str:
        return f"Pedido [{self.canal}] - Cliente: {self.cliente.nome} | Total: R$ {self.calcular_total():.2f}"


class MovimentacaoCaixa:
    def __init__(self, tipo: str, valor: float, descricao: str, categoria: str):
        if tipo not in ["Entrada", "Saída"]:
            raise ValueError("Tipo deve ser 'Entrada' ou 'Saída'.")
        if valor <= 0:
            raise ValueError("RF01: O valor monetário deve ser maior que zero.")
        self.tipo = tipo
        self.valor = float(valor)
        self.descricao = descricao
        self.categoria = categoria
        self.data_hora = datetime.now().strftime("%Y-%m-%d %H:%M")

    def __str__(self) -> str:
        return f"[{self.tipo}] {self.descricao}: R$ {self.valor:.2f}"
