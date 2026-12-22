from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os
import qrcode
from twilio.rest import Client
import time
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)

app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY')

app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_WHATSAPP_NUMBER = os.getenv('TWILIO_WHATSAPP_NUMBER')
twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)





db = SQLAlchemy(app)

class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
with app.app_context():
    db.create_all()

class Producto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    precio = db.Column(db.Float, nullable=False)
    def __repr__(self):
        return f'<Producto {self.nombre}>'
with app.app_context():
    db.create_all()

# ----------------------------- Rutas de autenticación -----------------------------
@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        usuario = request.form.get('username')
        clave = request.form.get('password')
        hash_seguro = generate_password_hash(clave, method='scrypt')
        nuevo_usuario = Usuario(username=usuario, password_hash=hash_seguro)
        try:
            db.session.add(nuevo_usuario)
            db.session.commit()
            flash('Registro exitoso. Ahora puedes iniciar sesión.', 'success')
            return redirect(url_for('login'))
        except:
            flash('Error al registrar el usuario.', 'error')

    return render_template('registro.html', title="Registro")

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        clave = request.form.get('password')

        user = Usuario.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, clave):
            session['user_id'] = user.id 
            session['username'] = user.username
            return redirect(url_for('dashboard'))
        else:
            flash('Usuario o contraseña incorrectos.', 'error')

    return render_template('login.html', title="Login")


@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash('Debes iniciar sesión para acceder al dashboard.', 'warning')
        return redirect(url_for('login'))

    return render_template('dashboard.html', nombre=session['username'])


@app.route('/logout')
def logout():
    session.clear()
    flash('Has cerrado sesión exitosamente.', 'info')
    return redirect(url_for('login'))

@app.route('/')
def index():
    productos = Producto.query.all()
    return render_template('index.html', title="Inicio", productos=productos)

@app.route('/api/buscar')
def buscar_producto():
    query = request.args.get('q', '').strip()
    if len(query) < 3:
        return jsonify([])  # Retorna una lista vacía si la consulta es menor a 3 caracteres
    productos = Producto.query.filter(Producto.nombre.ilike(f'%{query}%')).order_by(Producto.nombre.asc()).all()
    return jsonify([{'id': producto.id, 'nombre': producto.nombre, 'precio': producto.precio} for producto in productos])


@app.route('/agregar', methods=['POST'])
def agregar_producto():
    nombre = request.form.get('nombre')
    precio = request.form.get('precio')

    if nombre and precio:
        try:
            precio = float(precio)
            nuevo_producto = Producto(nombre=nombre, precio=precio)
            db.session.add(nuevo_producto)
            db.session.commit()
        except ValueError:
            pass  # Manejar el error de conversión si es necesario

    return redirect(url_for('index'))

@app.route('/borrar/<int:id>')
def eliminar_producto(id):
    producto = Producto.query.get(id)
    if producto:
        db.session.delete(producto)
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/editar/<int:id>', methods=['POST'])
def editar_producto(id):
    producto = Producto.query.get(id)
    if producto:
        producto.nombre = request.form.get('nombre')
        precio = request.form.get('precio')
        if precio:
            try:
                precio = float(precio)
                producto.precio = precio
                db.session.commit()
            except ValueError:
                pass  # Manejar el error de conversión si es necesario

    return redirect(url_for('index'))

@app.route('/')
def home():
    return render_template('index.html', title="Inicio")

@app.route('/servicios')
def servicios():
    servicios = [
        {
            "nombre": "mantenimiento de Pc",
            "descripcion": "servicio de mantenimiento de computadoras",
            "precio": 30000,
            "disponible": True  
        },
        {
            "nombre": "reparacion de hardware",
            "descripcion": "reparación de hardware, incluyendo reemplazo de piezas",
            "precio": 50000,
            "disponible": True
        },
        {
            "nombre": "actualizacion de equipos",
            "descripcion": "servicio de actualización de equipos, incluyendo instalación de software y drivers",
            "precio": 40000,
            "disponible": True
        }
    ]
    return render_template('servicios.html', title="Servicios", servicios=servicios)

