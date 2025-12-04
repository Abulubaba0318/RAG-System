import ollama
from embedders import query_vectors

def parse_excel_answer(question, results):
    """Parse Excel data intelligently based on question keywords"""
    question_lower = question.lower()
    
    # Collect all chunks (rows)
    chunks = []
    for match in results.matches[:10]:  # Get top 10 matches
        meta = match.metadata
        if meta.get('row'):  # Only Excel rows
            chunks.append({
                'text': meta.get('text', ''),
                'row': meta.get('row'),
                'sheet': meta.get('sheet_name', 'Unknown'),
                'source': meta.get('source_file', 'Unknown')
            })
    
    if not chunks:
        return None
    
    # Parse rows
    rows = []
    for chunk in chunks:
        cells = [cell.strip() for cell in chunk['text'].split('|')]
        rows.append({
            'cells': cells,
            'row_num': chunk['row'],
            'sheet': chunk['sheet'],
            'source': chunk['source']
        })
    
    # Assume first row is header
    # Note: This assumes the header row was retrieved in the search results.
    # If the header row is row 1, and it wasn't retrieved, this logic might fail.
    # However, we will proceed with the user's logic as requested.
    if not rows:
        return None

    header_row = min(rows, key=lambda x: x['row_num'])
    headers = [h.lower().replace('_', ' ') for h in header_row['cells']]
    data_rows = [r for r in rows if r['row_num'] > header_row['row_num']]
    
    if not data_rows:
        # If only one row was retrieved (likely the target row), and no header row found
        # We might need to rely on Ollama or try to guess.
        # For now, returning None lets it fall back to Ollama.
        return None
    
    # Detect what user is asking for
    target_column = None
    operation = None
    
    # Column detection
    if 'percentage' in question_lower or 'percent' in question_lower:
        for i, h in enumerate(headers):
            if 'percentage' in h or 'percent' in h:
                target_column = i
                break
    elif 'roll no' in question_lower and 'ids' in question_lower:
        for i, h in enumerate(headers):
            if 'total' in h and 'mark' in h:
                target_column = i
                break
    elif 'total' in question_lower and 'mark' in question_lower:
        for i, h in enumerate(headers):
            if 'total' in h and 'mark' in h:
                target_column = i
                break
    elif 'urdu' in question_lower and 'mark' in question_lower:
        for i, h in enumerate(headers):
            if 'urdu' in h and 'mark' in h:
                target_column = i
                break
    elif 'english' in question_lower and 'mark' in question_lower:
        for i, h in enumerate(headers):
            if 'english' in h and 'mark' in h:
                target_column = i
                break
    elif 'math' in question_lower and 'mark' in question_lower:
        for i, h in enumerate(headers):
            if 'math' in h and 'mark' in h:
                target_column = i
                break
    elif 'grade' in question_lower:
        for i, h in enumerate(headers):
            if 'grade' in h:
                target_column = i
                break
    
    # Operation detection
    if 'lowest' in question_lower or 'minimum' in question_lower or 'min' in question_lower:
        operation = 'min'
    elif 'highest' in question_lower or 'maximum' in question_lower or 'max' in question_lower:
        operation = 'max'
    
    # If asking for specific person's value
    if operation is None and target_column is not None:
        # Find the row that matches best (already retrieved by semantic search)
        best_row = data_rows[0]
        if target_column < len(best_row['cells']):
            value = best_row['cells'][target_column]
            column_name = header_row['cells'][target_column]
            return f"**Answer:** {value}\n\n**Column:** {column_name}\n**Source:** {best_row['source']} | Sheet: {best_row['sheet']} | Row: {best_row['row_num']}"
    
    # If asking for min/max
    if operation and target_column is not None:
        valid_rows = []
        for row in data_rows:
            if target_column < len(row['cells']):
                try:
                    # Try to convert to number
                    value_str = row['cells'][target_column].replace('%', '').strip()
                    value = float(value_str)
                    valid_rows.append((value, row))
                except:
                    continue
        
        if valid_rows:
            if operation == 'min':
                result_value, result_row = min(valid_rows, key=lambda x: x[0])
            else:  # max
                result_value, result_row = max(valid_rows, key=lambda x: x[0])
            
            # Get the full row data
            row_text = ' | '.join(result_row['cells'])
            column_name = header_row['cells'][target_column]
            
            return f"**Answer:** {row_text}\n\n**{column_name}:** {result_value}\n**Source:** {result_row['source']} | Sheet: {result_row['sheet']} | Row: {result_row['row_num']}"
    
    return None


