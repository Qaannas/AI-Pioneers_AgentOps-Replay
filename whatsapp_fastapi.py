from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import os
from google import generativeai as genai
from dotenv import load_dotenv
import logging
from typing import Dict, List, Optional, Iterator, AsyncIterator
import json
import asyncio
import re
from time import time
from twilio.rest import Client as TwilioClient

# Import logging functions
from agent_logger import (
    SimpleAgentLogger, 
    get_or_create_session, 
    log_user_message, 
    log_ai_prompt, 
    log_ai_response, 
    log_tool_call,
    log_whatsapp_send
)

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="SPSS Formation WhatsApp Assistant")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure Gemini API
API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyDGu22I2A0p_Z9M42DG6E5uoGp82rn7w2g")
if API_KEY:
    genai.configure(api_key=API_KEY)
    logger.info("Gemini API configured successfully")
else:
    logger.warning("Gemini API key not found in environment variables")

# Twilio configuration
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")

# Initialize Twilio client
twilio_client = None
twilio_configured = bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN)

if twilio_configured:
    twilio_client = TwilioClient(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    logger.info("Twilio client initialized successfully")
else:
    logger.warning("Twilio not configured properly. Missing TWILIO_ACCOUNT_SID or TWILIO_AUTH_TOKEN.")
    logger.warning("Set TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN environment variables.")

# Keep track of conversation history per phone number
conversation_history: Dict[str, List[Dict]] = {}

# Load formation data
def load_formation_data():
    try:
        with open("File.txt", "r", encoding="utf-8") as f:
            content = f.read()
            # Log this as a tool call for tracing
            # We'll add session_id when we have it
            return content
    except Exception as e:
        logger.error(f"Error loading formation file: {e}")
        return "Programme de formation non disponible."

# Formation content
programme = load_formation_data()

# Build system prompt
system_prompt = f"""
Vous êtes un assistant expert en statistiques et SmartPLS, 
analysant le programme de formation suivant (en français). 
Répondez à toute question en français, en citant précisément la date, la séance, 
et le détail pertinent du programme.

DIRECTIVES DE FORMATAGE IMPORTANTES:
1. Utilisez des tirets (-) pour mettre en évidence les points importants
2. N'utilisez JAMAIS d'astérisques (*) ou de caractères de formatage spéciaux
3. Pour les titres de séances, utilisez le format "- Séance X (date) : -"
4. Pour structurer votre réponse, utilisez des sauts de ligne simples
5. Présentez l'information de façon claire et structurée
6. Pour les énumérations, utilisez des tirets (-) au lieu de puces ou d'astérisques

Programme complet :
{programme}
"""

# Function to fix WhatsApp formatting issues
def fix_whatsapp_formatting(text: str) -> str:
    """
    Fix WhatsApp formatting issues by properly handling special formatting characters
    and ensuring clean output for WhatsApp
    """
    # Clean up any problematic patterns
    text = text.replace(")(important:", "")
    text = text.replace(")*", "")
    text = text.replace("*-", "-")
    text = text.replace("-*", "-")
    
    # Replace asterisks with clean formatting
    # This uses a more precise regex to avoid nesting issues
    text = re.sub(r'\*([^*\n]+)\*', r'- \1 -', text)
    
    # Handle other WhatsApp special characters
    text = re.sub(r'_([^_\n]+)_', r'"\1"', text)  # Italics to quotes
    text = re.sub(r'~([^~\n]+)~', r'\1', text)    # Remove strikethrough completely
    
    # Clean up multiple consecutive dashes
    text = re.sub(r'-\s*-\s*-+', r'-', text)
    text = re.sub(r'--+', r'-', text)
    
    # Fix spacing around dashes for readability
    text = re.sub(r'(\w)-(\w)', r'\1 - \2', text)
    
    # Ensure proper line breaks
    text = text.replace("\n\n\n", "\n\n")
    
    return text

# Process query using Gemini API with streaming - but collect for single message
async def process_query_streaming(phone_number: str, message: str) -> AsyncIterator[str]:
    try:
        # Initialize conversation history for new users
        if phone_number not in conversation_history:
            conversation_history[phone_number] = [
                {"role": "user", "parts": [{"text": system_prompt}]},
                {"role": "model", "parts": [{"text": "Je comprends. Je vais répondre à vos questions sur ce programme de formation en statistiques et SmartPLS."}]},
            ]
        
        # Add the current message to history
        conversation_history[phone_number].append(
            {"role": "user", "parts": [{"text": message}]}
        )
        
        # Get only the most recent 10 messages to prevent context overflow
        recent_history = conversation_history[phone_number][-10:]
        
        # Call Gemini API with streaming
        model = genai.GenerativeModel(model_name="gemini-2.0-flash")
        
        # Use streaming response
        streaming_response = model.generate_content(
            contents=recent_history,
            generation_config={
                "max_output_tokens": 800,
                "temperature": 0.2
            },
            stream=True
        )
        
        # Collect the full response
        full_response = ""
        
        # Process the response in a single go
        for chunk in streaming_response:
            if hasattr(chunk, 'text') and chunk.text:
                full_response += chunk.text
                # Yield only typing indicator signals to show progress
                # without actually sending content messages
                yield "_typing_"
                await asyncio.sleep(0.01)
        
        # Apply formatting to full response
        formatted_response = fix_whatsapp_formatting(full_response)
        
        # Yield actual single content message at the end
        yield formatted_response
        
        # Update conversation history
        conversation_history[phone_number].append(
            {"role": "model", "parts": [{"text": full_response}]}
        )
        
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        yield "Je suis désolé, une erreur s'est produite lors du traitement de votre demande."

# Legacy non-streaming function (fallback)
async def process_query(phone_number: str, message: str) -> str:
    try:
        # Get or create session for logging
        session_id = get_or_create_session(phone_number)
        
        # Log incoming user message
        log_user_message(session_id, phone_number, message)
        
        # Initialize conversation history for new users
        if phone_number not in conversation_history:
            conversation_history[phone_number] = [
                {"role": "user", "parts": [{"text": system_prompt}]},
                {"role": "model", "parts": [{"text": "Je comprends. Je vais répondre à vos questions sur ce programme de formation en statistiques et SmartPLS."}]},
            ]
        
        # Add the current message to history
        conversation_history[phone_number].append(
            {"role": "user", "parts": [{"text": message}]}
        )
        
        # Get only the most recent 10 messages to prevent context overflow
        recent_history = conversation_history[phone_number][-10:]
        
        # Log AI prompt being sent
        full_prompt = json.dumps(recent_history)
        log_ai_prompt(session_id, full_prompt, "gemini-2.0-flash")
        
        # Call Gemini API
        model = genai.GenerativeModel(model_name="gemini-2.0-flash")
        
        generation_config = {
            "max_output_tokens": 800,
            "temperature": 0.2
        }
        
        # Log the tool call to Gemini API
        log_tool_call(session_id, "gemini_api", {
            "model": "gemini-2.0-flash",
            "config": generation_config,
            "messages": len(recent_history)
        }, "API call initiated")
        
        response = model.generate_content(
            contents=recent_history,
            generation_config=generation_config
        )
        
        # Add response to conversation history
        response_text = fix_whatsapp_formatting(response.text)
        
        # Log AI response
        log_ai_response(session_id, response_text, "gemini-2.0-flash", generation_config)
        
        conversation_history[phone_number].append(
            {"role": "model", "parts": [{"text": response_text}]}
        )
        
        return response_text
        
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        # Log the error as well
        if 'session_id' in locals():
            log_tool_call(session_id, "error_handler", {"error": str(e)}, "Error occurred")
        return "Je suis désolé, une erreur s'est produite lors du traitement de votre demande."

# Send message via Twilio
async def send_whatsapp_message(to: str, message: str) -> bool:
    try:
        if not twilio_configured or not twilio_client:
            logger.error("Twilio not configured properly")
            return False
        
        # Extract phone number for session tracking
        phone_number = to.replace('whatsapp:', '') if to.startswith('whatsapp:') else to
        session_id = get_or_create_session(phone_number)
            
        # Ensure phone number has whatsapp: prefix for Twilio
        if not to.startswith('whatsapp:'):
            to = f'whatsapp:{to}'
            
        logger.info(f"Sending WhatsApp message via Twilio to: {to}")
        
        # Log the outgoing agent message
        log_whatsapp_send(session_id, phone_number, message, True)  # We'll update to False if it fails
        
        # Send message via Twilio
        twilio_message = twilio_client.messages.create(
            body=message,
            from_=TWILIO_WHATSAPP_NUMBER,
            to=to
        )
        
        # Log the successful delivery
        log_tool_call(session_id, "twilio_send", {
            "to": to,
            "message_id": twilio_message.sid,
            "status": twilio_message.status
        }, "Message sent successfully")
        
        logger.info(f"Message sent successfully via Twilio. SID: {twilio_message.sid}")
        return True
        
    except Exception as e:
        # Log the error if session exists
        if 'session_id' in locals():
            log_tool_call(session_id, "twilio_send_error", {"error": str(e)}, "Failed to send message")
        
        logger.error(f"Error sending WhatsApp message via Twilio: {e}")
        return False

# Typing indicator for Twilio (simplified)
async def set_whatsapp_typing_indicator(to: str) -> bool:
    try:
        logger.debug(f"Simulating typing indicator for: {to}")
        # Twilio doesn't have typing indicators like Meta's API
        # We just add a small delay to simulate processing time
        await asyncio.sleep(0.5)
        return True
    except Exception as e:
        logger.error(f"Error with typing indicator simulation: {e}")
        return False

# API routes
@app.get("/")
async def root():
    return {"message": "SPSS Formation WhatsApp Assistant API is running"}

# Health check endpoint
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "gemini_api_configured": bool(API_KEY),
        "twilio_configured": twilio_configured,
        "active_conversations": len(conversation_history),
        "twilio_whatsapp_number": TWILIO_WHATSAPP_NUMBER if twilio_configured else "not configured"
    }

