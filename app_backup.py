import streamlit as st
import pandas as pd
from datetime import datetime
import bcrypt
import time
import base64
from fpdf import FPDF
import plotly.graph_objects as go
import io
import sqlite3

# --- CONFIGURAÇÃO DE ALTO NÍVEL DA PÁGINA ---
st.set_page_config(
    page_title="Magic Number Pro | Enterprise V3",
    page_icon="🌴",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- CONSTANTES GLOBAIS - ORDEM ATUALIZADA ---
SETORES = ["EXTERNA", "PLANEJAMENTO", "ARTES", "VÍDEOS", "ALTERAÇÃO", "PDF", "ENVIAR P/ CLIENTE", "PROGRAMAR", "PROGRAMADO", "ENTREGA"]

# --- ESTILIZAÇÃO CSS CUSTOMIZADA GERAL (DASHBOARD) ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&display=swap');
    
    :root {
        --primary: #FF8C00; 
        --secondary: #6366F1;
        --bg-deep: #05070A;
    }

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
        background-color: var(--bg-deep);
        color: #E2E8F0;
    }

    .stApp {
        background: radial-gradient(circle at 20% 20%, rgba(255, 140, 0, 0.05) 0%, transparent 40%),
                    radial-gradient(circle at 80% 80%, rgba(99, 102, 241, 0.05) 0%, transparent 40%);
    }

    [data-testid="stMain"] .stButton button {
        background: linear-gradient(135deg, var(--primary) 0%, #FF6B00 100%) !important;
        border: none !important;
        border-radius: 12px !important;
        color: white !important;
        font-weight: 700 !important;
        padding: 10px 24px !important;
        box-shadow: 0 8px 16px rgba(255, 140, 0, 0.2) !important;
        transition: all 0.3s !important;
        text-transform: uppercase;
        letter-spacing: 1px;
    }

    [data-testid="stMain"] .stButton button:hover {
        box-shadow: 0 0 20px var(--primary) !important;
        transform: translateY(-2px) !important;
    }

    .dash-card {
        background: white;
        border-radius: 12px;
        padding: 15px;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin-bottom: 15px;
    }
    
    .dash-title {
        background-color: var(--primary);
        color: white;
        padding: 5px;
        border-radius: 5px;
        font-size: 0.8rem;
        font-weight: bold;
        text-transform: uppercase;
        margin-bottom: 10px;
    }

    .dash-value {
        color: #111;
        font-size: 2rem;
        font-weight: 800;
        margin: 0;
    }
    
    .sector-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 15px; }
    
    .sector-card { background: white; border-radius: 4px; overflow: hidden; text-align: center; border: 2px solid #E2E8F0; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
    .sector-header { background: var(--primary); color: white; font-weight: 900; font-size: 0.8rem; padding: 10px; text-transform: uppercase; }
    .sector-number { color: black; font-size: 1.8rem; font-weight: 900; padding: 12px 0; background: white; }
    .sector-label-check { background: #FFA726; color: white; font-size: 0.8rem; font-weight: 900; padding: 6px; letter-spacing: 1px;}
    .sector-label-pend { background: #FFA726; color: white; font-size: 0.8rem; font-weight: 900; padding: 6px; letter-spacing: 1px;}

    [data-testid="stSidebar"] {
        background-color: #05070A !important;
        border-right: 1px solid rgba(255,255,255,0.05) !important;
    }
    
    /* Scrollbar Estilizado para o Sidebar */
    [data-testid="stSidebar"] *::-webkit-scrollbar {
        width: 6px !important;
        display: block !important;
    }
    [data-testid="stSidebar"] *::-webkit-scrollbar-track {
        background: transparent !important;
    }
    [data-testid="stSidebar"] *::-webkit-scrollbar-thumb {
        background-color: rgba(255, 140, 0, 0.4) !important;
        border-radius: 10px !important;
    }
    [data-testid="stSidebar"] *::-webkit-scrollbar-thumb:hover {
        background-color: rgba(255, 140, 0, 0.8) !important;
    }
    
    [data-testid="stSidebar"] .stButton > button {
        justify-content: center !important; 
        padding: 12px 10px !important;
        border-radius: 0px !important; 
        border: none !important;
        background: transparent !important;
        color: #94A3B8 !important; 
        font-weight: 500 !important;
        font-size: 1rem !important;
        box-shadow: none !important;
        transition: background 0.2s ease, color 0.2s ease !important;
        width: 100% !important;
    }
    
    [data-testid="stSidebar"] .stButton > button:hover { background: rgba(255, 255, 255, 0.02) !important; color: #FFFFFF !important; transform: none !important; }
    [data-testid="stSidebar"] .stButton > button[kind="primary"] { background: linear-gradient(90deg, rgba(255, 140, 0, 0.1) 0%, transparent 100%) !important; border-left: 5px solid #FF8C00 !important; color: #FF8C00 !important; font-weight: 600 !important; }
    
    [data-testid="stDataFrame"] div[data-testid="stTable"] th {
        background-color: #FF8C00 !important;
        color: white !important;
        font-weight: 900 !important;
        font-size: 0.9rem !important;
        text-transform: uppercase !important;
        border-right: 1px solid rgba(255,255,255,0.2) !important;
        text-align: center !important;
    }
</style>
""", unsafe_allow_html=True)

# --- INTEGRAÇÃO DO BANCO DE DADOS (SQLITE) ---
@st.cache_resource
def init_db():
    conn = sqlite3.connect('presence_control.db', check_same_thread=False, timeout=10)
    c = conn.cursor()
    
    # Verifica se o banco já foi populado
    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    if not c.fetchone():
        # 1. TABELA USERS
        c.execute("CREATE TABLE users (email TEXT PRIMARY KEY, name TEXT, role TEXT, password TEXT, status TEXT)")
        initial_names = ["HELENITA", "ÉRIKA", "ROSILDA", "ADDISSON", "BRENNO", "NICKOLAS"]
        for n in initial_names:
            pw = bcrypt.hashpw("123456".encode(), bcrypt.gensalt()).decode()
            c.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?)", (f"{n.lower()}@empresa.com", n, "colaborador", pw, "Ativo"))
        pw_admin = bcrypt.hashpw("admin".encode(), bcrypt.gensalt()).decode()
        c.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?)", ("admin@empresa.com", "ADMINISTRADOR", "admin", pw_admin, "Ativo"))
        
        # 2. TABELA LOGS
        c.execute("CREATE TABLE logs (id INTEGER PRIMARY KEY AUTOINCREMENT, Timestamp TEXT, Operador TEXT, Evento TEXT, Observacao TEXT)")
        
        # 3. TABELA CONFIGURAÇÕES DE SISTEMA
        c.execute("CREATE TABLE sys_config (key TEXT PRIMARY KEY, value TEXT)")
        c.execute("INSERT INTO sys_config VALUES (?, ?)", ("magic_number", datetime.now().strftime("%d/%m")))
        
        # 4. TABELA CONFIGURAÇÕES DO CALENDÁRIO
        c.execute("CREATE TABLE cal_config (key TEXT PRIMARY KEY, value TEXT)")
        cal_defaults = {
            'dia_destaque': '16/01', 'mes': 'JANEIRO', 'ano': '2025',
            'dom': '28', 'seg': '29', 'ter': '30', 'qua': '31', 'qui': '1', 'sex': '2', 'sab': '3'
        }
        for k, v in cal_defaults.items():
            c.execute("INSERT INTO cal_config VALUES (?, ?)", (k, v))
            
        conn.commit()
        
        # 5. TABELA DA AGENDA (Usando Pandas de forma elegante)
        agenda_data = []
        for n in initial_names:
            agenda_data.append({
                "Colaborador": n, "Domingo": "Folga",
                "Segunda": "Edição Vídeos" if n == "HELENITA" else "Artes/Design",
                "Terça": "Planejamento", "Quarta": "Planejamento",
                "Quinta": "Planejamento", "Sexta": "Planejamento", "Sábado": "Folga"
            })
        pd.DataFrame(agenda_data).to_sql('agenda', conn, if_exists='replace', index=False)
        
        # 6. TABELA PAUTAS - COM NOVA ORDEM E COLUNA DE DATA
        clientes_img = [
            "GABRIEL SAMPAIO", "EDILENE TEIXEIRA", "LAB. MENESES", "LABVIDA PIRACURUCA",
            "LABVIDA COCAL", "KASA", "RUBION", "POLICLINICA", "CARTÃO DE TODOS",
            "GIOVANNA", "CAMILA", "MARIANA", "VICTOR", "FENELON", "MARINICE",
            "RENAN", "SANTOS", "SN", "CLÁUDIA", "VINO", "CNSG", "KARLA",
            "VITAL", "LUIS", "MARVITTA", "SHOPPING", "IGOR BOTELHO"
        ]
        pre_marcados = {
            "GABRIEL SAMPAIO": ["PLANEJAMENTO", "ARTES"], "EDILENE TEIXEIRA": ["PLANEJAMENTO", "ARTES"],
            "LAB. MENESES": ["PLANEJAMENTO", "ARTES"], "LABVIDA PIRACURUCA": ["PLANEJAMENTO", "ARTES"],
            "RUBION": ["EXTERNA", "PLANEJAMENTO", "ARTES", "VÍDEOS"], "CARTÃO DE TODOS": ["EXTERNA", "PLANEJAMENTO", "ARTES", "VÍDEOS"],
            "GIOVANNA": ["EXTERNA", "PLANEJAMENTO", "VÍDEOS"], "MARIANA": ["EXTERNA", "PLANEJAMENTO", "ARTES"],
            "KARLA": ["EXTERNA", "PLANEJAMENTO", "ARTES", "VÍDEOS"]
        }
        dados_iniciais = []
        for c_nome in clientes_img:
            linha = {"CLIENTE": c_nome}
            for s in SETORES:
                linha[s] = True if c_nome in pre_marcados and s in pre_marcados[c_nome] else False
            linha["DATA ÚLTIMO POST"] = None  # Campo de data
            dados_iniciais.append(linha)
        
        pd.DataFrame(dados_iniciais).to_sql('pautas', conn, if_exists='replace', index=False)
        
    else:
        # Verifica se precisa atualizar a estrutura da tabela pautas
        c.execute("PRAGMA table_info(pautas)")
        cols_pautas = [row[1] for row in c.fetchall()]
        
        # Se não tiver a nova estrutura, recria a tabela
        if 'EXTERNA' not in cols_pautas or 'CLIENTE' not in cols_pautas:
            # Tentar migrar dados da tabela antiga se existir
            try:
                # Verifica colunas antigas possíveis
                old_cols_map = {
                    'Externa': 'EXTERNA',
                    'Planejamento': 'PLANEJAMENTO',
                    'Artes': 'ARTES',
                    'Vídeos': 'VÍDEOS',
                    'PDF': 'PDF',
                    'Alteração': 'ALTERAÇÃO',
                    'Enviar p/ Cliente': 'ENVIAR P/ CLIENTE',
                    'Programar': 'PROGRAMAR',
                    'Programado': 'PROGRAMADO'
                }
                
                old_df = pd.read_sql("SELECT * FROM pautas", conn)
                
                # Criar novo dataframe com a estrutura atualizada
                new_data = []
                for _, row in old_df.iterrows():
                    new_row = {"CLIENTE": row.get('Cliente', row.get('CLIENTE', ''))}
                    for setor_old, setor_new in old_cols_map.items():
                        new_row[setor_new] = bool(row.get(setor_old, False))
                    # Adicionar ENTREGA como False
                    new_row["ENTREGA"] = False
                    # Manter data do último post se existir
                    new_row["DATA ÚLTIMO POST"] = row.get('Último Post', row.get('DATA ÚLTIMO POST', None))
                    new_data.append(new_row)
                
                # Dropar tabela antiga e criar nova
                c.execute("DROP TABLE pautas")
                pd.DataFrame(new_data).to_sql('pautas', conn, if_exists='replace', index=False)
                conn.commit()
                
            except Exception as e:
                # Se falhar, cria do zero
                st.warning(f"Recriando tabela pautas do zero. Erro: {e}")
                clientes_img = [
                    "GABRIEL SAMPAIO", "EDILENE TEIXEIRA", "LAB. MENESES", "LABVIDA PIRACURUCA",
                    "LABVIDA COCAL", "KASA", "RUBION", "POLICLINICA", "CARTÃO DE TODOS",
                    "GIOVANNA", "CAMILA", "MARIANA", "VICTOR", "FENELON", "MARINICE",
                    "RENAN", "SANTOS", "SN", "CLÁUDIA", "VINO", "CNSG", "KARLA",
                    "VITAL", "LUIS", "MARVITTA", "SHOPPING", "IGOR BOTELHO"
                ]
                dados_iniciais = []
                for c_nome in clientes_img:
                    linha = {"CLIENTE": c_nome}
                    for s in SETORES:
                        linha[s] = False
                    linha["DATA ÚLTIMO POST"] = None
                    dados_iniciais.append(linha)
                pd.DataFrame(dados_iniciais).to_sql('pautas', conn, if_exists='replace', index=False)
                conn.commit()
        
        c.execute("PRAGMA table_info(users)")
        cols = [row[1] for row in c.fetchall()]
        if 'password' not in cols:
            c.execute("ALTER TABLE users ADD COLUMN password TEXT")
            pw = bcrypt.hashpw("123456".encode(), bcrypt.gensalt()).decode()
            c.execute("UPDATE users SET password=?", (pw,))
            pw_admin = bcrypt.hashpw("admin".encode(), bcrypt.gensalt()).decode()
            c.execute("UPDATE users SET password=? WHERE email='admin@empresa.com'", (pw_admin,))
        if 'status' not in cols:
            c.execute("ALTER TABLE users ADD COLUMN status TEXT")
            c.execute("UPDATE users SET status='Ativo'")
        conn.commit()

    return conn

# Instanciando a conexão global
conn = init_db()

# --- FUNÇÕES DE ACESSO AO BANCO DE DADOS ---
def load_pautas():
    df = pd.read_sql("SELECT * FROM pautas", conn)
    for s in SETORES:
        if s in df.columns:
            df[s] = df[s].astype(bool) # SQLite guarda bool como 0 e 1, convertemos para bool.
    # Converter DATA ÚLTIMO POST para datetime
    if "DATA ÚLTIMO POST" in df.columns:
        df["DATA ÚLTIMO POST"] = pd.to_datetime(df["DATA ÚLTIMO POST"], errors='coerce')
    return df

def save_pautas(df):
    # CORREÇÃO: Converter para datetime antes de formatar
    df_save = df.copy()
    if "DATA ÚLTIMO POST" in df_save.columns:
        # Primeiro converte para datetime (erros viram NaT)
        df_save["DATA ÚLTIMO POST"] = pd.to_datetime(df_save["DATA ÚLTIMO POST"], errors='coerce')
        # Depois formata como string
        df_save["DATA ÚLTIMO POST"] = df_save["DATA ÚLTIMO POST"].dt.strftime('%Y-%m-%d')
    df_save.to_sql('pautas', conn, if_exists='replace', index=False)

def get_magic_number():
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM sys_config WHERE key='magic_number'")
    return cursor.fetchone()[0]

def update_magic_number(novo_valor):
    conn.execute("UPDATE sys_config SET value=? WHERE key='magic_number'", (novo_valor,))
    conn.commit()

def load_cal_config():
    df = pd.read_sql("SELECT * FROM cal_config", conn)
    return dict(zip(df['key'], df['value']))

def add_log(user, action, details):
    ts = datetime.now().strftime("%d/%m %H:%M")
    conn.execute("INSERT INTO logs (Timestamp, Operador, Evento, Observacao) VALUES (?, ?, ?, ?)", (ts, user, action, details))
    conn.commit()

def check_password(password, hashed):
    try: return bcrypt.checkpw(password.encode(), hashed.encode())
    except: return False

def create_donut(value, title, color="#FF8C00"):
    fig = go.Figure(data=[go.Pie(
        values=[value, max(100 - value, 0)],
        labels=['Feito', 'Pendente'], hole=.82, marker_colors=[color, '#1E293B'], 
        textinfo='none', hoverinfo='label+percent'
    )])
    fig.update_layout(showlegend=False, margin=dict(t=15, b=15, l=15, r=15), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', height=180, 
                      annotations=[dict(text=f"{value:.1f}%", x=0.5, y=0.5, font_size=16, font_weight="bold", showarrow=False, font_color='white' if value > 0 else '#64748B')])
    return fig

def generate_pdf_report(df):
    pdf = FPDF(orientation='L', unit='mm', format='A4')
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "Relatorio de Operacoes e Pautas - PresenceControl", ln=True, align='C')
    pdf.ln(5)
    pdf.set_font("Arial", 'B', 7)
    col_width = 23
    for col in df.columns:
        pdf.cell(col_width, 10, col[:12], border=1, align='C')
    pdf.ln()
    pdf.set_font("Arial", '', 6)
    for _, row in df.iterrows():
        for col in df.columns:
            val = row[col]
            if isinstance(val, bool):
                val_str = "OK" if val else "Pendente"
                pdf.set_text_color(0, 128, 0) if val else pdf.set_text_color(200, 0, 0)
            elif pd.isna(val):
                val_str = ""
                pdf.set_text_color(0, 0, 0)
            else:
                val_str = str(val)
                pdf.set_text_color(0, 0, 0)
            pdf.cell(col_width, 8, val_str[:15], border=1, align='C')
        pdf.ln()
    return pdf.output(dest='S').encode('latin-1')

# --- INTERFACE DE LOGIN ---
if 'user_logged' not in st.session_state:
    st.session_state.user_logged = None

def login_page():
    st.markdown("""
    <style>
        .stApp {
            background-color: #030508 !important;
            background-image: 
                radial-gradient(circle at 20% -10%, rgba(255, 140, 0, 0.15) 0%, transparent 50%),
                radial-gradient(circle at 80% 110%, rgba(255, 60, 0, 0.15) 0%, transparent 50%),
                radial-gradient(circle at 50% 50%, rgba(10, 15, 25, 1) 0%, #030508 100%) !important;
        }
        header { visibility: hidden !important; }
        div[data-testid="stForm"] {
            background: rgba(15, 20, 30, 0.5) !important;
            backdrop-filter: blur(25px) saturate(200%); border-radius: 32px !important;
            border: 1px solid rgba(255, 140, 0, 0.25) !important;
            box-shadow: 0 30px 60px rgba(0, 0, 0, 0.8), inset 0 1px 0 rgba(255, 255, 255, 0.1), 0 0 50px rgba(255, 140, 0, 0.15) !important;
            padding: 50px 40px !important; margin: auto; max-width: 480px; transition: all 0.4s ease;
        }
        
        /* Animação do balanço do Coqueiro */
        @keyframes balancoCoqueiro {
            0%, 100% { transform: rotate(0deg); }
            25% { transform: rotate(12deg); }
            75% { transform: rotate(-12deg); }
        }
        
        .logo-text { font-size: 4rem; font-weight: 800; color: #FFFFFF; margin: 0; letter-spacing: -2px; font-family: 'Plus Jakarta Sans', sans-serif; text-shadow: 0 4px 20px rgba(0,0,0,0.5); text-align: center; }
        
        .logo-tree { 
            display: inline-block; 
            transform-origin: bottom center; 
            animation: balancoCoqueiro 4s ease-in-out infinite; 
            margin: 0 2px;
            vertical-align: baseline;
            filter: drop-shadow(0 0 10px rgba(255, 140, 0, 0.4));
        }
        
        div[data-testid="stTextInput"] p { color: #94A3B8 !important; font-weight: 800 !important; font-size: 0.8rem !important; letter-spacing: 1.5px !important; text-transform: uppercase; }
        div[data-testid="stTextInput"] div[data-baseweb="input"] { background-color: rgba(0, 0, 0, 0.6) !important; border: 2px solid rgba(255, 255, 255, 0.05) !important; border-radius: 16px !important; }
        div[data-testid="stTextInput"] input { color: #FFFFFF !important; font-size: 1.1rem !important; font-weight: 600 !important; padding: 14px 20px !important; }
        div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within { border-color: #FF8C00 !important; background-color: rgba(0, 0, 0, 0.9) !important; box-shadow: 0 0 25px rgba(255, 140, 0, 0.5) !important; }
        div[data-testid="stFormSubmitButton"] button {
            background: linear-gradient(135deg, #FF8C00 0%, #FF3D00 100%) !important; color: white !important;
            border: none !important; border-radius: 50px !important; padding: 16px !important; font-size: 1.15rem !important;
            font-weight: 900 !important; letter-spacing: 2px !important; text-transform: uppercase !important; width: 100% !important; margin-top: 30px !important;
        }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height: 8vh;'></div>", unsafe_allow_html=True)
    _, col, _ = st.columns([1, 1.3, 1])
    with col:
        with st.form("auth_system", border=False):
            logo_html = """<div style="text-align: center; margin-bottom: 40px; position: relative;">
                <div style="background: rgba(255, 140, 0, 0.1); color: #FF8C00; padding: 6px 14px; border-radius: 20px; font-size: 0.75rem; font-weight: 900; letter-spacing: 2px; border: 1px solid rgba(255, 140, 0, 0.4); display: inline-block; margin-bottom: 20px; box-shadow: 0 0 20px rgba(255, 140, 0, 0.3);">SISTEMA ONLINE 🟢</div>
                <h1 class="logo-text">coque<span class="logo-tree"><svg width="45" height="45" viewBox="0 0 24 24" fill="none" stroke="#FF8C00" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; transform: scale(1.15); margin-bottom: 6px;"><path d="M12 22v-9" stroke-width="3"/><path d="M12 13c-4 0-7 3-7 3s2-5 7-5" fill="#FF8C00"/><path d="M12 13c4 0 7 3 7 3s-2-5-7-5" fill="#FF8C00"/><path d="M12 11c-3-2-5-6-5-6s3 3 5 4" fill="#FF8C00"/><path d="M12 11c3-2 5-6 5-6s-3 3-5 4" fill="#FF8C00"/><path d="M12 9c0-4 0-6 0-6s-2 3 0 6" fill="#FF8C00"/></svg></span>ro</h1>
                <p style="color: #94A3B8; font-size: 0.85rem; font-weight: 800; letter-spacing: 4px; margin-top: 5px; text-transform: uppercase;">Dashboard Operacional</p>
            </div>"""
            st.markdown(logo_html, unsafe_allow_html=True)
            
            email = st.text_input("E-MAIL DE ACESSO", placeholder="usuario@coqueiro.com").lower().strip()
            senha = st.text_input("CHAVE DE SEGURANÇA", type="password", placeholder="••••••••")
            
            if st.form_submit_button("ACESSAR SISTEMA"):
                cursor = conn.cursor()
                cursor.execute("SELECT email, name, role, password, status FROM users WHERE email=?", (email,))
                user_row = cursor.fetchone()
                
                if user_row:
                    if check_password(senha, user_row[3]):
                        st.session_state.user_logged = {
                            'email': user_row[0], 'name': user_row[1], 'role': user_row[2], 'status': user_row[4]
                        }
                        add_log(user_row[1], "AUTENTICAÇÃO", "Login efetuado no sistema.")
                        st.rerun()
                    else: st.error("⚠️ Senha incorreta. Acesso negado.")
                else: st.error("🚫 Usuário não localizado na base de dados.")

# --- APP PRINCIPAL ---
def main_app():
    if 'show_toast' in st.session_state:
        st.toast(st.session_state.show_toast, icon="✅")
        del st.session_state.show_toast

    if 'current_view' not in st.session_state:
        st.session_state.current_view = "Visão Geral"

    user = st.session_state.user_logged
    is_admin = user['role'] == 'admin'
    
    with st.sidebar:
        name_parts = user['name'].strip().split()
        initials = (name_parts[0][0] + (name_parts[1][0] if len(name_parts) > 1 else "")).upper()
        
        st.markdown(f"""
        <div style='background: #0B0F19; padding: 20px; border-radius: 16px; margin-bottom: 20px; border: 1px solid rgba(255,255,255,0.05); display: flex; align-items: center; gap: 15px;'>
            <div style='background: #FF8C00; min-width: 50px; height: 50px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 900; font-size: 1.4rem; color: white; box-shadow: 0 0 20px rgba(255, 140, 0, 0.4);'>
                {initials}
            </div>
            <div style='overflow: hidden; display: flex; flex-direction: column; justify-content: center;'>
                <span style='color: #64748B; font-size: 0.65rem; font-weight: 800; letter-spacing: 1px; text-transform: uppercase;'>SESSÃO ATIVA</span>
                <span style='font-size: 1.1rem; font-weight: 800; color: #FFFFFF; white-space: nowrap; text-overflow: ellipsis; overflow: hidden; margin: 2px 0;'>{user['name']}</span>
                <span style='color: #FF8C00; font-size: 0.75rem; font-weight: 800; text-transform: uppercase;'>{user['role']}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<div style='color: #64748B; font-size: 0.75rem; font-weight: 800; letter-spacing: 2px; text-transform: uppercase; margin-left: 20px; margin-bottom: 10px; margin-top: 10px;'>MENU PRINCIPAL</div>", unsafe_allow_html=True)
        
        if st.button("Visão Geral", type="primary" if st.session_state.current_view == "Visão Geral" else "secondary", use_container_width=True):
            st.session_state.current_view = "Visão Geral"
            st.rerun()

        if st.button("Painel Geral", type="primary" if st.session_state.current_view == "Painel Geral" else "secondary", use_container_width=True):
            st.session_state.current_view = "Painel Geral"
            st.rerun()
            
        if st.button("Controle de Clientes", type="primary" if st.session_state.current_view == "Controle de Clientes" else "secondary", use_container_width=True):
            st.session_state.current_view = "Controle de Clientes"
            st.rerun()
            
        if st.button("Escala Operacional", type="primary" if st.session_state.current_view == "Escala Operacional" else "secondary", use_container_width=True):
            st.session_state.current_view = "Escala Operacional"
            st.rerun()
        
        if is_admin:
            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            st.markdown("<div style='color: #64748B; font-size: 0.75rem; font-weight: 800; letter-spacing: 2px; text-transform: uppercase; margin-left: 20px; margin-bottom: 10px; margin-top: 10px;'>ADMINISTRAÇÃO</div>", unsafe_allow_html=True)
            
            if st.button("Controle de Ciclo", type="primary" if st.session_state.current_view == "Controle de Ciclo" else "secondary", use_container_width=True):
                st.session_state.current_view = "Controle de Ciclo"
                st.rerun()
                
            if st.button("Gestão de Acessos", type="primary" if st.session_state.current_view == "Gestão de Acessos" else "secondary", use_container_width=True):
                st.session_state.current_view = "Gestão de Acessos"
                st.rerun()
                
            if st.button("Exportar Relatórios", type="primary" if st.session_state.current_view == "Exportar Relatórios" else "secondary", use_container_width=True):
                st.session_state.current_view = "Exportar Relatórios"
                st.rerun()

        st.markdown("<div style='height: 30px;'></div>", unsafe_allow_html=True)
        if st.button("Sair do Sistema", use_container_width=True):
            add_log(user['name'], "SESSÃO ENCERRADA", "Logout realizado com sucesso.")
            st.session_state.user_logged = None
            st.rerun()

    view = st.session_state.current_view

    # --- INJEÇÃO DA CÓPIA FRESCA DOS DADOS DO SQLITE EM TODAS AS VIEWS ---
    df_pautas = load_pautas()
    magic_number_val = get_magic_number()

    if view == "Visão Geral":
        st.title("👁️ Centro de Comando")
        st.markdown("Visão consolidada em tempo real da *Produção, **Projetos, **Equipe* e *Auditoria*.")
        
        total_tasks = 0
        total_feitos = 0
        total_pendentes = 0
        setor_stats = {}
        for setor in SETORES:
            if setor in df_pautas.columns:
                feitos = df_pautas[setor].eq(True).sum()
                pendentes = df_pautas[setor].eq(False).sum()
                total_tasks += (feitos + pendentes)
                total_feitos += feitos
                total_pendentes += pendentes
                percentual = (feitos / (feitos + pendentes) * 100) if (feitos + pendentes) > 0 else 0
                setor_stats[setor] = {"feitos": feitos, "pendentes": pendentes, "percentual": percentual}
                
        progresso_geral = (total_feitos / total_tasks * 100) if total_tasks > 0 else 0
        # Verifica se todas as colunas de setores existem antes de calcular
        setores_existentes = [s for s in SETORES if s in df_pautas.columns]
        clientes_100 = sum([1 for _, row in df_pautas.iterrows() if all(row[s] == True for s in setores_existentes)])
                
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1: st.markdown(f'<div class="dash-card"><div class="dash-title">MAGIC NUMBER ⏱️</div><p class="dash-value">{magic_number_val}</p></div>', unsafe_allow_html=True)
        with col2: st.markdown(f'<div class="dash-card"><div class="dash-title">TOTAL CHECKS</div><p class="dash-value">{total_tasks}</p></div>', unsafe_allow_html=True)
        with col3: st.markdown(f'<div class="dash-card"><div class="dash-title">FEITOS</div><p class="dash-value">{total_feitos}</p></div>', unsafe_allow_html=True)
        with col4: st.markdown(f'<div class="dash-card"><div class="dash-title">PENDENTES</div><p class="dash-value">{total_pendentes}</p></div>', unsafe_allow_html=True)
        with col5: st.markdown(f'<div class="dash-card"><div class="dash-title">CLIENTES 100%</div><p class="dash-value">{clientes_100}</p></div>', unsafe_allow_html=True)

        st.markdown("<hr style='border-color: rgba(255,255,255,0.05); margin: 25px 0;'>", unsafe_allow_html=True)
        
        c1, c2 = st.columns([1, 2.5], gap="large")
        with c1:
            st.markdown("<h4 style='text-align: center; color: #94A3B8; font-size: 0.85rem; letter-spacing: 1px; font-weight: 800;'>PROGRESSO GERAL DO MÊS</h4>", unsafe_allow_html=True)
            fig_main = go.Figure(data=[go.Pie(values=[progresso_geral, max(100 - progresso_geral, 0)], labels=['Concluído', 'Pendente'], hole=.8, marker_colors=['#FF8C00', '#1E293B'], textinfo='none', hoverinfo='label+percent')])
            fig_main.update_layout(showlegend=False, margin=dict(t=20, b=20, l=20, r=20), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', height=250, annotations=[dict(text=f"{progresso_geral:.1f}%", x=0.5, y=0.5, font_size=35, font_weight="bold", showarrow=False, font_color='white')])
            st.plotly_chart(fig_main, use_container_width=True, config={'displayModeBar': False}, key="resumo_prog_donut")
            st.markdown("<div style='text-align:center; background:#FF8C00; color:white; border-radius:4px; font-size:0.9rem; font-weight:800; padding:6px; margin-top: -15px; box-shadow: 0 4px 6px rgba(0,0,0,0.2);'>PRODUÇÃO TOTAL ⭐</div>", unsafe_allow_html=True)

        with c2:
            st.markdown("<h4 style='color: #94A3B8; font-size: 0.85rem; letter-spacing: 1px; font-weight: 800; margin-bottom: 15px;'>DESEMPENHO DETALHADO POR SETOR</h4>", unsafe_allow_html=True)
            sec_cols = st.columns(3)
            for i, setor in enumerate(SETORES):
                with sec_cols[i % 3]:
                    if setor in setor_stats:
                        pct, feitos_sec, pend_sec = int(setor_stats[setor]['percentual']), setor_stats[setor]['feitos'], setor_stats[setor]['pendentes']
                        st.markdown(f"""
                        <div style="background: #0F172A; padding: 15px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.05); margin-bottom: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.2);">
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                                <span style="font-size: 0.85rem; font-weight: 800; color: #E2E8F0; text-transform: uppercase; letter-spacing: 0.5px;">{setor}</span><span style="font-size: 1rem; font-weight: 900; color: #FF8C00;">{pct}%</span>
                            </div>
                            <div style="width: 100%; background-color: rgba(255, 140, 0, 0.1); border-radius: 6px; height: 8px; overflow: hidden;">
                                <div style="width: {pct}%; background: linear-gradient(90deg, #FF8C00 0%, #FF3D00 100%); height: 100%; border-radius: 6px; transition: width 0.5s ease;"></div>
                            </div>
                            <div style="font-size: 0.75rem; margin-top: 8px; font-weight: 600;">
                                <span style="color: #10B981;">{feitos_sec} Feitos</span> <span style="color:#475569;">•</span> <span style="color: #EF4444;">{pend_sec} Pendentes</span>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
            
        st.markdown("<hr style='border-color: rgba(255,255,255,0.05); margin: 25px 0;'>", unsafe_allow_html=True)
        
        st.markdown("<h4 style='color: #94A3B8; font-size: 0.85rem; font-weight: 800; letter-spacing: 1.5px; text-transform: uppercase; margin-bottom: 15px;'>🚀 STATUS E GARGALOS DE PROJETOS</h4>", unsafe_allow_html=True)
        df_clientes_resumo = df_pautas[['CLIENTE', 'DATA ÚLTIMO POST']].copy()
        status_lista, proximas_etapas = [], []
        
        for idx, row in df_pautas.iterrows():
            progresso = (sum([1 for s in SETORES if s in row and row[s]]) / len(SETORES)) * 100
            if progresso == 100: status_lista.append("🟢 Concluído"); proximas_etapas.append("Tudo Pronto")
            elif progresso == 0: status_lista.append("🔴 Standby"); proximas_etapas.append(SETORES[0])
            else: status_lista.append("🟡 Em Produção"); proximas_etapas.append(f"Falta: {next((s for s in SETORES if s in row and not row[s]), 'Erro')}")
        
        df_clientes_resumo['Status'], df_clientes_resumo['Progresso (%)'], df_clientes_resumo['Próxima Ação'] = status_lista, (df_pautas[SETORES].sum(axis=1) / len(SETORES)) * 100, proximas_etapas
        st.dataframe(df_clientes_resumo[['CLIENTE', 'Status', 'Progresso (%)', 'Próxima Ação', 'DATA ÚLTIMO POST']], hide_index=True, use_container_width=True, height=360,
                     column_config={"Progresso (%)": st.column_config.ProgressColumn("Evolução", format="%d%%", min_value=0, max_value=100)})

        st.markdown("<hr style='border-color: rgba(255,255,255,0.05); margin: 25px 0;'>", unsafe_allow_html=True)
        st.markdown("<h4 style='color: #94A3B8; font-size: 0.85rem; font-weight: 800; letter-spacing: 1.5px; text-transform: uppercase; margin-bottom: 15px;'>🛡️ AUDITORIA DE AÇÕES RECENTES</h4>", unsafe_allow_html=True)
        
        df_hist = pd.read_sql("SELECT Timestamp, Operador, Evento, Observacao FROM logs ORDER BY id DESC LIMIT 50", conn)
        if not df_hist.empty:
            st.dataframe(df_hist, use_container_width=True, hide_index=True)
        else:
            st.info("Nenhuma atividade registrada nesta sessão ainda.")

    
    elif view == "Controle de Clientes":
        st.title("📋 Controle de Clientes e Checks")
        st.markdown("Marque ou desmarque as fases. *As alterações são gravadas instantaneamente no SQLite.*")
        
        # Botões de ação
        col_btn1, col_btn2, col_btn3 = st.columns([2, 2, 1])
        with col_btn1:
            if st.button("➕ ADICIONAR CLIENTE", use_container_width=True):
                st.session_state.show_add_client = True
        with col_btn2:
            if st.button("🗑️ REMOVER CLIENTE", use_container_width=True):
                st.session_state.show_remove_client = True
        
        # Formulário para adicionar novo cliente
        if st.session_state.get('show_add_client', False):
            with st.form("add_client_form"):
                st.subheader("Adicionar Novo Cliente")
                new_client_name = st.text_input("Nome do Cliente", placeholder="Ex: NOVO CLIENTE")
                
                col_form1, col_form2 = st.columns(2)
                with col_form1:
                    submit_add = st.form_submit_button("✅ ADICIONAR", use_container_width=True)
                with col_form2:
                    cancel_add = st.form_submit_button("❌ CANCELAR", use_container_width=True)
                
                if submit_add and new_client_name.strip():
                    # Verificar se cliente já existe
                    if new_client_name.upper() in df_pautas['CLIENTE'].values:
                        st.error("⚠️ Cliente já existe!")
                    else:
                        # Criar novo cliente com todos os campos zerados
                        new_row = {"CLIENTE": new_client_name.upper()}
                        for s in SETORES:
                            new_row[s] = False
                        new_row["DATA ÚLTIMO POST"] = None
                        
                        # Adicionar ao dataframe
                        df_pautas = pd.concat([df_pautas, pd.DataFrame([new_row])], ignore_index=True)
                        save_pautas(df_pautas)
                        add_log(user['name'], "NOVO CLIENTE", f"Adicionou {new_client_name.upper()}")
                        st.session_state.show_toast = f"Cliente {new_client_name.upper()} adicionado!"
                        st.session_state.show_add_client = False
                        st.rerun()
                elif cancel_add:
                    st.session_state.show_add_client = False
                    st.rerun()
        
        # Formulário para remover cliente
        if st.session_state.get('show_remove_client', False):
            with st.form("remove_client_form"):
                st.subheader("🗑️ Remover Cliente")
                st.warning("⚠️ Atenção: Esta ação não pode ser desfeita!")
                
                # Lista de clientes para remoção
                clientes_disponiveis = df_pautas['CLIENTE'].tolist()
                client_to_remove = st.selectbox("Selecione o cliente para remover:", clientes_disponiveis)
                
                col_form1, col_form2 = st.columns(2)
                with col_form1:
                    submit_remove = st.form_submit_button("🗑️ REMOVER", use_container_width=True, type="primary")
                with col_form2:
                    cancel_remove = st.form_submit_button("❌ CANCELAR", use_container_width=True)
                
                if submit_remove:
                    if len(df_pautas) <= 1:
                        st.error("⚠️ Não é possível remover o último cliente!")
                    else:
                        # Remover cliente
                        df_pautas = df_pautas[df_pautas['CLIENTE'] != client_to_remove]
                        save_pautas(df_pautas)
                        add_log(user['name'], "REMOVER CLIENTE", f"Removeu {client_to_remove}")
                        st.session_state.show_toast = f"Cliente {client_to_remove} removido!"
                        st.session_state.show_remove_client = False
                        st.rerun()
                elif cancel_remove:
                    st.session_state.show_remove_client = False
                    st.rerun()
        
        # Configuração das colunas na ORDEM CORRETA (SEM ETIQUETAS)
        config_colunas = {
            "CLIENTE": st.column_config.TextColumn("CLIENTE", required=True, disabled=True),
            "EXTERNA": st.column_config.CheckboxColumn("EXTERNA"),
            "PLANEJAMENTO": st.column_config.CheckboxColumn("PLANEJAMENTO"),
            "ARTES": st.column_config.CheckboxColumn("ARTES"),
            "VÍDEOS": st.column_config.CheckboxColumn("VÍDEOS"),
            "ALTERAÇÃO": st.column_config.CheckboxColumn("ALTERAÇÃO"),
            "PDF": st.column_config.CheckboxColumn("PDF"),
            "ENVIAR P/ CLIENTE": st.column_config.CheckboxColumn("ENVIAR P/ CLIENTE"),
            "PROGRAMAR": st.column_config.CheckboxColumn("PROGRAMAR"),
            "PROGRAMADO": st.column_config.CheckboxColumn("PROGRAMADO"),
            "ENTREGA": st.column_config.CheckboxColumn("ENTREGA"),
            "DATA ÚLTIMO POST": st.column_config.DateColumn("DATA ÚLTIMO POST", format="DD/MM/YYYY", min_value=datetime(2020, 1, 1), max_value=datetime(2030, 12, 31))
        }

        df_editado = st.data_editor(
            df_pautas, 
            column_config=config_colunas, 
            use_container_width=True, 
            num_rows="dynamic", 
            height=600, 
            hide_index=True, 
            key="pautas_editor"
        )
        
        if not df_editado.equals(df_pautas):
            save_pautas(df_editado)
            add_log(user['name'], "CHECK DE CLIENTES", "Atualizou status no banco de Pautas.")
            st.session_state.show_toast = "Alterações salvas no banco de dados!"
            st.rerun()

    elif view == "Painel Geral":
        st.title("Painel Geral Antigo")
        total_tasks, total_feitos, total_pendentes = 0, 0, 0
        setor_stats = {}
        for setor in SETORES:
            if setor in df_pautas.columns:
                feitos, pendentes = df_pautas[setor].eq(True).sum(), df_pautas[setor].eq(False).sum()
                total_tasks += (feitos + pendentes); total_feitos += feitos; total_pendentes += pendentes
                setor_stats[setor] = {"feitos": feitos, "pendentes": pendentes, "percentual": (feitos / (feitos + pendentes) * 100) if (feitos + pendentes) > 0 else 0}

        progresso_geral = (total_feitos / total_tasks * 100) if total_tasks > 0 else 0
        
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1: st.markdown(f'<div class="dash-card"><div class="dash-title">MAGIC NUMBER ⏱️</div><p class="dash-value">{magic_number_val}</p></div>', unsafe_allow_html=True)
        with col2: st.markdown(f'<div class="dash-card"><div class="dash-title">TOTAL CHECKS</div><p class="dash-value">{total_tasks}</p></div>', unsafe_allow_html=True)
        with col3: st.markdown(f'<div class="dash-card"><div class="dash-title">FEITOS</div><p class="dash-value">{total_feitos}</p></div>', unsafe_allow_html=True)
        with col4: st.markdown(f'<div class="dash-card"><div class="dash-title">PENDENTES</div><p class="dash-value">{total_pendentes}</p></div>', unsafe_allow_html=True)
        with col5: 
            setores_existentes = [s for s in SETORES if s in df_pautas.columns]
            clientes_100 = sum([1 for _, row in df_pautas.iterrows() if all(row[s] == True for s in setores_existentes)])
            st.markdown(f'<div class="dash-card"><div class="dash-title">CLIENTES 100%</div><p class="dash-value">{clientes_100}</p></div>', unsafe_allow_html=True)

        st.markdown("<br><br>", unsafe_allow_html=True)
        g_col1, g_col2 = st.columns([1, 2.5], gap="large")
        
        with g_col1:
            fig_main = go.Figure(data=[go.Pie(values=[progresso_geral, max(100 - progresso_geral, 0)], labels=['Concluído', 'Pendente'], hole=.8, marker_colors=['#FF8C00', '#1E293B'], textinfo='none', hoverinfo='label+percent')])
            fig_main.update_layout(showlegend=False, margin=dict(t=25, b=25, l=25, r=25), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', height=300, annotations=[dict(text=f"{progresso_geral:.1f}%", x=0.5, y=0.5, font_size=40, font_weight="bold", showarrow=False, font_color='white')])
            st.plotly_chart(fig_main, use_container_width=True, config={'displayModeBar': False}, key="main_prog_donut")
            st.markdown("<div style='text-align:center; background:#FF8C00; color:white; border-radius:4px; font-size:1.1rem; font-weight:800; padding:8px; margin-top: -15px; box-shadow: 0 4px 6px rgba(0,0,0,0.2);'>PAUTA ⭐</div>", unsafe_allow_html=True)

        with g_col2:
            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            sub_cols1 = st.columns(5, gap="medium")
            for idx, setor in enumerate(SETORES[:5]):
                with sub_cols1[idx]:
                    if setor in setor_stats:
                        st.plotly_chart(create_donut(setor_stats[setor]['percentual'], setor), use_container_width=True, config={'displayModeBar': False}, key=f"donut_{setor}")
                        st.markdown(f"<div style='text-align:center; background:#FF8C00; color:white; border-radius:4px; font-size:0.75rem; font-weight:800; padding:6px; margin-top: -15px;'>{setor.upper()}</div>", unsafe_allow_html=True)
            
            st.markdown("<div style='height:25px;'></div>", unsafe_allow_html=True)
            sub_cols2 = st.columns(5, gap="medium")  # CORRIGIDO: 5 colunas para 5 setores
            for idx, setor in enumerate(SETORES[5:]):
                with sub_cols2[idx]:
                    if setor in setor_stats:
                        st.plotly_chart(create_donut(setor_stats[setor]['percentual'], setor), use_container_width=True, config={'displayModeBar': False}, key=f"donut_{setor}")
                        st.markdown(f"<div style='text-align:center; background:#FF8C00; color:white; border-radius:4px; font-size:0.75rem; font-weight:800; padding:6px; margin-top: -15px;'>{setor.upper()}</div>", unsafe_allow_html=True)

        st.markdown("<hr style='border-color: #333; margin-top: 50px;'>", unsafe_allow_html=True)
        col_bottom_left, col_bottom_right = st.columns([1, 2.5], gap="large")
        
        with col_bottom_left:
            st.markdown(f"""
<div style="display: flex; flex-direction: column; background: white; border: 2px solid #E2E8F0; height: 100%; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
    <div style="background: #FF8C00; color: white; font-weight: 900; font-size: 1.5rem; padding: 15px; display: flex; justify-content: space-between; align-items: center;">
        <span style="flex:1"></span><span style="flex:2; text-align:center;">PAUTA</span><span style="flex:1; text-align:right; color:#FFD700; font-size:1.8rem;">⭐</span>
    </div>
    <div style="flex: 1; display: flex; align-items: center; justify-content: center; color: #111; font-size: 8rem; font-weight: 900; padding: 40px 0; line-height: 1;">{len(df_pautas)}</div>
    <div style="background: #FF8C00; color: white; font-weight: 800; font-size: 1.1rem; padding: 20px 10px; text-align: center;">TOTAL DE CLIENTES MÊS</div>
</div>""", unsafe_allow_html=True)

        with col_bottom_right:
            st.markdown("<div style='background: #FF8C00; color: white; font-weight: 900; font-size: 2rem; padding: 15px; text-align: center; margin-bottom: 20px; border-radius: 8px;'>CHECKS POR SETOR</div>", unsafe_allow_html=True)
            html_grid = "<div class='sector-grid'>\n"
            for setor in SETORES:
                if setor in setor_stats:
                    html_grid += f"<div class='sector-card'><div class='sector-header'>{setor}</div><div class='sector-number'>{setor_stats[setor]['feitos']}</div><div class='sector-label-check'>CHECKS</div><div class='sector-number'>{setor_stats[setor]['pendentes']}</div><div class='sector-label-pend'>PENDENTES</div></div>\n"
            st.markdown(html_grid + "</div>", unsafe_allow_html=True)

    elif view == "Gestão de Acessos" and is_admin:
        st.title("Gestão de Permissões")
        st.markdown("Gerencie os níveis de acesso gravados no SQLite.")
        
        users_df = pd.read_sql("SELECT email, name, role FROM users WHERE email != 'admin@empresa.com'", conn)
        nomes_colaboradores = users_df['name'].tolist()
        
        if nomes_colaboradores:
            target_name = st.selectbox("Colaborador", nomes_colaboradores)
            target_row = users_df[users_df['name'] == target_name].iloc[0]
            
            new_role = st.selectbox("Atribuir Novo Cargo", ["colaborador", "admin"], index=0 if target_row['role'] == 'colaborador' else 1)
            
            if st.button("SALVAR NOVA PERMISSÃO"):
                conn.execute("UPDATE users SET role=? WHERE email=?", (new_role, target_row['email']))
                conn.commit()
                add_log(user['name'], "ADMINISTRAÇÃO", f"Alterou o cargo de {target_name} para {new_role}")
                st.session_state.show_toast = f"Cargo de {target_name} atualizado no Banco de Dados!"
                st.rerun()

    elif view == "Exportar Relatórios" and is_admin:
        st.title("Exportação de Documentos")
        st.info("O relatório gerado lê as tabelas atualizadas do Banco de Dados.")
        pdf_bytes = generate_pdf_report(df_pautas)
        
        st.download_button(
            label="BAIXAR RELATÓRIO PDF AGORA",
            data=pdf_bytes,
            file_name=f"Relatorio_Pautas_{datetime.now().strftime('%d_%m_%Y')}.pdf",
            mime="application/pdf",
            on_click=lambda: add_log(user['name'], "EXPORTAÇÃO", "Baixou um relatório PDF.")
        )
            
    elif view == "Controle de Ciclo" and is_admin:
        st.title("Controle de Ciclo Operacional")
        
        col1, col2 = st.columns([1, 1], gap="large")
        with col1:
            st.subheader("Atualizar Magic Number")
            novo_magic_number = st.text_input("Data de Referência", value=magic_number_val)
            if st.button("SALVAR NOVA DATA"):
                update_magic_number(novo_magic_number)
                add_log(user['name'], "ADMINISTRAÇÃO", f"Magic Number alterado para {novo_magic_number}")
                st.session_state.show_toast = "Magic Number salvo no SQLite!"
                st.rerun()
        
        with col2:
            st.subheader("Reinício de Ciclo (Novo Mês)")
            st.warning("⚠️ *Ação Destrutiva:* Todos os checks voltarão a 0%.")
            if st.button("🚨 ZERAR PAUTA (CONFIRMAR)"):
                df_zerado = df_pautas.copy()
                for setor in SETORES: 
                    if setor in df_zerado.columns:
                        df_zerado[setor] = False
                save_pautas(df_zerado)
                add_log(user['name'], "SISTEMA (ALERTA)", "Zerou a tabela de Pautas no banco de dados.")
                st.session_state.show_toast = "Pauta reiniciada e gravada!"
                st.rerun()

# --- BOOTSTRAP ---
if st.session_state.user_logged is None:
    login_page()
else:
    main_app()

# =====================================================
# FUNÇÕES CRUD ATUALIZADAS (Baseadas na sua imagem)
# =====================================================

def conectar_banco():
    """Conecta ao banco de dados"""
    # Certifique-se que o caminho está correto para onde o arquivo está
    conn = sqlite3.connect('presenca_control.db') 
    return conn

def criar_usuario(email, name, role, password):
    """CREATE - Cria um novo usuário"""
    conn = conectar_banco()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO users (email, name, role, password) 
            VALUES (?, ?, ?, ?)
        """, (email, name, role, password))
        conn.commit()
        print(f"✓ Usuário '{name}' criado!")
    except Exception as e:
        print(f"Erro ao criar: {e}")
    finally:
        conn.close()

def ler_usuarios():
    """READ - Lê todos os usuários"""
    conn = conectar_banco()
    # Usa pandas para facilitar a leitura, igual você já faz na planilha
    try:
        df = pd.read_sql_query("SELECT * FROM users", conn)
        return df
    except Exception as e:
        print(f"Erro ao ler: {e}")
        return None
    finally:
        conn.close()

def atualizar_usuario(email_antigo, novo_name=None, novo_role=None):
    """UPDATE - Atualiza dados do usuário"""
    conn = conectar_banco()
    cursor = conn.cursor()
    try:
        # Exemplo: Atualiza nome e cargo baseado no email
        updates = []
        values = []
        
        if novo_name:
            updates.append("name = ?")
            values.append(novo_name)
            
        if novo_role:
            updates.append("role = ?")
            values.append(novo_role)
            
        values.append(email_antigo) # Para o WHERE
        
        if updates:
            query = f"UPDATE users SET {', '.join(updates)} WHERE email = ?"
            cursor.execute(query, values)
            conn.commit()
            print("✓ Usuário atualizado!")
    except Exception as e:
        print(f"Erro ao atualizar: {e}")
    finally:
        conn.close()