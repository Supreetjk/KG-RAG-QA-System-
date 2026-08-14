# Web Server Quick Start

This document explains how to run the web server for the KG-RAG-QA system.

## Prerequisites

1. Ensure all dependencies are installed:
   ```bash
   pip install -r requirements.txt --break-system-packages
   ```

2. Set your Anthropic API key (optional, only for LLM answer generation):
   ```bash
   # Windows PowerShell
   $env:ANTHROPIC_API_KEY = "sk-ant-..."
   ```

## Running the Web Server

1. **Start the Flask server:**
   ```bash
   python app.py
   ```
   
   The server will start on `http://localhost:5000`

2. **Open your browser and navigate to:**
   ```
   http://localhost:5000
   ```

## Usage

### Step 1: Build Knowledge Graph
1. Click the "Build Knowledge Graph" button
2. The system will process all `.txt` files in `data/sample_docs/`
3. You'll see the number of chunks, entities, and relations extracted

### Step 2: Ask Questions
1. Enter your question in the text area
2. Optionally check "Use Claude API for answer generation" (requires API key)
3. Click "Ask Question" (or press Ctrl+Enter)
4. View the results:
   - **Retrieval Summary**: Shows matched entities and context statistics
   - **Answer**: LLM-generated answer (if enabled)
   - **Retrieved Context**: Raw context used for answer generation

## Features

✅ **Hybrid Retrieval**: Combines vector search + knowledge graph expansion  
✅ **Entity Extraction**: Automatically extracts entities and relations from documents  
✅ **Knowledge Graph**: NetworkX-based graph for semantic relationships  
✅ **LLM Integration**: Optional Claude API for grounded answer generation  
✅ **Web UI**: Clean, responsive interface for easy interaction  

## Project Structure

```
app.py                      # Flask web server
frontend/
  index.html               # Main web page
  static/
    style.css             # Styling
    app.js                # Frontend JavaScript
src/                       # Backend logic
  ingest.py
  entity_extract.py
  kg_builder.py
  vector_store.py
  retriever.py
  qa.py
data/sample_docs/          # Input documents
storage/                   # Persisted KG and vector store
```

## API Endpoints

### POST `/api/build-kg`
Build knowledge graph from documents.
- **Response**: `{success: bool, message: str, chunks_count: int, entities_count: int, relations_count: int}`

### POST `/api/ask`
Ask a question.
- **Payload**: `{question: str, use_llm: bool}`
- **Response**: `{question: str, matched_entities: [], triples_count: int, chunks_count: int, context: str, answer?: str}`

### GET `/api/status`
Get system status.
- **Response**: `{kg_loaded: bool, store_loaded: bool, entities_count: int, relations_count: int}`

### GET `/api/documents`
List available documents.
- **Response**: `{documents: [str]}`

## Troubleshooting

**"Knowledge graph not built yet"**
→ Click "Build Knowledge Graph" first

**"No module named 'flask'"**
→ Run: `pip install flask flask-cors --break-system-packages`

**"Answer error: The 'anthropic' package..."**
→ The package is installed, but ANTHROPIC_API_KEY is not set or answer generation failed

**Port 5000 already in use**
→ Modify the last line in `app.py`: `app.run(debug=True, port=YOUR_PORT, host='0.0.0.0')`

## Notes

- The knowledge graph and vector store are persisted in the `storage/` directory
- Documents are loaded from `data/sample_docs/` (you can add more `.txt` files)
- The system works fully offline except for the optional Claude API calls
- The web interface will automatically refresh status every 10 seconds