# Test endpoint with Twilio
@app.get("/test/{phone_number}")
async def test_endpoint(phone_number: str, message: str):
    logger.info(f"Received test request from {phone_number}: {message}")
    
    try:
        # For debugging, log the Twilio configuration
        logger.info(f"Twilio Account SID: {'Configured' if TWILIO_ACCOUNT_SID else 'Missing'}")
        logger.info(f"Twilio Auth Token: {'Configured' if TWILIO_AUTH_TOKEN else 'Missing'}")
        
        # Use the non-streaming approach to ensure message delivery
        response = await process_query(phone_number, message)
        
        # Log the response for debugging
        logger.info(f"Generated response: {response[:100]}...")
        
        # Send via Twilio
        success = await send_whatsapp_message(phone_number, response)
        
        if success:
            logger.info(f"Message successfully sent via Twilio to {phone_number}")
        else:
            logger.error(f"Failed to send message via Twilio to {phone_number}")
        
        # Return response
        return {
            "status": "success" if success else "failed",
            "message": "Message sent via Twilio" if success else "Failed to send message via Twilio",
            "response_preview": response[:200] if response else "No response generated",
            "via": "twilio"
        }
        
    except Exception as e:
        logger.error(f"Error in test endpoint: {e}", exc_info=True)
        return {"status": "error", "message": str(e)}

