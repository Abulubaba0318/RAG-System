"""
File Manager Module
Handles file upload, indexing, and deletion operations
"""

import os
import shutil
import threading
import gradio as gr
from file_reader import read_file
from embedders import embed_texts, upsert_chunks, delete_vectors_by_filename

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

current_status = "Ready! Upload files and ask questions"


def get_file_list():
    """Get list of uploaded files"""
    if not os.path.exists(UPLOAD_FOLDER):
        return []
    return sorted([f for f in os.listdir(UPLOAD_FOLDER) if os.path.isfile(os.path.join(UPLOAD_FOLDER, f))])


def create_sliding_window_chunks(raw_chunks, chunk_size=1000, overlap=200):
    """
    Merges raw chunks into a continuous stream and re-chunks them using a sliding window.
    """
    if not raw_chunks:
        return []

    # 1. Flatten all text and keep track of metadata mapping
    all_words = []
    word_metadata_map = [] # Maps each word index to its original chunk metadata

    for chunk in raw_chunks:
        text = chunk.get("text", "")
        words = text.split()
        
        # Store metadata for this block of words
        meta = chunk.copy()
        del meta["text"] # Don't duplicate text in metadata
        
        for _ in words:
            word_metadata_map.append(meta)
        
        all_words.extend(words)

    # 2. Create Sliding Windows
    new_chunks = []
    step = chunk_size - overlap
    
    for i in range(0, len(all_words), step):
        window_words = all_words[i : i + chunk_size]
        window_text = " ".join(window_words)
        
        if not window_text.strip():
            continue

        # Get metadata from the start of the window
        # (We use the metadata of the first word in the window as the primary source)
        start_meta_index = i
        if start_meta_index < len(word_metadata_map):
            base_meta = word_metadata_map[start_meta_index].copy()
        else:
            base_meta = raw_chunks[-1].copy() if raw_chunks else {}
            if "text" in base_meta: del base_meta["text"]

        # Add chunk-specific info
        base_meta["text"] = window_text
        base_meta["chunk_id"] = i // step
        
        new_chunks.append(base_meta)

    return new_chunks


def upload_and_index(files):
    """Upload and index files in background threads"""
    global current_status
    if not files:
        return "No file selected!", gr.CheckboxGroup(choices=get_file_list())

    for file in files:
        filename = os.path.basename(file.name)
        dest_path = os.path.join(UPLOAD_FOLDER, filename)
        shutil.copy(file.name, dest_path)
        current_status += f"\nUploaded → {filename}"

        # Fix: Pass filename and dest_path as default args to capture current values
        def process_file(filename=filename, dest_path=dest_path):
            global current_status
            try:
                import pythoncom
                pythoncom.CoInitialize()
                print(f"Processing started for: {filename}")

                delete_vectors_by_filename(filename)

                chunks = read_file(dest_path)
                print(f"File read complete. Found {len(chunks)} raw chunks.")

                # Separate image chunks from text chunks
                image_chunks = [c for c in chunks if c.get('type') == 'image']
                text_chunks = [c for c in chunks if c.get('type') != 'image']
                
                print(f"Found {len(image_chunks)} image chunks and {len(text_chunks)} text chunks.")

                # Apply Sliding Window Chunking ONLY to text chunks
                if text_chunks:
                    text_chunks = create_sliding_window_chunks(text_chunks, chunk_size=200, overlap=40)
                    print(f"Semantic chunking complete. Created {len(text_chunks)} text chunks.")
                
                # Combine: Keep image chunks separate + chunked text
                chunks = image_chunks + text_chunks
                print(f"Total chunks after processing: {len(chunks)} ({len(image_chunks)} images + {len(text_chunks)} text)")

                for chunk in chunks:
                    chunk["source_file"] = filename

                if not chunks:
                    current_status += f"\n{filename} → No content found"
                    return

                texts = [c["text"] for c in chunks]
                
                print(f"Starting embedding for {len(texts)} chunks...")
                embeddings = embed_texts(texts)
                print("Embedding complete. Starting upsert...")
                
                count = upsert_chunks(chunks, embeddings)
                print(f"Upsert complete. Count: {count}")
                
                current_status += f"\n{filename} → {count} chunks indexed successfully!"

            except Exception as e:
                print(f"ERROR processing {filename}: {e}")
                current_status += f"\nERROR in {filename}: {str(e)}"

        threading.Thread(target=process_file, daemon=True).start()

    return current_status, gr.CheckboxGroup(choices=get_file_list())


def delete_selected(selected_files):
    """Delete selected files from local storage and Pinecone"""
    global current_status
    if not selected_files:
        current_status += "\nSelect files to delete!"
        return current_status, gr.CheckboxGroup(choices=get_file_list())

    for f in selected_files:
        path = os.path.join(UPLOAD_FOLDER, f)
        if os.path.exists(path):
            os.remove(path)
        delete_vectors_by_filename(f)
        current_status += f"\nDeleted → {f}"

    return current_status, gr.CheckboxGroup(choices=get_file_list())


def get_current_status():
    """Get current status message"""
    return current_status
