import streamlit as st
from passlib.context import CryptContext
from modules.db_connection import get_db_connection

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not plain_password or not hashed_password:
        return False
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def render_login_view():
    st.markdown("### Acceso Administrativo")

    with st.form("login_form", clear_on_submit=True):
        username = st.text_input("Usuario").strip().lower()
        password = st.text_input("Contraseña", type="password")
        submit = st.form_submit_button("Iniciar Sesión", type="primary")

        if submit:
            if not username or not password:
                st.error("Ingresa tu usuario y contraseña.")
                return

            conn = get_db_connection()
            if not conn:
                st.error("No se pudo conectar a la base de datos.")
                return

            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT id, username, password_hash, full_name, role
                        FROM users
                        WHERE LOWER(username) = %s AND is_active = TRUE;
                        """,
                        (username,),
                    )
                    user = cur.fetchone()
            finally:
                conn.close()

            if user and verify_password(password, user["password_hash"]):
                st.session_state.authenticated = True
                st.session_state.user_id = user["id"]
                st.session_state.user_name = user["full_name"] or user["username"]
                st.session_state.user_role = user["role"]
                st.session_state.current_page = "admin"
                st.rerun()
            else:
                st.error("Credenciales inválidas.")


render_login_form = render_login_view