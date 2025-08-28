# 🚀 AI-Powered Data Quality Assistant

A comprehensive full-stack application that helps data engineers and analysts manage, validate, and improve data quality using AI-powered rule suggestions and automated validation.

## ✨ Features

### 🔍 **Data Exploration**
- Interactive table browser with sample data preview
- Schema inspection and column analysis
- Data profiling and statistics

### 🎯 **Rule Management**
- Create and manage data quality rules
- AI-powered rule suggestions using OpenAI
- Support for multiple validation types:
  - Column constraints (null checks, uniqueness)
  - Data type validations
  - Range validations
  - Pattern matching (regex)
  - Custom business rules

### 📊 **Results Dashboard**
- Real-time validation results
- Visual charts and metrics
- Historical validation tracking
- Pass/fail statistics

### 🤖 **AI Integration**
- OpenAI-powered rule suggestions
- Intelligent fix recommendations
- Natural language rule creation

## 🏗️ Architecture

- **Frontend**: React 18 + Material-UI + React Router
- **Backend**: FastAPI + Python 3.8+
- **Database**: PostgreSQL (via Supabase)
- **AI**: OpenAI GPT integration
- **Validation Engine**: Great Expectations

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Node.js 16+
- PostgreSQL database
- OpenAI API key

### 1. Clone the Repository
```bash
git clone <your-repo-url>
cd outmaarket
```

### 2. Backend Setup
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration
```

### 3. Frontend Setup
```bash
cd frontend
npm install
```

### 4. Start Development Environment
```bash
# From project root
./start_dev.sh
```

## 🌐 Environment Variables

Create a `.env` file in the root directory:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/dbname

# Supabase (if using)
SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_KEY=your_supabase_key

# OpenAI
OPENAI_API_KEY=your_openai_api_key

# Server
HOST=0.0.0.0
PORT=8000
```

## 📁 Project Structure

```
outmaarket/
├── app/                    # Backend application
│   ├── api/              # API endpoints
│   ├── core/             # Core functionality
│   ├── models/           # Data models
│   └── services/         # Business logic
├── frontend/             # React frontend
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── services/     # API services
│   │   └── utils/        # Utility functions
│   └── public/           # Static assets
├── requirements.txt       # Python dependencies
├── start_dev.sh          # Development startup script
└── README.md            # This file
```

## 🚀 Deployment

### GitHub Pages (Frontend)
```bash
cd frontend
npm run build
# Deploy build/ folder to GitHub Pages
```

### Heroku (Full Stack)
```bash
# Create Procfile
echo "web: uvicorn app.main:app --host 0.0.0.0 --port \$PORT" > Procfile

# Deploy to Heroku
heroku create your-app-name
git push heroku main
```

### Docker
```bash
# Build and run with Docker Compose
docker-compose up --build
```

## 🧪 Testing

```bash
# Backend tests
python -m pytest

# Frontend tests
cd frontend
npm test
```

## 📚 API Documentation

Once running, visit:
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/v1/health

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) for the backend framework
- [React](https://reactjs.org/) for the frontend framework
- [Material-UI](https://mui.com/) for the UI components
- [Great Expectations](https://greatexpectations.io/) for data validation
- [OpenAI](https://openai.com/) for AI-powered features

## 📞 Support

If you have any questions or need help:
- Open an issue on GitHub
- Check the documentation
- Review the API endpoints

---

**Made with ❤️ for the data community**
