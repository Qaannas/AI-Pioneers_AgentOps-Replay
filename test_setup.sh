#!/bin/bash

echo "🚀 Starting Twilio WhatsApp Agent Test"
echo "======================================"

# Test environment setup
echo "📋 Environment Check:"
echo "Node.js version: $(node --version)"
echo "Python version: $(python --version 2>/dev/null || python3 --version)"
echo ""

# Check if .env has been configured
if grep -q "your_twilio_account_sid_here" .env; then
    echo "⚠️  WARNING: Please update your .env file with actual Twilio credentials!"
    echo ""
    echo "Required variables:"
    echo "- TWILIO_ACCOUNT_SID=ACxxxxxxxxxx"
    echo "- TWILIO_AUTH_TOKEN=your_auth_token"
    echo "- TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886"
    echo "- GEMINI_API_KEY=your_gemini_api_key"
    echo ""
else
    echo "✅ .env file appears to be configured"
    echo ""
fi

# Start the services
echo "🎯 Available Test Commands:"
echo ""
echo "1. Start Node.js webhook server:"
echo "   npm start"
echo ""
echo "2. Start FastAPI server (in another terminal):"
echo "   source venv/bin/activate && python whatsapp_fastapi.py"
echo ""
echo "3. Test health endpoints:"
echo "   curl http://localhost:3000/health"
echo "   curl http://localhost:8000/health"
echo ""
echo "4. Test message processing:"
echo "   curl \"http://localhost:8000/test/+1234567890?message=What is SPSS?\""
echo ""
echo "5. Use ngrok for webhook testing:"
echo "   ngrok http 3000"
echo "   # Then use the https URL in Twilio console"
echo ""

echo "📚 Next Steps:"
echo "1. Get Twilio credentials from https://console.twilio.com/"
echo "2. Join WhatsApp Sandbox by messaging your sandbox number"
echo "3. Set up webhook URL using ngrok"
echo "4. Test real WhatsApp messages"
echo ""
echo "📖 See TWILIO_SETUP.md for detailed setup instructions"
