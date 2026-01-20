from flask import Blueprint, render_template, session, redirect, url_for, flash, request, current_app, send_file
from functools import wraps
import os
import json
import re
from io import BytesIO
from pdfminer.high_level import extract_text
from firebase_config import db
from werkzeug.utils import secure_filename

from routes.bloom_rag_controller import (
    get_controller,
    BLOOM_LEVELS
)

mcq_bp = Blueprint(
    "mcq",
    __name__,
    template_folder="../mcq/templates",
    static_folder="../mcq/static",
)

from mcq.mcq_generator import generate_mcqs
from mcq.pdf_reader import extract_text_from_pdf
from mcq.pdf_utils import export_mcqs_to_pdf, export_units_to_pdf

_generated_mcqs = []
_generated_units = {}

_PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
_UPLOAD_DIR = os.path.join(_PROJECT_ROOT, "mcq", "uploads")
_OUTPUT_DIR = os.path.join(_PROJECT_ROOT, "mcq", "outputs")

def login_required(f):
    """
    Decorator to ensure a user is logged in before accessing a route.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('admin.login'))
        return f(*args, **kwargs)
    return decorated_function

def _get_cohere_key():
    """Get Cohere API key from environment."""
    return os.getenv("COHERE_API_KEY")

def _is_ai_available():
    """Check if AI service (Cohere) is available."""
    return bool(_get_cohere_key())


@mcq_bp.route("/generator", methods=['GET', 'POST'])
@login_required
def generator():
    if request.method == 'POST':
        cohere_key = _get_cohere_key()
        if not cohere_key:
            flash("COHERE_API_KEY is not configured. Please set it in your .env file.", "danger")
            return redirect(request.url)
        
        if 'mcq_file' not in request.files:
            flash("No file part in the request.", "danger")
            return redirect(request.url)

        file = request.files['mcq_file']
        if file.filename == '':
            flash("No file selected.", "danger")
            return redirect(request.url)

        if file and file.filename.endswith('.pdf'):
            try:
                # Extract text from PDF
                file_content = file.read()
                pdf_file = BytesIO(file_content)
                extracted_text = extract_text(pdf_file)
                
                # Clean text
                extracted_text = re.sub(r'\n+', ' ', extracted_text)
                extracted_text = re.sub(r'\s+', ' ', extracted_text)
                extracted_text = extracted_text.strip()
                
                if len(extracted_text) < 100:
                    flash("PDF contains very little text to analyze. Please ensure the PDF has sufficient content.", "warning")
                    return redirect(request.url)

                # Generate MCQs using Cohere via Bloom RAG Controller
                controller = get_controller(cohere_key)
                chunks = controller.chunk_text(extracted_text, max_chars=2000)
                
                generated_mcqs = []
                bloom_levels = ["Remember", "Understand", "Apply"]
                
                # Generate questions for each chunk (up to 50 questions)
                max_questions = min(50, len(chunks) * 3)
                questions_per_chunk = max(1, max_questions // len(chunks)) if chunks else 0
                
                for i, chunk in enumerate(chunks):
                    if len(generated_mcqs) >= max_questions:
                        break
                    
                    for j in range(questions_per_chunk):
                        if len(generated_mcqs) >= max_questions:
                            break
                        
                        bloom_level = bloom_levels[(i + j) % len(bloom_levels)]
                        try:
                            question = controller.generate_question_for_chunk(chunk, bloom_level)
                            generated_mcqs.append({
                                "question": question,
                                "options": {
                                    "A": "Option A - Please update",
                                    "B": "Option B - Please update",
                                    "C": "Option C - Please update",
                                    "D": "Option D - Please update"
                                },
                                "correct_answer": "A",
                                "note": f"Generated at {bloom_level} level. Please update options and correct answer."
                            })
                        except Exception as e:
                            current_app.logger.error(f"Error generating MCQ for chunk {i}: {e}")
                            continue
                
                if not generated_mcqs:
                    flash("Could not generate any MCQs from the PDF. Please try with different content.", "warning")
                else:
                    flash(f"Generated {len(generated_mcqs)} questions using Cohere. Please update options and correct answers manually.", "success")
                
                return render_template('mcq_generator.html', generated_mcqs=generated_mcqs)

            except Exception as e:
                current_app.logger.error(f"Error during file processing or AI generation: {e}")
                flash(f"An error occurred: {e}", "danger")
            
            return redirect(url_for('mcq.generator'))

    return render_template("mcq_generator.html")


@mcq_bp.route("/", methods=["GET"])
def mcq_index():
    return render_template("mcq_index.html")


@mcq_bp.route("/single", methods=["GET", "POST"])
def single_pdf():
    global _generated_mcqs
    if request.method == "POST":
        if "pdf_file" not in request.files:
            flash("No file part in the request.", "danger")
            return redirect(request.url)

        file = request.files["pdf_file"]
        if not file or not file.filename:
            flash("No file selected.", "danger")
            return redirect(request.url)

        if not file.filename.lower().endswith(".pdf"):
            flash("Please upload a PDF file.", "danger")
            return redirect(request.url)

        os.makedirs(_UPLOAD_DIR, exist_ok=True)
        filename = secure_filename(file.filename)
        pdf_path = os.path.join(_UPLOAD_DIR, filename)
        file.save(pdf_path)

        text = extract_text_from_pdf(pdf_path)
        if len((text or "").strip()) < 50:
            flash("PDF contains very little text. Please ensure the PDF has sufficient content.", "warning")
            return redirect(request.url)

        _generated_mcqs = generate_mcqs(text, min_questions=30)
        return render_template("preview.html", mcqs=_generated_mcqs)

    return render_template("index.html")


@mcq_bp.route("/multi", methods=["GET", "POST"])
def multi_units():
    global _generated_units
    if request.method == "POST":
        os.makedirs(_UPLOAD_DIR, exist_ok=True)
        _generated_units = {}

        any_uploaded = False
        for unit in range(1, 6):
            field = f"unit{unit}"
            file = request.files.get(field)
            if not file or not file.filename:
                continue

            any_uploaded = True
            if not file.filename.lower().endswith(".pdf"):
                flash(f"Unit {unit}: Please upload a PDF file.", "danger")
                continue

            filename = secure_filename(file.filename)
            pdf_path = os.path.join(_UPLOAD_DIR, f"unit{unit}_{filename}")
            file.save(pdf_path)

            text = extract_text_from_pdf(pdf_path)
            if len((text or "").strip()) < 50:
                flash(f"Unit {unit}: PDF contains very little text.", "warning")
                continue

            _generated_units[f"Unit {unit}"] = generate_mcqs(text, min_questions=30)

        if not any_uploaded:
            flash("Please upload at least one unit PDF.", "warning")
            return redirect(request.url)

        if not _generated_units:
            flash("No unit MCQs could be generated. Please try different PDFs.", "warning")
            return redirect(request.url)

        return render_template("preview_units.html", units=_generated_units)

    return render_template("multi_units.html")


@mcq_bp.route("/download", methods=["GET"])
def download_single():
    if not _generated_mcqs:
        flash("No generated MCQs found. Please generate MCQs first.", "warning")
        return redirect(url_for("mcq.single_pdf"))

    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(_OUTPUT_DIR, "mcqs.pdf")
    if os.path.exists(output_path):
        try:
            os.remove(output_path)
        except Exception:
            pass

    export_mcqs_to_pdf(_generated_mcqs, output_path)
    return send_file(output_path, as_attachment=True, download_name="mcqs.pdf")


@mcq_bp.route("/download-units", methods=["GET"])
def download_units():
    if not _generated_units:
        flash("No generated unit MCQs found. Please generate MCQs first.", "warning")
        return redirect(url_for("mcq.multi_units"))

    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(_OUTPUT_DIR, "mcqs_units.pdf")
    if os.path.exists(output_path):
        try:
            os.remove(output_path)
        except Exception:
            pass

    export_units_to_pdf(_generated_units, output_path)
    return send_file(output_path, as_attachment=True, download_name="mcqs_units.pdf")
