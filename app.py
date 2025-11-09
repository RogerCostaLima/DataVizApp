import streamlit as st
import pandas as pd
from pygwalker.api.streamlit import StreamlitRenderer
from sqlalchemy import create_engine
import time

# --- Configuração Inicial ---
# Configura o Streamlit para usar o layout "wide" (amplo)
st.set_page_config(
    page_title="DataViz Explorer com PyGWalker",
    layout="wide"
)

st.title("📊 Data Explorer No-Code com PyGWalker")
st.markdown("---")

# --- Funções de Ajuda (Mantidas) ---

@st.cache_data(show_spinner="Processando e convertendo dados para compatibilidade...")
def process_data_for_pygwalker(df):
    """
    Função agressiva para garantir a compatibilidade dos tipos de dados para o PyGWalker/Arrow.
    Converte colunas de data/hora e 'object' complexos para string.
    Esta correção visa eliminar o 'pyarrow.lib.ArrowTypeError'.
    """
    if df is None:
        return None
        
    # CORREÇÃO CRÍTICA DO ArrowTypeError: Força a conversão de todos os tipos de data/hora para string.
    for col in df.select_dtypes(include=['datetime64', 'datetime64[ns]']).columns:
        try:
            df[col] = df[col].dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            df[col] = df[col].astype(str)

    # Conversão de todas as colunas 'object' para string
    for col in df.select_dtypes(include=['object']).columns:
        try:
            df[col] = df[col].astype(str)
        except:
            pass

    return df.reset_index(drop=True)

@st.cache_data(show_spinner="Conectando e executando consulta SQL...")
def connect_and_query(db_url, sql_query):
    """Estabelece a conexão com o DB e executa a consulta."""
    try:
        engine = create_engine(db_url)
        df = pd.read_sql(sql_query, engine)
        
        if "limit" not in sql_query.lower():
             st.warning("Recomendamos adicionar 'LIMIT N' à sua consulta SQL para evitar carregar datasets massivos na memória.")
        
        return df
    except Exception as e:
        st.error(f"Falha na conexão ou na consulta SQL. Verifique as credenciais e a sintaxe: {e}")
        return None

# --- 1. Interface de Ingestão de Dados (Menu Lateral) ---

df = None # Inicializa df fora do sidebar

with st.sidebar:
    st.header("⚙️ Carga e Conexão de Dados")
    st.markdown("---")

    # As tabs de upload e SQL estão DENTRO do sidebar
    tab_file, tab_sql = st.tabs(["📁 Arquivo", "🔗 SQL"])

    with tab_file:
        st.subheader("Upload de Arquivo")
        uploaded_file = st.file_uploader(
            "**Selecione um arquivo CSV ou Excel**", 
            type=["csv", "xlsx", "xls"]
        )
        if uploaded_file is not None:
            try:
                if uploaded_file.name.endswith('.csv'):
                    loaded_df = pd.read_csv(uploaded_file, parse_dates=True)
                elif uploaded_file.name.endswith(('.xlsx', '.xls')):
                    loaded_df = pd.read_excel(uploaded_file, parse_dates=True)
                
                # Processa o DataFrame. 
                df = process_data_for_pygwalker(loaded_df)
                if df is not None:
                    st.success(f"Arquivo carregado com sucesso!")
            except Exception as e:
                st.error(f"Erro ao carregar o arquivo: {e}")

    with tab_sql:
        st.subheader("Conexão SQL")
        st.markdown("Insira os detalhes e a consulta.")
        
        with st.form("sql_connection_form"):
            db_type = st.selectbox("Tipo de Banco de Dados", ["postgresql", "mysql", "sqlite", "mssql", "outros"])
            host = st.text_input("Host (ex: localhost)", "localhost")
            port = st.text_input("Porta (ex: 5432)", "")
            user = st.text_input("Usuário", "")
            password = st.text_input("Senha", type="password")
            database = st.text_input("Nome do DB", "")
            
            sql_query = st.text_area("Consulta SQL (SELECT...)", height=150)
            
            submitted = st.form_submit_button("Conectar e Executar Consulta")
            
            if submitted and user and database and sql_query:
                # Lógica de Construção da URL do DB
                if db_type == "sqlite":
                     db_url = f"sqlite:///{database}"
                elif db_type == "mssql":
                     db_url = f"mssql+pyodbc://{user}:{password}@{host}/{database}?driver=ODBC+Driver+17+for+SQL+Server"
                else:
                     db_url = f"{db_type}://{user}:{password}@{host}:{port}/{database}"

                loaded_df = connect_and_query(db_url, sql_query)
                if loaded_df is not None:
                    st.success("Consulta SQL executada com sucesso!")
                    # Processa o DataFrame.
                    df = process_data_for_pygwalker(loaded_df)
            elif submitted:
                 st.warning("Por favor, preencha as informações necessárias.")
    
    st.markdown("---")
    st.info("Após o carregamento, você pode recolher o menu lateral para focar na visualização.")


# --- 2. Renderização do PyGWalker (Área Principal) ---

if df is not None:
    st.markdown("---")
    st.success(f"Dados prontos: {len(df)} linhas e {len(df.columns)} colunas.")
    
    st.header("✨ PyGWalker - Interface de Análise Visual Low-Code")
    st.info("Arraste as colunas para as áreas de 'Rows' (Linhas) e 'Columns' (Colunas). Use o **ícone de tela cheia** dentro do PyGWalker para maximizar a área de visualização.")

    renderer = StreamlitRenderer(df, spec="./pyg_config.json")

    # Chamando explorer() sem argumentos de dimensão
    renderer.explorer()
    
else:
    # Esta mensagem será exibida inicialmente
    st.info("Aguardando que você carregue um arquivo ou execute uma consulta SQL no **Menu Lateral**.")