def generate_answer_with_ollama(question, context_chunks):
    """
    Generates an answer using Ollama (Llama 3) based on the provided context.
    """
    if not context_chunks:
        return "I couldn't find any relevant information in the uploaded documents to answer your question."

    # Prepare context string
    context_text = ""
    for i, chunk in enumerate(context_chunks):
        source = chunk['metadata'].get('source_file', 'Unknown')
        text = chunk['metadata'].get('text', '').strip()
        context_text += f"-- Source {i+1} ({source}):\n{text}\n\n"

    # System prompt to guide the model
    system_prompt = """You are an intelligent assistant for a RAG system. 
    Your task is to answer the user's question STRICTLY based on the provided Context.
    
    Rules:
    1. Use ONLY the information from the Context. Do not use outside knowledge.
    2. If the answer is not in the Context, say "I cannot find the answer in the documents."
    3. If the question asks for a comparison (e.g., "difference between X and Y"), synthesize information from different parts of the context to provide a clear comparison.
    4. Be concise and direct. Do not mention "According to the context" or "Based on the provided text". Just give the answer.
    5. If the user asks for a list or steps, format it clearly with bullet points.
    """

    user_prompt = f"""
    Context:
    {context_text}

    Question: 
    {question}

    Answer:
    """

    try:
        response = ollama.chat(model='llama3', messages=[
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_prompt},
        ])
        return response['message']['content']
    except Exception as e:
        return f"Error generating answer with Ollama: {str(e)}"


def ask_question(question):
    """Main query handler with intelligent routing and LLM generation"""
    if not question.strip():
        return "Write a question first!"

    # 1. Expand Query (REMOVED - Using raw question)
    # expanded = expand_query(question)
    
    # 2. Retrieve relevant chunks
    # We fetch fewer chunks (top_k=5) to improve speed while keeping enough context
    results = query_vectors(question, top_k=5)
    
    if not results.matches:
        return "No relevant documents found."

    # 3. Filter and Prepare Context
    # We prioritize high-score matches but give the LLM a good mix
    context_matches = results.matches
    
    # (Optional) Image preference logic can still be applied to boost image chunks
    image_keywords = ['diagram', 'pipeline', 'workflow', 'chart', 'graph', 'picture', 'architecture', 'image', 'figure']
    if any(k in question.lower() for k in image_keywords):
        # Sort to prioritize images if user asked for them
        context_matches = sorted(context_matches, key=lambda x: (x.metadata.get('type') != 'image', -x.score))

    # --- EXCEL LOGIC CHECK ---
    # Check if the top result is from an Excel file
    if context_matches:
        best_match = context_matches[0]
        source_file = best_match.metadata.get('source_file', 'Unknown')
        if source_file.lower().endswith(('.xlsx', '.xls')):
            excel_answer = parse_excel_answer(question, results)
            if excel_answer:
                return excel_answer
    # -------------------------

    # 4. Generate Answer using LLM
    answer = generate_answer_with_ollama(question, context_matches)
    
    # 5. Append Sources (Optional but good for verification)
    # We list unique sources used
    used_files = set()
    for m in context_matches[:5]: # Only show top 5 sources to avoid clutter
        used_files.add(m.metadata.get('source_file', 'Unknown'))
    
    sources_text = "\n\n---\n**Sources:** " + ", ".join(sorted(used_files))
    
    return answer + sources_text
