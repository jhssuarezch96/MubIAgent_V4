import streamlit as st

ADMIN_PASSWORD = "mubi2024"

def login():
    with st.sidebar:
        st.markdown("### 🔐 Acceso")
        pwd = st.text_input("Contraseña", type="password", key="pwd_input")
        if st.button("Ingresar"):
            if pwd == ADMIN_PASSWORD:
                st.session_state.admin = True
                st.success("Acceso admin concedido")
            else:
                st.error("Contraseña incorrecta")
                