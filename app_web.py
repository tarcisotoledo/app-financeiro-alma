import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
import calendar

# ==========================================
# 1. SISTEMA DE LOGIN (SEGURANÇA ATUALIZADA)
# ==========================================
def login_sistema():
    if "autenticado" not in st.session_state:
        st.session_state["autenticado"] = False

    if not st.session_state["autenticado"]:
        st.markdown('<div style="text-align: center;"><h2>🔐 Acesso Restrito</h2><p>Feito com Alma - Finanças</p></div>', unsafe_allow_html=True)
        
        with st.form("login"):
            usuario = st.text_input("Usuário")
            senha = st.text_input("Senha", type="password")
            entrar = st.form_submit_button("Entrar")
            
            if entrar:
                # Senhas atualizadas conforme solicitado
                if (usuario == "Tarciso" and senha == "100666") or (usuario == "Marileia" and senha == "221015"):
                    st.session_state["autenticado"] = True
                    st.rerun()
                else:
                    st.error("Usuário ou senha incorretos.")
        return False
    return True

# ==========================================
# 2. FUNÇÕES DO BANCO DE DADOS E LÓGICA
# ==========================================
def adicionar_meses(data_origem, meses):
    mes = data_origem.month - 1 + meses
    ano = data_origem.year + mes // 12
    mes = mes % 12 + 1
    dia = min(data_origem.day, calendar.monthrange(ano, mes)[1])
    return data_origem.replace(year=ano, month=mes, day=dia)

def conectar_db():
    return sqlite3.connect('banco_feito_com_alma.db')

