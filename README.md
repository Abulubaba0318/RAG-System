# Private RAG System with Multimodal AI

A powerful Retrieval-Augmented Generation (RAG) system built with Gradio, Pinecone, PaddleOCR, and Ollama (Llama 3) for intelligent document querying.

## Features

### 📁 Multi-Format Support
- **PDF** - Text extraction + Advanced OCR
- **DOCX** - Microsoft Word documents (converted to PDF)
- **PPTX** - PowerPoint presentations with slide-specific referencing
- **XLSX/XLS** - Excel spreadsheets with intelligent data parsing

### 🧠 Intelligent Query Processing
- **Advanced OCR** - Uses PaddleOCR to extract text from images, charts, and diagrams with high accuracy.
- **Local LLM** - Uses Ollama (Llama 3) for secure, local answer generation.
- **Image Detection** - Automatically processes images within documents.
- **Excel Intelligence** - Extracts specific values (percentage, marks, grades) and performs min/max operations.
- **Semantic Search** - Uses SentenceTransformer embeddings for accurate retrieval.
- **Multi-Source** - Handles text, images, and structured data seamlessly.

### 🎯 Smart Features
- **Duplicate Prevention** - Automatically removes old vectors when re-uploading files.
- **Threading** - Background file processing for responsive UI.
- **Source Tracking** - Shows exact location (Page/Slide/Sheet + Row) of retrieved information.
- **CPU Optimized** - Runs efficiently on CPU.

## Installation

### Prerequisites
- Python 3.8+
- [Ollama](https://ollama.com/) installed and running
- Tesseract OCR (optional, as PaddleOCR is now primary)

### Install Dependencies
```bash
pip install -r requirements.txt
```

Or manually:
```bash
pip install gradio pinecone-client sentence-transformers pypdf python-docx python-pptx openpyxl pytesseract pillow opencv-python pymupdf python-dotenv paddlepaddle paddleocr docx2pdf ollama huggingface_hub
```

### Ollama Setup
1. Download and install [Ollama](https://ollama.com/).
2. Pull the Llama 3 model:
   ```bash
   ollama pull llama3
   ```
3. Ensure Ollama is running in the background.

## Configuration

### Environment Variables
Create a `.env` file in the project root:
```env
PINECONE_API_KEY=your-api-key-here
PINECONE_INDEX_NAME=your-index-name
UPLOAD_FOLDER=uploads
```

### Pinecone Setup
1. Create a free account at [Pinecone](https://www.pinecone.io/)
2. Create an index with:
   - Dimension: 768 (Note: We are using `all-mpnet-base-v2` which is 768 dimensions)
   - Metric: cosine

## Usage

### Start the Application
```bash
python app.py
```

The Gradio interface will launch at `http://127.0.0.1:7860`

### Upload & Index Files
1. Click "Drop files here" or drag files into the upload area
2. Click "Upload & Index"
3. Wait for indexing to complete (status shown in Status box)
4. **First-time users**: PaddleOCR models will download on first use.

### Ask Questions
**General Queries:**
- "What is the system architecture?"
- "Explain the database design"

**Image-Specific:**
- "Show me the workflow diagram"
- "What does the pipeline chart show?"

**Excel-Specific:**
- "What is the percentage of John?"
- "Who has the lowest marks?"
- "What are the English marks of Sarah?"

### Delete Files
1. Select files from the checkbox list
2. Click "Delete Selected"
3. Files and their vectors will be removed

## Project Structure

```
RAG/
├── app.py                 # Main Gradio UI
├── file_manager.py        # File upload/delete operations
├── query_handler.py       # Intelligent query processing & Ollama integration
├── file_reader.py         # Multi-format file reading + OCR
├── embedders.py           # Pinecone & embedding operations
├── ocr_engine.py          # PaddleOCR integration
├── .env                   # Environment variables (create this)
├── .gitignore            # Git ignore file
├── requirements.txt       # Python dependencies
├── uploads/               # Uploaded files storage
└── README.md             # This file
```

## Module Overview

### `app.py`
Clean Gradio interface with minimal business logic

### `file_manager.py`
- File upload and indexing
- Background threading for processing
- File deletion with vector cleanup

### `query_handler.py`
- Excel intelligent parsing (min/max, specific values)
- Integration with Ollama (Llama 3) for answer generation
- Source-specific formatting (Slide/Page/Sheet)

### `file_reader.py`
- PDF text + PaddleOCR for images
- DOCX text extraction (via PDF conversion)
- PPTX slide + image extraction
- Excel row-by-row parsing with sheet names
- Image preprocessing (CLAHE, denoising)

### `embedders.py`
- SentenceTransformer embeddings (all-mpnet-base-v2)
- Pinecone vector operations
- Metadata management

### `ocr_engine.py`
- PaddleOCR initialization and text extraction logic
- Handles image conversion and preprocessing

## Chunking Strategy

### PDF/DOCX
- **Page-level chunking**: Each page becomes a separate chunk
- **Image-level chunking**: Each image (with OCR text) is a separate chunk

### PPTX
- **Slide-level chunking**: Each slide's text is one chunk
- **Image-level chunking**: Each image per slide is a separate chunk

### Excel
- **Row-level chunking**: Each row becomes a separate chunk

## Troubleshooting

### Ollama Not Running
Ensure you have installed Ollama and it is running in the background. Run `ollama serve` if needed.

### PaddleOCR Errors
- **Missing dependencies**: Ensure `paddlepaddle` and `paddleocr` are installed.
- **First run**: It downloads models, which might take time.

### Pinecone Connection Error
Verify API key and index name in `.env` file. Ensure your index dimension matches the model (768).

### File Upload Fails
Check file format is supported and not corrupted.

## License

This project is for educational and personal use.

## Credits

Built with:
- [Gradio](https://gradio.app/) - UI framework
- [Pinecone](https://www.pinecone.io/) - Vector database
- [SentenceTransformers](https://www.sbert.net/) - Embeddings
- [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) - Optical Character Recognition
- [Ollama](https://ollama.com/) - Local LLM runner
- [OpenCV](https://opencv.org/) - Image preprocessing
