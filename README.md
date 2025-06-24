# Bibliography Validator

A standalone Python web application that validates academic bibliographies using AI and CrossRef API.

## Features

- 📝 **Web Interface**: Simple web form to input bibliography text
- 🤖 **AI-Powered Parsing**: Uses OpenAI LLM to parse and structure bibliography entries
- ✅ **CrossRef Validation**: Validates references against the CrossRef database
- 📊 **Detailed Results**: Shows validation status, confidence scores, and identified issues
- 💾 **Download Results**: Save validation results as JSON to Downloads folder
- 🎯 **Match Scoring**: Intelligent matching algorithm with confidence scoring

## Installation

1. **Clone or download this repository**

2. **Install Python dependencies** (use a virtualenv or conda environment if you prefer):
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**:
   - Copy `.env.example` to `.env`
   - Add your OpenAI API key:
     ```
     OPENAI_API_KEY=your_openai_api_key_here
     OPENAI_BASE_URL=https://api.openai.com/v1
     ```

4. **Test the setup**:
   ```bash
   # Test CrossRef API (no API key needed)
   python test_crossref.py
   
   # Test with sample bibliography
   python demo.py
   ```

5. **Run the web application**:
   ```bash
   # Using the startup script
   ./start.sh
   
   # Or manually
   python run.py
   
   # Or directly
   python app.py
   ```

6. **Open your browser** and go to `http://localhost:5000`

## Usage

1. **Input Bibliography**: Paste your bibliography text into the text area
2. **Validate**: Click "Validate Bibliography" to process the references
3. **Review Results**: Examine the validation results, confidence scores, and issues
4. **Download**: Save the results to your Downloads folder as a JSON file

## Validation Status Types

- **✅ Validated**: High confidence match found in CrossRef (>80% similarity)
- **⚠️ Partial Match**: Moderate confidence match (50-80% similarity)
- **❌ Not Found**: No suitable match found in CrossRef
- **🚫 Error**: Error occurred during validation

## API Configuration

The application supports custom OpenAI-compatible APIs. Set the `OPENAI_BASE_URL` environment variable to use alternative endpoints.

## CrossRef API

This application uses the [CrossRef API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) to validate references. No API key is required for basic usage, but please be respectful of rate limits.

## File Structure

```
bibliography-validator/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── templates/
│   └── index.html        # Web interface
└── README.md             # This file
```

## Dependencies

- **Flask**: Web framework
- **OpenAI**: LLM API for bibliography parsing
- **habanero**: Modern CrossRef API client
- **python-dotenv**: Environment variable management
- **requests**: HTTP client

## Troubleshooting

### Common Issues

1. **OpenAI API Key Error**: Ensure your API key is correctly set in the `.env` file
2. **CrossRef Rate Limits**: If you get rate limit errors, wait a few minutes before retrying
3. **Download Permission**: Ensure the application has write permissions to your Downloads folder

### Error Messages

- **"No bibliography text provided"**: Enter some text in the bibliography field
- **"CrossRef API error"**: Network or API issue with CrossRef service
- **"Network error"**: Check your internet connection

## Contributing

Feel free to submit issues and enhancement requests!

## License

This project is open source and available under the MIT License. See [LICENSE](LICENSE) for details.