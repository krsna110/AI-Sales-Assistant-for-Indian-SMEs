import os
import re
from dotenv import load_dotenv
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
from backend.rag import retrieve_context, load_and_embed_catalog, PINECONE_INDEX_NAME
from backend.database import insert_conversation, insert_lead

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

genai.configure(api_key=GEMINI_API_KEY)

# Configure Gemini API with safety settings
model = genai.GenerativeModel(
    model_name="gemini-2.5-flash-preview",
    safety_settings={
        HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
    }
)

chat = model.start_chat(history=[])

def init_rag():
    """Initializes the RAG system by loading and embedding the product catalog."""
    load_and_embed_catalog()

def get_gemini_response(user_message: str, lead_id: int | None = None):
    """Gets a response from Gemini, incorporating RAG and intent detection."""
    # 1. Retrieve context from RAG
    context = retrieve_context(user_message, PINECONE_INDEX_NAME)
    
    # 2. Intent Detection
    intent_prompt = f"""Classify the intent of the following customer message:
        Customer: {user_message}
        Context: {context}
        Is the customer asking about price, availability, or delivery (hot_lead), just browsing (browsing), or asking a general FAQ (faq)?
        Respond with only one word: hot_lead, browsing, or faq.
        """
    intent_response = model.generate_content(intent_prompt).text.strip().lower()

    # 3. Lead Capture (if hot_lead)
    name, phone, product_interest = None, None, None
    if intent_response == "hot_lead":
        extraction_prompt = f"""From the following customer message, extract the customer's name, phone number, and product interest. 
            If a piece of information is not available, respond with 'N/A'.
            Customer Message: {user_message}
            Example: Name: Anjali, Phone: 9876543210, Product Interest: iPhone 15
            """
        extraction_response = model.generate_content(extraction_prompt).text.strip()
        
        name_match = re.search(r"Name: ([^,]+)", extraction_response)
        phone_match = re.search(r"Phone: (\d+)", extraction_response)
        product_match = re.search(r"Product Interest: (.+)", extraction_response)

        name = name_match.group(1).strip() if name_match else "N/A"
        phone = phone_match.group(1).strip() if phone_match else "N/A"
        product_interest = product_match.group(1).strip() if product_match else "N/A"

        if lead_id is None: # Only insert new lead if it's a new conversation/hot lead
            lead_id = insert_lead(name, phone, product_interest, intent_response)

    # 4. Generate response using Gemini
    response_prompt = f"""You are an AI Sales Assistant for Sharma Electronics in Bhopal. 
        Answer the customer's query politely and professionally, using the provided product catalog context. 
        If the customer is a hot lead, try to get their contact details if not already provided, or encourage them to visit the store.
        Keep responses in Hindi or Hinglish where appropriate.
        Customer Query: {user_message}
        Product Catalog Context: {context}
        Your Intent Classification for this message: {intent_response}
        """
    
    full_response = chat.send_message(response_prompt).text

    # 5. Save conversation
    if lead_id:
        insert_conversation(lead_id, user_message, full_response)

    return full_response, intent_response, name, phone, product_interest, lead_id

def generate_followup_message(lead_info: dict):
    """Generates a follow-up message for a pending lead."""
    prompt = f"""Generate a polite and persuasive follow-up message in Hindi/Hinglish for a customer who was interested in a product but hasn't made a purchase after 24 hours. 
        The customer's name is {lead_info.get("name", "customer")}, and they were interested in {lead_info.get("product_interest", "our products")}. 
        Encourage them to complete the purchase or ask if they need more information. Keep it concise.
        """
    followup_message = model.generate_content(prompt).text
    return followup_message
