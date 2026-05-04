import os
import uuid
import socket
import qrcode
from flask import Flask, render_template, request, redirect, url_for, send_from_directory, flash

app = Flask(__name__)
app.secret_key = 'nptel_secret_key_demo'

# Configure upload and QR code directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
QR_FOLDER = os.path.join(BASE_DIR, 'static', 'qrcodes')

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['QR_FOLDER'] = QR_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 # 16 MB max limit

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(QR_FOLDER, exist_ok=True)

# Allowed extensions
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_local_ip():
    try:
        # Create a socket to find the local IP address
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

@app.route('/')
def index():
    return redirect(url_for('admin'))

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        if 'certificate' not in request.files:
            flash('No file part')
            return redirect(request.url)
        
        file = request.files['certificate']
        if file.filename == '':
            flash('No selected file')
            return redirect(url_for('admin'))
        
        if file and allowed_file(file.filename):
            # Generate a unique ID for the certificate
            cert_id = str(uuid.uuid4())
            ext = file.filename.rsplit('.', 1)[1].lower()
            filename = f"{cert_id}.{ext}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Generate URL for the certificate viewer
            # Use the local network IP so it can be scanned from a phone
            local_ip = get_local_ip()
            port = 5000
            viewer_url = f"http://{local_ip}:{port}/cert/{cert_id}"
            
            # Generate QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(viewer_url)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            
            qr_filename = f"qr_{cert_id}.png"
            qr_filepath = os.path.join(app.config['QR_FOLDER'], qr_filename)
            img.save(qr_filepath)
            
            return render_template('index.html', 
                                   success=True, 
                                   qr_code=f"qrcodes/{qr_filename}", 
                                   cert_id=cert_id,
                                   viewer_url=viewer_url)
        
        flash('Invalid file type. Allowed: PDF, PNG, JPG, JPEG')
        return redirect(url_for('admin'))
        
    return render_template('index.html')

@app.route('/cert/<cert_id>')
def view_cert(cert_id):
    # Find the file with the matching cert_id
    found_file = None
    for filename in os.listdir(app.config['UPLOAD_FOLDER']):
        if filename.startswith(cert_id):
            found_file = filename
            break
            
    if not found_file:
        return render_template('view_cert.html', not_found=True)
        
    return render_template('view_cert.html', cert_file=found_file)

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    # Run on 0.0.0.0 to allow access from other devices on the network
    app.run(host='0.0.0.0', port=5000, debug=True)
