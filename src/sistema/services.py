import streamlit as st
import pandas as pd
from datetime import date
import urllib.parse
from sistema import persistence
from sistema.models import Cliente, Refeicao, Bebida, Pedido, MovimentacaoCaixa

def main():
    st.set_page_config(
        page_title="Restaurante Temperô - Gestão Integrada",
        page_icon="🍽️",
        layout="wide",
        initial_sidebar_state="collapsed"
    )

    persistence.init_db()
    menu_diario = persistence.carregar_config("menu_diario")
    precos_sucos = persistence.carregar_config("precos_sucos")

    st.markdown("""
        <style>
        .app-header {
            background: linear-gradient(135deg, #059669 0%, #10b981 100%);
            padding: 20px;
            border-radius: 16px;
            color: white;
            text-align: center;
            margin-bottom: 20px;
        }
        .stButton>button {
            border-radius: 10px !important;
            font-weight: 700 !important;
            background-color: #10b981 !important;
            color: white !important;
            width: 100% !important;
        }
        </style>
    """, unsafe_allow_html=True)

    if "modo_admin" not in st.session_state:
        st.session_state.modo_admin = False

    if "pedido_atual" not in st.session_state:
        st.session_state.pedido_atual = None

    if st.session_state.modo_admin:
        st.markdown("<div class='app-header'><h1>🔒 Painel de Gestão — Restaurante Temperô</h1></div>", unsafe_allow_html=True)
        
        if st.button("⬅️ Voltar para a Visão do Cliente"):
            st.session_state.modo_admin = False
            st.rerun()

        tab_pedidos, tab_caixa, tab_cardapio = st.tabs([
            "📋 Fila de Pedidos (KDS)",
            "💰 Controle de Caixa",
            "⚙️ Cardápio & Preços"
        ])

        with tab_pedidos:
            st.subheader("Pedidos Recebidos")
            pedidos = persistence.carregar_pedidos()
            if not pedidos:
                st.info("Nenhum pedido registado.")
            else:
                for ped in pedidos:
                    with st.expander(f"Pedido #{ped['id']} - {ped['cliente']} | Status: {ped['estado']} | R$ {ped['total']:.2f}"):
                        st.write(f"**Data:** {ped['data']} | **Retirada:** {ped['horario_retirada']}")
                        st.write(f"**Telefone:** {ped['telefone']}")
                        st.write(f"**Itens:** {ped['pedido']}")
                        st.write(f"**Pagamento:** {ped['pagamento']}")

                        estados = ["Aguardando Preparo", "Em Preparo", "Pronto", "Saiu para Entrega", "Finalizado", "Cancelado"]
                        idx_atual = estados.index(ped['estado']) if ped['estado'] in estados else 0
                        novo_status = st.selectbox("Atualizar Status:", estados, index=idx_atual, key=f"st_{ped['id']}")
                        
                        if st.button("💾 Atualizar Status", key=f"btn_{ped['id']}"):
                            persistence.atualizar_status_pedido(ped['id'], novo_status)
                            if novo_status == "Finalizado":
                                mov = MovimentacaoCaixa("Entrada", float(ped['total']), f"Pedido #{ped['id']} - {ped['cliente']}", "Vendas")
                                persistence.registrar_movimentacao_caixa(mov)
                            st.success("Status atualizado!")
                            st.rerun()

        with tab_caixa:
            st.subheader("Lançamento de Movimentação Financeira")
            with st.form("form_caixa"):
                col_cx1, col_cx2 = st.columns(2)
                with col_cx1:
                    tipo_mov = st.selectbox("Tipo de Movimentação:", ["Entrada", "Saída"])
                    valor_mov = st.number_input("Valor (R$):", min_value=0.01, step=1.0)
                with col_cx2:
                    desc_mov = st.text_input("Descrição:")
                    cat_mov = st.selectbox("Categoria:", ["Vendas", "Insumos", "Pagamento Funcionários", "Outros"])
                
                if st.form_submit_button("Registrar Movimentação"):
                    try:
                        mov = MovimentacaoCaixa(tipo_mov, valor_mov, desc_mov, cat_mov)
                        persistence.registrar_movimentacao_caixa(mov)
                        st.success(f"Registrado: {mov}")
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))

            st.divider()
            st.subheader("Extrato e Fechamento de Caixa")
            movs = persistence.carregar_movimentacoes_caixa()
            if movs:
                df_movs = pd.DataFrame(movs)
                entradas = df_movs[df_movs["tipo"] == "Entrada"]["valor"].sum()
                saidas = df_movs[df_movs["tipo"] == "Saída"]["valor"].sum()
                saldo_esperado = entradas - saidas

                c1, c2, c3 = st.columns(3)
                c1.metric("Entradas", f"R$ {entradas:.2f}")
                c2.metric("Saídas", f"R$ {saidas:.2f}")
                c3.metric("Saldo Esperado", f"R$ {saldo_esperado:.2f}")

                st.dataframe(df_movs, use_container_width=True)

        with tab_cardapio:
            st.subheader("Configuração de Preços e Carnes")
            carnes_txt = st.text_area("Carnes disponíveis (separadas por vírgula):", ", ".join(menu_diario.get("carnes", [])))
            preco_marmita = st.number_input("Preço da Refeição (R$):", value=float(menu_diario.get("preco_marmita", 20.0)), step=1.0)
            if st.button("Salvar Cardápio"):
                menu_diario["carnes"] = [c.strip() for c in carnes_txt.split(",") if c.strip()]
                menu_diario["preco_marmita"] = preco_marmita
                persistence.salvar_config("menu_diario", menu_diario)
                st.success("Cardápio salvo!")
                st.rerun()

    else:
        st.markdown("""
            <div class='app-header'>
                <h1>🍽️ Restaurante Temperô</h1>
                <p>Faça o seu pedido online de forma rápida e prática</p>
            </div>
        """, unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)
        with col1:
            nome_cli = st.text_input("Seu Nome:")
        with col2:
            tel_cli = st.text_input("Seu Telefone / WhatsApp:")
        with col3:
            modalidade = st.selectbox("Modalidade:", ["Retirada", "Entrega"])

        endereco_cli = ""
        if modalidade == "Entrega":
            endereco_cli = st.text_input("Endereço Completo para Entrega (Obrigatório):")

        horario_ret = st.text_input("Horário Previsto:", value="12:00")

        st.divider()
        st.subheader("🥗 1. Monte sua Refeição")
        col_r1, col_r2, col_r3 = st.columns([1, 2, 2])
        with col_r1:
            qtd_ref = st.number_input("Qtd:", min_value=1, value=1, step=1, key="qtd_ref")
        with col_r2:
            carne_sel = st.selectbox("Carne:", menu_diario.get("carnes", []))
        with col_r3:
            base_sel = st.selectbox("Acompanhamento Base:", menu_diario.get("tipos_arroz", []))
        obs_ref = st.text_input("Observação da refeição (opcional):")

        if st.button("➕ Adicionar Refeição ao Pedido"):
            if not nome_cli or not tel_cli:
                st.error("Por favor, preencha seu nome e telefone.")
            else:
                try:
                    cliente_obj = Cliente(nome_cli, tel_cli, endereco_cli)
                    if st.session_state.pedido_atual is None:
                        st.session_state.pedido_atual = Pedido(cliente_obj, canal="Web", modalidade=modalidade, horario_retirada=horario_ret)
                    else:
                        st.session_state.pedido_atual.cliente = cliente_obj
                        st.session_state.pedido_atual.modalidade = modalidade

                    ref_obj = Refeicao(carne_sel, float(menu_diario.get("preco_marmita", 20.0)), base_sel, obs_ref)
                    st.session_state.pedido_atual.adicionar_item(ref_obj, qtd_ref)
                    st.success(f"Adicionado: {ref_obj}")
                except ValueError as err:
                    st.error(str(err))

        st.divider()
        st.subheader("🥤 2. Bebidas e Sucos")
        estoque_bebidas = [i for i in persistence.carregar_estoque() if i["categoria"] == "Bebidas" and i["qtd"] > 0]
        
        col_b1, col_b2 = st.columns(2)
        with col_b1:
            st.markdown("**Refrigerantes / Outros**")
            if estoque_bebidas:
                opcoes_beb = {f"{b['item']} (R$ {b['preco_unitario']:.2f})": b for b in estoque_bebidas}
                beb_escolhida_str = st.selectbox("Selecione a bebida:", list(opcoes_beb.keys()))
                qtd_beb = st.number_input("Quantidade:", min_value=1, value=1, step=1, key="qtd_beb")
                if st.button("➕ Adicionar Bebida"):
                    if not nome_cli or not tel_cli:
                        st.error("Preencha seu nome e telefone primeiro.")
                    else:
                        try:
                            b_dados = opcoes_beb[beb_escolhida_str]
                            cliente_obj = Cliente(nome_cli, tel_cli, endereco_cli)
                            if st.session_state.pedido_atual is None:
                                st.session_state.pedido_atual = Pedido(cliente_obj, canal="Web", modalidade=modalidade, horario_retirada=horario_ret)
                            
                            beb_obj = Bebida(b_dados["item"], float(b_dados["preco_unitario"]), b_dados["subcategoria"])
                            st.session_state.pedido_atual.adicionar_item(beb_obj, qtd_beb)
                            persistence.baixar_estoque_item(b_dados["item"], qtd_beb)
                            st.success(f"Adicionado: {beb_obj}")
                        except ValueError as err:
                            st.error(str(err))

        with col_b2:
            st.markdown("**Sucos Naturais**")
            if precos_sucos:
                suco_sel = st.selectbox("Selecione o suco:", list(precos_sucos.keys()))
                qtd_suco = st.number_input("Quantidade de sucos:", min_value=1, value=1, step=1, key="qtd_suco")
                if st.button("➕ Adicionar Suco"):
                    if not nome_cli or not tel_cli:
                        st.error("Preencha seu nome e telefone primeiro.")
                    else:
                        try:
                            cliente_obj = Cliente(nome_cli, tel_cli, endereco_cli)
                            if st.session_state.pedido_atual is None:
                                st.session_state.pedido_atual = Pedido(cliente_obj, canal="Web", modalidade=modalidade, horario_retirada=horario_ret)
                            
                            suco_obj = Bebida(f"Suco de {suco_sel}", float(precos_sucos[suco_sel]), "Suco Natural")
                            st.session_state.pedido_atual.adicionar_item(suco_obj, qtd_suco)
                            st.success(f"Adicionado: {suco_obj}")
                        except ValueError as err:
                            st.error(str(err))

        st.divider()
        st.subheader("🛒 Resumo do Seu Pedido")
        pedido = st.session_state.pedido_atual
        if pedido is None or len(pedido) == 0:
            st.info("Seu carrinho está vazio.")
        else:
            for idx, entry in enumerate(pedido.itens):
                item_obj = entry["item"]
                qtd_item = entry["quantidade"]
                st.write(f"• **{qtd_item}x** {item_obj} — Subtotal: **R$ {item_obj.calcular_subtotal(qtd_item):.2f}**")

            st.markdown(f"### 💰 Total a Pagar: **R$ {pedido.calcular_total():.2f}** *(Total de itens: {len(pedido)})*")
            
            forma_pag = st.selectbox("Forma de Pagamento:", ["Pix", "Dinheiro", "Cartão"])
            if st.button("🚀 Finalizar Pedido"):
                persistence.salvar_pedido_db(pedido, forma_pag)
                resumo_wa = "\n".join([f"- {e['quantidade']}x {e['item'].nome}" for e in pedido.itens])
                msg_wa = f"NOVO PEDIDO ({modalidade}):\nCliente: {pedido.cliente.nome}\n{resumo_wa}\nTotal: R$ {pedido.calcular_total():.2f}\nPagamento: {forma_pag}"
                link_wa = f"https://wa.me/5599981370792?text={urllib.parse.quote(msg_wa)}"
                
                st.session_state.pedido_atual = None
                st.success("Pedido registado com sucesso no sistema!")
                st.markdown(f"👉 **[Enviar comprovante pelo WhatsApp]({link_wa})**")

    st.markdown("---")
    with st.expander("🔐 Acesso Restrito (Gestor / Cozinha)"):
        senha = st.text_input("Senha de Administrador:", type="password")
        if st.button("Entrar"):
            if senha == "1234":
                st.session_state.modo_admin = True
                st.rerun()
            else:
                st.error("Senha incorreta.")
