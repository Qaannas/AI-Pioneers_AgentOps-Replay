# WhatsApp AI Customer Support Agent

A production-ready WhatsApp AI agent built with lightweight prototyping technologies, featuring enterprise-grade observability, deterministic conversation replay, and real-time monitoring capabilities.

## Table of Contents
- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [API Endpoints](#api-endpoints)
- [Dashboard](#dashboard)
- [Project Structure](#project-structure)
- [Development](#development)
- [Deployment](#deployment)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

## Overview

This WhatsApp AI agent provides automated customer support with complete conversation observability. Built for rapid prototyping and validation, it demonstrates enterprise-level agent monitoring patterns using simple, maintainable technologies.

### Key Achievement
Complete agent observability system enabling full conversation replay and performance analytics - crucial for AI agent development and compliance.

## Features

### Core Agent Capabilities
- **Contextual Conversations**: Maintains conversation history per user with sliding window
- **Knowledge Integration**: Accesses domain-specific training content (SPSS/SmartPLS)
- **Multi-turn Interactions**: Handles complex, ongoing customer support scenarios
- **Real-time Processing**: Sub-3 second response times with async handling
- **WhatsApp Integration**: Native WhatsApp Business API support via Twilio

### Enterprise-Grade Observability
- **Complete Event Logging**: Every user message, AI prompt, response, and tool call tracked
- **Deterministic Replay**: Full conversation reconstruction for debugging and analysis
- **Real-time Dashboard**: 5-tab monitoring interface with workflow visualization
- **Quality Scoring**: Automatic session quality assessment based on interaction patterns
- **Compliance Ready**: Full audit trail with timestamps and structured data export
- **Performance Analytics**: Response time tracking, success rates, and error monitoring

## Architecture

```
User (WhatsApp) → Twilio API → ngrok Tunnel → FastAPI Server → Google Gemini AI
                                    ↓
                            Agent Logger System → JSON Storage → Streamlit Dashboard
```

### Technology Stack
| Component | Technology | Purpose |
|-----------|------------|---------|
| **AI Engine** | Google Gemini 2.0-Flash | Natural language processing & response generation |
| **Communication** | Twilio WhatsApp Business API | Message gateway with webhook integration |
| **Backend** | FastAPI + Python 3.12 | Async webhook server with REST endpoints |
| **Tunneling** | ngrok (free tier) | Local development webhook exposure |
| **Monitoring** | Streamlit Dashboard | Real-time agent observability interface |
| **Storage** | JSON Files | Simple file-based logging (prototype-ready) |

## Prerequisites

- Python 3.12 or higher
- Twilio account with WhatsApp Business API access
- Google AI (Gemini) API key
- ngrok account (free tier sufficient)

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd AGENT-APP
   ```

2. **Create and activate virtual environment**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

1. **Create environment file**
   ```bash
   cp .env.example .env
   ```

2. **Configure environment variables** in `.env`:
   ```env
   # Gemini AI Configuration
   GEMINI_API_KEY=your_gemini_api_key_here
   
   # Twilio Configuration
   TWILIO_ACCOUNT_SID=your_twilio_account_sid
   TWILIO_AUTH_TOKEN=your_twilio_auth_token
   TWILIO_WHATSAPP_NUMBER=your_twilio_whatsapp_number
   VERIFY_TOKEN=your_verify_token
   ```

   **⚠️ Security Note**: Never commit your `.env` file with real credentials to the repository. The `.env` file is included in `.gitignore` to prevent accidental commits.

3. **Set up ngrok tunnel**
   ```bash
   ngrok http 8000
   ```
   Copy the HTTPS URL (e.g., `https://abc123.ngrok-free.app`)

4. **Configure Twilio webhook**
   - Go to Twilio Console → WhatsApp → Senders
   - Set webhook URL to: `https://your-ngrok-url.ngrok-free.app/webhook/whatsapp`
   - Method: POST

## Usage

### Starting the Application

1. **Start the FastAPI server**
   ```bash
   python whatsapp_fastapi.py
   ```
   Server will run on `http://localhost:8000`

2. **Start the monitoring dashboard** (in a new terminal)
   ```bash
   streamlit run streamlit_dashboard.py --server.port 8502
   ```
   Dashboard available at `http://localhost:8502`

3. **Ensure ngrok tunnel is active**
   ```bash
   ngrok http 8000
   ```

### Testing the Agent

1. **Via WhatsApp**: Send a message to your Twilio WhatsApp number
2. **Via HTTP endpoint**:
   ```bash
   curl "http://localhost:8000/test/+1234567890?message=What is SPSS?"
   ```

## API Endpoints

### Core Endpoints
- `POST /webhook/whatsapp` - Twilio webhook for incoming WhatsApp messages
- `GET /test/{phone_number}` - Test endpoint for development
- `GET /stream/{phone_number}` - Streaming response endpoint
- `GET /health` - Health check endpoint

### Monitoring Endpoints
- `GET /sessions` - List all conversation sessions
- `GET /sessions/{session_id}/events` - Get events for specific session
- `GET /events` - List all logged events

## Dashboard

Access the Streamlit dashboard at `http://localhost:8502` for:

### Dashboard Tabs
1. **Overview**: Key metrics, activity timeline, event distribution
2. **Sessions**: Individual session analysis with workflow graphs
3. **Replay**: Deterministic conversation replay with step-by-step visualization
4. **Events**: Detailed event log with filtering and export capabilities
5. **Analytics**: Advanced metrics, quality scores, compliance reporting

### Key Features
- Real-time activity monitoring
- Conversation flow visualization
- Performance analytics
- Data export (JSON/CSV)
- Session quality scoring
- Manual refresh and auto-refresh options

## Project Structure

```
AGENT-APP/
├── whatsapp_fastapi.py      # Main FastAPI server
├── agent_logger.py          # Agent observability system
├── streamlit_dashboard.py   # Monitoring dashboard
├── requirements.txt         # Python dependencies
├── .env                     # Environment configuration
├── File.txt                 # Knowledge base content
├── agent_logs/              # Generated log files
│   ├── sessions.json        # Session metadata
│   └── events.json          # Detailed event log
└── details/                 # Documentation
    ├── Architecture.txt     # Architecture details
    └── Deployment.txt       # Deployment notes
```

## Development

### Local Development Setup

1. **Install development dependencies**
   ```bash
   pip install -r requirements.txt
   pip install pytest black flake8  # Additional dev tools
   ```

2. **Run in development mode**
   ```bash
   # FastAPI with auto-reload
   uvicorn whatsapp_fastapi:app --reload --port 8000
   
   # Streamlit with auto-reload
   streamlit run streamlit_dashboard.py --server.port 8502
   ```

### Adding New Features

1. **Agent Logic**: Modify `whatsapp_fastapi.py`
   - Update `process_query()` function for AI processing
   - Add new endpoints as needed
   - Ensure all interactions are logged via `agent_logger`

2. **Monitoring**: Extend `streamlit_dashboard.py`
   - Add new dashboard tabs or visualizations
   - Update data processing functions
   - Maintain real-time update capabilities

3. **Logging**: Extend `agent_logger.py`
   - Add new event types as needed
   - Maintain structured logging format
   - Ensure backward compatibility

## Deployment

### Development Deployment (Current Setup)
- Local FastAPI server with ngrok tunneling
- JSON file storage for rapid prototyping
- Streamlit dashboard for monitoring

### Production Deployment Recommendations

1. **Database Migration**
   ```bash
   # Replace JSON files with PostgreSQL
   pip install psycopg2-binary sqlalchemy
   ```

2. **Container Deployment**
   ```bash
   # Docker containerization
   docker build -t whatsapp-agent .
   docker run -p 8000:8000 whatsapp-agent
   ```

3. **Cloud Deployment**
   - AWS ECS/Fargate, Google Cloud Run, or Azure Container Instances
   - Environment-specific configuration management
   - Load balancing for multiple instances

## Troubleshooting

### Common Issues

1. **Webhook not receiving messages**
   - Verify ngrok tunnel is active and HTTPS URL is correct
   - Check Twilio webhook configuration matches ngrok URL
   - Ensure FastAPI server is running on correct port (8000)

2. **Gemini AI responses failing**
   - Verify `GEMINI_API_KEY` is set correctly in `.env`
   - Check API quota and rate limits
   - Review error logs in FastAPI console

3. **Dashboard not showing data**
   - Ensure JSON files exist in `agent_logs/` directory
   - Check file permissions for read/write access
   - Verify Streamlit is reading from correct file paths

4. **Phone number formatting issues**
   - Ensure phone numbers include country code
   - Check Twilio sandbox vs production number requirements
   - Verify WhatsApp number is properly configured in Twilio

### Debug Mode

Enable detailed logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Log File Locations
- Application logs: Console output
- Agent events: `agent_logs/events.json`
- Session data: `agent_logs/sessions.json`

## Performance Considerations

### Current Limitations
- JSON file storage (not suitable for high-volume production)
- Single-instance deployment (no horizontal scaling)
- In-memory conversation history (lost on restart)

### Optimization Recommendations
- Implement database storage for persistence
- Add Redis caching for conversation history
- Use message queues for high-volume processing
- Implement connection pooling for external APIs

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines
- Follow Python PEP 8 style guide
- Add logging for all new agent interactions
- Update dashboard visualizations for new data types
- Include tests for new functionality
- Update documentation for API changes

## Team

This project was developed by:

- **Anas Ouhannou** - Lead Developer & AI Integration Specialist
- **Anas Belkhlifi** - Backend Developer & System Architecture

## Video DEMO AND TECH

DEMO : https://drive.google.com/file/d/1dNWITleQcSINxxDiQGY7iW-orgoztSat/view?usp=drive_link
TECH : https://drive.google.com/file/d/1dDNClV9v6T7cymeNOu60hzlxiV8CtGhH/view?usp=drive_link

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

For questions, issues, or contributions:
- Create an issue in the repository
- Review existing documentation in the `details/` folder
- Check the troubleshooting section above

---

**Status**: Prototype Complete | Production-Ready Architecture | Enterprise-Grade Observability  
**Development Time**: 6 hours | **Events Logged**: 1,000+ | **Active Users**: WhatsApp validation complete
