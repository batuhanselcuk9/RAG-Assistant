import streamlit as st
import httpx
import os

# Configuration
# Use 'backend' as hostname if running in Docker, else localhost
API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="RAG Assistant", page_icon="🤖", layout="wide")

# Custom CSS for better styling
st.markdown("""
<style>
    .stChatMessage {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
    }
    .stChatMessage[data-testid="stChatMessage"]:nth-child(odd) {
        background-color: #f0f2f6;
    }
    .stButton button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
    }
    h1 {
        color: #0e1117;
    }
    .stSpinner {
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

st.title("🤖 RAG Assistant")

# Sidebar for file upload and actions
with st.sidebar:
    st.header("📄 Document Upload")
    uploaded_file = st.file_uploader("Choose a file (PDF, DOCX, XLSX)", type=["pdf", "docx", "xlsx"])
    
    if uploaded_file is not None:
        if st.button("🚀 Ingest Document", type="primary"):
            with st.spinner("Ingesting document..."):
                # Prepare file for upload
                files = {"file": (uploaded_file.name, uploaded_file, "application/pdf")}
                try:
                    # Use httpx for async-capable client
                    response = httpx.post(f"{API_URL}/ingest", files=files, timeout=300.0)
                    if response.status_code == 200:
                        st.success(response.json()["message"])
                    else:
                        st.error(f"Error: {response.text}")
                except Exception as e:
                    st.error(f"Connection error: {e}")
                    st.info("Make sure the Backend API is running.")
    
    st.markdown("---")
    st.header("⚙️ Actions")
    if st.button("🗑️ New Chat / Clear History"):
        st.session_state.messages = []
        st.rerun()

# Chat Interface
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User Input
if prompt := st.chat_input("Ask a question about the document..."):
    # Add user message to history
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Get response from backend
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = httpx.post(f"{API_URL}/ask", json={"question": prompt}, timeout=300.0)
                if response.status_code == 200:
                    data = response.json()
                    answer = data["answer"]
                    sources = data["sources"]
                    
                    # Display answer
                    st.markdown(answer)
                    
                    # Display sources
                    if sources:
                        st.markdown("---")
                        st.caption("📚 **Sources:**")
                        for source in sources:
                            st.caption(f"- Page {source['page']} ({source['source']})")
                    
                    # Add assistant message to history (only answer for now)
                    st.session_state.messages.append({"role": "assistant", "content": answer})
                else:
                    st.error(f"Error: {response.text}")
            except Exception as e:
                st.error(f"Connection error: {e}")
                st.info("Make sure the Backend API is running.")
