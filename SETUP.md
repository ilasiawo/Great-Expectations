# Setup Guide for AI Data Quality Assistant

## 🚀 Quick Setup

### 1. Environment Configuration

Create a `.env` file in the root directory with the following variables:

```env
# OpenAI Configuration (REQUIRED for AI features)
OPENAI_API_KEY=your_actual_openai_api_key_here

# Supabase Configuration
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_SERVICE_KEY=your_supabase_service_key_here

# Database Configuration
DATABASE_URL=postgresql://postgres.[project-ref]:[password]@aws-0-[region].pooler.supabase.com:6543/postgres
```

### 2. Get Your OpenAI API Key

1. Go to [OpenAI Platform](https://platform.openai.com/api-keys)
2. Sign in or create an account
3. Click "Create new secret key"
4. Copy the key and paste it in your `.env` file

**Note**: The AI Rule Generation feature requires a valid OpenAI API key to function.

### 3. Test the Setup

1. Start the backend: `python run_backend.py`
2. Start the frontend: `cd frontend && npm start`
3. Navigate to Rule Management
4. Select a table and click "AI Generate"

## 🔧 Troubleshooting

### AI Rule Generation Not Working?

- **Check API Key**: Ensure `OPENAI_API_KEY` is set correctly in `.env`
- **Check Backend Logs**: Look for OpenAI API errors in the console
- **Verify Table Selection**: Make sure you've selected a table with schema and sample data
- **Check Network**: Ensure your backend can reach OpenAI's API

### Import Functionality Issues?

- **File Format**: Ensure you're uploading a valid JSON file
- **File Structure**: The JSON should contain an array of rule objects
- **Table Selection**: Make sure you've selected a target table for import

### Common Error Messages

- `"OpenAI API error"`: Check your API key and billing status
- `"Failed to generate rule"`: Verify table selection and data availability
- `"Invalid JSON file format"`: Check your import file structure

## 📁 Example Files

### Sample Rule JSON for Import

```json
[
  {
    "name": "email_validation",
    "description": "Validates email format",
    "column": "email",
    "rule_type": "regex",
    "parameters": {
      "pattern": "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"
    },
    "ge_config": {}
  },
  {
    "name": "age_range_check",
    "description": "Validates age is between 0 and 150",
    "column": "age",
    "rule_type": "range",
    "parameters": {
      "min_value": 0,
      "max_value": 150
    },
    "ge_config": {}
  }
]
```

## 🆘 Need Help?

1. Check the main README.md for detailed feature descriptions
2. Review the API documentation at `/docs` when running the backend
3. Check console logs for specific error messages
4. Ensure all environment variables are properly set

