# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

TradingAgents-CN is a Chinese-enhanced multi-agent trading decision framework based on large language models. It's a comprehensive fork of TauricResearch/TradingAgents with extensive Chinese market support, multiple LLM provider integration, and production-ready deployment infrastructure.

## Development Commands

### Quick Start
```bash
# Development mode (local)
python start_web.py                    # Start Streamlit web interface
python webServer/run.py                # Start Flask API server

# Docker deployment (production)
docker-compose up -d --build           # Full deployment with databases
docker-compose up -d web mongodb redis # Minimal deployment

# Testing
python -m pytest tests/                # Run all tests
python tests/test_all_apis.py          # Test all API endpoints
python examples/dashscope/demo_dashscope_chinese.py  # Demo analysis
```

### Common Development Tasks
```bash
# Install in development mode
pip install -e .

# Check system status
python scripts/validation/check_system_status.py

# View logs
python scripts/view_logs.py
docker-compose logs -f web

# Database management
python scripts/setup/init_database.py
python scripts/maintenance/cleanup_cache.py --days 7
```

## High-Level Architecture

### Multi-Tier System Design

**Frontend Layer (Streamlit)**: `web/`
- `app.py` - Main Streamlit application entry point
- `components/` - Reusable UI components (sidebar, header, forms, results)
- `modules/` - Business logic modules and user management

**API Layer (Flask)**: `webServer/`
- `run.py` - Flask application factory and entry point
- `api/` - REST endpoints (fundamental_api.py, market_api.py, social_api.py, scheduler_api.py)
- `services/` - Business logic and scheduler functionality
- `agentAnalyst/` - Specialized analyst agents (coordinator, fundamental, market, news, social media)

**Core Engine**: `tradingagents/`
- `graph/trading_graph.py` - Main LangGraph orchestrator
- `agents/` - Multi-agent system (analysts, researchers, traders, managers)
- `llm_adapters/` - Unified LLM provider interface (OpenAI, Google, Anthropic, DashScope)
- `dataflows/` - Data processing pipelines
- `tools/` - Trading analysis tools and utilities

**Infrastructure**: Docker + MongoDB + Redis
- Multi-service deployment with health checks
- Persistent data storage and high-performance caching
- Management interfaces (Mongo Express, Redis Commander)

### Key Architectural Patterns

1. **Multi-Agent Orchestration**: LangGraph-based workflow with specialized agents for different analysis types
2. **LLM Provider Abstraction**: Unified interface supporting 4+ providers with 60+ models
3. **Multi-Source Data Integration**: Intelligent fallback chain (Redis → MongoDB → API → Local Cache)
4. **Microservices Design**: Separate web UI and API server with containerized deployment

### Agent Ecosystem Flow

```
[Market Data] → [Analyst Agents] → [Research Teams] → [Trading Decision]
     ↓              ↓                    ↓               ↓
- Technical      - Market            - Bull Team      - Buy/Hold/Sell
- Fundamental    - Fundamental       - Bear Team      - Confidence Score
- News           - News              - Risk Debate    - Target Price
- Social Media   - Social Media      - Manager        - Risk Assessment
```

### Data Processing Pipeline

**Source Priority**: Tushare (A-shares) → AkShare → FinnHub (US) → Yahoo Finance → Local Cache
**Cache Strategy**: Redis (real-time) → MongoDB (historical) → API fallback → Error handling
**Market Support**: A-shares (000001), US stocks (AAPL), Hong Kong (0700.HK)

## Configuration Management

### Environment Configuration
- `.env` - Main configuration file (API keys, database settings)
- `tradingagents/default_config.py` - Application defaults
- `webServer/config/scheduler_config.py` - Task scheduling
- `docker-compose.yml` - Container orchestration

### LLM Provider Configuration
The system supports multiple LLM providers through a unified adapter pattern:
- **DashScope (Alibaba)**: qwen-turbo, qwen-plus, qwen-max
- **Google AI**: 9 verified models including Gemini 2.5 series
- **OpenAI**: Native and custom endpoint support
- **OpenRouter**: 60+ models aggregation platform

### Critical Configuration Notes
- Database settings differ between local and Docker deployment (localhost vs container names)
- LLM model selection is persistent via URL parameters
- Scheduler configuration in `webServer/config/schedule.yaml`
- Chinese locale support with timezone configuration

## Testing and Quality Assurance

### Test Structure
- `tests/` - Comprehensive test suite with API, integration, and model-specific tests
- `scripts/validation/` - System validation and status checking scripts
- `examples/` - Working demonstrations for different LLM providers

### Key Test Files
- `test_all_apis.py` - End-to-end API validation
- `test_config_loading.py` - Configuration system testing
- `test_gemini_25.py` - Google AI model integration
- `test_risk_assessment.py` - Financial analysis validation

## Deployment Architecture

### Docker Services
```yaml
web:           # Streamlit app on port 8501
mongodb:       # Database on port 27017
redis:         # Cache on port 6379
redis-commander: # Management UI on port 8081
mongo-express:   # Database UI on port 8082
```

### Health Monitoring
- Built-in health checks for all services
- Automatic restart policies
- Centralized logging with rotation
- Performance monitoring endpoints

## Development Guidelines

### Working with Agents
- Agent definitions in `tradingagents/agents/`
- Each agent has specific tools and prompt templates
- Use `TradingAgentsGraph` class for orchestration
- Modify agent behavior through configuration, not code when possible

### Adding New LLM Providers
- Create adapter in `tradingagents/llm_adapters/`
- Implement unified interface methods
- Add configuration in `default_config.py`
- Update web UI model selection in `web/components/`

### Data Source Integration
- Add new sources in `tradingagents/dataflows/`
- Implement fallback mechanism in data retrieval chain
- Cache frequently accessed data in Redis/MongoDB
- Handle market-specific data formats (A-shares vs US stocks)

### Database Operations
- MongoDB for persistent storage of analysis results and historical data
- Redis for high-speed caching and session state
- Intelligent fallback to API calls when cache misses
- Use provided database management scripts for maintenance

## Important Implementation Details

### Chinese Market Support
- A-share stock codes (6-digit numbers: 000001, 600519)
- Hong Kong stocks with .HK suffix (0700.HK)
- Chinese financial data providers (Tushare, AkShare)
- Timezone handling for Asian markets

### Multi-Language LLM Handling
- Chinese-optimized prompts for domestic models
- English prompts for international models
- Automatic language detection and routing
- Cultural context awareness in financial analysis

### Performance Optimization
- Aggressive caching strategy reduces API costs
- Asynchronous processing for real-time progress updates
- Connection pooling for database operations
- Smart model selection based on task complexity

### Error Handling and Fallbacks
- Graceful degradation when services are unavailable
- Multiple data source fallbacks
- LLM provider switching on failures
- Comprehensive logging for debugging

## Security and Compliance

- API keys managed through environment variables
- No hardcoded credentials in code
- Database authentication required
- Container isolation for production deployment
- Audit logging for financial analysis operations

## Key Files to Understand

- `tradingagents/graph/trading_graph.py` - Main orchestration logic
- `web/app.py` - Primary user interface
- `webServer/run.py` - API server application factory
- `docker-compose.yml` - Complete deployment configuration
- `tradingagents/default_config.py` - System configuration defaults
- `requirements.txt` - 280 dependencies including financial data libraries