# Reset conversation endpoint
@app.post("/reset/{phone_number}")
async def reset_conversation(phone_number: str):
    if phone_number in conversation_history:
        conversation_history.pop(phone_number)
        return {"status": "success", "message": f"Conversation history reset for {phone_number}"}
    else:
        return {"status": "not_found", "message": f"No conversation history found for {phone_number}"}

# Twilio webhook handler
@app.post("/webhook")
async def twilio_webhook_handler(request: Request):
    try:
        # Get form data from Twilio (not JSON)
        body = await request.form()
        
        # Log the full webhook request for debugging
        logger.info(f"Twilio webhook received: {dict(body)}")
        
        from_number = body.get("From", "")  # Format: whatsapp:+1234567890
        message_body = body.get("Body", "")
        message_status = body.get("MessageStatus", "")
        
        # Only process incoming messages (not status updates)
        if not message_status and message_body and from_number:
            # Clean phone number (remove whatsapp: prefix)
            clean_phone_number = from_number.replace("whatsapp:", "")
            
            # Get or create session for logging
            session_id = get_or_create_session(clean_phone_number)
            
            logger.info(f"Received message from {clean_phone_number}: {message_body}")
            
            # Log the webhook event
            log_tool_call(session_id, "twilio_webhook", {
                "from": from_number,
                "body": message_body,
                "status": message_status
            }, "Webhook received from Twilio")
            
            try:
                # Generate response
                response = await process_query(clean_phone_number, message_body)
                
                # Send via Twilio
                success = await send_whatsapp_message(clean_phone_number, response)
                
                if success:
                    logger.info(f"Response sent successfully via Twilio to {clean_phone_number}")
                else:
                    logger.error(f"Failed to send response via Twilio to {clean_phone_number}")
                    
            except Exception as e:
                logger.error(f"Error processing message: {e}", exc_info=True)
                # Send error message to user
                await send_whatsapp_message(
                    clean_phone_number, 
                    "Je suis désolé, une erreur s'est produite. Veuillez réessayer plus tard."
                )
        
        # Return empty TwiML response
        from fastapi.responses import Response
        return Response(
            content='<?xml version="1.0" encoding="UTF-8"?><Response></Response>',
            media_type="application/xml"
        )
        
    except Exception as e:
        logger.error(f"Error handling Twilio webhook: {e}", exc_info=True)
        # Return TwiML error response
        from fastapi.responses import Response
        return Response(
            content='<?xml version="1.0" encoding="UTF-8"?><Response><Message>Une erreur s\'est produite.</Message></Response>',
            media_type="application/xml",
            status_code=500
        )

