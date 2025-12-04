"""
Private RAG System - Main Application
Clean and modular Gradio UI
"""

import gradio as gr
from file_manager import get_file_list, upload_and_index, delete_selected, get_current_status
from query_handler import ask_question

# ─────────────────────── UI ───────────────────────
with gr.Blocks() as demo:
    gr.Markdown("# Private RAG System\n### Upload → Index → Ask → Delete")

    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### File Manager")
            file_list = gr.CheckboxGroup(label="Uploaded Files", choices=get_file_list())
            uploader = gr.File(file_count="multiple", label="Drop files here", file_types=[".pdf",".docx",".pptx",".xlsx",".xls"])

            with gr.Row():
                upload_btn = gr.Button("Upload & Index", variant="primary")
                delete_btn = gr.Button("Delete Selected", variant="stop")

            status_box = gr.Textbox(label="Status", value=get_current_status(), lines=12, interactive=False)

        with gr.Column(scale=2):
            gr.Markdown("### Ask Your Documents")
            question_box = gr.Textbox(lines=5, label="Your Question", placeholder="e.g. Show me the database diagram\nWhat is system architecture?")
            answer_box = gr.Textbox(lines=15, label="Answer", interactive=False)
            ask_btn = gr.Button("Get Answer", variant="primary")

    # Events
    upload_btn.click(upload_and_index, inputs=uploader, outputs=[status_box, file_list])
    delete_btn.click(delete_selected, inputs=file_list, outputs=[status_box, file_list])
    ask_btn.click(ask_question, inputs=question_box, outputs=answer_box)
    question_box.submit(ask_question, question_box, answer_box)

    # Refresh file list on load
    demo.load(lambda: gr.CheckboxGroup(choices=get_file_list()), outputs=file_list)

demo.launch()
