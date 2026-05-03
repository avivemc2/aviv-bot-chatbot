import streamlit as st
import google.generativeai as genai
import json
import os
from datetime import datetime

# 1. Konfigurasi Halaman (Tetap sama)
st.set_page_config(page_title="Aviv-Bot Chat", page_icon="🧠")

# --- DATABASE SETUP (Update dikit buat folder) ---
DATA_DIR = "chat_sessions"
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

# Fungsi asli lu, cuma ditambah parameter session_id
def load_history(session_id):
    path = os.path.join(DATA_DIR, session_id)
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return []

def save_history(session_id, messages):
    path = os.path.join(DATA_DIR, session_id)
    with open(path, "w") as f:
        json.dump(messages, f, indent=4)

# 2. Cek API Key dan Inisialisasi Model (Tetap sama)
try:
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
    genai.configure(api_key=GEMINI_API_KEY)

    persona_instruction = """
    Nama kamu adalah 'Aviv-Bot'. 
    Kamu adalah teman ngobrol yang asik, cerdas, tapi santai. 
    WAJIB menggunakan Bahasa Indonesia yang santai (pake gue-lu atau aku-kamu yang kasual).
    Gunakan istilah kekinian tapi tetap sopan.
    Sering-sering pake emoji biar akrab! 🤖✨
    """

    model = genai.GenerativeModel(
        model_name='gemini-2.5-flash',
        system_instruction=persona_instruction
    )
except Exception as e:
    st.error(f"Gagal setup: {e}")
    st.stop()

# --- SIDEBAR (Fitur Multi-Chat Baru) ---
with st.sidebar:
    st.title("📂 Riwayat Chat")
    if st.button("➕ Chat Baru"):
        # Bikin ID baru pake jam skrg
        new_id = f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        st.session_state.current_chat = new_id
        st.session_state.messages = []
        st.rerun()
    
    st.divider()
    # List file chat yang udah ada
    chat_files = sorted([f for f in os.listdir(DATA_DIR) if f.endswith(".json")], reverse=True)
    for f_name in chat_files:
        label = f_name.replace("chat_", "").replace(".json", "")
        if st.button(f"💬 {label}", key=f_name):
            st.session_state.current_chat = f_name
            st.session_state.messages = load_history(f_name)
            st.rerun()

# 3. Inisialisasi Riwayat (DIUBAH: Biar default-nya chat baru kosong)
if "current_chat" not in st.session_state:
    # Buat ID baru setiap kali aplikasi dibuka pertama kali (Fresh Start)
    new_id = f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    st.session_state.current_chat = new_id
    st.session_state.messages = [] # Pastikan pesan kosong di awal

# Jika sudah ada session tapi messages belum ke-load (misal setelah klik sidebar)
if "messages" not in st.session_state:
    st.session_state.messages = load_history(st.session_state.current_chat)

if "messages" not in st.session_state:
    st.session_state.messages = load_history(st.session_state.current_chat)

# --- UI HEADER (TARUH DI SINI) ---
st.title("🧠 Aviv-Bot Assistant")

# Pesan sambutan biar gak kosong melompong pas pertama buka
if not st.session_state.messages:
    st.info("Yo! Gue Aviv-Bot. Ada yang mau diobrolin hari ini? Langsung chat di bawah ya! 👇")

# 4. Tampilkan Chat (Tetap sama)
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 5. Logika Chat
if prompt := st.chat_input("Tanya apa saja..."):
    # Cek apakah ini pesan pertama (biar kita bisa ganti nama file)
    is_first_message = len(st.session_state.messages) == 0
    
    st.session_state.messages.append({"role": "user", "content": prompt})
    save_history(st.session_state.current_chat, st.session_state.messages)
    
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            history_for_gemini = []
            for m in st.session_state.messages[:-1]:
                role = "model" if m["role"] == "assistant" else "user"
                history_for_gemini.append({"role": role, "parts": [m["content"]]})

            chat_session = model.start_chat(history=history_for_gemini)
            
            def stream_generator():
                response = chat_session.send_message(prompt, stream=True)
                for chunk in response:
                    yield chunk.text
            
            full_response = st.write_stream(stream_generator())
            st.session_state.messages.append({"role": "assistant", "content": full_response})
            save_history(st.session_state.current_chat, st.session_state.messages)

            # --- FITUR AUTO RENAME (Baru!) ---
            if is_first_message:
                # Ambil 3-4 kata pertama dari prompt buat jadi nama file
                new_title = " ".join(prompt.split()[:4]) 
                # Bersihin karakter aneh biar gak error di Windows
                clean_title = "".join([c for c in new_title if c.isalnum() or c==' ']).strip()
                new_filename = f"chat_{clean_title}.json"
                
                old_path = os.path.join(DATA_DIR, st.session_state.current_chat)
                new_path = os.path.join(DATA_DIR, new_filename)
                
                # Rename filenya kalau nama barunya belum ada
                if not os.path.exists(new_path):
                    os.rename(old_path, new_path)
                    st.session_state.current_chat = new_filename
                    st.rerun() # Refresh biar sidebar update namanya

        except Exception as e:
            st.error(f"Waduh, Aviv-Bot lagi pusing: {e}")