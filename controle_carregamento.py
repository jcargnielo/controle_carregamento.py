import os
import zipfile
import streamlit as st
import pandas as pd
from datetime import datetime
from io import BytesIO
from PIL import Image
from pathlib import Path

# =============================================
# CONFIGURAÇÕES INICIAIS
# =============================================

# Configurações da página
st.set_page_config(
    page_title="Controle de Carregamento",
    page_icon="🚢",
    layout="wide"
)

# Configuração de diretórios
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"

# Garante que os diretórios existam
DATA_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(exist_ok=True)

# Caminho do arquivo CSV
DB_PATH = DATA_DIR / "database.csv"

# Inicialização do session_state
if 'data' not in st.session_state:
    if DB_PATH.exists():
        st.session_state.data = pd.read_csv(DB_PATH)
    else:
        st.session_state.data = pd.DataFrame(columns=[
            'Nota Fiscal', 
            'Número do Lacre', 
            'Fotos', 
            'Salvo por SC', 
            'Confirmado por RJ', 
            'Data/Hora SC', 
            'Data/Hora RJ'
        ])
    
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    
if 'user_type' not in st.session_state:
    st.session_state.user_type = None
    
if 'form_data' not in st.session_state:
    st.session_state.form_data = {'nf': '', 'lacre': '', 'fotos': []}

# =============================================
# FUNÇÕES AUXILIARES (CORRIGIDAS)
# =============================================

def create_zip():
    """Cria um arquivo ZIP com todas as imagens salvas"""
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zipf:
        # Adiciona o banco de dados apenas se existir
        if DB_PATH.exists():
            zipf.write(DB_PATH, arcname="database.csv")
        
        # Adiciona as imagens se existirem
        if UPLOAD_DIR.exists():
            for root, _, files in os.walk(UPLOAD_DIR):
                for file in files:
                    file_path = os.path.join(root, file)
                    zipf.write(file_path, arcname=f"uploads/{file}")
    zip_buffer.seek(0)
    return zip_buffer

def perform_logout():
    """Realiza o logout do usuário"""
    st.session_state.logged_in = False
    st.session_state.user_type = None
    st.session_state.form_data = {'nf': '', 'lacre': '', 'fotos': []}
    st.rerun()

def save_image_locally(uploaded_file):
    """Salva uma imagem no diretório de uploads com nome único"""
    # Gera um nome único para o arquivo
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_ext = os.path.splitext(uploaded_file.name)[1]
    new_filename = f"{timestamp}_{uploaded_file.name.replace(' ', '_')}"
    file_path = UPLOAD_DIR / new_filename
    
    # Salva o arquivo
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    return new_filename

def save_data_locally():
    """Salva o DataFrame no arquivo CSV"""
    st.session_state.data.to_csv(DB_PATH, index=False)

def save_data():
    """Salva os dados do formulário e as imagens"""
    if st.session_state.user_type == 'SC':
        if not st.session_state.form_data['nf'] or not st.session_state.form_data['lacre']:
            st.error("Preencha todos os campos obrigatórios!")
            return
            
        # Salva as imagens e coleta os nomes
        saved_files = []
        for foto in st.session_state.form_data['fotos']:
            try:
                filename = save_image_locally(foto)
                saved_files.append(filename)
            except Exception as e:
                st.error(f"Erro ao salvar {foto.name}: {str(e)}")
                continue
                
        if not saved_files and st.session_state.form_data['fotos']:
            st.error("Nenhuma imagem foi salva corretamente!")
            return
            
        new_entry = {
            'Nota Fiscal': st.session_state.form_data['nf'],
            'Número do Lacre': st.session_state.form_data['lacre'],
            'Fotos': ", ".join(saved_files),
            'Salvo por SC': "✅",
            'Confirmado por RJ': "⏳",
            'Data/Hora SC': datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            'Data/Hora RJ': ""
        }
        
        st.session_state.data = pd.concat([st.session_state.data, pd.DataFrame([new_entry])], ignore_index=True)
        save_data_locally()  # Salva no arquivo CSV
        st.success(f"Dados salvos! Imagens salvas: {len(saved_files)}")
        st.session_state.form_data = {'nf': '', 'lacre': '', 'fotos': []}
        
    elif st.session_state.user_type == 'RJ' and hasattr(st.session_state, 'confirmados'):
        for idx in st.session_state.confirmados:
            st.session_state.data.at[idx, 'Confirmado por RJ'] = "✅"
            st.session_state.data.at[idx, 'Data/Hora RJ'] = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        save_data_locally()  # Salva no arquivo CSV
        st.success("Confirmações salvas!")
        del st.session_state.confirmados
        st.rerun()

def export_data():
    """Exporta os dados para CSV"""
    if not st.session_state.data.empty:
        csv = st.session_state.data.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📤 Exportar para CSV",
            data=csv,
            file_name=f'controle_carregamento_{datetime.now().strftime("%Y%m%d")}.csv',
            mime='text/csv',
            use_container_width=True
        )

# =============================================
# INTERFACE DO USUÁRIO (ATUALIZADA)
# =============================================

# Tela de login
if not st.session_state.logged_in:
    st.title("Acesso ao Sistema")
    
    with st.container():
        col1, col2, col3 = st.columns([1,2,1])
        with col2:
            with st.form("login_form"):
                user_type = st.selectbox("Selecione sua localidade:", 
                                       ["", "Rio de Janeiro", "Santa Catarina", "Admin"])
                password = st.text_input("Senha:", type="password")
                
                if st.form_submit_button("Entrar", use_container_width=True):
                    if user_type == "Rio de Janeiro" and password == "RJ0021":
                        st.session_state.logged_in = True
                        st.session_state.user_type = "RJ"
                        st.rerun()
                    elif user_type == "Santa Catarina" and password in ["SC4700", "tromba"]:
                        st.session_state.logged_in = True
                        st.session_state.user_type = "SC"
                        st.rerun()
                    elif user_type == "Admin" and password == "tromba":
                        st.session_state.logged_in = True
                        st.session_state.user_type = "Admin"
                        st.rerun()
                    else:
                        st.error("Credenciais inválidas. Tente novamente.")

