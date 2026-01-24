import streamlit as st
import base64
import os

def set_png_as_page_bg(png_file):
    """
    Set a PNG image as the page background
    
    Args:
        png_file: Path to the background image file
    """
    try:
        if os.path.exists(png_file):
            with open(png_file, "rb") as f:
                data = f.read()
            bin_str = base64.b64encode(data).decode()
            page_bg_img = f'''
            <style>
            .stApp {{
                background-image: url("data:image/png;base64,{bin_str}");
                background-size: cover;
                background-position: center;
                background-repeat: no-repeat;
                background-attachment: fixed;
            }}
            </style>
            '''
            st.markdown(page_bg_img, unsafe_allow_html=True)
        else:
            # If background image doesn't exist, use a gradient instead
            page_bg_img = '''
            <style>
            .stApp {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                background-attachment: fixed;
            }
            </style>
            '''
            st.markdown(page_bg_img, unsafe_allow_html=True)
    except Exception as e:
        st.warning(f"Could not load background image: {e}")


def apply_css_styles():
    """
    Apply custom CSS styles to the Streamlit app
    """
    css = """
    <style>
    /* Title styling */
    .title {
        font-size: 3.5rem;
        font-weight: bold;
        text-align: center;
        color: #ffffff;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
        margin-bottom: 10px;
        padding: 20px;
        background: rgba(0, 0, 0, 0.3);
        border-radius: 10px;
    }
    
    /* Subtitle styling */
    .subtitle {
        font-size: 1.5rem;
        text-align: center;
        color: #f0f0f0;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.5);
        margin-bottom: 20px;
        padding: 10px;
    }
    
    /* File uploader styling */
    .stFileUploader {
        background: rgba(255, 255, 255, 0.1);
        border-radius: 10px;
        padding: 20px;
    }
    
    /* Button styling */
    .stButton>button {
        background-color: #667eea;
        color: white;
        border-radius: 5px;
        padding: 10px 24px;
        font-size: 16px;
        border: none;
        transition: all 0.3s;
    }
    
    .stButton>button:hover {
        background-color: #764ba2;
        transform: scale(1.05);
    }
    
    /* Video container */
    .stVideo {
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        background-color: rgba(255, 255, 255, 0.1);
        border-radius: 5px;
        font-weight: bold;
    }
    
    /* Info box styling */
    .stAlert {
        border-radius: 10px;
    }
    
    /* Progress bar styling */
    .stProgress > div > div {
        background-color: #667eea;
    }
    
    /* Login form styling */
    .login-form {
        background: rgba(255, 255, 255, 0.9);
        padding: 30px;
        border-radius: 15px;
        box-shadow: 0 8px 16px rgba(0,0,0,0.3);
        max-width: 400px;
        margin: 50px auto;
    }
    
    /* Text input styling */
    .stTextInput>div>div>input {
        background-color: rgba(255, 255, 255, 0.8);
        border-radius: 5px;
    }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def user_authentication():
    """
    Simple user authentication system using session state
    """
    # Initialize session state variables
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    if 'username' not in st.session_state:
        st.session_state.username = ''
    
    # If not logged in, show login form
    if not st.session_state.logged_in:
        st.markdown("<div class='login-form'>", unsafe_allow_html=True)
        st.markdown("### 🔐 Login to Emosentia")
        
        # Login form
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submit = st.form_submit_button("Login")
            
            if submit:
                # Simple authentication (you can enhance this with a database)
                # For demo purposes, accepting any non-empty username/password
                if username and password:
                    # You can add real authentication logic here
                    # Example: check against a database or predefined credentials
                    if len(username) >= 3 and len(password) >= 3:
                        st.session_state.logged_in = True
                        st.session_state.username = username
                        st.rerun()
                    else:
                        st.error("Username and password must be at least 3 characters long")
                else:
                    st.error("Please enter both username and password")
        
        # Registration option
        st.markdown("---")
        st.markdown("*Demo Mode: Use any username (3+ chars) and password (3+ chars)*")
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Stop execution if not logged in
        st.stop()
    
    else:
        # Show logout button in sidebar
        with st.sidebar:
            st.markdown(f"### Welcome, {st.session_state.username}! 👋")
            if st.button("Logout"):
                st.session_state.logged_in = False
                st.session_state.username = ''
                st.rerun()


def create_demo_credentials():
    """
    Create demo credentials for testing
    Returns a dictionary of username: password pairs
    """
    return {
        'demo': 'demo123',
        'admin': 'admin123',
        'user': 'user123'
    }


def authenticate_user(username, password):
    """
    Authenticate user against demo credentials
    
    Args:
        username: User's username
        password: User's password
    
    Returns:
        bool: True if authentication successful, False otherwise
    """
    credentials = create_demo_credentials()
    return username in credentials and credentials[username] == password