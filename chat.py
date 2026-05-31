import streamlit as st
from openai import OpenAI
import json
import os

# -----------------------------------------------------------------------------
# 1. CONFIGURAÇÃO DA API
# -----------------------------------------------------------------------------
API_KEY = "sk-3c9e9e64035a4f2bb590c7da3d7e41bf"
client = OpenAI(api_key=API_KEY, base_url="https://api.deepseek.com")

def traduzir_mensagem(texto, idioma_destino):
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": f"Você é um tradutor automático. Traduza o texto a seguir de forma natural para o idioma: {idioma_destino}. Responda APENAS com a tradução, sem aspas ou explicações adicionais."},
                {"role": "user", "content": texto}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"[Erro na tradução: {e}]"

# -----------------------------------------------------------------------------
# 2. BANCO DE DADOS COMPARTILHADO (ARQUIVO JSON)
# -----------------------------------------------------------------------------
ARQUIVO_BD = "banco_de_dados.json"

def carregar_db():
    if os.path.exists(ARQUIVO_BD):
        with open(ARQUIVO_BD, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"usuarios": {}, "mensagens": []}

def salvar_db(db):
    with open(ARQUIVO_BD, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=4)

db = carregar_db()

if 'usuario_logado' not in st.session_state:
    st.session_state['usuario_logado'] = None

# -----------------------------------------------------------------------------
# 3. INTERFACE DE REGISTRO E LOGIN
# -----------------------------------------------------------------------------
def tela_autenticacao():
    st.title("🌐 Chat Global Translator")
    aba1, aba2 = st.tabs(["Login", "Registrar"])

    with aba1:
        st.subheader("Entrar")
        login_user = st.text_input("Usuário", key="login_user")
        login_senha = st.text_input("Senha", type="password", key="login_senha")
        if st.button("Entrar"):
            if login_user in db['usuarios'] and db['usuarios'][login_user]['senha'] == login_senha:
                st.session_state['usuario_logado'] = login_user
                st.rerun()
            else:
                st.error("Usuário ou senha incorretos.")

    with aba2:
        st.subheader("Criar Perfil")
        reg_user = st.text_input("Novo Usuário", key="reg_user")
        reg_senha = st.text_input("Senha", type="password", key="reg_senha")
        reg_idioma = st.selectbox("Seu Idioma Materno", ["Português", "English", "Español", "Français", "Deutsch", "日本語", "中文"])
        reg_foto = st.selectbox("Escolha uma Foto", ["😎", "🦊", "🐼", "🤖", "👽", "🦄", "🐶"])
        
        if st.button("Registrar"):
            if reg_user in db['usuarios']:
                st.warning("Este usuário já existe!")
            elif reg_user and reg_senha:
                db['usuarios'][reg_user] = {
                    "senha": reg_senha,
                    "foto": reg_foto,
                    "idioma": reg_idioma,
                    "contatos": [],
                    "pedidos": []
                }
                salvar_db(db)
                st.success("Conta criada! Vá para a aba de Login para entrar.")
            else:
                st.warning("Preencha todos os campos.")

# -----------------------------------------------------------------------------
# 4. FUNÇÃO DE ATUALIZAÇÃO AUTOMÁTICA DO CHAT (1.3 SEGUNDOS)
# -----------------------------------------------------------------------------
@st.fragment(run_every=1.3)
def exibir_mensagens_em_tempo_real(usuario_atual, contato_selecionado, foto_usuario, foto_contato):
    db_atualizado = carregar_db() 
    historico = [m for m in db_atualizado['mensagens'] 
                 if (m['de'] == usuario_atual and m['para'] == contato_selecionado) or 
                    (m['de'] == contato_selecionado and m['para'] == usuario_atual)]
    
    if not historico:
        st.caption("Nenhuma mensagem ainda. Diga um 'Oi'!")
        
    for msg in historico:
        if msg['de'] == usuario_atual:
            st.chat_message("user", avatar=foto_usuario).write(f"**Você:** {msg['original']}")
        else:
            st.chat_message("assistant", avatar=foto_contato).write(f"**{msg['de']}:** {msg['traduzida']} *(Original: {msg['original']})*")

