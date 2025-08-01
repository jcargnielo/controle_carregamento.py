import os
import zipfile
import streamlit as st
import pandas as pd
from datetime import datetime
from io import BytesIO, StringIO
from PIL import Image

# =============================================
# CONFIGURAÇÕES INICIAIS
# =============================================

# Configurações da página
st.set_page_config(
    page_title="Controle de Carregamento",
    page_icon="🚢",
    layout="wide"
)

# Pasta para salvar as imagens
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Inicialização do session_state
if 'data' not in st.session_state:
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
# FUNÇÕES AUXILIARES
# =============================================

def create_zip():
    """Cria um arquivo ZIP com todas as imagens salvas"""
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(UPLOAD_FOLDER):
            for file in files:
                file_path = os.path.join(root, file)
                zipf.write(file_path, file)
    zip_buffer.seek(0)
    return zip_buffer

def perform_logout():
    """Realiza o logout do usuário"""
    st.session_state.logged_in = False
    st.session_state.user_type = None
    st.session_state.form_data = {'nf': '', 'lacre': '', 'fotos': []}
    st.rerun()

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
                file_path = os.path.join(UPLOAD_FOLDER, foto.name)
                with open(file_path, "wb") as f:
                    f.write(foto.getbuffer())
                saved_files.append(foto.name)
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
        st.success(f"Dados salvos! Imagens salvas: {len(saved_files)}")
        st.session_state.form_data = {'nf': '', 'lacre': '', 'fotos': []}
        
    elif st.session_state.user_type == 'RJ' and hasattr(st.session_state, 'confirmados'):
        for idx in st.session_state.confirmados:
            st.session_state.data.at[idx, 'Confirmado por RJ'] = "✅"
            st.session_state.data.at[idx, 'Data/Hora RJ'] = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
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
# INTERFACE DO USUÁRIO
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
    # SIDEBAR
    # =============================================
    with st.sidebar:
        st.markdown(f"### 👤 Usuário: {st.session_state.user_type}")
        
        # Botão para baixar todas as imagens
        if os.path.exists(UPLOAD_FOLDER) and any(os.scandir(UPLOAD_FOLDER)):
            st.markdown("---")
            st.markdown("### 📦 Opções de Imagens")
            if st.button("🗑️ Limpar Todas as Imagens", use_container_width=True):
                for file in os.listdir(UPLOAD_FOLDER):
                    os.remove(os.path.join(UPLOAD_FOLDER, file))
                st.rerun()
                
            zip_buffer = create_zip()
            st.download_button(
                label="📥 Baixar Todas as Imagens (ZIP)",
                data=zip_buffer,
                file_name="imagens_carregamento.zip",
                mime="application/zip",
                use_container_width=True
            )
        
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
                img_path = os.path.join(UPLOAD_FOLDER, img_name)
                try:
                    with Image.open(img_path) as img:
                        cols[idx%3].image(img, caption=img_name, use_column_width=True)
                except Exception as e:
                    cols[idx%3].error(f"Erro ao carregar {img_name}")
        else:
            st.info("Nenhuma imagem encontrada para esta Nota Fiscal")
    else:
        st.info("📭 Nenhum registro encontrado.")