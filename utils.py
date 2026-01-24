import streamlit as st
import base64


# Function to get base64 of binary file
def get_base64_of_bin_file(bin_file):
    with open(bin_file, 'rb') as f:
        data = f.read()
    return base64.b64encode(data).decode()


# Function to set background
def set_png_as_page_bg(png_file):
    bin_str = get_base64_of_bin_file(png_file)
    page_bg_img = f'''
    <style>
    .stApp {{
        background-image: url("data:image/png;base64,{bin_str}");
        background-size: cover;
    }}
    </style>
    '''
    st.markdown(page_bg_img, unsafe_allow_html=True)


# Function to add CSS styles
def apply_css_styles():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Exo:wght@400&display=swap');
        @import url('https://fonts.googleapis.com/css2?family=Cormorant:wght@400&display=swap');

        .title {
            text-align: center;
            font-family: 'Exo', sans-serif;
            font-size: 120px;
            margin-top: 0;
        }

        .subtitle {
            text-align: center;
            font-family: 'Cormorant', sans-serif;
            font-size: 20px;
            margin: 0;
            padding: 0;
            text-transform: uppercase;
        }
        </style>
        """,
        unsafe_allow_html=True
    )


# Function to handle user authentication
def user_authentication():
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    if 'username' not in st.session_state:
        st.session_state.username = "User"

    st.sidebar.subheader("Account")
    if not st.session_state.logged_in:
        with st.sidebar.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit_button = st.form_submit_button("Login")

            if submit_button:
                if username == "ajay" and password == "pass@2":
                    st.session_state.logged_in = True
                    st.session_state.username = username
                    st.sidebar.success("Logged in successfully!")
                else:
                    st.sidebar.error("Invalid username or password.")
    else:
        st.sidebar.success(f"You are logged in as {st.session_state.username}")
        if st.sidebar.button("Logout"):
            st.session_state.logged_in = False
            st.session_state.username = "User"
            st.sidebar.success("Logged out successfully!")