@app.route('/contacto', methods=['GET', 'POST'])
def contacto():
    mensaje_error = None
    mensaje_exito = None

    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        email = request.form.get('email', '').strip()
        telefono = request.form.get('telefono', '').strip()
        mensaje = request.form.get('mensaje', '').strip()

        if not nombre or not email or not telefono or not mensaje:
            mensaje_error = "Por favor, complete todos los campos."
        elif '@' not in email or '.' not in email:
            mensaje_error = "Por favor, ingrese un correo electrónico válido."
        elif not telefono.isdigit() or len(telefono) < 7:
            mensaje_error = "Por favor, ingrese un número de teléfono válido."
        else:
            mensaje_exito = "¡Gracias por contactarnos! Nos pondremos en contacto contigo pronto."
            print(f"Nuevo mensaje de contacto:\nNombre: {nombre}\nEmail: {email}\nTeléfono: {telefono}\nMensaje: {mensaje}")
    return render_template('contacto.html', title="Contacto", mensaje_error=mensaje_error, mensaje_exito=mensaje_exito)

@app.route('/reservas')
def formulario_reserva():
    return render_template('reserva.html', titulo="Reservas")

@app.route('/reservar', methods=['POST'])
def reservar():
    nombre = request.form.get('nombre')
    telefono = request.form.get('telefono')
    servicio = request.form.get('servicio')
    if not nombre or not telefono or not servicio:
        flash('Por favor, complete todos los campos.', 'error')
        return redirect(url_for('index'))
    ticket_id = "TKT-2026-01"
    try:
        qr_data = f"Nombre: {nombre}\nTeléfono: {telefono}\nServicio: {servicio}\nTicket ID: {ticket_id}"
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(qr_data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        ruta_qr = f"static/qr_{ticket_id}.png"
        os.makedirs("static/qr_codes", exist_ok=True)
        img.save(ruta_qr)
    except Exception as e:
        print(f"Error al generar el código QR: {e}")
        flash('Error al generar el código QR.', 'error')
        return redirect(url_for('index'))
    try:
        mensaje_texto = f"Hola {nombre}, tu reserva para el servicio '{servicio}' ha sido confirmada. Tu Ticket ID es: {ticket_id}. Presenta este código QR al llegar: {request.url_root}{ruta_qr}"
        mensaje = twilio_client.messages.create(
            body=mensaje_texto,
            from_=TWILIO_WHATSAPP_NUMBER,
            to=f'whatsapp:+{telefono}'
        )
        print(f"Mensaje enviado: SID {mensaje.sid}")
        flash('Reserva realizada con éxito. Se ha enviado un mensaje de confirmación a tu WhatsApp.', 'success')
    except Exception as e:
        print(f"Error al enviar el mensaje de WhatsApp: {e}")
        flash('Error al enviar el mensaje de confirmación por WhatsApp.', 'error')
        return redirect(url_for('index'))


    # --- ENDPOINTS API AUXILIARES CON LATENCIA
@app.route('/api/reservas', methods=['GET'])
def api_obtener_reservas():
    if 'user_id' not in session:
        return jsonify({"error": "No autorizado"}), 403
    time.sleep(2)  # Simula una latencia de 2 segundos
    if 'mock_reservas' not in session:
        session['mock_reservas'] = []
    return jsonify(session['mock_reservas'])

@app.route('/api/reservas/crear', methods=['POST'])
def api_crear_reserva_simulada():
    if 'user_id' not in session:
        return jsonify({"error": "No autorizado"}), 403
    time.sleep(2)  # Simula una latencia de 2 segundos
    import random
    servicios = ["mantenimiento de Pc", "reparacion de hardware", "actualizacion de equipos"]
    id_ticket = f"MOCK-{random.randint(1000, 9999):04d}"
    nueva_reserva = {
        "id": id_ticket,
        "servicio": random.choice(servicios),
        "estado": "Confirmada"
    }
    if 'mock_reservas' not in session:
        session['mock_reservas'] = []
    reservas = session['mock_reservas']
    reservas.append(nueva_reserva)
    session['mock_reservas'] = reservas
    return jsonify(nueva_reserva), 201

@app.route('/api/reservas/limpiar', methods=['POST'])
def api_eliminar_reservas_simuladas():
    if 'user_id' not in session:
        return jsonify({"error": "No autorizado"}), 403
    time.sleep(2)  # Simula una latencia de 2 segundos
    session['mock_reservas'] = []
    return jsonify({"status": "success"}), 200

if __name__ == '__main__':
    app.run(debug=True)
