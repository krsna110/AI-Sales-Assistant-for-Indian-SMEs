import streamlit as st
import requests
import json
import pandas as pd
from datetime import datetime, timedelta
import matplotlib.pyplot as plt

# Backend API URL
BACKEND_URL = "http://127.0.0.1:8000"

st.set_page_config(layout="wide", page_title="SME AI Sales Assistant - Sharma Electronics")

# Custom Dark Theme for Streamlit
st.markdown("""
<style>
.stApp {
    background-color: #1a1a1a;
    color: #f0f0f0;
}
.stTextInput>div>div>input {
    background-color: #2c2c2c;
    color: #f0f0f0;
    border: 1px solid #555555;
}
.stButton>button {
    background-color: #4CAF50;
    color: white;
    border-radius: 5px;
    border: none;
    padding: 10px 20px;
}
.stButton>button:hover {
    background-color: #45a049;
}
.stTabs [data-baseweb="tab-list"] button [data-testid="stMarkdownContainer"] p {
    font-size: 1.2rem;
}
.stTabs [data-baseweb="tab-list"] {
    gap: 24px;
}
.stTabs [data-baseweb="tab"] {
    height: 50px;
    white-space: pre-wrap;
    background-color: #2c2c2c;
    border-radius: 4px 4px 0px 0px;
    gap: 1px;
    padding-top: 10px;
    padding-bottom: 10px;
    padding-left: 20px;
    padding-right: 20px;
}
.stTabs [aria-selected="true"] {
    background-color: #4CAF50;
    color: white;
}
.stDataFrame {
    color: #f0f0f0;
}
</style>
""", unsafe_allow_html=True)

st.sidebar.title("Sharma Electronics")
st.sidebar.markdown("### AI Sales Assistant")

# --- Customer Chat Tab ---
def customer_chat_tab():
    st.header("Customer Chat")

    if "lead_id" not in st.session_state:
        st.session_state["lead_id"] = None
    if "messages" not in st.session_state:
        st.session_state["messages"] = []

    for message in st.session_state["messages"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Type your message here..."):
        st.session_state["messages"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        payload = {"user_message": prompt, "lead_id": st.session_state["lead_id"]}
        response = requests.post(f"{BACKEND_URL}/chat", json=payload)
        
        if response.status_code == 200:
            data = response.json()
            agent_response = data["agent_response"]
            intent = data["intent"]
            lead_info = data["lead_info"]

            st.session_state["lead_id"] = lead_info["lead_id"]

            st.session_state["messages"].append({"role": "assistant", "content": agent_response})
            with st.chat_message("assistant"):
                st.markdown(agent_response)

            if intent == "hot_lead":
                st.warning(f"Hot Lead Detected! Product Interest: {lead_info['product_interest']}. Name: {lead_info['name']}, Phone: {lead_info['phone']}")
        else:
            st.error("Error communicating with the backend.")

# --- Owner Dashboard Tab ---
def owner_dashboard_tab():
    st.header("Owner Dashboard")

    tab1, tab2, tab3 = st.tabs(["Live Leads", "Top Questions", "Follow-up Queue"])

    with tab1:
        st.subheader("Live Leads")
        response = requests.get(f"{BACKEND_URL}/leads")
        if response.status_code == 200:
            leads_data = response.json()["leads"]
            if leads_data:
                df_leads = pd.DataFrame(leads_data, columns=["id", "name", "phone", "product_interest", "timestamp", "intent", "status"])
                st.dataframe(df_leads)
            else:
                st.info("No leads captured yet.")
        else:
            st.error("Error fetching leads.")

    with tab2:
        st.subheader("Top 5 Most Asked Questions This Week")
        # This would require more sophisticated tracking in the backend, for now, we\"ll use a placeholder
        # In a real scenario, you\"d fetch this data from the database based on conversation history
        st.info("Feature under development. This will show top questions based on conversation history.")
        # Example placeholder data for a bar chart
        top_questions = {
            "Product A Availability": 15,
            "Price of Product B": 12,
            "Delivery options": 10,
            "Warranty info": 8,
            "Return policy": 7
        }
        df_questions = pd.DataFrame(list(top_questions.items()), columns=["Question", "Count"])
        fig, ax = plt.subplots()
        ax.barh(df_questions["Question"], df_questions["Count"], color="#4CAF50")
        ax.set_xlabel("Count")
        ax.set_ylabel("Question")
        ax.set_title("Top 5 Questions")
        st.pyplot(fig)

    with tab3:
        st.subheader("Follow-up Queue")
        # In a real app, you would fetch this from the scheduler backend
        # For now, let\"s simulate a queue
        response = requests.get(f"{BACKEND_URL}/followup_queue")
        if response.status_code == 200:
            followup_items = response.json()["followup_queue"]
            if followup_items:
                for item in followup_items:
                    st.write(f"Lead ID: {item['lead_id']}")
                    st.info(item['message'])
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button(f"Approve & Send Lead {item['lead_id']}", key=f"approve_{item['lead_id']}"):
                            send_response = requests.put(f"{BACKEND_URL}/leads/{item['lead_id']}/status", params={"status": "followed_up"})
                            if send_response.status_code == 200:
                                requests.post(f"{BACKEND_URL}/followup_queue/{item['lead_id']}/approve") # Call backend to remove from queue
                                st.success(f"Follow-up for Lead {item['lead_id']} sent!")
                                # Re-fetch to update the queue
                                st.rerun()
                            else:
                                st.error("Error sending follow-up.")
                    with col2:
                        if st.button(f"Reject Lead {item['lead_id']}", key=f"reject_{item['lead_id']}"):
                            requests.post(f"{BACKEND_URL}/followup_queue/{item['lead_id']}/reject") # Call backend to remove from queue
                            st.warning(f"Follow-up for Lead {item['lead_id']} rejected.")
                            # Re-fetch to update the queue
                            st.rerun()
            else:
                st.info("No follow-ups in the queue.")
        else:
            st.error("Error fetching follow-up queue.")

# Main app logic
page = st.sidebar.radio("Navigation", ["Customer Chat", "Owner Dashboard"])

if page == "Customer Chat":
    customer_chat_tab()
elif page == "Owner Dashboard":
    owner_dashboard_tab()

# Main app logic
page = st.sidebar.radio("Navigation", ["Customer Chat", "Owner Dashboard"])

if page == "Customer Chat":
    customer_chat_tab()
elif page == "Owner Dashboard":
    owner_dashboard_tab()