# Conteúdo após login
else:
    st.title("Controle de Carregamento de Container")
    
    # =============================================
    # SIDEBAR (ATUALIZADA)
    # =============================================
    with st.sidebar:
        st.markdown(f"### 👤 Usuário: {st.session_state.user_type}")
        
        # Botão para backup
        st.markdown("---")
        st.markdown("### 💾 Backup Completo")
        
        # Verifica se há dados para backup
        has_data = DB_PATH.exists() or any(UPLOAD_DIR.iterdir())
        
        if has_data:
            try:
                zip_buffer = create_zip()
                st.download_button(
                    label="📥 Baixar Backup Completo (ZIP)",
                    data=zip_buffer,
                    file_name=f"backup_carregamento_{datetime.now().strftime('%Y%m%d')}.zip",
                    mime="application/zip",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"Erro ao criar backup: {str(e)}")
        else:
            st.warning("Nenhum dado disponível para backup")
        
        # Upload de backup
        st.markdown("---")
        uploaded_backup = st.file_uploader(
            "📤 Restaurar Backup", 
            type=["zip"],
            accept_multiple_files=False,
            help="Faça upload de um backup ZIP para restaurar os dados"
        )
        
        if uploaded_backup:
            st.warning("Isso substituirá todos os dados atuais!")
            if st.button("Confirmar Restauração", use_container_width=True):
                try:
                    with zipfile.ZipFile(uploaded_backup) as zip_ref:
                        zip_ref.extractall(BASE_DIR)
                    st.success("Backup restaurado com sucesso!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao restaurar backup: {str(e)}")
        
        st.markdown("---")
        st.button("🚪 Sair", on_click=perform_logout, use_container_width=True)
    
    # =============================================
    # FORMULÁRIOS
    # =============================================
    
    # Usuário Santa Catarina
    if st.session_state.user_type in ["SC", "Admin"]:
        st.subheader("📝 Novo Lançamento")
        
        with st.form(key='form_carregamento', clear_on_submit=True):
            cols = st.columns(2)
            with cols[0]:
                nf = st.text_input("Nota Fiscal:", value=st.session_state.form_data['nf'], key="nf_input")
            with cols[1]:
                lacre = st.text_input("Número do Lacre:", value=st.session_state.form_data['lacre'], key="lacre_input")
            
            fotos = st.file_uploader("📸 Fotos do Carregamento:", 
                                    accept_multiple_files=True, 
                                    type=["png", "jpg", "jpeg"], 
                                    key="fotos_upload")
            
            submitted = st.form_submit_button("💾 Salvar Lançamento", use_container_width=True)
            
            if submitted:
                st.session_state.form_data = {
                    'nf': nf,
                    'lacre': lacre,
                    'fotos': fotos if fotos else []
                }
                save_data()
    
    # Usuário Rio de Janeiro
    if st.session_state.user_type in ["RJ", "Admin"]:
        st.subheader("✅ Confirmação de Lançamentos")
        
        if not st.session_state.data.empty:
            # Filtrar itens não confirmados
            df_to_confirm = st.session_state.data[
                (st.session_state.data['Salvo por SC'] == "✅") & 
                (st.session_state.data['Confirmado por RJ'] == "⏳")
            ]
            
            if not df_to_confirm.empty:
                with st.form(key='form_confirmacao'):
                    st.write("Selecione os lançamentos que deseja confirmar:")
                    
                    # Criar checkboxes para cada item
                    confirmacoes = []
                    for idx, row in df_to_confirm.iterrows():
                        confirmado = st.checkbox(
                            f"**NF:** {row['Nota Fiscal']} | **Lacre:** {row['Número do Lacre']} | Data: {row['Data/Hora SC']}",
                            key=f"confirm_{idx}"
                        )
                        confirmacoes.append((idx, confirmado))
                    
                    if st.form_submit_button("✔️ Confirmar Selecionados", use_container_width=True):
                        st.session_state.confirmados = [idx for idx, confirmado in confirmacoes if confirmado]
                        save_data()
            else:
                st.info("🎉 Todos os lançamentos já foram confirmados!")
    
    # =============================================
    # VISUALIZAÇÃO DE DADOS E IMAGENS
    # =============================================
    st.subheader("📋 Registros")
    if not st.session_state.data.empty:
        st.dataframe(st.session_state.data, use_container_width=True)
        export_data()
        
        # Visualizador de imagens
        st.subheader("🖼️ Visualizador de Imagens")
        selected_nf = st.selectbox("Selecione uma Nota Fiscal:", 
                                 st.session_state.data['Nota Fiscal'].unique())
        
        selected_row = st.session_state.data[st.session_state.data['Nota Fiscal'] == selected_nf].iloc[0]
        image_files = [f.strip() for f in selected_row['Fotos'].split(",") if f.strip()]
        
        if image_files:
            cols = st.columns(3)
            for idx, img_name in enumerate(image_files):
                img_path = UPLOAD_DIR / img_name
                try:
                    with Image.open(img_path) as img:
                        cols[idx%3].image(img, caption=img_name, use_column_width=True)
                except Exception as e:
                    cols[idx%3].error(f"Erro ao carregar {img_name}: {str(e)}")
        else:
            st.info("Nenhuma imagem encontrada para esta Nota Fiscal")
    else:
        st.info("📭 Nenhum registro encontrado.")