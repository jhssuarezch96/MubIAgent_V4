import streamlit as st

ADMIN_USER = "admin"
ADMIN_PASS = "mubi123"

def login():

    with st.sidebar:

        st.markdown("### 🔐 Admin")

        username = st.text_input("Usuario")
        password = st.text_input("Contraseña", type="password")

        if st.button("Sign in"):

            if username == ADMIN_USER and password == ADMIN_PASS:
                st.session_state.admin = True
                st.success("Acceso concedido")

            else:
                st.error("Credenciales incorrectas")