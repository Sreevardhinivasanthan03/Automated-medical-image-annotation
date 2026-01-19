from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import json
from datetime import datetime
import base64
from io import BytesIO
from PIL import Image
import uuid

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff'}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Create upload folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs('projects', exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ==================== STATIC FILES ====================

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:filename>')
def serve_static(filename):
    if filename.endswith('.html'):
        return send_from_directory('pages', filename)
    elif filename.startswith('css/'):
        return send_from_directory('css', filename.split('/', 1)[1])
    elif filename.startswith('js/'):
        return send_from_directory('js', filename.split('/', 1)[1])
    elif filename.startswith('assets/'):
        return send_from_directory('assets', filename.split('/', 1)[1])
    return send_from_directory('.', filename)

# ==================== API ENDPOINTS ====================

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle image file upload"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'File type not allowed. Use PNG, JPG, GIF, BMP, or TIFF'}), 400
        
        # Save file with unique name
        filename = secure_filename(file.filename)
        unique_name = f"{uuid.uuid4()}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
        file.save(filepath)
        
        # Get image info
        img = Image.open(filepath)
        width, height = img.size
        
        return jsonify({
            'success': True,
            'filename': unique_name,
            'original_name': filename,
            'size': os.path.getsize(filepath),
            'width': width,
            'height': height,
            'url': f'/uploads/{unique_name}'
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/ai-annotate', methods=['POST'])
def ai_annotate():
    """Simulate AI annotation of an image"""
    try:
        data = request.json
        image_path = data.get('image_path', '')
        
        if not image_path:
            return jsonify({'error': 'No image path provided'}), 400
        
        # Simulate AI annotation - returns detected regions
        annotations = {
            'success': True,
            'annotations': [
                {
                    'type': 'rectangle',
                    'x': 50,
                    'y': 50,
                    'width': 150,
                    'height': 200,
                    'label': 'Detected Region 1',
                    'confidence': 0.92,
                    'color': '#FF6B6B'
                },
                {
                    'type': 'circle',
                    'x': 300,
                    'y': 150,
                    'radius': 75,
                    'label': 'Detected Anomaly',
                    'confidence': 0.87,
                    'color': '#FF5252'
                },
                {
                    'type': 'polygon',
                    'points': [[200, 350], [350, 300], [400, 450], [250, 480]],
                    'label': 'Tissue Area',
                    'confidence': 0.85,
                    'color': '#FFD93D'
                }
            ],
            'processing_time': 2.5,
            'model': 'MedAnnotate AI v1.0'
        }
        
        return jsonify(annotations), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/save-project', methods=['POST'])
def save_project():
    """Save annotation project"""
    try:
        data = request.json
        project_id = str(uuid.uuid4())
        
        project = {
            'id': project_id,
            'name': data.get('name', 'Untitled Project'),
            'created': datetime.now().isoformat(),
            'images': data.get('images', []),
            'annotations': data.get('annotations', [])
        }
        
        # Save to file
        filepath = os.path.join('projects', f'{project_id}.json')
        with open(filepath, 'w') as f:
            json.dump(project, f, indent=2)
        
        return jsonify({
            'success': True,
            'project_id': project_id,
            'message': 'Project saved successfully'
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/projects', methods=['GET'])
def get_projects():
    """Get all saved projects"""
    try:
        projects = []
        for filename in os.listdir('projects'):
            if filename.endswith('.json'):
                with open(os.path.join('projects', filename), 'r') as f:
                    project = json.load(f)
                    projects.append(project)
        
        return jsonify({
            'success': True,
            'projects': projects,
            'count': len(projects)
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/project/<project_id>', methods=['GET'])
def get_project(project_id):
    """Get specific project"""
    try:
        filepath = os.path.join('projects', f'{project_id}.json')
        
        if not os.path.exists(filepath):
            return jsonify({'error': 'Project not found'}), 404
        
        with open(filepath, 'r') as f:
            project = json.load(f)
        
        return jsonify({
            'success': True,
            'project': project
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/export-image', methods=['POST'])
def export_image():
    """Export annotated image"""
    try:
        data = request.json
        image_data = data.get('image_data', '')
        filename = data.get('filename', 'annotated_image.png')
        
        if not image_data.startswith('data:image'):
            return jsonify({'error': 'Invalid image data'}), 400
        
        # Convert base64 to image
        header, encoded = image_data.split(',', 1)
        img_data = base64.b64decode(encoded)
        
        # Save to uploads folder
        unique_name = f"{uuid.uuid4()}_export_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
        
        with open(filepath, 'wb') as f:
            f.write(img_data)
        
        return jsonify({
            'success': True,
            'filename': unique_name,
            'url': f'/uploads/{unique_name}',
            'message': 'Image exported successfully'
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/uploads/<filename>', methods=['GET'])
def download_file(filename):
    """Download uploaded or exported file"""
    try:
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    except Exception as e:
        return jsonify({'error': str(e)}), 404

@app.route('/api/delete-file/<filename>', methods=['DELETE'])
def delete_file(filename):
    """Delete uploaded file"""
    try:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        os.remove(filepath)
        
        return jsonify({
            'success': True,
            'message': 'File deleted successfully'
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/delete-project/<project_id>', methods=['DELETE'])
def delete_project(project_id):
    """Delete project"""
    try:
        filepath = os.path.join('projects', f'{project_id}.json')
        
        if not os.path.exists(filepath):
            return jsonify({'error': 'Project not found'}), 404
        
        os.remove(filepath)
        
        return jsonify({
            'success': True,
            'message': 'Project deleted successfully'
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'online',
        'service': 'MedAnnotate Backend',
        'version': '1.0.0',
        'timestamp': datetime.now().isoformat()
    }), 200

# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    print("🏥 MedAnnotate Backend Server Starting...")
    print("📍 Serving on http://127.0.0.1:8000")
    print("📁 Upload folder: ./uploads")
    print("💾 Projects folder: ./projects")
    print("✅ CORS enabled")
    app.run(host='127.0.0.1', port=8000, debug=True)
