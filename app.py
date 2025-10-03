from flask import Flask, redirect, render_template, request, url_for
from flask_socketio import SocketIO, emit
from werkzeug.utils import secure_filename
from pyngrok import ngrok
from flask_sqlalchemy import SQLAlchemy
import uuid
from datetime import datetime
import random

app = Flask(__name__)

socketio = SocketIO(app)

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Database models
class Room(db.Model):
    id = db.Column(db.String, primary_key=True)
    code = db.Column(db.String(8), unique=True, nullable=False)
    host_uuid = db.Column(db.String, unique=True)
    name = db.Column(db.String(100))
    date_of_creation = db.Column(db.DateTime, default=datetime.utcnow)


#App data
port = 5000
is_online = False


#Routes
@app.route('/')
def home():
    return render_template('index.html', is_online=is_online)
    


#Customer function
#Redirects customer as host to the room page
@app.route('/create_drive', methods=['POST'])
def create_drive():
    #TODO: code needs to be unique, also maybe add characters to the code
    room = Room(id=str(uuid.uuid4()), code=str(random.randint(10**7, 10**8 - 1)), host_uuid=str(uuid.uuid4()), name="")
    db.session.add(room)
    db.session.commit() #Store in db
    #Customer clicks here to create room.
    return redirect(url_for("room", room_id=room.id, host = 'True', host_uuid=room.host_uuid)) #Customer is the host.


#Printer function
#Redirects printer as the 'participant' to the room page
@app.route('/join_room', methods=['POST'])
def join_room():
    code = request.form.get('code')
    room = Room.query.filter_by(code=code).first() #Fetch room from db
    if room:
        return redirect(url_for("room", room_id=room.id, host = 'False'))  #Printer is not the host
    return "Room not found", 404


#Temporary room
@app.route('/room')
def room():
    #Get Room
    room_id = request.args.get('room_id')
    room = Room.query.filter_by(id=room_id).first()

    #Check if host (customer) or participant (printer)
    is_host = request.args.get('host')
    if is_host == 'True':
        host_uuid = request.args.get('host_uuid')
        if room.host_uuid != host_uuid:   #If someone tries to access host page without being the host (if someone is messing around)
            return "Access denied", 403
    
    if is_host == 'True':
        return render_template('room_host.html', room = room, is_online=is_online)  #For customers
    else:
        return render_template('room_participant.html', room = room, is_online=is_online)  #For printers


#Customer after uploading files
@app.route('/submitfiles', methods=['POST'])
def submitfiles():
    data = request.files.getlist('file')   #List of files that the customer submitted
    for file in data:
        filename = secure_filename(file.filename)
        file.save(f'static/uploads/{filename}')    #Saving files. NOT IN THE PRINTER'S COMPUTER. Saved in the server's computer
    
    socketio.emit('new_files', {'files': [secure_filename(file.filename) for file in data]})
    return redirect(url_for('home'))  #After uploading customer gets sent to home page.

if __name__ == '__main__':
    with app.app_context():   # Create database tables if they don't exist
        db.create_all()
       
    if not is_online:
        public_url = ngrok.connect(port).public_url
        print(f"public url: {public_url}")
    socketio.run(app, debug=True, port=5000)



    #TODO:
    #1. Allow only .pdf, .docx, .png, .jpg, .jpeg files to be uploaded