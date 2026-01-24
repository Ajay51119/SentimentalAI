import streamlit as st
import base64

def set_png_as_page_bg(png_file):
    with open(png_file, "rb") as f:
        data = base64.b64encode(f.read()).decode()

    css = f"""
    <style>
    .stApp {{
        background-image: url("data:image/png;base64,{data}");
        background-size: cover;
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def apply_css_styles():
    st.markdown("""
        <style>
            .title {
                font-size: 48px;
                font-weight: bold;
                text-align: center;
            }
            .subtitle {
                font-size: 20px;
                text-align: center;
            }
        </style>
    """, unsafe_allow_html=True)


def user_authentication():
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    if not st.session_state.logged_in:
        st.sidebar.header("Login")
        username = st.sidebar.text_input("Username")
        password = st.sidebar.text_input("Password", type="password")

        if st.sidebar.button("Login"):
            if username and password:
                st.session_state.logged_in = True
                st.session_state.username = username
                st.rerun()
            else:
                st.sidebar.error("Enter username & password")