# -----------------------------------------------------------------------------
# 5. INTERFACE PRINCIPAL DO CHAT
# -----------------------------------------------------------------------------
def tela_chat():
    usuario_atual = st.session_state['usuario_logado']
    dados_usuario = db['usuarios'][usuario_atual]
    
    if 'pedidos' not in dados_usuario:
        dados_usuario['pedidos'] = []
    
    with st.sidebar:
        st.title(f"{dados_usuario['foto']} {usuario_atual}")
        st.caption(f"Idioma: {dados_usuario['idioma']}")
        if st.button("Sair"):
            st.session_state['usuario_logado'] = None
            st.rerun()
            
        st.divider()
        
        if dados_usuario['pedidos']:
            st.subheader("🔔 Pedidos Pendentes")
            for remetente in dados_usuario['pedidos']:
                col1, col2 = st.columns([2, 1])
                col1.write(f"**{remetente}** quer ser seu amigo!")
                if col2.button("Aceitar", key=f"aceitar_{remetente}"):
                    dados_usuario['contatos'].append(remetente)
                    if 'contatos' not in db['usuarios'][remetente]:
                        db['usuarios'][remetente]['contatos'] = []
                    db['usuarios'][remetente]['contatos'].append(usuario_atual)
                    dados_usuario['pedidos'].remove(remetente)
                    salvar_db(db)
                    st.success(f"{remetente} adicionado!")
                    st.rerun()
            st.divider()

        st.subheader("Adicionar Contato")
        novo_contato = st.text_input("Nome exato do usuário")
        if st.button("Enviar Pedido"):
            if novo_contato in db['usuarios'] and novo_contato != usuario_atual:
                if novo_contato not in dados_usuario['contatos']:
                    if 'pedidos' not in db['usuarios'][novo_contato]:
                        db['usuarios'][novo_contato]['pedidos'] = []
                    
                    if usuario_atual not in db['usuarios'][novo_contato]['pedidos']:
                        db['usuarios'][novo_contato]['pedidos'].append(usuario_atual)
                        salvar_db(db)
                        st.success("Pedido enviado! Aguarde a pessoa aceitar.")
                    else:
                        st.warning("Você já enviou um pedido para esta pessoa.")
                else:
                    st.warning("Esta pessoa já está nos seus contatos.")
            else:
                st.error("Usuário não encontrado.")

        st.divider()
        st.subheader("Seus Contatos")
        contato_selecionado = st.radio("Conversar com:", dados_usuario['contatos']) if dados_usuario['contatos'] else None

    if contato_selecionado:
        dados_contato = db['usuarios'][contato_selecionado]
        st.subheader(f"Conversando com {dados_contato['foto']} {contato_selecionado}")
        
        container_mensagens = st.container(height=500)
        with container_mensagens:
            exibir_mensagens_em_tempo_real(
                usuario_atual, 
                contato_selecionado, 
                dados_usuario['foto'], 
                dados_contato['foto']
            )
        
        nova_mensagem = st.chat_input("Digite sua mensagem...")
        if nova_mensagem:
            with st.spinner("Traduzindo..."):
                idioma_destino = dados_contato['idioma']
                texto_traduzido = traduzir_mensagem(nova_mensagem, idioma_destino)
                
                db_atual = carregar_db()
                db_atual['mensagens'].append({
                    "de": usuario_atual,
                    "para": contato_selecionado,
                    "original": nova_mensagem,
                    "traduzida": texto_traduzido
                })
                salvar_db(db_atual)
            st.rerun()
    else:
        st.info("Aceite um pedido ou adicione um contato na barra lateral para começar a conversar!")

# -----------------------------------------------------------------------------
# 6. INICIA O APP
# -----------------------------------------------------------------------------
if st.session_state['usuario_logado'] is None:
    tela_autenticacao()
else:
    tela_chat()
