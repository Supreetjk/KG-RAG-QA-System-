"""Flask web server for KG-RAG-QA system."""

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import os
import sys
import json
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add src to path
sys.path.insert(0, os.path.dirname(__file__))

from src.ingest import load_documents
from src.kg_builder import build_graph, save_graph, load_graph
from src.vector_store import VectorStore
from src.retriever import retrieve
from src.qa import answer, format_context

app = Flask(__name__, template_folder='frontend', static_folder='frontend/static')
CORS(app)

# Configuration
STORAGE_DIR = Path('storage')
DOCS_DIR = Path('data/sample_docs')
STORAGE_DIR.mkdir(exist_ok=True)
DOCS_DIR.mkdir(exist_ok=True)

# Global state
current_graph = None
current_store = None


# Document extraction functions
def extract_text_from_pdf(filepath: str) -> str:
    """Extract text from PDF file. Handles both text-based and scanned PDFs."""
    try:
        from PyPDF2 import PdfReader
        text = []
        with open(filepath, 'rb') as f:
            reader = PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)
        
        extracted = '\n'.join(text)
        
        # If no text extracted, try OCR
        if not extracted.strip():
            print(f"No text extracted from PDF, attempting OCR...")
            extracted = extract_text_from_pdf_ocr(filepath)
        
        return extracted if extracted else ""
    except Exception as e:
        print(f"Error extracting PDF: {e}")
        return ""


def extract_text_from_pdf_ocr(filepath: str) -> str:
    """Extract text from scanned PDF using OCR."""
    try:
        import pytesseract
        from pdf2image import convert_from_path
        
        print("Converting PDF pages to images for OCR...")
        images = convert_from_path(filepath)
        
        text = []
        for i, image in enumerate(images):
            print(f"Processing page {i + 1}/{len(images)} with OCR...")
            page_text = pytesseract.image_to_string(image)
            if page_text.strip():
                text.append(page_text)
        
        result = '\n'.join(text)
        print(f"OCR extraction complete. Extracted {len(result)} characters.")
        return result
    except ImportError:
        print("Warning: pytesseract or pdf2image not installed. Cannot process scanned PDFs.")
        print("Install with: pip install pytesseract pdf2image")
        return ""
    except Exception as e:
        print(f"Error during OCR extraction: {e}")
        return ""


def extract_text_from_docx(filepath: str) -> str:
    """Extract text from DOCX file."""
    try:
        from docx import Document
        doc = Document(filepath)
        text = []
        for para in doc.paragraphs:
            text.append(para.text)
        return '\n'.join(text)
    except Exception as e:
        print(f"Error extracting DOCX: {e}")
        return ""


def extract_text_from_doc(filepath: str) -> str:
    """Extract text from DOC file (older format)."""
    try:
        # For older .doc files, we can try to use python-docx
        # or fall back to a basic approach
        from docx import Document
        doc = Document(filepath)
        text = []
        for para in doc.paragraphs:
            text.append(para.text)
        return '\n'.join(text)
    except Exception as e:
        print(f"Error extracting DOC: {e}")
        return ""