# Helper function to process webhook messages with streaming
async def process_and_send_streaming(phone_number: str, message: str):
    # First send a typing indicator to WhatsApp
    try:
        # Set typing indicator (shows "typing..." in WhatsApp)
        await set_whatsapp_typing_indicator(phone_number)
        
        full_response = None
        typing_count = 0
        
        # Process the response with streaming but only send the final result
        async for chunk in process_query_streaming(phone_number, message):
            if chunk == "_typing_":
                # This is just a progress indicator, don't send to WhatsApp
                typing_count += 1
                if typing_count % 20 == 0:  # Every ~20 tokens, refresh typing indicator
                    await set_whatsapp_typing_indicator(phone_number)
                continue
            else:
                # This is the final response
                full_response = chunk
        
        if full_response:
            # Send the complete, formatted response as a single message
            success = await send_whatsapp_message(phone_number, full_response)
            if success:
                logger.info(f"Sent complete response to {phone_number}")
            else:
                logger.error(f"Failed to send response to {phone_number}")
                
        logger.info(f"Completed streaming response processing with {typing_count} tokens")
        
    except Exception as e:
        logger.error(f"Error in streaming webhook response: {e}")
        
        # Try non-streaming as fallback
        try:
            response = await process_query(phone_number, message)
            await send_whatsapp_message(phone_number, response)
        except Exception as e2:
            logger.error(f"Fallback also failed: {e2}")
            await send_whatsapp_message(
                phone_number, 
                "Je suis désolé, je ne peux pas répondre pour le moment. Veuillez réessayer plus tard."
            )

@app.post("/query")
async def handle_query(request: Request):
    try:
        data = await request.json()
        phone_number = data.get("phone_number", "default_user")
        message = data.get("message", "")
        
        logger.info(f"Received query from {phone_number}: {message}")
        
        # Initiate streaming process in background task
        task = asyncio.create_task(process_and_send_streaming(phone_number, message))
        
        return {
            "status": "streaming_initiated",
            "message": "Streaming response initiated, messages will be sent to WhatsApp",
            "query": message
        }
        
    except Exception as e:
        logger.error(f"Error handling query: {e}")
        return {"status": "error", "message": str(e)}

# Start the server
if __name__ == "__main__":
    logger.info("Starting FastAPI server for WhatsApp Assistant")
    uvicorn.run("whatsapp_fastapi:app", host="0.0.0.0", port=8000, reload=True)