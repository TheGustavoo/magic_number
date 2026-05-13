# database.py
import sqlite3
import bcrypt
import pandas as pd
from datetime import datetime
from contextlib import contextmanager

DB_NAME = "presence_control.db"
SETORES = ["Externa", "Planejamento", "Artes", "Vídeos", "PDF", "Alteração", "Enviar p/ Cliente", "Programar", "Programado"]

@contextmanager
def get_db():
    """Gerenciador de conexão com o banco"""
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    """Inicializa as tabelas do banco de dados"""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Tabela de Usuários
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                role TEXT DEFAULT 'colaborador',
                password_hash TEXT NOT NULL,
                status TEXT DEFAULT 'Ativo',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Tabela de Pautas/Projetos
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pautas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente TEXT UNIQUE NOT NULL,
                ultimo_post TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Tabela de Checks por Setor (relacionada com pautas)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS checks_setores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pauta_id INTEGER NOT NULL,
                setor TEXT NOT NULL,
                concluido BOOLEAN DEFAULT 0,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (pauta_id) REFERENCES pautas(id) ON DELETE CASCADE,
                UNIQUE(pauta_id, setor)
            )
        """)
        
        # Tabela de Agenda/Escala
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agenda (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                colaborador TEXT NOT NULL,
                dia_semana TEXT NOT NULL,
                atividade TEXT DEFAULT 'Folga',
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(colaborador, dia_semana)
            )
        """)
        
        # Tabela de Histórico/Auditoria
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operador TEXT NOT NULL,
                evento TEXT NOT NULL,
                observacao TEXT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Tabela de Configurações
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS config (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Seeds iniciais (apenas se não houver usuários)
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            def hash_pw(pw): return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()
            
            # Usuários iniciais
            initial_names = ["HELENITA", "ÉRIKA", "ROSILDA", "ADDISSON", "BRENNO", "NICKOLAS"]
            for n in initial_names:
                email = f"{n.lower()}@empresa.com"
                cursor.execute(
                    "INSERT INTO users (email, name, role, password_hash) VALUES (?, ?, ?, ?)",
                    (email, n, 'colaborador', hash_pw("123456"))
                )
            
            # Admin
            cursor.execute(
                "INSERT INTO users (email, name, role, password_hash) VALUES (?, ?, ?, ?)",
                ("admin@empresa.com", "ADMINISTRADOR", "admin", hash_pw("admin"))
            )
            
            # Clientes iniciais nas pautas
            clientes_img = [
                "GABRIEL SAMPAIO", "EDILENE TEIXEIRA", "LAB. MENESES", "LABVIDA PIRACURUCA",
                "LABVIDA COCAL", "KASA", "RUBION", "POLICLINICA", "CARTÃO DE TODOS",
                "GIOVANNA", "CAMILA", "MARIANA", "VICTOR", "FENELON", "MARINICE",
                "RENAN", "SANTOS", "SN", "CLÁUDIA", "VINO", "CNSG", "KARLA",
                "VITAL", "LUIS", "MARVITTA", "SHOPPING", "IGOR BOTELHO"
            ]
            pre_marcados = {
                "GABRIEL SAMPAIO": ["Planejamento", "Artes"],
                "EDILENE TEIXEIRA": ["Planejamento", "Artes"],
                "LAB. MENESES": ["Planejamento", "Artes"],
                "LABVIDA PIRACURUCA": ["Planejamento", "Artes"],
                "LABVIDA COCAL": ["Planejamento", "Artes"],
                "KASA": ["Planejamento", "Artes"],
                "RUBION": ["Externa", "Planejamento", "Artes", "Vídeos"],
                "POLICLINICA": ["Planejamento", "Artes"],
                "CARTÃO DE TODOS": ["Externa", "Planejamento", "Artes", "Vídeos"],
                "GIOVANNA": ["Externa", "Planejamento", "Vídeos"],
                "CAMILA": ["Planejamento", "Artes"],
                "MARIANA": ["Externa", "Planejamento", "Artes"],
                "VICTOR": ["Planejamento", "Artes"],
                "FENELON": ["Planejamento", "Artes", "Vídeos"],
                "RENAN": ["Externa", "Planejamento"],
                "SANTOS": ["Planejamento", "Artes"],
                "SN": ["Planejamento"],
                "CLÁUDIA": ["Planejamento"],
                "VINO": ["Planejamento", "Artes"],
                "KARLA": ["Externa", "Planejamento", "Artes", "Vídeos"],
                "VITAL": ["Planejamento"],
                "LUIS": ["Planejamento", "Artes"],
                "MARVITTA": ["Planejamento"]
            }
            
            for c in clientes_img:
                cursor.execute("INSERT INTO pautas (cliente) VALUES (?)", (c,))
                pauta_id = cursor.lastrowid
                for setor in SETORES:
                    concluido = 1 if (c in pre_marcados and setor in pre_marcados[c]) else 0
                    cursor.execute(
                        "INSERT INTO checks_setores (pauta_id, setor, concluido) VALUES (?, ?, ?)",
                        (pauta_id, setor, concluido)
                    )
            
            # Agenda inicial
            dias = ["Domingo", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"]
            for n in initial_names:
                for dia in dias:
                    if dia == "Domingo" or dia == "Sábado":
                        atividade = "Folga"
                    elif dia == "Segunda" and n == "HELENITA":
                        atividade = "Edição Vídeos"
                    elif dia == "Segunda":
                        atividade = "Artes/Design"
                    else:
                        atividade = "Planejamento"
                    cursor.execute(
                        "INSERT INTO agenda (colaborador, dia_semana, atividade) VALUES (?, ?, ?)",
                        (n, dia, atividade)
                    )
            
            # Configurações iniciais
            cal_defaults = {
                'dia_destaque': '16/01', 'mes': 'JANEIRO', 'ano': '2025',
                'dom': '28', 'seg': '29', 'ter': '30', 'qua': '31', 'qui': '1', 'sex': '2', 'sab': '3'
            }
            for k, v in cal_defaults.items():
                cursor.execute("INSERT OR IGNORE INTO config (key, value) VALUES (?, ?)", (k, v))
            
            cursor.execute("INSERT OR IGNORE INTO config (key, value) VALUES (?, ?)", 
                          ('magic_number', datetime.now().strftime("%d/%m")))
        
        conn.commit()

# === FUNÇÕES CRUD ===

def get_user_by_email(email):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        row = cursor.fetchone()
        return dict(row) if row else None

def add_log_db(operador, evento, observacao):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO audit_log (operador, evento, observacao) VALUES (?, ?, ?)",
            (operador, evento, observacao)
        )
        conn.commit()

def get_pautas_dataframe():
    """Retorna as pautas como DataFrame no formato original"""
    with get_db() as conn:
        # Busca todos os clientes
        pautas = pd.read_sql_query("SELECT id, cliente, ultimo_post FROM pautas", conn)
        
        # Busca os checks por setor
        checks = pd.read_sql_query(
            "SELECT pauta_id, setor, concluido FROM checks_setores", 
            conn
        )
        
        # Pivot para formato largo
        checks_pivot = checks.pivot_table(
            index='pauta_id', 
            columns='setor', 
            values='concluido', 
            fill_value=0
        ).astype(bool)
        
        # Merge
        result = pautas.merge(checks_pivot, left_on='id', right_index=True, how='left')
        
        # Garante que todos os setores existam
        for setor in SETORES:
            if setor not in result.columns:
                result[setor] = False
        
        # Seleciona e ordena colunas
        cols = ['Cliente' if c == 'cliente' else 'Último Post' if c == 'ultimo_post' else c 
                for c in ['cliente', 'ultimo_post'] + SETORES if c in result.columns]
        result = result.rename(columns={'cliente': 'Cliente', 'ultimo_post': 'Último Post'})
        
        return result[cols] if all(c in result.columns for c in cols) else result

def update_pautas_dataframe(df):
    """Atualiza o banco a partir de um DataFrame editado"""
    with get_db() as conn:
        cursor = conn.cursor()
        
        for _, row in df.iterrows():
            cliente = row['Cliente']
            ultimo_post = row.get('Último Post', '')
            
            # Atualiza ou insere pauta
            cursor.execute("""
                INSERT INTO pautas (cliente, ultimo_post) VALUES (?, ?)
                ON CONFLICT(cliente) DO UPDATE SET ultimo_post = ?, updated_at = CURRENT_TIMESTAMP
            """, (cliente, ultimo_post, ultimo_post))
            
            pauta_id = cursor.execute(
                "SELECT id FROM pautas WHERE cliente = ?", (cliente,)
            ).fetchone()[0]
            
            # Atualiza checks por setor
            for setor in SETORES:
                if setor in row:
                    concluido = 1 if row[setor] else 0
                    cursor.execute("""
                        INSERT INTO checks_setores (pauta_id, setor, concluido) 
                        VALUES (?, ?, ?)
                        ON CONFLICT(pauta_id, setor) 
                        DO UPDATE SET concluido = ?, updated_at = CURRENT_TIMESTAMP
                    """, (pauta_id, setor, concluido, concluido))
        
        conn.commit()

def get_agenda_dataframe():
    """Retorna a agenda como DataFrame no formato matriz"""
    with get_db() as conn:
        df = pd.read_sql_query(
            "SELECT colaborador, dia_semana, atividade FROM agenda", 
            conn
        )
        return df.pivot_table(
            index='colaborador', 
            columns='dia_semana', 
            values='atividade', 
            aggfunc='first'
        ).reset_index().rename(columns={'colaborador': 'Colaborador'})

def update_agenda_dataframe(df):
    """Atualiza a agenda a partir de DataFrame editado"""
    with get_db() as conn:
        cursor = conn.cursor()
        dias_map = {
            'Domingo': 'Domingo', 'Segunda': 'Segunda', 'Terça': 'Terça',
            'Quarta': 'Quarta', 'Quinta': 'Quinta', 'Sexta': 'Sexta', 'Sábado': 'Sábado'
        }
        
        for _, row in df.iterrows():
            colaborador = row['Colaborador']
            for dia_db, dia_col in dias_map.items():
                if dia_col in row:
                    atividade = row[dia_col]
                    cursor.execute("""
                        INSERT INTO agenda (colaborador, dia_semana, atividade) 
                        VALUES (?, ?, ?)
                        ON CONFLICT(colaborador, dia_semana) 
                        DO UPDATE SET atividade = ?, updated_at = CURRENT_TIMESTAMP
                    """, (colaborador, dia_db, atividade, atividade))
        conn.commit()

def get_config(key, default=None):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM config WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row[0] if row else default

def set_config(key, value):
    with get_db() as conn:
        conn.execute("""
            INSERT INTO config (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = ?, updated_at = CURRENT_TIMESTAMP
        """, (key, value, value))
        conn.commit()

def get_all_users():
    with get_db() as conn:
        return pd.read_sql_query("SELECT email, name, role, status FROM users", conn)

def update_user_role(email, new_role):
    with get_db() as conn:
        conn.execute(
            "UPDATE users SET role = ? WHERE email = ?", 
            (new_role, email)
        )
        conn.commit()

def reset_pautas_checks():
    """Zera todos os checks para novo ciclo"""
    with get_db() as conn:
        conn.execute("UPDATE checks_setores SET concluido = 0, updated_at = CURRENT_TIMESTAMP")
        conn.commit()