def extract_text_from_markdown(filepath: str) -> str:
    """Extract text from Markdown file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        print(f"Error extracting Markdown: {e}")
        return ""


def extract_text_from_txt(filepath: str) -> str:
    """Extract text from TXT file."""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except Exception as e:
        print(f"Error extracting TXT: {e}")
        return ""


def extract_text_from_odt(filepath: str) -> str:
    """Extract text from ODT file."""
    try:
        import zipfile
        import xml.etree.ElementTree as ET
        
        text = []
        with zipfile.ZipFile(filepath, 'r') as zip_ref:
            xml_content = zip_ref.read('content.xml')
            root = ET.fromstring(xml_content)
            
            # ODT namespace
            namespace = {'text': 'urn:oasis:names:tc:opendocument:xmlns:text:1.0'}
            
            for paragraph in root.findall('.//text:p', namespace):
                para_text = ''.join(paragraph.itertext())
                if para_text.strip():
                    text.append(para_text)
        
        return '\n'.join(text)
    except Exception as e:
        print(f"Error extracting ODT: {e}")
        return ""


def extract_text_from_file(filepath: str, filename: str) -> str:
    """Extract text from any supported file format."""
    ext = Path(filename).suffix.lower()
    
    if ext == '.pdf':
        return extract_text_from_pdf(filepath)
    elif ext == '.docx':
        return extract_text_from_docx(filepath)
    elif ext == '.doc':
        return extract_text_from_doc(filepath)
    elif ext == '.md':
        return extract_text_from_markdown(filepath)
    elif ext == '.odt':
        return extract_text_from_odt(filepath)
    elif ext == '.txt':
        return extract_text_from_txt(filepath)
    else:
        # Try reading as text
        return extract_text_from_txt(filepath)


def load_existing_data():
    """Load existing knowledge graph and vector store if available."""
    global current_graph, current_store
    
    graph_path = STORAGE_DIR / 'graph.gpickle'
    store_path = STORAGE_DIR / 'vector_store.pkl'
    
    if graph_path.exists() and store_path.exists():
        try:
            current_graph = load_graph(str(graph_path))
            current_store = VectorStore.load(str(store_path))
            return True
        except Exception as e:
            print(f"Error loading existing data: {e}")
            return False
    return False


@app.route('/')
def index():
    """Serve the main page."""
    return render_template('index.html')


@app.route('/api/build-kg', methods=['POST'])
def build_kg():
    """Build knowledge graph from documents in data/sample_docs."""
    global current_graph, current_store
    
    try:
        # Load and chunk documents
        print(f"Loading documents from {DOCS_DIR} ...")
        chunks = load_documents(str(DOCS_DIR))
        
        if not chunks:
            return jsonify({'error': 'No documents found in data/sample_docs'}), 400
        
        print(f"Building knowledge graph...")
        # Build knowledge graph
        current_graph = build_graph(chunks)
        
        print(f"Building vector store...")
        # Build vector store
        current_store = VectorStore.build(chunks)
        
        print(f"Saving to storage...")
        # Save to storage
        save_graph(current_graph, str(STORAGE_DIR / 'graph.gpickle'))
        current_store.save(str(STORAGE_DIR / 'vector_store.pkl'))
        
        # Save chunks metadata
        chunks_data = [
            {
                'id': chunk.id,
                'text': chunk.text,
                'source': chunk.source,
                'entities': list(chunk.entities) if chunk.entities else []
            }
            for chunk in chunks
        ]
        with open(STORAGE_DIR / 'chunks.json', 'w') as f:
            json.dump(chunks_data, f, indent=2)
        
        return jsonify({
            'success': True,
            'message': f'Knowledge graph built successfully',
            'chunks_count': len(chunks),
            'entities_count': current_graph.number_of_nodes(),
            'relations_count': current_graph.number_of_edges()
        })
    
    except Exception as e:
        import traceback
        print(f"Error: {traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/ask', methods=['POST'])
def ask_question():
    """Ask a question against the knowledge graph."""
    global current_graph, current_store
    
    try:
        data = request.json
        question = data.get('question', '').strip()
        use_llm = data.get('use_llm', True)
        
        if not question:
            return jsonify({'error': 'Question cannot be empty'}), 400
        
        # Load data if not in memory
        if current_graph is None or current_store is None:
            if not load_existing_data():
                return jsonify({'error': 'Knowledge graph not built yet. Please build it first.'}), 400
        
        # Retrieve context
        result = retrieve(question, current_graph, current_store)
        
        context = format_context(result)
        
        response_data = {
            'question': question,
            'matched_entities': list(result.matched_entities),
            'triples_count': len(result.triples),
            'chunks_count': len(result.chunks),
            'context': context
        }
        
        # Generate answer using LLM if requested
        if use_llm:
            try:
                llm_answer = answer(question, result)
                response_data['answer'] = llm_answer
            except Exception as e:
                response_data['answer_error'] = str(e)
        
        return jsonify(response_data)
    
    except Exception as e:
        import traceback
        print(f"Error: {traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/status', methods=['GET'])
def status():
    """Get current system status."""
    global current_graph, current_store
    
    # Try to load existing data if not in memory
    if current_graph is None or current_store is None:
        load_existing_data()
    
    status_info = {
        'kg_loaded': current_graph is not None,
        'store_loaded': current_store is not None,
        'entities_count': current_graph.number_of_nodes() if current_graph else 0,
        'relations_count': current_graph.number_of_edges() if current_graph else 0,
        'chunks_available': (STORAGE_DIR / 'chunks.json').exists()
    }
    
    return jsonify(status_info)


@app.route('/api/documents', methods=['GET'])
def list_documents():
    """List available documents in data/sample_docs."""
    try:
        docs = [f.name for f in DOCS_DIR.glob('*.txt') if f.is_file()]
        return jsonify({'documents': docs})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/upload-document', methods=['POST'])
def upload_document():
    """Upload a document (any format) to the documents directory."""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'Empty filename'}), 400
        
        # Supported formats
        SUPPORTED_FORMATS = {'.txt', '.pdf', '.docx', '.doc', '.md', '.odt'}
        file_ext = Path(file.filename).suffix.lower()
        
        if file_ext not in SUPPORTED_FORMATS:
            return jsonify({
                'error': f'Unsupported file format. Supported: {", ".join(SUPPORTED_FORMATS)}'
            }), 400
        
        # Save uploaded file temporarily
        temp_path = DOCS_DIR / file.filename
        file.save(str(temp_path))
        
        try:
            # Extract text from the uploaded file
            extracted_text = extract_text_from_file(str(temp_path), file.filename)
            
            if not extracted_text or extracted_text.strip() == '':
                return jsonify({'error': 'Could not extract text from the file'}), 400
            
            # Save extracted text as .txt file
            base_name = Path(file.filename).stem
            txt_filename = f"{base_name}_extracted.txt"
            txt_path = DOCS_DIR / txt_filename
            
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(extracted_text)
            
            # Remove the original file if it's not a txt file
            if file_ext != '.txt':
                try:
                    temp_path.unlink()
                except:
                    pass
            
            print(f"Uploaded and converted document: {file.filename} -> {txt_filename}")
            
            return jsonify({
                'success': True,
                'message': f'Document "{file.filename}" uploaded and processed successfully',
                'filename': txt_filename,
                'original_filename': file.filename,
                'characters': len(extracted_text)
            })
        
        except Exception as e:
            # Clean up on error
            try:
                temp_path.unlink()
            except:
                pass
            
            import traceback
            print(f"Error processing document: {traceback.format_exc()}")
            return jsonify({'error': f'Error processing file: {str(e)}'}), 500
    
    except Exception as e:
        import traceback
        print(f"Error uploading document: {traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/add-text-document', methods=['POST'])
def add_text_document():
    """Add a text document from pasted content."""
    try:
        data = request.json
        filename = data.get('filename', '').strip()
        content = data.get('content', '').strip()
        
        if not filename:
            return jsonify({'error': 'Filename is required'}), 400
        
        if not content:
            return jsonify({'error': 'Content cannot be empty'}), 400
        
        # Ensure filename ends with .txt
        if not filename.endswith('.txt'):
            filename += '.txt'
        
        # Save file to data/sample_docs directory
        filepath = DOCS_DIR / filename
        with open(str(filepath), 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"Added text document: {filename}")
        
        return jsonify({
            'success': True,
            'message': f'Document {filename} added successfully',
            'filename': filename
        })
    
    except Exception as e:
        import traceback
        print(f"Error adding text document: {traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    # Load existing data on startup
    load_existing_data()
    
    print("Starting KG-RAG-QA Web Server...")
    print("Open http://localhost:5000 in your browser")
    
    # Run Flask app
    # Free hosts (Render, Railway, HF Spaces, etc.) assign the port via $PORT
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(debug=debug, port=port, host='0.0.0.0')