def criar_tabelas():
    conn = conectar_db()
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS cartoes (id INTEGER PRIMARY KEY, nome TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS categorias (id INTEGER PRIMARY KEY, nome TEXT)')
    c.execute('''CREATE TABLE IF NOT EXISTS lancamentos 
                 (id INTEGER PRIMARY KEY, data TEXT, tipo TEXT, descricao TEXT, 
                  categoria TEXT, valor REAL, status TEXT)''')
    conn.commit()
    conn.close()

def calcular_totais_mes(mes, ano):
    conn = conectar_db()
    filtro = f"{ano}-{mes}"
    ganhos = conn.execute("SELECT SUM(valor) FROM lancamentos WHERE tipo = 'Receita' AND strftime('%Y-%m', data) = ?", (filtro,)).fetchone()[0] or 0.0
    gastos = conn.execute("SELECT SUM(valor) FROM lancamentos WHERE tipo IN ('Gasto', 'Gasto Cartao') AND strftime('%Y-%m', data) = ?", (filtro,)).fetchone()[0] or 0.0
    conn.close()
    return ganhos, gastos

def formatar_moeda(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def dar_baixa_lancamento(id_lancamento):
    conn = conectar_db()
    conn.execute("UPDATE lancamentos SET status = CASE WHEN tipo = 'Receita' THEN 'Recebido' ELSE 'Pago' END WHERE id = ?", (id_lancamento,))
    conn.commit()
    conn.close()

def desfazer_baixa_lancamento(id_lancamento):
    conn = conectar_db()
    conn.execute("UPDATE lancamentos SET status = 'Pendente' WHERE id = ?", (id_lancamento,))
    conn.commit()
    conn.close()

def excluir_lancamento(id_lancamento):
    conn = conectar_db()
    conn.execute("DELETE FROM lancamentos WHERE id = ?", (id_lancamento,))
    conn.commit()
    conn.close()

def exibir_tabela_lancamentos(df_lancamentos, prefixo_chave):
    if df_lancamentos.empty:
        st.info("Nenhum lançamento encontrado.")
        return
    df_lancamentos = df_lancamentos.sort_values(by="data", ascending=False)
    for index, row in df_lancamentos.iterrows():
        data_formatada = datetime.strptime(row['data'], '%Y-%m-%d').strftime('%d/%m/%Y')
        col1, col2, col3, col4, col5 = st.columns([1.5, 3, 2, 1.5, 3])
        with col1: st.write(f"📅 {data_formatada}")
        with col2: st.write(f"**{row['descricao']}**")
        valor_formatado = formatar_moeda(row['valor'])
        if row['tipo'] == 'Receita':
            with col3: st.success(valor_formatado)
        else:
            with col3: st.error(valor_formatado)
        with col4:
            if row['status'] == 'Pendente': st.warning("⚠️ Pendente")
            else: st.info("✅ OK")
        with col5:
            btn_col1, btn_col2 = st.columns(2)
            with btn_col1:
                if row['status'] == 'Pendente':
                    if st.button(f"Baixar ✔️", key=f"bx_{prefixo_chave}_{row['id']}"):
                        dar_baixa_lancamento(row['id'])
                        acao = "recebida" if row['tipo'] == 'Receita' else "paga"
                        msg = f"✅ *Feito com Alma - Finanças*%0AAviso: A conta/receita *'{row['descricao']}'* no valor de {valor_formatado} acaba de ser {acao}!"
                        st.session_state['zap_msg_pendente'] = f"https://api.whatsapp.com/send?text={msg}"
                        st.rerun() 
                else:
                    if st.button(f"Desfazer ↩️", key=f"dsf_{prefixo_chave}_{row['id']}"):
                        desfazer_baixa_lancamento(row['id'])
                        st.rerun()
            with btn_col2:
                if st.button("Excluir 🗑️", key=f"del_lan_{prefixo_chave}_{row['id']}"):
                    excluir_lancamento(row['id'])
                    st.rerun()

# ==========================================
# 3. INICIALIZAÇÃO E INTERFACE
# ==========================================
criar_tabelas()

if login_sistema(): 
    st.set_page_config(page_title="Feito com Alma - Finanças", page_icon="🍃", layout="wide")
    
    st.markdown("""
        <style>
        .caixa-azul {background-color: #1E88E5; padding: 20px; border-radius: 10px; color: white; text-align: center;}
        .caixa-verde {background-color: #4CAF50; padding: 15px; border-radius: 10px; color: white; text-align: center; font-weight: bold; font-size: 20px;}
        .caixa-laranja {background-color: #FF9800; padding: 15px; border-radius: 10px; color: white; text-align: center; font-weight: bold; font-size: 20px;}
        </style>
    """, unsafe_allow_html=True)

    if st.sidebar.button("Sair (Logout)"):
        st.session_state["autenticado"] = False
        st.rerun()

    if 'zap_msg_pendente' in st.session_state:
        st.success("✅ Status atualizado!")
        st.link_button("📲 Enviar Aviso no WhatsApp", st.session_state['zap_msg_pendente'])
        del st.session_state['zap_msg_pendente']
        st.write("---")

    menu = st.sidebar.radio("Navegação:", [
        "🏠 Menu Principal",
        "1 - Registrar Ganhos / Salários",
        "2 - Registrar Gastos Diários",
        "3 - Resumo do Mês (Checklist)",
        "4 - Cadastro de Cartões",
        "5 - Cadastro: Tipos de Gastos",
        "6 - Gastos em Cartões / Carnês"
    ])

    if menu == "🏠 Menu Principal":
        hoje = datetime.now()
        total_ganhos, total_gastos = calcular_totais_mes(hoje.strftime("%m"), hoje.strftime("%Y"))
        saldo = total_ganhos - total_gastos
        st.markdown(f'<div class="caixa-azul"><h2>Resumo Financeiro</h2><p>{hoje.strftime("%m/%Y")}</p></div><br>', unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1: st.markdown(f'<div class="caixa-verde">▲ GANHOS <br><br> {formatar_moeda(total_ganhos)}</div>', unsafe_allow_html=True)
        with col2: st.markdown(f'<div class="caixa-laranja">▼ GASTOS <br><br> {formatar_moeda(total_gastos)}</div>', unsafe_allow_html=True)
        st.write("---")
        st.subheader(f"Saldo do Mês: {formatar_moeda(saldo)}")

    elif menu == "1 - Registrar Ganhos / Salários":
        st.header("1 - Registrar Ganhos")
        data_receb = st.date_input("Data", datetime.now())
        origem = st.selectbox("Origem:", ["Salário Tarciso", "Salário Marileia", "Vendas - Feito com Alma", "Outros"])
        valor = st.number_input("Valor (R$):", min_value=0.00, format="%.2f")
        status_inicial = st.selectbox("Status:", ["Recebido", "Pendente"])
        if st.button("Salvar Receita", type="primary"):
            if valor > 0:
                conn = conectar_db()
                conn.execute('INSERT INTO lancamentos (data, tipo, descricao, categoria, valor, status) VALUES (?, ?, ?, ?, ?, ?)',
                             (data_receb.strftime("%Y-%m-%d"), 'Receita', origem, 'Entrada Fixa', valor, status_inicial))
                conn.commit(); conn.close(); st.success("Salvo!"); st.rerun()
        conn = conectar_db()
        df_rec = pd.read_sql_query("SELECT * FROM lancamentos WHERE tipo = 'Receita' ORDER BY id DESC LIMIT 5", conn)
        conn.close(); exibir_tabela_lancamentos(df_rec, "m1")

    elif menu == "2 - Registrar Gastos Diários":
        st.header("2 - Gastos Diários")
        data_gasto = st.date_input("Data", datetime.now())
        desc = st.text_input("Descrição:")
        conn = conectar_db()
        cat_salvas = [l[0] for l in conn.execute('SELECT nome FROM categorias').fetchall()]
        conn.close()
        cat = st.selectbox("Categoria:", cat_salvas if cat_salvas else ["Nenhuma"])
        valor = st.number_input("Valor (R$):", min_value=0.00, format="%.2f")
        status_inicial = st.selectbox("Status:", ["Pago", "Pendente"])
        if st.button("Salvar Gasto", type="primary"):
            if desc and valor > 0:
                conn = conectar_db()
                conn.execute('INSERT INTO lancamentos (data, tipo, descricao, categoria, valor, status) VALUES (?, ?, ?, ?, ?, ?)',
                             (data_gasto.strftime("%Y-%m-%d"), 'Gasto', desc, cat, valor, status_inicial))
                conn.commit(); conn.close(); st.success("Salvo!"); st.rerun()
        conn = conectar_db()
        df_gas = pd.read_sql_query("SELECT * FROM lancamentos WHERE tipo = 'Gasto' ORDER BY id DESC LIMIT 5", conn)
        conn.close(); exibir_tabela_lancamentos(df_gas, "m2")

    elif menu == "3 - Resumo do Mês (Checklist)":
        st.header("3 - Checklist do Mês")
        meses_opcoes = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12"]
        c1, c2 = st.columns(2)
        with c1: mes_f = st.selectbox("Mês:", meses_opcoes, index=datetime.now().month - 1)
        with c2: ano_f = st.text_input("Ano:", value=str(datetime.now().year))
        conn = conectar_db()
        df_l = pd.read_sql_query("SELECT * FROM lancamentos WHERE strftime('%Y-%m', data) = ?", conn, params=(f"{ano_f}-{mes_f}",))
        conn.close(); exibir_tabela_lancamentos(df_l, "m3")

    elif menu == "4 - Cadastro de Cartões":
        st.header("4 - Gestão de Cartões")
        novo = st.text_input("Nome do Cartão:")
        if st.button("Adicionar"):
            if novo:
                conn = conectar_db(); conn.execute('INSERT INTO cartoes (nome) VALUES (?)', (novo,)); conn.commit(); conn.close(); st.rerun()
        conn = conectar_db(); df_c = pd.read_sql_query("SELECT * FROM cartoes", conn); conn.close()
        for i, r in df_c.iterrows():
            col_a, col_b = st.columns([4, 1])
            col_a.write(f"💳 {r['nome']}")
            if col_b.button("🗑️", key=f"dcar_{r['id']}"):
                conn = conectar_db(); conn.execute("DELETE FROM cartoes WHERE id = ?", (r['id'],)); conn.commit(); conn.close(); st.rerun()

    elif menu == "5 - Cadastro: Tipos de Gastos":
        st.header("5 - Categorias de Gasto")
        nova = st.text_input("Nova Categoria:")
        if st.button("Adicionar"):
            if nova:
                conn = conectar_db(); conn.execute('INSERT INTO categorias (nome) VALUES (?)', (nova,)); conn.commit(); conn.close(); st.rerun()
        conn = conectar_db(); df_ct = pd.read_sql_query("SELECT * FROM categorias", conn); conn.close()
        for i, r in df_ct.iterrows():
            col_a, col_b = st.columns([4, 1])
            col_a.write(f"🏷️ {r['nome']}")
            if col_b.button("🗑️", key=f"dcat_{r['id']}"):
                conn = conectar_db(); conn.execute("DELETE FROM categorias WHERE id = ?", (r['id'],)); conn.commit(); conn.close(); st.rerun()

    elif menu == "6 - Gastos em Cartões / Carnês":
        st.header("6 - Compras Parceladas")
        data_ini = st.date_input("1º Vencimento", datetime.now())
        desc_p = st.text_input("O que comprou?")
        conn = conectar_db(); carts = [l[0] for l in conn.execute('SELECT nome FROM cartoes').fetchall()]; conn.close()
        cart_p = st.selectbox("Onde parcelou?", carts if carts else ["Nenhum"])
        v_tot = st.number_input("Valor Total", min_value=0.00, format="%.2f")
        parc = st.number_input("Parcelas", min_value=1, max_value=48, value=1)
        if st.button("Lançar Parcelas", type="primary"):
            if desc_p and v_tot > 0:
                conn = conectar_db()
                for i in range(parc):
                    d_venc = adicionar_meses(data_ini, i).strftime("%Y-%m-%d")
                    conn.execute('INSERT INTO lancamentos (data, tipo, descricao, categoria, valor, status) VALUES (?, ?, ?, ?, ?, ?)',
                                 (d_venc, 'Gasto Cartao', f"{desc_p} ({i+1}/{parc})", cart_p, v_tot/parc, 'Pendente'))
                conn.commit(); conn.close(); st.success("Parcelas geradas!"); st.rerun()
        conn = conectar_db()
        df_p = pd.read_sql_query("SELECT * FROM lancamentos WHERE tipo = 'Gasto Cartao' ORDER BY id DESC LIMIT 10", conn)
        conn.close(); exibir_tabela_lancamentos(df_p, "m6")